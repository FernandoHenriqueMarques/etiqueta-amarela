"""Grava as ofertas escolhidas pelo coletor em `ofertas/{id do anúncio}` no Firestore.

Usa o Admin SDK (passa por cima das regras): a chave da conta de serviço fica FORA do
repositório e o caminho vem de GOOGLE_APPLICATION_CREDENTIALS (no `.env` da raiz do repo).

- Oferta nova: cria com todos os campos e status "pendente".
- Oferta que já existe: o link expira e preço/condições mudam, então tudo o que foi coletado
  é regravado. Se tinha sido aprovada em outro dia, volta para "pendente" (nova decisão, com o
  preço de agora). As recusadas nem chegam aqui: ver `bloqueadas`.
"""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
COLECAO = "ofertas"
LOJA = "mercadolivre"
# Recapturados a cada coleta.
COLETADOS = ["titulo", "preco", "precoAntigo", "desconto", "link", "imagem", "loja",
             "categoria", "mensagem", "nota", "motivos", "tema"]


def _carregar_env():
    env = RAIZ / ".env"
    if not env.exists():
        return
    for linha in env.read_text().splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            k, v = linha.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def _cliente():
    if os.environ.get("FIRESTORE_EMULATOR_HOST"):   # testes: nunca toca a produção
        from google.auth.credentials import AnonymousCredentials
        from google.cloud import firestore as gcf
        return gcf.Client(project=os.environ.get("GCLOUD_PROJECT", "clube-etiqueta-amarela"), credentials=AnonymousCredentials())
    _carregar_env()
    cred = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if not cred or not Path(cred).exists():
        sys.exit("Falta a chave do Firebase: GOOGLE_APPLICATION_CREDENTIALS no .env da raiz "
                 "apontando para o .json da conta de serviço (fora do repositório).")
    import firebase_admin
    from firebase_admin import credentials, firestore
    if not firebase_admin._apps:
        firebase_admin.initialize_app(credentials.Certificate(cred))
    return firestore.client()


def _numero(txt, tipo=float):
    try:
        return tipo(float(txt)) if str(txt).strip() != "" else None
    except ValueError:
        return None


def documento(of):
    """Oferta no formato do coletor -> campos do documento no Firestore."""
    return {
        "titulo": of["produto"],
        "preco": _numero(of["preco_pix"]),
        "precoAntigo": _numero(of["preco_anterior"]),
        "desconto": _numero(of["desconto_pct"], int) or 0,
        "link": of["link"],
        "imagem": of["imagem"],
        "loja": LOJA,
        "categoria": of["categoria_id"] or "geral",   # casa | tenis | perfumes | geral
        "mensagem": of["mensagem"],
        "nota": of["nota"],
        "motivos": of["motivos"],
        "tema": of.get("tema"),                        # {dia, nome, emoji} da programação da semana, ou None
    }


def id_anuncio(of):
    return of["id"].removeprefix("bot-")


def _resumo(v):
    s = str(v).replace("\n", " ")
    return s if len(s) <= 40 else s[:37] + "…"


DIAS = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]   # datetime.weekday() 0..6


def tema_de_hoje(agora=None, log=print):
    """Lê config/programacao. Devolve o tema do dia ({dia, nome, emoji, categorias, buscas, todas})
    se a programação estiver ligada, ou None (aí o coletor usa um grupo por categoria, como antes)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    agora = agora or datetime.now(ZoneInfo("America/Fortaleza"))
    snap = _cliente().collection("config").document("programacao").get()
    prog = snap.to_dict() if snap.exists else None
    if not prog or not prog.get("ativa"):
        return None
    dia = DIAS[agora.weekday()]
    tema = dict((prog.get("dias") or {}).get(dia) or {})
    if not tema:
        log(f"Programação ligada, mas sem tema para {dia}: busca geral.")
    tema["dia"] = dia
    tema.setdefault("nome", "Oferta do dia")
    return tema


def _hoje(ts):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    fuso = ZoneInfo("America/Fortaleza")
    return bool(ts) and ts.astimezone(fuso).date() == datetime.now(fuso).date()


def bloqueadas(ids):
    """Quais destes anúncios não podem ser sugeridos agora: recusados, aprovados hoje (não repetir
    no mesmo dia) ou com mensagem ainda agendada."""
    from google.cloud.firestore_v1.base_query import FieldFilter
    db = _cliente()
    fora = {(m.to_dict() or {}).get("ofertaId") for m in
            db.collection("mensagens").where(filter=FieldFilter("status", "==", "agendada")).stream()} & set(ids)
    for s in db.get_all([db.collection(COLECAO).document(i) for i in ids]):
        d = (s.to_dict() or {}) if s.exists else {}
        if d.get("status") == "nao" or (d.get("status") == "sim" and _hoje(d.get("decididaEm"))):
            fora.add(s.id)
    return fora


def gravar(ofertas, dry_run=False, log=print):
    """Cria/atualiza as ofertas. Devolve (que entraram na fila, só atualizadas).
    Com dry_run só lê o Firestore e mostra o que faria."""
    from firebase_admin import firestore
    db = _cliente()
    col = db.collection(COLECAO)
    docs = {id_anuncio(of): documento(of) for of in ofertas}
    refs = {i: col.document(i) for i in docs}
    existentes = {s.id: s.to_dict() for s in db.get_all(list(refs.values())) if s.exists}

    agora = firestore.SERVER_TIMESTAMP
    batch = db.batch()
    novas = atualizadas = 0
    titulo = "[dry-run] nada será gravado" if dry_run else "gravando"
    log(f"Firestore ({titulo}): {len(docs)} ofertas, {len(existentes)} já existem")
    for i, doc in docs.items():
        if i in existentes:
            antes = existentes[i]
            mudou = [k for k in COLETADOS if antes.get(k) != doc[k]]
            volta = antes.get("status") == "sim" and not _hoje(antes.get("decididaEm"))
            log(f"  {'DE VOLTA' if volta else 'ATUALIZA'} {i}  " +
                ("aprovada em outro dia -> pendente" if volta else f"status mantido: {antes.get('status')}"))
            for k in mudou:
                log(f"      {k}: {_resumo(antes.get(k))}  ->  {_resumo(doc[k])}")
            fila = {"status": "pendente", "coletadaEm": agora, "decididaEm": None, "decididaPor": None} if volta else {}
            batch.update(refs[i], {**doc, **fila, "atualizadaEm": agora})
            novas, atualizadas = novas + volta, atualizadas + (not volta)
        else:
            log(f"  NOVA     {i}  R$ {doc['preco']}  ({doc['desconto']}% OFF)  nota {doc['nota']}  "
                f"{doc['titulo'][:45]}")
            batch.create(refs[i], {**doc, "status": "pendente", "coletadaEm": agora,
                                   "atualizadaEm": agora})
            novas += 1
    if dry_run:
        log(f"[dry-run] poria {novas} na fila e atualizaria {atualizadas}. Nada foi gravado.")
        return novas, atualizadas
    if docs:
        batch.commit()
    log(f"Firestore: {novas} na fila (novas ou de volta), {atualizadas} só atualizadas.")
    return novas, atualizadas
