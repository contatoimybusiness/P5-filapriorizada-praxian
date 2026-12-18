#!/usr/bin/env bash
# Sobe o projeto no Codespaces (modelo do iniciar.sh do curso):
#   1. prepara o .env e gera o SERVICO_TOKEN (só na primeira vez)
#   2. sobe o serviço da fila na porta 8000
#   3. sobe o n8n em Docker na porta 5678
#   4. cria a credencial "Serviço da fila P05" e importa o workflow
# Uso, na raiz do projeto: bash n8n/iniciar.sh   (pode rodar de novo: ele só refaz o que falta)
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
cd "$RAIZ"
VERSAO="${N8N_VERSAO:-2.41.3}"

passo() { printf "\n\033[1m== %s\033[0m\n" "$1"; }

# ---------------------------------------------------------------- 1. .env
passo "1/4 Arquivo .env"
[ -f .env ] || { cp .env.example .env; echo "Criei o .env a partir do .env.example."; }
if ! grep -q "^SERVICO_TOKEN=." .env; then
  TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
  if grep -q "^SERVICO_TOKEN=" .env; then
    sed -i "s|^SERVICO_TOKEN=.*|SERVICO_TOKEN=$TOKEN|" .env
  else
    echo "SERVICO_TOKEN=$TOKEN" >> .env
  fi
  echo "Gerei um SERVICO_TOKEN novo no .env (o .env não vai para o Git)."
fi
# Lê só o token. A chave do Gemini fica onde está (Secrets do Codespaces ou .env) e quem a lê é o serviço.
SERVICO_TOKEN="$(grep '^SERVICO_TOKEN=' .env | cut -d= -f2-)"
if [ -z "${GEMINI_API_KEY:-}" ] && ! grep -q "^GEMINI_API_KEY=." .env; then
  echo "Aviso: sem GEMINI_API_KEY (Secrets do Codespaces ou .env). Os motivos vão sair pela frase-modelo."
fi

# ---------------------------------------------------------------- 2. serviço da fila
passo "2/4 Serviço da fila (porta 8000)"
python3 -m pip install -q -r requirements.txt
pkill -f "uvicorn fila.servico" 2>/dev/null || true
TZ="America/Sao_Paulo" nohup python3 -m uvicorn fila.servico:app --host 0.0.0.0 --port 8000 >/tmp/servico_fila.log 2>&1 &
for _ in $(seq 1 20); do
  curl -fs localhost:8000/saude >/dev/null 2>&1 && break; sleep 1
done
curl -fs localhost:8000/saude || { echo "O serviço não respondeu. Veja: tail -30 /tmp/servico_fila.log"; exit 1; }
echo

# ---------------------------------------------------------------- 3. n8n
passo "3/4 n8n (porta 5678)"
if [ -n "${CODESPACE_NAME:-}" ]; then
  URL="https://${CODESPACE_NAME}-5678.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}/"
else
  URL="http://localhost:5678/"
fi
if docker ps -a --format '{{.Names}}' | grep -qx n8n; then
  echo "Contêiner n8n já existe: iniciando."
  docker start n8n >/dev/null
else
  echo "Criando o contêiner n8n $VERSAO. Na primeira vez, o download leva uns 2 a 4 minutos."
  docker run -d --name n8n --restart unless-stopped \
    -p 5678:5678 \
    -e GENERIC_TIMEZONE="America/Sao_Paulo" -e TZ="America/Sao_Paulo" \
    -e N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=true \
    -e N8N_DIAGNOSTICS_ENABLED=false -e N8N_PERSONALIZATION_ENABLED=false \
    -e WEBHOOK_URL="$URL" -e N8N_EDITOR_BASE_URL="$URL" \
    -e N8N_PROXY_HOPS=1 -e N8N_PUSH_BACKEND=sse \
    -e N8N_LISTEN_ADDRESS=0.0.0.0 \
    -v n8n_data:/home/node/.n8n \
    --add-host=host.docker.internal:host-gateway \
    "n8nio/n8n:$VERSAO" >/dev/null
fi
printf "Esperando o n8n responder"
for _ in $(seq 1 90); do
  curl -fs http://localhost:5678/healthz >/dev/null 2>&1 && break
  printf "."; sleep 2
done
echo
curl -fs http://localhost:5678/healthz >/dev/null 2>&1 || { echo "O n8n não respondeu em 3 minutos. Veja: docker logs n8n --tail 50"; exit 1; }
echo "n8n no ar."

# ---------------------------------------------------------------- 4. credencial e workflow
passo "4/4 Credencial e workflow dentro do n8n"
# A credencial leva o token direto para o contêiner, sem gravar em disco nem no workflow.
printf '%s' "[{\"id\":\"servicoFilaP05\",\"name\":\"Serviço da fila P05\",\"type\":\"httpHeaderAuth\",\"data\":{\"name\":\"X-Token\",\"value\":\"$SERVICO_TOKEN\"}}]" \
  | docker exec -i n8n sh -c 'cat > /tmp/cred.json && n8n import:credentials --input=/tmp/cred.json >/dev/null 2>&1; s=$?; rm -f /tmp/cred.json; exit $s' \
  && echo "Credencial \"Serviço da fila P05\" pronta (cabeçalho X-Token com o token do .env)." \
  || echo "Não consegui criar a credencial: crie à mão no n8n (Header Auth, nome X-Token)."
docker cp n8n/fila-priorizada.json n8n:/tmp/wf.json
docker exec n8n n8n import:workflow --input=/tmp/wf.json >/dev/null && echo "Workflow \"P05 - Fila priorizada com motivo\" importado."

cat <<FIM

Tudo pronto.
  n8n:     $URL   (ou aba PORTS, porta 5678 > ícone do globo)
  Serviço: http://localhost:8000/docs   (visto de dentro do n8n: http://host.docker.internal:8000)
  No n8n, abra "P05 - Fila priorizada com motivo" e clique em Execute workflow (leva uns 3 minutos).
  O resultado fica em Overview > Data tables > p05_fila.
FIM
