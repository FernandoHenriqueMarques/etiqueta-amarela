# PRD — Etiqueta Amarela

## Problema
Os sócios garimpam ofertas de afiliado (hoje Mercado Livre) e publicam em grupos de WhatsApp.
Hoje não há um lugar pra decidir o que sai, quando sai, em qual grupo, nem como saber o que
funcionou.

## Quem usa
- **Curadores** (os dois sócios), quase sempre no celular. Mandam links, aprovam ou recusam,
  agendam.
- **Membros dos grupos** não usam o painel: só recebem as mensagens e clicam nos links.

## Objetivos
0. A fila de aprovação é alimentada principalmente por um **bot que escolhe ofertas**. A entrada
   manual é exceção: só colar o link, o resto é lido e verificado automaticamente.
1. Aprovar uma oferta olhando **a mensagem exatamente como sai no WhatsApp** (sem vitrine de loja).
2. Organizar as ofertas por **categoria**, e cada categoria tem **o seu grupo de WhatsApp**
   (Casa, Tênis, Perfumes...). O **bot cria o grupo** a partir do nome e da categoria; a entrada
   nos grupos é só por **link de convite**.
3. **Medir** cada grupo (= categoria): membros, entradas, saídas, ofertas publicadas e, com o
   link curto, cliques.

## Fora do escopo agora
- **Link curto próprio** com contagem de cliques: está no backlog (ver `Roadmap.md`). Sem ele, as
  métricas de clique não existem; as telas mostram que o recurso ainda vai chegar.
- Comissão e vendas: só por importação do relatório do Mercado Livre, no futuro.
- Adicionar pessoas aos grupos pelo bot (dá erro de privacidade e atrapalha o grupo).

## Restrições
- O envio usa a Evolution API, um método não oficial. Ritmo baixo, sem disparo em massa,
  e um limite de ofertas por grupo por dia.
- Repositório público: nenhum ID de grupo, chave, planilha ou dado pessoal nos arquivos versionados.

## Design
Telas aprovadas no canvas do Claude Design, página "Painel v2", em 2026-12-05.
Tokens: amarelo `#FFD21F`, tinta `#15233B`, fundo `#E9ECF0`, vermelho `#D7362B`,
verde `#0E8A4F`, azul `#1D5FD1`, fonte Archivo. A prévia usa as cores do WhatsApp.
Só tema claro (sem modo escuro), decisão de 2026-12-05.
