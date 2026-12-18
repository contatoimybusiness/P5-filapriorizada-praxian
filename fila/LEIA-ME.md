# fila/

Código Python da fila priorizada:

- `regras.py`: regras e score, sem IA (consentimento, critérios, pontos, desempate e marca `recuperar`);
- `motivo.py`: o Gemini escreve o motivo só com os critérios que pontuaram; schema Pydantic, checagem por código, nova tentativa e frase-modelo de reserva;
- `servico.py`: o serviço FastAPI que o n8n chama (`POST /fila` com o cabeçalho `X-Token`).
