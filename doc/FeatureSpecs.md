# FeatureSpecs — Painel Etiqueta Amarela

O painel é feito pro celular, mas também funciona no computador. Tem uma barra inferior com
4 abas: **Aprovar · Semana · Grupos · Desempenho**.

## 0. Semana (programação: um grupo só, um tema por dia) — teste desde 2026-12-21
- Chave "Um grupo só, um tema por dia" (liga/desliga) + **grupo único** que recebe todas as ofertas
  (só grupos prontos; ligar sem grupo escolhido abre a escolha primeiro).
- 7 cartões (SEG..DOM), o de hoje marcado. Cada dia: emoji, nome do tema, descrição,
  **categorias do Mercado Livre** (lista fixa de categorias de topo, `MLBxxxx`), opção **Todas**
  (listas de mais vendidos e comissão extra) e até 5 **palavras de busca**.
- Padrão (arte do grupo): SEG Casa · TER Tecnologia · QUA Economia · QUI Autocuidado · SEX Estilo ·
  SÁB Esporte e Lazer · DOM Super Etiqueta (todas).
- O bot lê o tema do dia (America/Fortaleza) a cada coleta; a mensagem sai com "EMOJI *TEMA* EMOJI" no topo.
- Aprovar mostra "Hoje: <tema>" no topo e o tema da oferta no destino; com a programação ligada o
  destino padrão é o grupo único ("Trocar" continua valendo). Agendar para um dia de outro tema gera aviso.
- Desligada: volta o comportamento de um grupo por categoria.

## 1. Aprovar
- Fila de ofertas `pendente`, **uma por vez**, mais antigas primeiro. Mostra "1 de N" e uma
  barra de progresso.
- No topo, o **grupo de destino** (nome do grupo e da categoria, e a origem da oferta). "Trocar" muda
  o grupo para outro já cadastrado.
- O conteúdo é a **bolha do WhatsApp, sempre inteira** (imagem completa + texto todo, nada recolhido
  nem coberto), com a formatação do WhatsApp (`*negrito*`, `_itálico_`, `~riscado~`, links).
  Os botões Não / Sim ficam logo abaixo da mensagem (não fixos por cima dela).
- **Editar mensagem**: abre o texto para edição, salva e a prévia atualiza.
- **Não** → recusa e vai pra próxima.
- **Sim, publicar** → abre a folha "Quando publicar no grupo?":
  - **Enviar agora** (destaque, verde).
  - ou agendar: dia (Hoje / Amanhã / Outro dia) + horário (12:00 / 18:00 / 20:00 / Outro).
  - O botão final diz o que acontece: "Agendar para hoje, 20:00".
  - Avisa se o grupo já tem oferta no mesmo horário ou se passou do limite do dia (sem bloquear).
- Fila vazia: "Tudo aprovado. Quando chegar oferta nova, ela aparece aqui." + botão "Colar link de uma oferta".
- Acesso secundário a **Agendadas** e **Recusadas** (lista simples, com "Voltar para aprovar"
  enquanto não tiver sido publicada).

## 2. Colar link (dentro de Aprovar, não é aba)
A fonte principal da fila é o **bot que escolhe ofertas** (futuro breve). A entrada manual é a
exceção: um botão **"+ Colar link"** no topo de Aprovar.
- O curador informa **só o link** (meli.la ou mercadolivre.com.br). "Ler link" (ou Enter).
- O servidor lê o produto (extrator do Mercado Livre) e preenche nome, preço, preço anterior,
  desconto, loja (e se é oficial), estrelas, vendas, frete, imagem e **categoria sugerida**.
- **Verificações** mostradas antes de mandar:
  - bloqueiam: link que não é do Mercado Livre, produto ou preço não lidos, oferta **já na fila**;
  - avisam: sem desconto real (preço anterior não é maior), sem imagem, já publicada/agendada
    nos últimos 7 dias, categoria não reconhecida (aí o grupo é escolhido em "Trocar").
- **Mandar para aprovação** → oferta `pendente` com `origem = painel`, mensagem montada pelo modelo,
  grupo = o da categoria sugerida. Publicar sem grupo não é possível: "Sim" abre "Trocar".
- Cada oferta mostra a origem na fila: escolhida pelo bot · enviada no grupo interno · colada no painel.
- *(Backlog)* Cada grupo recebe um link curto próprio.

## 3. Grupos (categorias)
- Lista de categorias. Cada uma tem 1 grupo e mostra membros, saldo da semana (entraram − saíram)
  e ofertas publicadas na semana. Destaca "Perdendo membros" quando o saldo é negativo.
- **+ Criar grupo**: o curador informa só a **categoria** (nova, ou uma existente sem grupo) e o
  **nome do grupo** (sugestão: "Etiqueta Amarela <categoria>"). O **bot cria o grupo** no WhatsApp
  (Evolution `group/create`), fica administrador, gera o **link de convite** e o servidor guarda
  o ID do grupo. Limite de ofertas por dia começa em 5. Os sócios e os membros entram pelo convite.
  A validar na Fase 3: se o WhatsApp exige pelo menos um participante na criação.
- Tocar numa categoria → Desempenho daquele grupo.
- **Copiar link de convite** em cada grupo.

## 4. Desempenho (por grupo)
- Período: 7 dias / 30 dias / Tudo.
- Indicadores: **Membros** (entraram / saíram), **Ofertas publicadas** (média por dia),
  **Cliques** e **cliques por oferta** quando houver link curto (até lá: "Chega com o link curto"),
  e **Comissão** ("Importar relatório do ML", futuro).
- **Saídas após publicação**: quantas pessoas saíram até 1 h depois de cada publicação. Serve
  como sinal de que a oferta ou a frequência incomodou.
- **Últimas publicadas** do grupo (com cliques quando houver link curto).
- Com o link curto: cliques por horário (melhor horário) e as ofertas com mais cliques.
