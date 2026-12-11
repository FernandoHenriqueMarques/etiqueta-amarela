# Bot de ofertas

Plano em `../doc/BotOfertas.md`.

## Coletar ofertas (modo demonstração)
`data/config.json` (fora do git) precisa ter `{"tag": "<etiqueta de afiliado>"}`.
```sh
.venv/bin/python -m ofertas_bot coletar             # busca, dá nota, gera links, grava ../bot-ofertas.js
.venv/bin/python -m ofertas_bot coletar --sem-links # só para testar a nota, sem criar links
.venv/bin/python -m ofertas_bot coletar --max 5   # no máximo 5 sugestões
```
Histórico de preços e sugestões em `data/ofertas.db` (SQLite). Pesos, filtros e categorias no
topo de `ofertas_bot/coletor.py`. Uma oferta sugerida não volta por 7 dias.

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
