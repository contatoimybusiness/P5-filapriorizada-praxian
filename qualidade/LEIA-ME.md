# qualidade/

- `golden_set.json`: 10 casos (6 normais, 2 ambíguos, 2 adversariais), cada um com o critério "Passa se…", mais o teste de reprodutibilidade;
- `avaliar.py`: confere os casos só com código e checa se duas montagens da fila dão a mesma ordem. Uso: `python qualidade/avaliar.py`;
- `resultados.md`: as duas rodadas registradas (11/11, mesma ordem).
