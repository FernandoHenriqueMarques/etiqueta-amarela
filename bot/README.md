# Bot de ofertas

Plano em `../doc/BotOfertas.md`.

## Coletar ofertas
`data/config.json` (fora do git) precisa ter `{"tag": "<etiqueta de afiliado>"}`.
```sh
.venv/bin/python -m ofertas_bot coletar             # busca, dá nota, gera links, grava no Firestore
.venv/bin/python -m ofertas_bot coletar --dry-run   # mostra o que gravaria; não grava nada
.venv/bin/python -m ofertas_bot coletar --saida js  # grava ../bot-ofertas.js (formato antigo da POC)
.venv/bin/python -m ofertas_bot coletar --sem-links # só para testar a nota, sem criar links
.venv/bin/python -m ofertas_bot coletar --max 3   # no máximo 3 sugestões (padrão: 5)
```
Firestore: documento `ofertas/{id do anúncio}` (ex.: `MLB123…`) com `titulo, preco, precoAntigo,
desconto, link, imagem, loja, categoria, mensagem, nota, motivos, status, coletadaEm, atualizadaEm`.
Oferta nova entra com `status: "pendente"`. Se for sugerida de novo em outra semana, tudo o que foi
coletado é regravado (o link expira) e a aprovada volta para `pendente`. Recusada não volta sozinha.
A chave da conta de serviço fica fora do repo; o caminho vai em `GOOGLE_APPLICATION_CREDENTIALS`
no `.env` da raiz (fora do git).
Histórico de preços e sugestões em `data/ofertas.db` (SQLite). Pesos, filtros e categorias no
topo de `ofertas_bot/coletor.py`. Uma oferta sugerida não volta por 6 dias
(`NAO_REPETIR_DIAS`): no mesmo dia da semana seguinte já pode. Anúncio sem link do ML passa a vaga
para o próximo e fica 3 dias de fora (`SEM_LINK_DIAS`).

## Servidor (MAC MINI SERVER)
Instalado em `~/etiqueta-amarela/bot` (venv próprio). Chave do Firebase em
`~/.config/etiqueta-amarela/firebase-admin.json` (600), apontada pelo `~/etiqueta-amarela/.env`.
- `etiqueta-bot.service` (sempre ligado): `ofertas_bot servidor` — a cada minuto publica a
  próxima mensagem aprovada (no máximo 1 por minuto; mais de 2 h de atraso vira `expirada`) e
  cria os grupos pedidos no painel (só o bot, "somente admins", convite gravado no grupo).
- `etiqueta-coleta.timer`: de hora em hora, 8h–18h, `coletar --max 5 --avisar`.
  Erro 5xx do ML: tenta de novo após 5 s e 15 s; se continuar, pula só aquela busca. A coleta
  só falha (e avisa) se nenhuma busca trouxer produto ou se a geração dos links falhar.
- Avisos: grupo **Etiqueta Amarela · Admin** (criado pelo serviço; convite vai no privado do
  Fernando). Se o problema for o próprio WhatsApp, aviso pelo Telegram (no máximo 1 por hora).
- Testar sem mexer em nada: `.venv/bin/python -m ofertas_bot servidor --uma-vez --dry-run`.
- Logs: `journalctl -u etiqueta-bot -f` e `journalctl -u etiqueta-coleta`.

O login é sempre feito por uma pessoa, na página oficial do Mercado Livre, numa janela do
navegador. O script nunca recebe nem guarda a senha; guarda só a sessão (cookies) em
`data/sessao.json`. `data/` fica fora do git: trate como senha.

## Instalação (Mac mini 2024)
```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
```

## Teste de viabilidade
1. `.venv/bin/python -m ofertas_bot login`: abre uma janela comum do Chromium (sem automação;
   o ML recusa login em navegador automatizado). Faça o login (usuário + SMS) e feche a janela.
   Os cookies são lidos pela porta de depuração local enquanto a janela está aberta.
2. `.venv/bin/python -m ofertas_bot verificar`: sem janela, só com a sessão salva. `OK` = a
   sessão abre o painel.
3. Testar a mesma sessão no MAC MINI SERVER (outro IP):
   ```sh
   ssh macmini-server 'mkdir -p ~/ofertas-bot/data && chmod 700 ~/ofertas-bot/data'
   rsync -a --exclude .venv --exclude __pycache__ --exclude data/ ./ macmini-server:ofertas-bot/
   rsync -a data/sessao.json macmini-server:ofertas-bot/data/
   ssh macmini-server 'cd ~/ofertas-bot && python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt && .venv/bin/python -m playwright install chromium && .venv/bin/python -m ofertas_bot verificar'
   ```
4. Repetir `verificar` nos dias seguintes para medir quanto tempo a sessão dura.
