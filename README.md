# P5 · Fila priorizada com motivo

> Projeto final · Praxian AI (Green Belt) · **todos os dados são fictícios**.

Um script em Python lê 30 leads, calcula um score com critérios declarados, marca os leads parados como `recuperar` e pede ao Gemini **só** a frase de motivo, a partir dos critérios que pontuaram. O n8n dispara a fila e grava o resultado.

> Em construção: este README será completado ao longo do projeto.

## Estrutura de pastas

| Pasta / arquivo | Para que serve |
|---|---|
| `dados/` | Leads e catálogo fictícios entregues pelo instrutor |
| `fila/` | Código Python: score, motivo e serviço |
| `n8n/` | Workflow exportado do n8n e prints |
| `qualidade/` | Golden set, avaliação e registro das rodadas |
| `docs/` | Plano do projeto, falha conhecida e vídeo |
| `.env.example` | Variáveis de ambiente necessárias (sem valores) |
| `requirements.txt` | Bibliotecas Python do projeto |
