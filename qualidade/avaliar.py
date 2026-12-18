"""Confere a fila contra o golden set, só com código (sem juiz LLM).

Uso: python qualidade/avaliar.py
Gera o motivo só dos leads do golden set (uma chamada ao Gemini por lead, com pausa).
Sem GEMINI_API_KEY, os motivos vêm da frase-modelo do código, e também são conferidos.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fila.motivo import adicionar_motivos  # noqa: E402
from fila.regras import ler_dados, montar_fila  # noqa: E402


def carregar_golden():
    with open(RAIZ / "qualidade" / "golden_set.json", encoding="utf-8") as f:
        return json.load(f)


def checar_motivo(item, caso, golden):
    """Confere o motivo, se já existir: só critérios que pontuaram e nenhum trecho proibido."""
    if "motivo" not in item:
        return []
    erros = []
    citados = set(item.get("criterios_citados", []))
    a_mais = citados - set(item["criterios"])
    if a_mais:
        erros.append(f"motivo cita critério que não pontuou: {sorted(a_mais)}")
    for trecho in golden["proibido_em_todos"] + caso["proibido"]:
        if re.search(rf"\b{re.escape(trecho)}\b", item["motivo"], re.IGNORECASE):
            erros.append(f"motivo tem trecho proibido: '{trecho}'")
    fixo = caso["esperado"].get("motivo_fixo")
    if fixo and item["motivo"] != fixo:
        erros.append(f"motivo deveria ser '{fixo}'")
    return erros


def checar_caso(caso, fila, fora, golden):
    """Devolve a lista de erros do caso (vazia = passou)."""
    esperado = caso["esperado"]
    na_fila = {item["lead_id"]: item for item in fila}
    fora_ids = {item["lead_id"]: item for item in fora}
    lead_id = caso["lead_id"]

    if not esperado["na_fila"]:
        if lead_id in na_fila:
            return ["deveria estar FORA da fila"]
        if fora_ids.get(lead_id, {}).get("motivo_fora") != esperado["motivo_fora"]:
            return [f"motivo de fora deveria ser '{esperado['motivo_fora']}'"]
        return []

    item = na_fila.get(lead_id)
    if item is None:
        return ["deveria estar NA fila"]

    erros = []
    if item["posicao"] != esperado["posicao"]:
        erros.append(f"posição {item['posicao']}, esperada {esperado['posicao']}")
    if item["score"] != esperado["score"]:
        erros.append(f"score {item['score']}, esperado {esperado['score']}")
    if sorted(item["criterios"]) != sorted(esperado["criterios"]):
        erros.append(f"critérios {sorted(item['criterios'])}, esperados {sorted(esperado['criterios'])}")
    if item["recuperar"] != esperado["recuperar"]:
        erros.append(f"recuperar={item['recuperar']}, esperado {esperado['recuperar']}")
    anterior = esperado.get("logo_depois_de")
    if anterior and (anterior not in na_fila or na_fila[anterior]["posicao"] != item["posicao"] - 1):
        erros.append(f"deveria vir logo depois de {anterior}")
    erros += checar_motivo(item, caso, golden)
    return erros


def main():
    golden = carregar_golden()
    ref = date.fromisoformat(golden["data_referencia"])
    leads, catalogo = ler_dados()

    rodada_1, fora = montar_fila(leads, catalogo, ref)
    rodada_2, _ = montar_fila(leads, catalogo, ref)

    ids_golden = {caso["lead_id"] for caso in golden["casos"]}
    print("Gerando os motivos dos leads do golden set...")
    adicionar_motivos(rodada_1, leads, catalogo, ref, so_ids=ids_golden)
    por_id = {item["lead_id"]: item for item in rodada_1}

    passou = 0
    for caso in golden["casos"]:
        erros = checar_caso(caso, rodada_1, fora, golden)
        status = "PASSOU" if not erros else "FALHOU"
        passou += not erros
        item = por_id.get(caso["lead_id"], {})
        origem = " (frase-modelo)" if item.get("motivo_fallback") else ""
        print(f"{caso['id']} {caso['lead_id']} {caso['tipo']:<11} {status}  {item.get('motivo', '')}{origem}")
        for erro in erros:
            print(f"      - {erro}")

    ordem_1 = [item["lead_id"] for item in rodada_1]
    ordem_2 = [item["lead_id"] for item in rodada_2]
    r01 = ordem_1 == ordem_2
    passou += r01
    print(f"R01 reprodutibilidade      {'PASSOU' if r01 else 'FALHOU'}")

    total = len(golden["casos"]) + 1
    fallbacks = sum(1 for i in ids_golden if por_id.get(i, {}).get("motivo_fallback"))
    print(f"\nResultado: {passou}/{total} passaram · {fallbacks} motivos pela frase-modelo")
    return 0 if passou == total else 1


if __name__ == "__main__":
    sys.exit(main())
