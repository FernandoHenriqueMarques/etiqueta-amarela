# Etiqueta Amarela — Painel de curadoria

Painel para aprovar ofertas de afiliado e publicá-las nos grupos de WhatsApp por categoria.

- **Site:** estático (`index.html`, sem build), publicado no GitHub Pages.
- **Dados:** Firebase (plano gratuito): login Google, Firestore e regras em `firestore.rules`.
  Só entra quem está em `aprovados/{e-mail}`. O bot (`bot/`) grava as ofertas em `ofertas/`.
- **Documentação:** `doc/PRD.md`, `doc/FeatureSpecs.md`, `doc/DataSpec.md`, `doc/Roadmap.md`.

## Telas
Entrar (Google), Aprovar (a mensagem como sai no WhatsApp; Sim/Não, enviar agora ou agendar
para hoje/amanhã), Categorias e grupos (o grupo no WhatsApp é criado pelo bot no servidor),
Desempenho (vazio até o publicador estar no ar).

## Testes locais
`index.html?emulador&como=<e-mail>` (só em `localhost`) usa os emuladores do Firebase
(Auth 9099, Firestore 8085) e entra sem Google.

## Manual do usuário
`manual.html` (botão "?" no painel). Prints em `img/manual/`. Ao mudar uma tela, atualize o texto
e refaça os prints.
