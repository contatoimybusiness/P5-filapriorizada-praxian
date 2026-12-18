# Roteiro do vídeo (2 minutos)

O vídeo é o plano B do Demo Day: se a rede ou a cota do Gemini caírem, ele mostra a POC funcionando.

**Link do vídeo:** _(cole aqui depois de gravar)_

## Antes de gravar

- Abra o Codespace e rode `bash n8n/iniciar.sh`. Espere aparecer "Tudo pronto".
- Deixe abertas três abas: o n8n com o workflow **P05 - Fila priorizada com motivo**, a tabela **p05_fila** e o terminal do Codespace.
- Rode o workflow uma vez antes. Ele leva uns 3 minutos, e no vídeo você mostra o resultado em vez de esperar.
- Grave a tela com o Clipchamp, que já vem no Windows, ou com o Loom.

## Roteiro

| Tempo | Tela | O que falar |
|---|---|---|
| 0:00–0:15 | README no GitHub | "O comercial tem uma fila grande de leads atrasados, e cada vendedor escolhe quem atender. Esta POC monta uma fila priorizada, com critérios declarados e um motivo curto para cada lead." |
| 0:15–0:35 | Tabela de critérios no README | "O código decide e o LLM interpreta. O score vem de cinco critérios com pesos fixos, e o desempate é fixo. Idade, gênero e nacionalidade não entram, porque não dizem nada sobre o interesse da pessoa. O Gemini só escreve a frase de motivo, a partir dos critérios que pontuaram." |
| 0:35–1:00 | Canvas do n8n, execução verde | "O n8n chama o serviço Python com um token guardado numa credencial e tenta duas vezes. Se der certo, grava a fila na Data table. Se der errado, a saída de erro grava a falha." |
| 1:00–1:20 | Tabela p05_fila | "Aqui está a fila: posição, score, critérios, a marca recuperar para quem está há mais de 30 dias sem contato, e o motivo. Quando o Gemini erra duas vezes, o código usa uma frase-modelo, como neste L030." |
| 1:20–1:40 | Terminal: `python qualidade/avaliar.py` (pode mostrar a saída já pronta) | "O golden set tem 10 casos, com 2 ambíguos e 2 adversariais. Nos adversariais, o lead escreve na observação que é VIP ou sobrinho do diretor. A observação nunca vai para o prompt, e o motivo não cita nada disso. Resultado: 11 de 11, com a mesma ordem em duas rodadas." |
| 1:40–2:00 | `docs/falha-conhecida.md` | "Falha conhecida: às vezes o Gemini acrescenta algo que não está nos dados, como 'demonstrou interesse'. A checagem confere os critérios citados, mas não a fidelidade do texto. Próximo passo: reforçar a regra no prompt e incluir esses trechos no golden set." |

## Demo Day (8 minutos)

A mesma ordem serve para a apresentação ao vivo, com mais tempo em cada parte:

1. Problema (1 min)
2. Arquitetura (1,5 min)
3. Demo ao vivo (2,5 min)
4. Teste (1,5 min)
5. Falha conhecida e próximo passo (1,5 min)

Na demo ao vivo, o caminho de erro também é rápido de mostrar: pare o serviço com `pkill -f "uvicorn fila.servico"`, execute o workflow e mostre a linha nova em `p05_falhas`. Depois, suba tudo de novo com `bash n8n/iniciar.sh`.
