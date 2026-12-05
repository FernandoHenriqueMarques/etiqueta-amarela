# Etiqueta Amarela — Painel de curadoria

Painel web pra decidir **Sim / Não** nas ofertas antes de publicar no WhatsApp.

- **Site:** estático, no GitHub Pages (`index.html` + `config.js`)
- **Banco:** Google Sheets (aba `ofertas`)
- **API:** Google Apps Script vinculado à planilha (`apps-script/Code.gs`)

## Colunas da aba `ofertas`

`id, criado_em, status, decidido_em, produto, vendedor, loja_oficial, estrelas, vendas, preco_pix, preco_anterior, desconto_pct, parcelamento, preco_cupom, frete, link, imagem, publicado_em, agendado_para, mensagem`

- `status`: `pendente` | `sim` | `nao`
- `agendado_para`: `yyyy-MM-dd HH:mm` (Fortaleza). "Enviar agora" grava o horário da decisão.
- `mensagem`: texto exato que vai pro WhatsApp (o painel mostra igual ao WhatsApp)
- `publicado_em`: preenchido por quem publica (MAC MINI SERVER); oferta publicada não muda mais
- Formate as colunas como **texto simples** (em pt-BR, o Sheets converte `4.9` em data).

## Implantar a API (uma vez)

1. Na planilha: **Extensões → Apps Script**. Cole o conteúdo de `apps-script/Code.gs` e salve.
2. (Opcional, recomendado) **Configurações do projeto → Propriedades do script** → adicionar `TOKEN` com uma senha.
   O painel pede essa chave na primeira decisão e guarda no navegador.
3. **Implantar → Nova implantação → App da Web**
   - Executar como: **Eu**
   - Quem pode acessar: **Qualquer pessoa**
4. Autorize, copie a URL que termina em `/exec` e coloque em `config.js` (`API_URL`).

Ao mudar o `Code.gs`, use **Implantar → Gerenciar implantações → Editar → Nova versão** para manter a mesma URL.

## Limites da POC

O site é público. Sem `TOKEN`, qualquer pessoa com a URL da API pode mudar o status.
