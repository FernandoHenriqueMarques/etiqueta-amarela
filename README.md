# Etiqueta Amarela — Painel de curadoria

Painel para aprovar ofertas de afiliado e publicá-las nos grupos de WhatsApp por categoria.

- **Site:** estático (`index.html`), publicado no GitHub Pages.
- **Hoje:** modo demonstração com dados de exemplo (`mock-dados.js`). Nada é salvo.
- **Documentação:** `doc/PRD.md`, `doc/FeatureSpecs.md`, `doc/DataSpec.md`, `doc/Roadmap.md`.

## Telas
Aprovar (a mensagem como sai no WhatsApp, com "+ Colar link" para entrada manual), Categorias e grupos, Desempenho.

## Legado da POC
`apps-script/Code.gs` é a API da POC sobre Google Sheets. Será substituída pelo servidor
próprio na Fase 2 (ver `doc/Roadmap.md`).

## Manual do usuário
`manual.html` (botão "?" no painel). Prints em `img/manual/`. Ao mudar uma tela, atualize o texto
e refaça os prints.
