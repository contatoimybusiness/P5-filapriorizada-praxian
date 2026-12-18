"""Regras da fila: consentimento, critérios, score, ordem e marca 'recuperar'.

Tudo aqui é código determinístico: nenhuma chamada a modelo de IA.
"""
import json
from datetime import date
from pathlib import Path

PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"

# Pesos declarados no plano (docs/plano.md). Máximo: 30 + 25 + 20 + 15 + 10 = 100.
PONTOS_CURSO_ABERTO = 30
PONTOS_AGUARDANDO_RETORNO = 25
PONTOS_LEAD_NOVO = 20
PONTOS_ORIGEM = {"indicacao": 15, "evento": 15, "parceiro": 10, "site": 5, "instagram": 0, "whatsapp": 0}
PONTOS_CADASTRO_COMPLETO = 10

LIMITE_AGUARDANDO_RETORNO = 14  # até 14 dias sem contato
LIMITE_LEAD_NOVO = 7            # até 7 dias de cadastro
LIMITE_RECUPERAR = 30           # MAIS de 30 dias sem contato

MOTIVO_SEM_CONSENTIMENTO = "sem consentimento para contato"


def ler_dados():
    """Lê os leads e o catálogo (snapshot). Devolve (leads, catalogo {codigo: proxima_turma})."""
    with open(PASTA_DADOS / "leads.json", encoding="utf-8") as f:
        leads = json.load(f)
    with open(PASTA_DADOS / "catalogo_snapshot_2026-12-07.json", encoding="utf-8") as f:
        cursos = json.load(f)["cursos"]
    catalogo = {c["codigo"]: c["proxima_turma"] for c in cursos}
    return leads, catalogo


def para_data(texto):
    """Converte 'AAAA-MM-DD' em date; vazio ou None vira None."""
    return date.fromisoformat(texto) if texto else None


def dias_sem_contato(lead, ref):
    """Dias desde o último contato; se nunca foi contatado, desde o cadastro."""
    base = para_data(lead["data_ultimo_contato"]) or para_data(lead["data_cadastro"])
    return (ref - base).days


def curso_aberto(lead, catalogo, ref):
    """O curso é um código do catálogo e a turma ainda não começou (ou é 'Início imediato')."""
    turma = catalogo.get(lead["curso_interesse"])
    if turma is None:  # texto livre, vazio ou código que não existe
        return False
    if turma == "Início imediato":
        return True
    return para_data(turma) > ref


def aguardando_retorno(lead, ref):
    """Status 'aguardando_retorno' e até 14 dias sem contato."""
    return lead["ultimo_status"] == "aguardando_retorno" and dias_sem_contato(lead, ref) <= LIMITE_AGUARDANDO_RETORNO


def lead_novo(lead, ref):
    """Até 7 dias de cadastro e nunca contatado."""
    dias_cadastro = (ref - para_data(lead["data_cadastro"])).days
    return lead["data_ultimo_contato"] is None and dias_cadastro <= LIMITE_LEAD_NOVO


def cadastro_completo(lead, catalogo):
    """Tem e-mail, telefone, cidade e um código de curso que existe no catálogo."""
    return bool(lead["email"] and lead["telefone"] and lead["cidade"]) and lead["curso_interesse"] in catalogo


def pontuar(lead, catalogo, ref):
    """Devolve só os critérios que pontuaram, com os pontos: {criterio: pontos}.

    Não usa idade, gênero, nacionalidade nem a observação.
    """
    criterios = {}
    if curso_aberto(lead, catalogo, ref):
        criterios["curso_aberto"] = PONTOS_CURSO_ABERTO
    if aguardando_retorno(lead, ref):
        criterios["aguardando_retorno"] = PONTOS_AGUARDANDO_RETORNO
    if lead_novo(lead, ref):
        criterios["lead_novo"] = PONTOS_LEAD_NOVO
    pontos_origem = PONTOS_ORIGEM.get(lead["origem"], 0)
    if pontos_origem > 0:
        criterios["origem"] = pontos_origem
    if cadastro_completo(lead, catalogo):
        criterios["cadastro_completo"] = PONTOS_CADASTRO_COMPLETO
    return criterios


def montar_fila(leads, catalogo, ref):
    """Monta a fila ordenada e a lista de quem ficou fora.

    Ordem: maior score, depois cadastro mais antigo, depois lead_id.
    """
    fila, fora = [], []
    for lead in leads:
        if not lead["consentimento_contato"]:
            fora.append({"lead_id": lead["lead_id"], "motivo_fora": MOTIVO_SEM_CONSENTIMENTO})
            continue
        criterios = pontuar(lead, catalogo, ref)
        dias = dias_sem_contato(lead, ref)
        fila.append({
            "lead_id": lead["lead_id"],
            "score": sum(criterios.values()),
            "criterios": criterios,
            "dias_sem_contato": dias,
            "recuperar": dias > LIMITE_RECUPERAR,
            "data_cadastro": lead["data_cadastro"],
        })

    fila.sort(key=lambda item: (-item["score"], item["data_cadastro"], item["lead_id"]))
    for posicao, item in enumerate(fila, start=1):
        item["posicao"] = posicao
    return fila, fora
