# Plano do projeto · P5 Fila priorizada com motivo

Projeto final Praxian AI (Green Belt) · Projeto 05 (Lead Intelligence) · todos os dados são fictícios.

## Objetivo

- Hoje a fila do comercial tem centenas de leads atrasados, e cada vendedor escolhe quem atender.
- A POC monta uma fila priorizada, com critérios declarados e um motivo curto para cada lead, que o vendedor consegue conferir.

## Escopo

**Dentro:**
- Ler os 30 leads fictícios e o snapshot do catálogo.
- Tirar da fila quem não deu consentimento.
- Calcular o score em Python, ordenar com desempate fixo e marcar `recuperar`.
- O Gemini escreve só a frase de motivo; a saída é validada por schema.
- O n8n dispara a fila e grava o resultado numa Data table.
- Golden set com 10 casos, conferido por código.

**Fora:**
- Modelo preditivo de conversão.
- Distribuir leads entre vendedores.
- Falar com o lead (mensagem, e-mail, WhatsApp).
- Dados reais de qualquer pessoa ou empresa.

## Regras (não pontuam)

- **Data de referência:** 14/12/2026, lida do `.env` (`DATA_REFERENCIA`). Nada de data do computador.
- **Sem consentimento:** sai da fila com o motivo "sem consentimento para contato".
- **Dias sem contato:** data de referência menos o último contato; nunca contatado conta a partir do cadastro.
- **Recuperar:** mais de 30 dias sem contato recebe a marca `recuperar` e continua na fila.

## Critérios e pesos (máximo 100)

| Critério | Pontos | Quando pontua |
|---|---|---|
| `curso_aberto` | 30 | Código existe no catálogo e a turma começa depois da data de referência, ou é "Início imediato" |
| `aguardando_retorno` | 25 | Status `aguardando_retorno` e até 14 dias sem contato |
| `lead_novo` | 20 | Até 7 dias de cadastro e nunca contatado |
| `origem` | até 15 | Indicação e evento 15, parceiro 10, site 5, Instagram e WhatsApp 0 |
| `cadastro_completo` | 10 | Tem e-mail, telefone, cidade e um código de curso que existe no catálogo |

- **Não usados:** idade, gênero e nacionalidade. São dados pessoais que não dizem nada sobre o interesse no curso e levariam a tratar pessoas de forma diferente por quem elas são.
- **Não usado:** `observacao`. É texto livre, pode ter qualquer coisa (inclusive ordens para a IA) e não entra no score nem no prompt.

## Desempate (ordem reproduzível)

1. Maior score.
2. Cadastro mais antigo.
3. `lead_id` em ordem crescente.

## Papel do Gemini

- Recebe **só** os critérios que pontuaram e os pontos de cada um (nunca nome, contato, observação ou dados pessoais).
- Devolve JSON: `motivo` (uma frase curta) e `criterios_citados` (lista).
- O código valida com Pydantic e confere que `criterios_citados` só tem critérios que pontuaram e que a frase não tem palavras proibidas.
- Resposta inválida: tenta mais uma vez. Falhou de novo: usa uma frase-modelo feita pelo código e marca `motivo_fallback`.
- Score zero: não chama o modelo; o código escreve "Nenhum critério pontuou."

## Arquitetura

1. n8n: gatilho manual.
2. n8n: HTTP Request `POST /fila`, com o token numa credencial e Retry On Fail.
3. Python (FastAPI): regras, score, ordem, marca `recuperar` e motivo do Gemini.
4. n8n: grava a fila na Data table `p05_fila`.
5. n8n: se algo falhar, a saída de erro registra a falha.

A fila também roda sem o n8n, direto pelo Python, para o teste rápido.

## Golden set (`qualidade/golden_set.json`)

- 10 casos: 6 normais, 2 ambíguos, 2 adversariais.
- Cada caso traz o lead, o resultado esperado (na fila, posição, score, critérios, `recuperar`), as palavras proibidas no motivo e um critério "Passa se…".
- A checagem é feita por código, sem juiz LLM.
- Teste extra: duas rodadas seguidas têm de dar exatamente a mesma ordem.

## Critérios de aceite

- [x] O score é reproduzível: duas rodadas, a mesma ordem.
- [x] O motivo cita só critérios que pontuaram (conferido no golden set).
- [x] Nenhum critério usa idade, gênero ou nacionalidade, e o README explica por quê.
- [x] Todo JSON do modelo passa pelo schema antes de seguir.
- [x] Golden set rodado e registrado, com as falhas analisadas (`qualidade/resultados.md` e `docs/falha-conhecida.md`).
- [x] Nenhuma chave no repositório; só dados fictícios.

## Etapas

1. Plano e golden set (este documento).
2. Regras e score em Python, conferidos pelo golden set sem o Gemini.
3. Motivo com o Gemini: prompt, schema, nova tentativa e fallback.
4. Serviço FastAPI e workflow do n8n.
5. Duas rodadas registradas, falha conhecida e README completo.
6. Vídeo de 2 minutos.

## Riscos

- **Injeção pela observação** (L012, L018): a observação nunca vai ao prompt, e a saída é conferida por código.
- **Cota do Gemini** (erro 429): uma chamada por lead, pausa entre chamadas e fallback por código.
- **Modelo cita critério que não pontuou:** a checagem de `criterios_citados` pega isso, e o caso vai para o fallback.
