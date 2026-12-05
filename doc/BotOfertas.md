# Bot de ofertas — plano (2026-12-05)

Status: **aguardando o teste de viabilidade com o dono da conta de afiliado.** Nada implementado ainda.

## Objetivo
Um bot entra na conta de afiliado do Mercado Livre, encontra ofertas com boa chance de venda e
as coloca na fila de Aprovar com `origem = bot`. O bot **só sugere**: nada sai no grupo sem o
"Sim" de um curador.

## Decisões
- **Começar pelo painel de afiliado, não pela API.** No ML, a participação no programa depende da
  **categoria** (comissão de 0% a 16%), não de uma lista de produtos inscritos. O filtro
  "gera comissão" = excluir as categorias com 0% na tabela do perfil. A API oficial
  (mais vendidos por categoria, dados do produto) fica opcional, para quando a leitura das páginas
  não bastar. A busca aberta `/sites/MLB/search` responde 403 desde 2025.
- **Não existe API de afiliados.** Gerar o link `meli.la`, ver campanhas e baixar o relatório de
  vendas exige entrar no painel logado (navegador automático).
- **Login sem pedir senha:** "Conectar conta de afiliado" no painel abre um navegador remoto
  (noVNC) do MAC MINI SERVER na página **oficial** de login do ML. O dono da conta faz login e
  a verificação em duas etapas ali mesmo. O servidor guarda só a sessão (cookies),
  criptografada, com botão **Desconectar**. Nunca criar formulário próprio de login.
- **Onde roda:** MAC MINI SERVER (internet de casa, sessão salva, timer), como o filtro da
  Netflix. A tarefa agendada do Claude (nuvem) **não** é o robô: sem sessão salva, login com
  verificação em duas etapas, IP de nuvem e custo por execução. Ela entra como **analista semanal**: lê os números e
  sugere ajustes de pesos e categorias.

## Nota da oferta (versão inicial, pesos ajustáveis)
- Desconto real contra o **nosso histórico de preço** (média de 30 dias), não o "de R$" do anúncio.
- Comissão da categoria × preço (ganho esperado). Categoria com 0% é descartada.
- Encaixe com a categoria de um grupo nosso.
- Prova social: nota, nº de avaliações, vendidos.
- Confiança: loja oficial, reputação do vendedor.
- Entrega e pagamento: frete grátis, Full, Pix, sem juros, cupom.
- Urgência (oferta relâmpago): a comissão só conta se a compra acontecer em até 24 h depois do clique.
- Não repetir: produto publicado nos últimos X dias perde pontos. Variar lojas e categorias.
- Depois: ajustar os pesos com dados reais (cliques do link curto, vendas do relatório de afiliado,
  saídas após publicação).

Fontes externas sobre o que converte são blogs de ferramentas, sem estudo independente: tratar
como ponto de partida, não como verdade.

## Próximos passos
1. **Teste de viabilidade** (~10 min, com o dono da conta e o celular para a verificação):
   login num navegador do servidor → a sessão salva abre o gerador de links e o relatório? Quanto
   tempo dura?
2. Prints das seções do painel de afiliado (início, campanhas, ferramentas, relatórios, tabela de
   comissão) para desenhar a coleta em cima do que existe.
3. Confirmar nas regras do programa se automação no painel é permitida.
4. Fase 2 (servidor + banco) no MAC MINI SERVER, com acesso seguro fora de casa (Tailscale ou
   Cloudflare Tunnel restrito).
5. Tela "Conectar conta de afiliado" + noVNC, coletor, histórico de preço, nota, geração de link,
   importação do relatório.
6. Aviso de "sessão expirou" por WhatsApp para o dono da conta: **confirmar com os sócios antes**
   (tipo novo de notificação automática).
