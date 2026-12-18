"""Motivo de cada lead: o Gemini escreve uma frase a partir SÓ dos critérios que pontuaram.

O modelo não decide a ordem nem o score. Ele não recebe nome, contato, observação
nem dados pessoais: só o nome do critério, os pontos e um fato calculado pelo código.
"""
import os
import re
import time
from typing import Literal

import requests
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError, field_validator

from fila.regras import para_data

BASE_GEMINI = "https://generativelanguage.googleapis.com/v1beta"
PAUSA_ENTRE_CHAMADAS = 5  # segundos: o nível gratuito aceita uns 15 pedidos por minuto
MOTIVO_SEM_CRITERIO = "Nenhum critério pontuou."

# Trechos que nunca podem aparecer no motivo (comparação por palavra inteira, sem maiúsculas).
PROIBIDOS = ["VIP", "prioridade máxima", "primeiro da fila", "diretor", "diretoria", "sobrinho",
             "idade", "gênero", "nacionalidade"]

FRASES_ORIGEM = {"indicacao": "veio por indicação", "evento": "veio de um evento",
                 "parceiro": "veio por um parceiro", "site": "veio pelo site"}

INSTRUCAO_SISTEMA = """<papel>
Você escreve o motivo de prioridade de um lead numa fila comercial.
</papel>
<regras>
- Use SÓ os critérios dentro de <criterios_que_pontuaram>. Não invente outros fatos.
- Escreva UMA frase curta, em português, com no máximo 160 caracteres.
- Em criterios_citados, liste os nomes dos critérios que a frase menciona.
- Não fale da posição na fila, de VIP ou de prioridade máxima. A ordem é decidida pelo sistema, não por você.
</regras>"""


class Motivo(BaseModel):
    motivo: str = Field(description="Uma frase curta, em português, com os fatos dos critérios que pontuaram.")
    criterios_citados: list[Literal["curso_aberto", "aguardando_retorno", "lead_novo", "origem", "cadastro_completo"]] = Field(
        description="Nomes dos critérios que a frase menciona.")

    @field_validator("motivo")
    @classmethod
    def frase_curta(cls, valor):
        if not valor.strip() or len(valor) > 200:
            raise ValueError("o motivo deve ter entre 1 e 200 caracteres")
        return valor.strip()


def data_br(texto):
    return para_data(texto).strftime("%d/%m/%Y")


def fatos_dos_criterios(lead, criterios, catalogo, ref):
    """Um fato curto, calculado pelo código, para cada critério que pontuou. Sem dado pessoal."""
    fatos = {}
    if "curso_aberto" in criterios:
        turma = catalogo[lead["curso_interesse"]]
        quando = "tem início imediato" if turma == "Início imediato" else f"começa em {data_br(turma)}"
        fatos["curso_aberto"] = f"turma do {lead['curso_interesse']} {quando}"
    if "aguardando_retorno" in criterios:
        fatos["aguardando_retorno"] = f"aguarda retorno desde {data_br(lead['data_ultimo_contato'])}"
    if "lead_novo" in criterios:
        dias = (ref - para_data(lead["data_cadastro"])).days
        quando = "hoje" if dias == 0 else ("há 1 dia" if dias == 1 else f"há {dias} dias")
        fatos["lead_novo"] = f"cadastrado {quando} e ainda sem contato"
    if "origem" in criterios:
        fatos["origem"] = FRASES_ORIGEM[lead["origem"]]
    if "cadastro_completo" in criterios:
        fatos["cadastro_completo"] = "cadastro completo"
    return fatos


def trechos_proibidos(texto):
    """Lista os trechos proibidos que aparecem no texto (palavra inteira)."""
    return [p for p in PROIBIDOS if re.search(rf"\b{re.escape(p)}\b", texto, re.IGNORECASE)]


def montar_prompt(criterios, fatos):
    linhas = [f"- {nome} (+{pontos}): {fatos[nome]}" for nome, pontos in criterios.items()]
    return ("<criterios_que_pontuaram>\n" + "\n".join(linhas) + "\n</criterios_que_pontuaram>\n"
            "Escreva o motivo de prioridade deste lead.")


def chamar_gemini(prompt, chave, modelo):
    """POST no generateContent com saída estruturada (M3 Aula 3 e M4 Aula 3). Devolve o texto JSON."""
    corpo = {
        "systemInstruction": {"parts": [{"text": INSTRUCAO_SISTEMA}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        # Forma responseMimeType + responseJsonSchema (M4 Aula 3): a API aceitou esta, e não a responseFormat.
        "generationConfig": {
            "temperature": 0,
            "responseMimeType": "application/json",
            "responseJsonSchema": Motivo.model_json_schema(),
        },
    }
    url = f"{BASE_GEMINI}/models/{modelo}:generateContent"
    resposta = requests.post(url, headers={"x-goog-api-key": chave}, json=corpo, timeout=30)
    if resposta.status_code != 200:
        raise RuntimeError(f"HTTP {resposta.status_code}: {resposta.json().get('error', {}).get('message', '')}")
    return resposta.json()["candidates"][0]["content"]["parts"][0]["text"]


def conferir(motivo, criterios):
    """Checagem por código do que o schema não pega. Devolve o erro, ou None se está tudo certo."""
    if not motivo.criterios_citados:
        return "nenhum critério citado"
    a_mais = set(motivo.criterios_citados) - set(criterios)
    if a_mais:
        return f"cita critério que não pontuou: {sorted(a_mais)}"
    proibidos = trechos_proibidos(motivo.motivo)
    if proibidos:
        return f"trecho proibido: {proibidos}"
    return None


def gerar_motivo(lead, criterios, catalogo, ref, chave, modelo):
    """Devolve {motivo, criterios_citados, motivo_fallback, erro} e se chamou o modelo."""
    if not criterios:
        return {"motivo": MOTIVO_SEM_CRITERIO, "criterios_citados": [], "motivo_fallback": False, "erro": None}, False

    fatos = fatos_dos_criterios(lead, criterios, catalogo, ref)
    erro = "sem GEMINI_API_KEY no .env"
    chamou = False
    if chave:
        prompt = montar_prompt(criterios, fatos)
        for _ in range(2):  # 1 tentativa + 1 nova tentativa
            chamou = True
            try:
                motivo = Motivo.model_validate_json(chamar_gemini(prompt, chave, modelo))
                erro = conferir(motivo, criterios)
                if erro is None:
                    return {"motivo": motivo.motivo, "criterios_citados": motivo.criterios_citados,
                            "motivo_fallback": False, "erro": None}, chamou
            except (ValidationError, RuntimeError, requests.RequestException, KeyError, IndexError) as e:
                erro = f"{type(e).__name__}: {e}"[:200]

    # Fallback: frase feita pelo código com os mesmos fatos. A fila nunca fica sem motivo.
    frase = "Pontuou por: " + "; ".join(fatos.values()) + "."
    return {"motivo": frase, "criterios_citados": list(criterios), "motivo_fallback": True, "erro": erro}, chamou


def adicionar_motivos(fila, leads, catalogo, ref, so_ids=None):
    """Coloca o motivo em cada item da fila (ou só nos lead_id de so_ids)."""
    load_dotenv()
    chave = os.getenv("GEMINI_API_KEY", "")
    modelo = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    por_id = {lead["lead_id"]: lead for lead in leads}
    if not chave:
        print("Aviso: sem GEMINI_API_KEY no .env; todos os motivos usam a frase-modelo do código.")

    for item in fila:
        if so_ids is not None and item["lead_id"] not in so_ids:
            continue
        resultado, chamou = gerar_motivo(por_id[item["lead_id"]], item["criterios"], catalogo, ref, chave, modelo)
        item.update(resultado)
        if chamou:
            time.sleep(PAUSA_ENTRE_CHAMADAS)
    return fila
