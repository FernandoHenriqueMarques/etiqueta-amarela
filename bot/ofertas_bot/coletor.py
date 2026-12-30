"""Coletor: busca ofertas no hub de afiliado, dá nota, escolhe as melhores e gera os links.

Saída (destino):
  firestore (padrão)  grava em ofertas/{id do anúncio} no Firestore (ver firestore.py)
  js                  `bot-ofertas.js` na raiz do repo (formato antigo da POC; fora do git)
Histórico de preços e sugestões em data/ofertas.db. Com dry_run nada é gravado (nem o banco).
"""
import json
import math
import re
import sqlite3
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from .ml import ErroDoML, Painel

# Nossas categorias (casa, tenis, perfumes; vazio = geral) -> busca no hub.
# Grupo "geral" recebe o que vem das listas gerais.
FONTES = [
    # (categoria_id, grupo_id, filtros do hub, busca)
    ("casa", "g-casa", [{"id": "category", "value": "MLB1574"}], ""),
    ("tenis", "g-tenis", [{"id": "category", "value": "MLB1430"}], "tênis"),
    ("perfumes", "g-perfumes", [{"id": "category", "value": "MLB1246"}], "perfume"),
    ("", "g-geral", [], ""),
    ("", "g-geral", [{"id": "best_seller", "value": True}], ""),
    ("", "g-geral", [{"id": "extra_commission", "value": True}], ""),
]
PAGINAS_POR_FONTE = 2          # 18 produtos por página
MAX_SUGESTOES = 5
MAX_POR_CATEGORIA = 4
MAX_POR_FONTE_TEMA = 2         # programação da semana: mínimo por fonte; sobe para dividir o máximo igualmente entre as fontes
NAO_REPETIR_DIAS = 6           # mesmo anúncio (item_id), em dias de calendário: na semana seguinte, no mesmo dia do tema, já pode voltar
SEM_LINK_DIAS = 3              # anúncio para o qual o ML não gerou link: não tentar de novo por estes dias
RODADAS_DE_LINK = 3            # sem link, a vaga passa para o próximo; no máximo estas chamadas por coleta
NAO_REPETIR_PRODUTO_HORAS = 24 # mesmo produto em outro anúncio: título parecido ou mesma foto
TITULO_PARECIDO = 0.75         # palavras em comum / total; pega 128GB x 256GB, deixa passar masculino x feminino

# Filtros mínimos
MIN_ESTRELAS = 4.3
MIN_DESCONTO = 10
MIN_PRECO = 15.0

# Produto vindo das listas gerais, mas com cara de categoria nossa -> vai para ela.
PALAVRAS = {"perfumes": r"\bperfume|eau de (parfum|toilette)|\bcolônia\b", "tenis": r"\bt[êe]nis\b"}
GRUPO_DA_CATEGORIA = {cat: grp for cat, grp, _, _ in FONTES if cat}

EMOJI = {"casa": "🏠", "tenis": "👟", "perfumes": "🧴", "": "🛍️"}
RODAPE = "\n\n_Preço e estoque podem mudar a qualquer momento. Confira no site antes de comprar._"


# ---------- leitura do card ----------
def _comp(card, cid):
    for c in card.get("components", []):
        if c.get("id") == cid:
            return c
    return {}


def _vendidos(txt):
    m = re.search(r"\+?\s*(\d+(?:[.,]\d+)?)\s*(mil)?\s*vendid", txt or "", re.I)
    if not m:
        return 0
    n = float(m.group(1).replace(",", "."))
    return int(n * 1000) if m.group(2) else int(n)


def ler_card(card):
    md = card.get("metadata", {})
    titulo = _comp(card, "title").get("title", {}).get("text", "")
    rev = _comp(card, "review_compacted").get("review_compacted", {})
    estrelas, vend_txt = 0.0, ""
    for v in rev.get("values", []):
        t = v.get("label", {}).get("text", "")
        if v.get("key") == "label":
            try:
                estrelas = float(t.replace(",", "."))
            except ValueError:
                pass
        elif v.get("key") == "label2":
            vend_txt = t.strip("| ").strip()
    chip = _comp(card, "affiliates_commission_chip").get("chip", {})
    chip_txt = json.dumps(chip, ensure_ascii=False)
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*%", chip_txt)
    comissao = float(m.group(1).replace(",", ".")) if m else 0.0
    extra = "EXTRAS" in chip_txt or md.get("extra_commission") == "true"
    pr = _comp(card, "price").get("price", {})
    atual = (pr.get("current_price") or {}).get("value")
    anterior = (pr.get("previous_price") or {}).get("value")
    desc_txt = (pr.get("discount_label") or {}).get("text", "")
    parc = pr.get("installments") or {}
    parc_txt = parc.get("text", "")
    for v in parc.get("values", []):
        if v.get("type") == "price":
            parc_txt = parc_txt.replace("{" + v["key"] + "}", _brl(v["price"]["value"]))
        elif v.get("type") == "label":
            parc_txt = parc_txt.replace("{" + v["key"] + "}", v["label"]["text"])
    destaque = re.sub(r"\{[^}]*\}\s*", "", _comp(card, "highlight").get("highlight", {}).get("text", "")).strip()
    fotos = (card.get("pictures") or {}).get("pictures") or [{}]
    url = "https://" + md.get("url", "") if md.get("url") else ""
    desconto = round((1 - atual / anterior) * 100) if atual and anterior and anterior > atual else 0
    return {
        "item_id": md.get("id"), "produto_id": md.get("product_id"), "url": url,
        "titulo": titulo, "estrelas": estrelas, "vendidos": _vendidos(vend_txt), "vendidos_txt": vend_txt,
        "comissao": comissao, "comissao_extra": extra,
        "preco": atual, "preco_anterior": anterior, "desconto": desconto,
        "pix": "pix" in desc_txt.lower(), "parcelamento": parc_txt, "sem_juros": bool(parc.get("no_interest")),
        "destaque": destaque,
        "imagem": f"https://http2.mlstatic.com/D_NQ_NP_2X_{fotos[0]['id']}-F.webp" if fotos[0].get("id") else "",
    }


# ---------- nota ----------
def nota(o, media_30d=None):
    """0..100. Pesos iniciais (ajustar com dados reais). Devolve (nota, motivos)."""
    motivos = []
    ganho = (o["preco"] or 0) * o["comissao"] / 100
    s_ganho = min(1, math.log1p(ganho) / math.log1p(30))           # R$ 30 por venda = máximo
    # desconto real contra o nosso histórico quando houver; senão o "de R$" do anúncio
    if media_30d and o["preco"]:
        desc = max(0, round((1 - o["preco"] / media_30d) * 100))
        motivos.append(f"{desc}% abaixo da média de 30 dias")
    else:
        desc = o["desconto"]
    s_desc = min(1, desc / 50)
    s_estr = max(0, min(1, (o["estrelas"] - 4.0) / 1.0))
    s_vend = min(1, math.log10(o["vendidos"] + 1) / 4)              # +10mil = máximo
    n = 30 * s_ganho + 25 * s_desc + 10 * s_estr + 15 * s_vend
    bonus = {"OFERTA IMPERDÍVEL": 8, "MAIS VENDIDO": 5, "MAIS BUSCADO": 3, "MAIS COMPARTILHADO": 2}
    for k, v in bonus.items():
        if k in o["destaque"].upper():
            n += v
            motivos.append(o["destaque"].lower())
    if o["comissao_extra"]:
        n += 5
        motivos.append("ganhos extras")
    if o["sem_juros"]:
        n += 2
    motivos.insert(0, f"comissão {o['comissao']:g}% (≈ {_brl(ganho)} por venda)")
    return round(min(100, n)), motivos


def passa_filtros(o):
    return (o["item_id"] and o["preco"] and o["preco"] >= MIN_PRECO and o["comissao"] > 0
            and o["estrelas"] >= MIN_ESTRELAS and o["desconto"] >= MIN_DESCONTO)


# ---------- produto repetido ----------
IGNORAR = {"de", "da", "do", "para", "com", "e", "em", "a", "o", "por", "sem", "kit"}


def _palavras(titulo):
    s = unicodedata.normalize("NFD", (titulo or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return set(re.findall(r"[a-z0-9]+", s)) - IGNORAR


def mesmo_produto(a, b):
    """a, b: (título, imagem). Mesma foto ou títulos quase iguais = mesmo produto."""
    if a[1] and a[1] == b[1]:
        return True
    x, y = _palavras(a[0]), _palavras(b[0])
    return bool(x and y) and len(x & y) / len(x | y) >= TITULO_PARECIDO


# ---------- banco ----------
def _db(caminho):
    db = sqlite3.connect(caminho)
    db.executescript("""
      CREATE TABLE IF NOT EXISTS precos (item_id TEXT, em TEXT, preco REAL, preco_anterior REAL,
                                         comissao REAL, PRIMARY KEY (item_id, em));
      CREATE TABLE IF NOT EXISTS sugestoes (item_id TEXT, em TEXT, nota INTEGER, link TEXT,
                                            categoria_id TEXT, dados TEXT);
      CREATE TABLE IF NOT EXISTS sem_link (item_id TEXT PRIMARY KEY, em TEXT);
    """)
    return db


def _media_30d(db, item_id, hoje):
    r = db.execute("SELECT AVG(preco), COUNT(DISTINCT substr(em,1,10)) FROM precos "
                   "WHERE item_id=? AND em >= ? AND substr(em,1,10) < ?",
                   (item_id, (hoje - timedelta(days=30)).strftime("%Y-%m-%d"), hoje.strftime("%Y-%m-%d"))).fetchone()
    return r[0] if r and r[1] and r[1] >= 7 else None   # só confia com 7+ dias de histórico


# ---------- mensagem ----------
def _brl(v):
    return ("R$ " + f"{v:,.2f}").replace(",", "X").replace(".", ",").replace("X", ".")


def mensagem(o, categoria_id, link, tema=None):
    """tema (programação da semana): {"nome": "Dia da Casa", "emoji": "🏠"} muda o topo e o emoji."""
    if tema:
        emoji = tema.get("emoji") or "🛍️"
        linhas = [f"{emoji} *{tema.get('nome', '').upper()}* {emoji}", "", f"🔥 *{o['titulo']}*", ""]
    else:
        linhas = ["🔥 *OFERTA DO DIA* 🔥", "", f"{EMOJI.get(categoria_id, '🛍️')} *{o['titulo']}*", ""]
    social = [x for x in [f"⭐ {o['estrelas']:g}" if o["estrelas"] else "", o["vendidos_txt"]] if x]
    if social:
        linhas += [" · ".join(social), ""]
    preco = f"💰 *{_brl(o['preco'])}{' no Pix' if o['pix'] else ''}*"
    if o["preco_anterior"] and o["desconto"]:
        preco = f"~{_brl(o['preco_anterior'])}~ {preco} ({o['desconto']}% OFF)"
    linhas.append(preco)
    if o["parcelamento"]:
        linhas.append(f"💳 {o['parcelamento']}")
    linhas += ["", f"🛒 Compre aqui: {link}"]
    return "\n".join(linhas) + RODAPE


# ---------- programação da semana ----------
GERAIS = [[], [{"id": "best_seller", "value": True}], [{"id": "extra_commission", "value": True}]]


def fontes_do_tema(tema):
    """Tema do dia (config/programacao no Firestore) -> lista de fontes no formato de FONTES.

    Tudo vai para a categoria "geral" (um grupo só); a diversidade é por fonte (categoria do ML
    ou busca), para o dia não sair com 5 ofertas da mesma categoria do ML.
    tema: {"categorias": ["MLB1574", ...], "buscas": ["limpeza", ...], "todas": bool}
    """
    fontes = [("", f"ml:{c}", [{"id": "category", "value": c}], "") for c in tema.get("categorias") or []]
    fontes += [("", f"busca:{b}", [], b) for b in tema.get("buscas") or [] if b.strip()]
    if tema.get("todas") or not fontes:
        fontes += [("", "geral", f, "") for f in GERAIS]
    return fontes


# ---------- execução ----------
def _escolher(candidatos, maximo, tema, por_fonte, certos=()):
    """Os melhores candidatos (já em ordem de nota), com limite por fonte e sem produto repetido.
    certos: escolhidos que já têm link e continuam na lista."""
    escolhidos, por_cat = [], {}
    ids = {c[2]["item_id"] for c in certos}
    for c in [*certos, *(c for c in candidatos if c[2]["item_id"] not in ids)]:
        _, _, o, cat, grp = c
        if len(escolhidos) >= maximo:
            break
        chave = grp if tema else cat     # com tema, grp guarda a fonte (ml:MLB… / busca:…)
        if por_cat.get(chave, 0) >= (por_fonte if tema else MAX_POR_CATEGORIA):
            continue
        if any(mesmo_produto((o["titulo"], o["imagem"]), (e[2]["titulo"], e[2]["imagem"])) for e in escolhidos):
            continue                     # dois anúncios do mesmo produto na mesma rodada: fica o de maior nota
        por_cat[chave] = por_cat.get(chave, 0) + 1
        escolhidos.append(c)
    return escolhidos


def coletar(sessao, ua, tag, banco, saida, gerar_links=True, log=print, maximo=None,
            destino="firestore", dry_run=False, tema=None):
    """tema: o dia da programação da semana (ver fontes_do_tema); sem tema, usa FONTES (um grupo por categoria)."""
    maximo = maximo or MAX_SUGESTOES
    agora = datetime.now()
    em = agora.strftime("%Y-%m-%d %H:%M")
    db = _db(banco)
    vistos, falha = {}, None
    fontes = fontes_do_tema(tema) if tema else FONTES
    if tema:
        log(f"Tema do dia: {tema.get('nome')} ({len(fontes)} fontes)")
    # com tema: divide as sugestões igualmente entre as fontes (ex.: 10 em 2 categorias = 5 de cada)
    por_fonte = max(MAX_POR_FONTE_TEMA, math.ceil(maximo / max(1, len({f[1] for f in fontes})))) if tema else None
    with Painel(sessao, ua) as p:
        for cat, grp, filtros, busca in fontes:
            for pg in range(PAGINAS_POR_FONTE):
                try:
                    cards, _ = p.buscar(filtros, offset=pg * 18, busca=busca)
                except ErroDoML as e:     # só esta busca falhou: segue com as outras
                    falha = e
                    log(f"  {grp if tema else (cat or 'geral')} {busca} p{pg + 1}: falhou, pulando ({str(e)[:160]})")
                    break
                log(f"  {grp if tema else (cat or 'geral')} {'' if tema else (filtros[0]['id'] if filtros else '')} {busca} p{pg + 1}: {len(cards)}")
                for c in cards:
                    o = ler_card(c)
                    if o["item_id"] and o["item_id"] not in vistos:
                        c_, g_ = cat, grp
                        if not cat and not tema:
                            for k, rx in PALAVRAS.items():
                                if re.search(rx, o["titulo"], re.I):
                                    c_, g_ = k, GRUPO_DA_CATEGORIA[k]
                                    break
                        vistos[o["item_id"]] = (o, c_, g_)
                if len(cards) < 18:
                    break
        if falha and not vistos:
            raise falha                   # nenhuma busca trouxe produto: a coleta falhou mesmo
        if not dry_run:
            for o, _, _ in vistos.values():
                db.execute("INSERT OR REPLACE INTO precos VALUES (?,?,?,?,?)",
                           (o["item_id"], em, o["preco"], o["preco_anterior"], o["comissao"]))
            db.commit()

        limite = (agora - timedelta(days=NAO_REPETIR_DIAS)).strftime("%Y-%m-%d")   # desde 0h daquele dia
        recentes = {r[0] for r in db.execute("SELECT item_id FROM sugestoes WHERE em >= ?", (limite,))}
        limite_link = (agora - timedelta(days=SEM_LINK_DIAS)).strftime("%Y-%m-%d %H:%M")
        recentes |= {r[0] for r in db.execute("SELECT item_id FROM sem_link WHERE em >= ?", (limite_link,))}
        limite_prod = (agora - timedelta(hours=NAO_REPETIR_PRODUTO_HORAS)).strftime("%Y-%m-%d %H:%M")
        sugeridos = [(d.get("produto"), d.get("imagem")) for d in
                     (json.loads(r[0]) for r in db.execute("SELECT dados FROM sugestoes WHERE em >= ?", (limite_prod,)))]
        candidatos, ja_sugeridos = [], 0
        for o, cat, grp in vistos.values():
            if not passa_filtros(o):
                continue
            if o["item_id"] in recentes or any(mesmo_produto((o["titulo"], o["imagem"]), s) for s in sugeridos):
                ja_sugeridos += 1
                continue
            n, motivos = nota(o, _media_30d(db, o["item_id"], agora))
            candidatos.append((n, motivos, o, cat, grp))
        candidatos.sort(key=lambda x: -x[0])
        if destino == "firestore" and candidatos:
            from .firestore import bloqueadas
            fora = bloqueadas([c[2]["item_id"] for c in candidatos])
            if fora:
                log(f"  {len(fora)} fora: recusadas, aprovadas hoje ou com envio agendado")
                candidatos = [c for c in candidatos if c[2]["item_id"] not in fora]

        escolhidos = _escolher(candidatos, maximo, tema, por_fonte)
        log(f"{len(vistos)} produtos lidos, {ja_sugeridos} já sugeridos, {len(candidatos)} passaram nos filtros, {len(escolhidos)} escolhidos")

        links, sem_link = {}, set()
        for _ in range(RODADAS_DE_LINK if gerar_links else 0):
            faltam = [e[2] for e in escolhidos if e[2]["url"] not in links]
            if not faltam:
                break
            links.update(p.gerar_links([o["url"] for o in faltam], tag))
            falhos = [o for o in faltam if o["url"] not in links]
            if not falhos:
                break
            for o in falhos:
                log(f"  sem link para {o['titulo'][:40]}; passando a vaga")
                sem_link.add(o["item_id"])
            # quem já tem link fica; as vagas vão para os próximos da lista
            certos = [e for e in escolhidos if e[2]["url"] in links]
            escolhidos = _escolher([c for c in candidatos if c[2]["item_id"] not in sem_link],
                                   maximo, tema, por_fonte, certos)
        if links and not dry_run:            # nenhum link na coleta toda = problema do ML, não dos anúncios
            db.executemany("INSERT OR REPLACE INTO sem_link VALUES (?,?)", [(i, em) for i in sem_link])
            db.commit()

    ofertas = []
    for i, (n, motivos, o, cat, grp) in enumerate(escolhidos):
        link = links.get(o["url"])
        if gerar_links and not link:
            continue
        link = link or o["url"]
        of = {
            "id": f"bot-{o['item_id']}", "criado_em": em, "status": "pendente", "decidido_em": "",
            "origem": "bot", "categoria_id": cat, "grupos": ["g-geral" if tema else grp],
            "produto": o["titulo"], "vendedor": "", "loja_oficial": "", "estrelas": f"{o['estrelas']:g}",
            "vendas": o["vendidos_txt"].replace(" vendidos", ""), "preco_pix": f"{o['preco']}",
            "preco_anterior": f"{o['preco_anterior'] or ''}", "desconto_pct": f"{o['desconto']}",
            "link": link, "imagem": o["imagem"], "mensagem": mensagem(o, cat, link, tema),
            "nota": n, "motivos": motivos, "comissao_pct": o["comissao"],
        }
        if tema:
            of["tema"] = {"dia": tema.get("dia", ""), "nome": tema.get("nome", ""), "emoji": tema.get("emoji", "")}
        ofertas.append(of)
        db.execute("INSERT INTO sugestoes VALUES (?,?,?,?,?,?)",
                   (o["item_id"], em, n, link, (tema or {}).get("dia") or cat, json.dumps(of, ensure_ascii=False)))

    resultado = {"novas": 0, "atualizadas": 0}
    try:
        if destino == "firestore":
            from .firestore import gravar
            resultado["novas"], resultado["atualizadas"] = gravar(ofertas, dry_run=dry_run, log=log)
        elif dry_run:
            log(f"[dry-run] gravaria {len(ofertas)} ofertas em {saida}")
        else:
            js = ("// Gerado pelo bot de ofertas (bot/ofertas_bot/coletor.py). Não editar à mão.\n"
                  f"window.BOT_OFERTAS = {json.dumps({'gerado_em': em, 'ofertas': ofertas}, ensure_ascii=False, indent=1)};\n")
            Path(saida).write_text(js)
        if not dry_run:
            db.commit()   # só marca como sugerida (NAO_REPETIR_DIAS) se a gravação deu certo
    finally:
        db.close()
    for of in ofertas:
        log(f"  {of['nota']:>3}  {of['categoria_id'] or 'geral':8} {_brl(float(of['preco_pix'])):>12}  "
            f"{of['desconto_pct']:>3}% OFF  {of['produto'][:50]}  {of['link']}")
    return {"ofertas": ofertas, **resultado}
