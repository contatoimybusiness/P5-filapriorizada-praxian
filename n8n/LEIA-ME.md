# n8n/

- `iniciar.sh`: sobe tudo no Codespaces (serviço da fila na porta 8000, n8n na 5678), cria a credencial e importa o workflow. Rode na raiz: `bash n8n/iniciar.sh`.
- `fila-priorizada.json`: o workflow "P05 - Fila priorizada com motivo".

O workflow: **Executar fila** (manual) → cria as tabelas `p05_fila` e `p05_falhas` (se não existirem) → **Pedir fila ao serviço** (POST com o token da credencial, 2 tentativas) → grava uma linha por lead em `p05_fila`. Se o serviço falhar, a saída de erro grava a rodada e a mensagem em `p05_falhas`.

O token fica só na credencial do n8n e no `.env`; o workflow exportado não tem segredo. A chave do Gemini nem passa pelo n8n: só o serviço a usa.
