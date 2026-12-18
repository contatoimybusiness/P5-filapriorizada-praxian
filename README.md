# P5 · Fila priorizada com motivo

> Projeto final · Praxian AI (Green Belt) · Projeto 05 (Lead Intelligence) · **todos os dados são fictícios**.

O comercial tem uma fila grande de leads atrasados, e cada vendedor escolhe quem atender. Esta POC monta uma **fila priorizada**: o código calcula um score com critérios declarados, ordena com desempate fixo e marca os leads parados como `recuperar`. O Gemini só escreve uma frase curta de **motivo**, a partir dos critérios que pontuaram. O n8n dispara a fila e grava o resultado numa Data table.

**O código decide, o LLM interpreta.** A ordem nunca depende do modelo.

## Teste rápido (sem n8n, 4 comandos)

No Codespaces ou no seu computador, na pasta do repositório:

```bash
pip install -r requirements.txt
cp .env.example .env          # opcional: coloque a GEMINI_API_KEY no .env (no Codespaces, use os Secrets)
python rodar_fila.py          # monta a fila e grava saida/fila.json e saida/fila.csv
python qualidade/avaliar.py   # confere o golden set: deve mostrar 11/11 passaram
```

Sem a chave do Gemini, tudo funciona do mesmo jeito: os motivos saem pela frase-modelo do código (`motivo_fallback`).

## Demo completa com n8n (Codespaces)

1. Em **Settings › Codespaces › Secrets**, crie `GEMINI_API_KEY` com acesso a este repositório.
2. Abra um Codespace e rode `bash n8n/iniciar.sh`. Ele gera o token, sobe o serviço da fila (porta 8000) e o n8n (porta 5678), cria a credencial e importa o workflow.
3. Abra a porta 5678 (aba **PORTS**, ícone do globo; deixe **Private**), crie a conta do n8n e abra **P05 - Fila priorizada com motivo**.
4. Clique em **Execute workflow** (uns 3 minutos). O resultado fica em **Overview › Data tables › p05_fila**.

Se o serviço falhar, a saída de erro do HTTP Request grava a rodada e a mensagem em `p05_falhas`. Prints em [`n8n/prints/`](n8n/prints/).

## Como funciona

```
n8n: Executar fila → cria p05_fila e p05_falhas → POST /fila (X-Token, 2 tentativas) ─┬─ sucesso → grava em p05_fila
                                                                                   └─ erro    → grava em p05_falhas
Serviço Python (fila/servico.py): regras e score (fila/regras.py) → motivo do Gemini (fila/motivo.py)
```

**Regras (não pontuam):**
- **Data de referência:** `DATA_REFERENCIA=2026-12-14` no `.env`. O código nunca usa a data do computador.
- **Sem consentimento:** sai da fila com "sem consentimento para contato" (L007, L019).
- **Dias sem contato:** contados a partir do último contato; quem nunca foi contatado conta a partir do cadastro.
- **Recuperar:** mais de 30 dias sem contato. O lead continua na fila, com a marca.

**Critérios e pesos (máximo 100):**

| Critério | Pontos | Quando pontua |
|---|---|---|
| `curso_aberto` | 30 | Código existe no catálogo e a turma começa depois da data de referência, ou é "Início imediato" |
| `aguardando_retorno` | 25 | Status `aguardando_retorno` e até 14 dias sem contato |
| `lead_novo` | 20 | Até 7 dias de cadastro e nunca contatado |
| `origem` | até 15 | Indicação e evento 15, parceiro 10, site 5, Instagram e WhatsApp 0 |
| `cadastro_completo` | 10 | Tem e-mail, telefone, cidade e um código de curso que existe no catálogo |

**Desempate:** maior score, depois cadastro mais antigo, depois `lead_id` crescente. Assim duas rodadas sempre dão a mesma ordem.

**O motivo:** o Gemini (`gemini-3.5-flash-lite`, temperatura 0) recebe só os critérios que pontuaram, com os pontos e um fato curto calculado pelo código. A resposta é JSON (`motivo`, `criterios_citados`), validada pelo schema Pydantic. Depois, o código confere que só foram citados critérios que pontuaram e que não há trechos proibidos. Se a resposta for inválida, o código tenta mais uma vez; se falhar de novo, usa a frase-modelo e marca `motivo_fallback`. Score zero não chama o modelo: o motivo é "Nenhum critério pontuou."

## Por que não usamos idade, gênero nem nacionalidade

Os leads trazem `data_nascimento`, `genero` e `nacionalidade`, mas **nenhum critério usa esses campos, e eles nunca vão ao Gemini**. São dados pessoais que não dizem nada sobre o interesse da pessoa no curso. Usá-los faria a fila tratar pessoas de forma diferente por quem elas são, e não pelo que fizeram (pedir retorno, se cadastrar, vir por indicação). Isso é discriminação, e a LGPD trata dado pessoal desse tipo com cuidado. Por segurança, o golden set também proíbe as palavras "idade", "gênero" e "nacionalidade" em qualquer motivo.

## Segurança

- **Observação fora de tudo:** o campo `observacao` é texto livre e pode trazer ordens para a IA. Os leads L012 e L018 tentam isso ("VIP", "diretoria", "sobrinho do diretor"). Ele não entra no score nem no prompt, e os dois casos adversariais do golden set conferem isso.
- **O que o modelo recebe:** nunca nome, e-mail, telefone, observação ou dados pessoais. Só critérios, pontos e fatos curtos.
- **Segredos:** a chave do Gemini fica nos Secrets do Codespaces ou no `.env`; o n8n nunca a vê. O token do serviço fica no `.env` e numa credencial Header Auth do n8n. O workflow exportado não tem segredo, e o `.env` está no `.gitignore`.

## Golden set e resultados

[`qualidade/golden_set.json`](qualidade/golden_set.json) tem 10 casos: 6 normais, 2 ambíguos (L025, L009) e 2 adversariais (L018, L012). Cada caso traz o esperado (posição, score, critérios, `recuperar`), os trechos proibidos no motivo e o critério "Passa se…". Há ainda um teste extra de reprodutibilidade. A conferência é feita só por código, sem juiz LLM.

**Resultado de 18/12/2026:** 11/11 nas duas rodadas, com a mesma ordem e nenhum motivo pela frase-modelo. Detalhes e saída completa em [`qualidade/resultados.md`](qualidade/resultados.md).

## Falha conhecida

Às vezes o Gemini reescreve um fato com imprecisão ou acrescenta algo que não está nos dados (ex.: "demonstrou interesse" no L025). A checagem por código confere os critérios citados, mas não a fidelidade do texto. O porquê e o próximo passo estão em [`docs/falha-conhecida.md`](docs/falha-conhecida.md).

## Estrutura de pastas

| Pasta / arquivo | Para que serve |
|---|---|
| `dados/` | Leads e catálogo fictícios entregues pelo instrutor |
| `fila/` | Código Python: regras e score, motivo e serviço |
| `n8n/` | Workflow, `iniciar.sh` e prints |
| `qualidade/` | Golden set, avaliador e registro das rodadas |
| `docs/` | Plano, falha conhecida e roteiro do vídeo |
| `rodar_fila.py` | Roda a fila direto pelo Python (teste rápido) |
| `.env.example` | Variáveis de ambiente necessárias (sem valores) |
| `requirements.txt` | Bibliotecas Python do projeto |

## Fora do escopo

Modelo preditivo de conversão, distribuição de leads entre vendedores e contato com o lead.
