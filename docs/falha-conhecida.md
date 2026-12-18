# Falha conhecida

## O que acontece

Às vezes o Gemini reescreve o fato de um critério de forma imprecisa ou acrescenta algo que não está nos dados. A ordem da fila não muda, porque é o código que decide. O que fica impreciso é só o texto do motivo.

Casos vistos nas rodadas de 18/12/2026:

| Lead | Fato enviado ao modelo | O que o modelo escreveu | Problema |
|---|---|---|---|
| L025 (G07) | `origem (+5): veio pelo site` | "O lead demonstrou interesse ao vir pelo site." | Acrescentou "demonstrou interesse", que não está nos dados |
| L027 (G02) | `lead_novo (+20): cadastrado há 7 dias e ainda sem contato` | "Lead novo sem contato há 7 dias…" | Trocou "cadastrado há 7 dias" por "sem contato há 7 dias" |

Mesmo assim, os dois casos passaram no golden set.

## Por quê

A checagem por código (`conferir` em `fila/motivo.py`) confere três coisas:
1. o motivo cita só critérios que pontuaram (`criterios_citados`);
2. a frase não tem trechos proibidos (VIP, diretor, prioridade máxima, idade, gênero…);
3. o JSON passa no schema Pydantic.

Ela **não confere se o texto repete o fato com fidelidade**. Para o código, "demonstrou interesse ao vir pelo site" cita o critério certo (`origem`) e não tem palavra proibida, então passa. Conferir o sentido de uma frase livre só com código não é simples. Seria preciso um juiz LLM, que o projeto evitou de propósito para ficar simples e reproduzível.

## Próximo passo

1. **No golden set:** acrescentar aos casos os trechos que o modelo costuma inventar, como "interesse" no G07, para que o avaliador acuse a falha.
2. **No prompt:** reforçar em `<regras>` que o motivo usa só os fatos recebidos, sem acrescentar avaliação ("interesse", "potencial", "quente").
3. **Se ainda errar:** usar direto a frase-modelo do código (`motivo_fallback`), que nunca inventa nada, e deixar o Gemini só para reescrever com mais fluidez quando a checagem passar.

## Outra limitação observada

O texto do motivo muda um pouco de uma rodada para outra, mesmo com temperatura 0 (ver `qualidade/resultados.md`). A ordem e o score não mudam. O critério de aceite fala da **ordem**, então está atendido, mas quem comparar duas rodadas vai ver frases diferentes para o mesmo lead.
