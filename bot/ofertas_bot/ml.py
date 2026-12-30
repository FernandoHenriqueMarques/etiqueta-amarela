"""Acesso ao painel de afiliado do ML com a sessão salva (sem janela).

Usa as mesmas chamadas que a própria página do hub faz, de dentro dela (com o token CSRF
da página). Ritmo baixo: uma chamada por vez, com pausa.
"""
import json
import random
import re
import time

from playwright.sync_api import sync_playwright

URL_HUB = "https://www.mercadolivre.com.br/afiliados/hub"
API_BUSCA = "/affiliate-program/api/hub/search?is_affiliate=true&device=desktop"
API_LINK = "/affiliate-program/api/v2/affiliates/linkbuilder/createLink"

_JS_POST = """async ([url, corpo]) => {
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || '';
  const r = await fetch(url, {method: 'POST', credentials: 'include',
    headers: {'content-type': 'application/json', 'accept': 'application/json, text/plain, */*',
              'x-csrf-token': csrf, 'x-custom-origin': location.origin},
    body: JSON.stringify(corpo)});
  return {status: r.status, texto: await r.text()};
}"""


ESPERAS_5XX = (5, 15)   # erro 5xx do ML costuma ser passageiro: tenta de novo após 5 s e 15 s


class SemLogin(Exception):
    pass


class ErroDoML(RuntimeError):
    """O ML respondeu 5xx em todas as tentativas."""


class Painel:
    def __init__(self, sessao, ua, pausa=(3, 6)):
        self.sessao, self.ua, self.pausa = str(sessao), ua, pausa

    def __enter__(self):
        self._pw = sync_playwright().start()
        self._nav = self._pw.chromium.launch(headless=True)
        self.ctx = self._nav.new_context(storage_state=self.sessao, locale="pt-BR", user_agent=self.ua,
                                         viewport={"width": 1280, "height": 900})
        self.page = self.ctx.new_page()
        for tentativa in range(3):  # o ML às vezes fecha a conexão; tentar de novo com calma
            try:
                self.page.goto(URL_HUB, wait_until="domcontentloaded", timeout=90_000)
                break
            except Exception:
                if tentativa == 2:
                    self._nav.close()
                    self._pw.stop()
                    raise
                time.sleep(30)
        if "/login" in self.page.url or "/jms/" in self.page.url:
            self.__exit__()
            raise SemLogin(self.page.url)
        self._ultima = 0.0
        return self

    def __exit__(self, *_):
        try:
            self.ctx.storage_state(path=self.sessao)  # guarda cookies renovados
        except Exception:
            pass
        self._nav.close()
        self._pw.stop()

    def _post(self, url, corpo):
        espera = self._ultima + random.uniform(*self.pausa) - time.time()
        if espera > 0:
            time.sleep(espera)
        for pausa in (*ESPERAS_5XX, None):
            r = self.page.evaluate(_JS_POST, [url, corpo])
            self._ultima = time.time()
            if r["status"] < 500 or pausa is None:
                break
            print(f"  ML respondeu {r['status']}; tentando de novo em {pausa}s")
            time.sleep(pausa)
        if r["status"] in (401, 403):
            raise SemLogin(f"{url} -> {r['status']}")
        if r["status"] != 200:
            raise (ErroDoML if r["status"] >= 500 else RuntimeError)(f"{url} -> {r['status']}: {r['texto'][:200]}")
        return json.loads(r["texto"])

    def buscar(self, filtros=(), sort="relevance", offset=0, busca=""):
        """Uma página (18) de produtos do hub. filtros: [{"id": "category", "value": "MLB1574"},
        {"id": "best_seller", "value": True}, {"id": "extra_commission", "value": True}]"""
        d = self._post(API_BUSCA, {"search": busca, "sort": sort, "filters": list(filtros),
                                   "offset": offset})
        m = d.get("polycard_client_model") or {}
        return m.get("polycards") or [], m.get("next_offset")

    def gerar_links(self, urls, tag):
        """URLs de produto -> {url: "https://meli.la/xxx"} (uma chamada para várias)."""
        d = self._post(API_LINK, {"urls": list(urls), "tag": tag})
        def norm(u):
            return re.sub(r"^https?://", "", u or "").split("?")[0].split("#")[0].rstrip("/")
        por_url = {norm(u): u for u in urls}
        saida = {}
        for item in d.get("urls") or []:
            u = por_url.get(norm(item.get("origin_url")))
            if u and item.get("short_url"):
                saida[u] = item["short_url"]
        return saida
