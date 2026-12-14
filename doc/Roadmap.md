# Roadmap — Etiqueta Amarela

## Fase 1 — Painel v2 ligado ao Firebase (2026-12-14)
- [x] Login Google + `aprovados/{e-mail}`; sem modo demonstração (a POC foi descontinuada).
- [x] Aprovar/recusar, editar mensagem, enviar agora ou agendar (hoje/amanhã) → `mensagens/`.
- [x] Grupos: pedido de criação pelo painel (`grupos/`, status `criar`); o servidor cria no WhatsApp.
- [ ] "+ Colar link" volta quando o extrator ler um link sob demanda no servidor.

## Fase 2 — Servidor (MAC MINI SERVER, Admin SDK)
Decidido: Firebase (Spark) como banco; o servidor de casa roda coletor, criador de grupos e
publicador com o Admin SDK. (Texto abaixo é o plano antigo, mantido como histórico.)
- Recomendação: API própria (FastAPI + SQLite, mesmo padrão do KidsFlix) no MAC MINI SERVER
  para validar, exposta em HTTPS. O site no GitHub Pages é HTTPS e não pode chamar `http://` da
  rede de casa. Depois, a mesma API vai pra nuvem em produção.
- A planilha + Apps Script da POC não dá conta de grupos, publicações e eventos; ela fica
  só como histórico.
- [ ] Endpoints: ofertas (listar, criar, decidir, editar mensagem), categorias/grupos, métricas.
- [ ] Leitor de link do Mercado Livre como endpoint (`tools/extrair-ml.py`): dados + categoria sugerida.
- [ ] Mapa categoria do Mercado Livre → nossa categoria.
- [ ] Chave de acesso para os curadores.

## Fase 3 — Publicador e métricas de grupo
- [ ] Publicador no servidor: publicações vencidas (`agendado_para <= agora`, sem `publicado_em`)
  → imagem + mensagem no grupo via Evolution → grava `publicado_em`. Ritmo baixo e respeito ao `limite_dia`.
- [ ] Webhook de entradas/saídas → `eventos_membros`; leitura periódica do total de membros.
- [ ] Criar grupo pelo bot (Evolution `group/create` + convite) a partir do painel.

## Fase 4 — Bot que escolhe ofertas
Plano detalhado e decisões em `doc/BotOfertas.md` (aguardando teste de viabilidade do login).
- [ ] Bot busca ofertas (critérios: desconto real, loja oficial, avaliação, vendas, categoria) e põe na fila com `origem = bot`.
- [ ] Desempenho por origem (bot × curadores) para calibrar o bot.

## Backlog
- **Link curto próprio** por (oferta, grupo) com contagem de cliques; domínio a escolher;
  prévia do link (foto/nome do produto) servida pelo redirecionador.
- Cliques por horário, melhor horário por categoria, desempenho por loja e por faixa de desconto.
- Captar automaticamente os links que os sócios mandam no grupo interno.
- Importar relatório de comissões do Mercado Livre.
- Desempenho por curador (quem trouxe, quantas aprovadas, cliques).
