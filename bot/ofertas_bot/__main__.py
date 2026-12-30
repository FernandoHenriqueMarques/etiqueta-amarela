"""Bot de ofertas — Fase 1: teste de viabilidade do login no painel de afiliado do ML.

Comandos:
  login      abre uma janela do navegador na página OFICIAL de login do Mercado Livre.
             A pessoa digita usuário/senha/código ali mesmo (o script nunca vê a senha).
             Depois do login, navegue pelo painel de afiliado: cada página visitada vira
             print + HTML em data/inspecao/. Feche a janela para terminar; a sessão
             (cookies) fica em data/sessao.json.
  exportar   (roda sozinho no fim do login) com a sessão salva, tira os prints do painel.
  coletar    busca ofertas no hub, dá nota, gera links e grava no Firestore
             (--saida js: grava ../bot-ofertas.js, como antes; --dry-run: não grava nada)
  servidor   (MAC MINI SERVER) publica as mensagens aprovadas e cria os grupos pedidos no painel
  verificar  sem janela, usa só a sessão salva e tenta abrir as páginas do painel.
             Responde: a sessão ainda vale? (rodar no Mac e depois no MAC MINI SERVER)
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
NAVEGADOR = DATA / "navegador"
SESSAO = DATA / "sessao.json"
INSPECAO = DATA / "inspecao"

URL_AFILIADOS = "https://www.mercadolivre.com.br/afiliados"
# páginas que o `verificar` tenta abrir; ajustar depois de ver os prints do login
PAGINAS = [URL_AFILIADOS, "https://www.mercadolivre.com.br/afiliados/linkbuilder"]


def _prep():
    DATA.mkdir(exist_ok=True)
    DATA.chmod(0o700)
    INSPECAO.mkdir(exist_ok=True)


def _slug(url: str) -> str:
    s = re.sub(r"^https?://(www\.)?", "", url.split("?")[0].split("#")[0])
    return re.sub(r"[^a-zA-Z0-9]+", "_", s).strip("_")[:80] or "pagina"


def _capturar(page, prefixo=""):
    url = page.url
    if "mercadolivre.com.br" not in url or "/login" in url or "/jms/" in url:
        return
    nome = f"{datetime.now():%H%M%S}_{prefixo}{_slug(url)}"
    try:
        page.wait_for_load_state("networkidle", timeout=15_000)
    except Exception:
        pass
    try:
        page.screenshot(path=str(INSPECAO / f"{nome}.png"), full_page=True)
        (INSPECAO / f"{nome}.html").write_text(page.content())
        with open(INSPECAO / "paginas.txt", "a") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\t{url}\n")
        print(f"  capturado: {url}", flush=True)
    except Exception as e:
        print(f"  (não deu para capturar {url}: {e})")


def _salvar_sessao(ctx):
    SESSAO.write_text(json.dumps(ctx.storage_state()))
    SESSAO.chmod(0o600)


def _parar(*_):
    raise KeyboardInterrupt  # `remoto.sh parar` encerra salvando a sessão


PORTA_CDP = 9333


def _ua():
    """User-Agent de Chrome comum na versão do Chromium instalado (sem 'HeadlessChrome')."""
    so = ("Macintosh; Intel Mac OS X 10_15_7" if sys.platform == "darwin"
          else "X11; Linux x86_64")
    return (f"Mozilla/5.0 ({so}) AppleWebKit/537.36 (KHTML, like Gecko) "
            f"Chrome/{VERSAO_CHROME}.0.0.0 Safari/537.36")


VERSAO_CHROME = "159"


def _cookies_do_navegador():
    """Lê os cookies do Chromium aberto pela porta de depuração local (só leitura, não
    mexe em nenhuma página). Devolve no formato `storage_state` do Playwright."""
    import urllib.request
    import websocket
    info = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORTA_CDP}/json/version",
                                            timeout=5))
    ws = websocket.create_connection(info["webSocketDebuggerUrl"], timeout=10)
    try:
        ws.send(json.dumps({"id": 1, "method": "Storage.getCookies"}))
        while True:
            r = json.loads(ws.recv())
            if r.get("id") == 1:
                break
    finally:
        ws.close()
    cookies = []
    for c in r["result"]["cookies"]:
        cookies.append({
            "name": c["name"], "value": c["value"], "domain": c["domain"],
            "path": c["path"], "expires": c.get("expires", -1) if not c.get("session") else -1,
            "httpOnly": c.get("httpOnly", False), "secure": c.get("secure", False),
            "sameSite": c.get("sameSite", "Lax"),
        })
    return {"cookies": cookies, "origins": []}


def login():
    """Abre um Chromium COMUM (sem automação) na página oficial do ML.

    Com o Playwright controlando a janela, o ML recusou o login ("limite de tentativas").
    Reabrir o perfil com o Playwright depois apaga os cookies (criptografia do perfil).
    Por isso: navegador comum + porta de depuração local; a cada poucos segundos o script
    só LÊ os cookies (Storage.getCookies) e grava data/sessao.json.
    """
    _prep()
    with sync_playwright() as pw:
        exe = pw.chromium.executable_path
    cmd = [exe, f"--user-data-dir={NAVEGADOR}", "--no-first-run", "--no-default-browser-check",
           "--lang=pt-BR", f"--remote-debugging-port={PORTA_CDP}",
           "--remote-debugging-address=127.0.0.1"]
    tela = os.environ.get("OFERTAS_TELA")  # ex.: "720x1280" no navegador remoto (noVNC)
    if tela:
        w, h = tela.split("x")
        cmd += ["--window-position=0,0", f"--window-size={w},{h}"]
    cmd.append(URL_AFILIADOS)
    print("1. Faça o login na janela (usuário, senha e o código de verificação).")
    print(f"2. Depois abra o painel de afiliado ({URL_AFILIADOS}) e passe por cada seção:")
    print("   início, links/gerador, campanhas/ofertas, relatórios, tabela de comissão.")
    print("3. Feche a janela quando terminar.", flush=True)
    nav = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    signal.signal(signal.SIGTERM, _parar)
    inicio, ultimo = time.time(), 0
    try:
        while nav.poll() is None and time.time() - inicio < 1800:
            time.sleep(5)
            try:
                estado = _cookies_do_navegador()
            except Exception:
                continue
            n = len(estado["cookies"])
            if n:
                SESSAO.write_text(json.dumps(estado))
                SESSAO.chmod(0o600)
                if n != ultimo:
                    print(f"  sessão salva ({n} cookies)", flush=True)
                    ultimo = n
    except KeyboardInterrupt:
        pass
    if nav.poll() is None:
        nav.terminate()
        try:
            nav.wait(timeout=30)
        except subprocess.TimeoutExpired:
            nav.kill()
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    exportar()


def _contexto(pw):
    nav = pw.chromium.launch(headless=True)
    ctx = nav.new_context(storage_state=str(SESSAO), locale="pt-BR", user_agent=_ua(),
                          viewport={"width": 1280, "height": 900})
    return nav, ctx


def exportar():
    """Com a sessão salva (sem janela), tira print + HTML das páginas do painel."""
    _prep()
    if not SESSAO.exists():
        sys.exit("Sem sessão salva.")
    n = len(json.loads(SESSAO.read_text()).get("cookies", []))
    print(f"Sessão: {SESSAO} ({n} cookies)", flush=True)
    with sync_playwright() as pw:
        nav, ctx = _contexto(pw)
        page = ctx.new_page()
        for url in PAGINAS:
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60_000)
            except Exception as e:
                print(f"  demorou: {url} ({e.__class__.__name__})")
            if "/login" in page.url or "/jms/" in page.url:
                print(f"  SEM LOGIN em {url}")
            else:
                _capturar(page, "export_")
        nav.close()
    print(f"Prints: {INSPECAO}", flush=True)


def verificar():
    _prep()
    if not SESSAO.exists():
        sys.exit("Sem sessão salva. Rode `login` primeiro.")
    ok = True
    with sync_playwright() as pw:
        nav, ctx = _contexto(pw)
        page = ctx.new_page()
        for url in PAGINAS:
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60_000)
            except Exception as e:
                print(f"  demorou: {url} ({e.__class__.__name__})")
            try:
                page.wait_for_load_state("networkidle", timeout=15_000)
            except Exception:
                pass
            logado = "/login" not in page.url and "/jms/" not in page.url
            ok = ok and logado
            print(f"{'OK ' if logado else 'SEM LOGIN'}  {url}  ->  {page.url}")
            page.screenshot(path=str(INSPECAO / f"verificar_{_slug(url)}.png"), full_page=True)
        if ok:
            _salvar_sessao(ctx)  # guarda cookies renovados
        nav.close()
    print("Sessão válida." if ok else "Sessão NÃO vale mais (ou a página pediu login).")
    sys.exit(0 if ok else 1)


def coletar(sem_links=False, maximo=None, destino="firestore", dry_run=False, avisar=False):
    """Busca ofertas no hub, dá nota e grava no Firestore (ou ../bot-ofertas.js)."""
    from .coletor import coletar as _coletar
    from .ml import SemLogin
    _prep()
    cfg = json.loads((DATA / "config.json").read_text()) if (DATA / "config.json").exists() else {}
    tag = os.environ.get("OFERTAS_TAG") or cfg.get("tag")
    if not tag and not sem_links:
        sys.exit("Falta a etiqueta de afiliado: data/config.json {\"tag\": \"...\"} ou OFERTAS_TAG.")
    saida = Path(os.environ.get("OFERTAS_SAIDA") or BASE.parent / "bot-ofertas.js")
    aviso = (lambda t: _avisar(t)) if (avisar and not dry_run) else (lambda t: None)
    tema = None
    if destino == "firestore":
        from .firestore import tema_de_hoje
        tema = tema_de_hoje()          # programação da semana (painel, aba Semana); None = desligada
    try:
        r = _coletar(SESSAO, _ua(), tag, DATA / "ofertas.db", saida, gerar_links=not sem_links,
                     maximo=maximo, destino=destino, dry_run=dry_run, tema=tema)
    except SemLogin as e:
        aviso("⚠️ A sessão do Mercado Livre expirou: o bot parou de buscar ofertas. "
              "É preciso fazer o login de novo (bot/README.md, navegador remoto).")
        sys.exit(f"Sessão expirou ({e}). Faça o login de novo.")
    except Exception as e:
        aviso(f"⚠️ A coleta de ofertas falhou: {str(e)[:200]}")
        raise
    if destino == "firestore" and avisar and not dry_run:
        hora = datetime.now().strftime("%Hh")
        fila = _fila_pendente()
        fila_txt = f"{fila} oferta(s) esperando aprovação" if fila is not None else "Confira a fila"
        if r["novas"]:
            aviso(f"🛍️ Coleta das {hora}{' (' + tema['nome'] + ')' if tema else ''}: {r['novas']} oferta(s) para aprovar. {fila_txt} no painel:\n{PAINEL}")
        else:
            aviso(f"🔎 Coleta das {hora}: nenhuma oferta nova desta vez. {fila_txt} no painel:\n{PAINEL}")
    if destino == "js" and not dry_run:
        print(f"Gravado: {saida}")


PAINEL = "https://fernandohenriquemarques.github.io/etiqueta-amarela/"


def _fila_pendente():
    from google.cloud.firestore_v1.base_query import FieldFilter
    from .firestore import _cliente
    try:
        q = _cliente().collection("ofertas").where(filter=FieldFilter("status", "==", "pendente"))
        return int(q.count().get()[0][0].value)
    except Exception:
        return None


def _avisar(texto):
    from .avisos import avisar_admin
    from .firestore import _cliente
    try:
        avisar_admin(_cliente(), texto)
    except Exception as e:
        print(f"(aviso não enviado: {e}) {texto}")


def servidor(uma_vez=False, dry_run=False):
    """Publica as mensagens aprovadas e cria os grupos pedidos no painel (MAC MINI SERVER)."""
    from .servidor import servir
    servir(uma_vez=uma_vez, dry_run=dry_run)


def main():
    p = argparse.ArgumentParser(prog="ofertas_bot")
    p.add_argument("comando", choices=["login", "verificar", "exportar", "coletar", "servidor"])
    p.add_argument("--sem-links", action="store_true", help="coletar sem gerar links meli.la")
    p.add_argument("--max", type=int, help="quantas sugestões no máximo (padrão: MAX_SUGESTOES do coletor)")
    p.add_argument("--saida", choices=["firestore", "js"], default="firestore",
                   help="onde gravar: firestore (padrão) ou js (../bot-ofertas.js, formato antigo)")
    p.add_argument("--dry-run", action="store_true",
                   help="coleta e mostra o que faria, sem gravar nada (Firestore, .js nem banco local)")
    p.add_argument("--avisar", action="store_true", help="coletar: avisa no grupo admin (seleção pronta, sessão expirada)")
    p.add_argument("--uma-vez", action="store_true", help="servidor: roda um ciclo só e sai")
    a = p.parse_args()
    if a.comando == "coletar":
        coletar(a.sem_links, a.max, a.saida, a.dry_run, a.avisar)
    elif a.comando == "servidor":
        servidor(a.uma_vez, a.dry_run)
    else:
        {"login": login, "verificar": verificar, "exportar": exportar}[a.comando]()


if __name__ == "__main__":
    main()
