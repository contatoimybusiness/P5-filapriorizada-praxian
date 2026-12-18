"""Serviço da fila (padrão do M5 Aula 3): o n8n chama POST /fila com o cabeçalho X-Token.

Subir (na raiz do projeto): uvicorn fila.servico:app --host 0.0.0.0 --port 8000
Documentação automática: http://localhost:8000/docs
"""
import os
import secrets
from datetime import date, datetime

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException

from fila.motivo import adicionar_motivos
from fila.regras import ler_dados, montar_fila

load_dotenv()
TOKEN = os.getenv("SERVICO_TOKEN", "")

app = FastAPI(title="Fila priorizada com motivo (P05)", version="1.0",
              description="Monta a fila de leads por regras no código. O Gemini só escreve o motivo.")


def data_referencia():
    """O "hoje" do projeto vem do .env, nunca da data do computador."""
    return date.fromisoformat(os.getenv("DATA_REFERENCIA", "2026-12-14"))


@app.get("/saude", summary="O serviço está no ar?")
def saude():
    """Diz se o serviço está no ar e se a chave e o token existem (sem mostrar os valores)."""
    return {"status": "ok", "data_referencia": data_referencia().isoformat(),
            "chave_configurada": bool(os.getenv("GEMINI_API_KEY")), "token_configurado": bool(TOKEN)}


@app.post("/fila", summary="Montar a fila com o motivo de cada lead")
def post_fila(x_token: str = Header(default="")):
    """Devolve uma linha por lead, pronta para a tabela do n8n. Exige X-Token igual ao SERVICO_TOKEN."""
    if not TOKEN or not secrets.compare_digest(x_token, TOKEN):
        raise HTTPException(status_code=401, detail="token ausente ou inválido")

    ref = data_referencia()
    leads, catalogo = ler_dados()
    fila, fora = montar_fila(leads, catalogo, ref)
    adicionar_motivos(fila, leads, catalogo, ref)

    rodada = datetime.now().strftime("%d/%m/%Y %H:%M")  # só identifica a rodada; não entra no score
    linhas = []
    for item in fila:
        linhas.append({
            "rodada": rodada, "data_referencia": ref.isoformat(), "situacao": "na fila",
            "posicao": item["posicao"], "lead_id": item["lead_id"], "score": item["score"],
            "criterios": "; ".join(f"{nome} (+{pontos})" for nome, pontos in item["criterios"].items()),
            "dias_sem_contato": item["dias_sem_contato"], "recuperar": item["recuperar"],
            "motivo": item["motivo"], "motivo_fallback": item["motivo_fallback"],
        })
    for item in fora:
        linhas.append({
            "rodada": rodada, "data_referencia": ref.isoformat(), "situacao": "fora da fila",
            "posicao": 0, "lead_id": item["lead_id"], "score": 0, "criterios": "",
            "dias_sem_contato": 0, "recuperar": False,
            "motivo": item["motivo_fora"], "motivo_fallback": False,
        })
    return linhas
