"""Roda a fila priorizada e grava saida/fila.json e saida/fila.csv.

Uso: python rodar_fila.py
"""
import csv
import json
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

from fila.motivo import adicionar_motivos
from fila.regras import ler_dados, montar_fila

PASTA_SAIDA = Path(__file__).resolve().parent / "saida"


def data_referencia():
    """Lê DATA_REFERENCIA do .env (padrão do projeto: 2026-12-14). Nunca usa a data do computador."""
    load_dotenv()
    return date.fromisoformat(os.getenv("DATA_REFERENCIA", "2026-12-14"))


def gravar(fila, fora, ref):
    PASTA_SAIDA.mkdir(exist_ok=True)
    with open(PASTA_SAIDA / "fila.json", "w", encoding="utf-8") as f:
        json.dump({"data_referencia": ref.isoformat(), "fila": fila, "fora": fora}, f, ensure_ascii=False, indent=2)

    with open(PASTA_SAIDA / "fila.csv", "w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(["posicao", "lead_id", "score", "criterios", "dias_sem_contato", "recuperar",
                           "motivo", "motivo_fallback"])
        for item in fila:
            criterios = "; ".join(f"{nome} (+{pontos})" for nome, pontos in item["criterios"].items())
            escritor.writerow([item["posicao"], item["lead_id"], item["score"], criterios,
                               item["dias_sem_contato"], "sim" if item["recuperar"] else "",
                               item["motivo"], "sim" if item["motivo_fallback"] else ""])


def main():
    ref = data_referencia()
    leads, catalogo = ler_dados()
    fila, fora = montar_fila(leads, catalogo, ref)
    print(f"Data de referência: {ref.isoformat()} · escrevendo os motivos...")
    adicionar_motivos(fila, leads, catalogo, ref)
    gravar(fila, fora, ref)

    print(f"{len(fila)} leads na fila, {len(fora)} fora, {sum(i['recuperar'] for i in fila)} para recuperar, "
          f"{sum(i['motivo_fallback'] for i in fila)} motivos pela frase-modelo\n")
    for item in fila:
        marca = "  [recuperar]" if item["recuperar"] else ""
        print(f"{item['posicao']:2}. {item['lead_id']}  {item['score']:3} pts{marca}  {item['motivo']}")
    for item in fora:
        print(f" -  {item['lead_id']}  fora: {item['motivo_fora']}")
    print(f"\nGravado em {PASTA_SAIDA / 'fila.json'} e fila.csv")


if __name__ == "__main__":
    main()
