# Changelog

## 1.0.0 — 2026-12-14

- Primeira versão do ARA 490 Roteiro: planejador de roteiro de viagem
  100% local em Python (só biblioteca padrão).
- Paradas com coordenadas informadas pelo usuário, distâncias estimadas
  em linha reta (haversine) com rumo inicial e ponto cardeal.
- Distribuição por dias, orçamento por categoria e checklist de viagem,
  com alertas de trecho longo, dia vazio e dia cheio.
- CLI com `demo`, `analise`, `grafico`, `serve` e `help`.
- Mapa web em 127.0.0.1:4900 no formato de mapa rodoviário dobrável,
  com API JSON (`/api/saude`, `/api/demo`, `/api/analise`).
- Gráfico SVG determinístico conferido byte a byte nos testes e no CI.
