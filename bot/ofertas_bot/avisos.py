"""Envio pelo WhatsApp (wa-send / Evolution) e avisos para o grupo admin e o Telegram.

- WhatsApp: sempre pelo `wa-send` do MAC MINI SERVER (a chave da Evolution não sai de lá).
  A criação de grupo usa a API local da Evolution, lendo a chave do .env dela na hora.
- Grupo admin ("Etiqueta Amarela · Admin"): avisos do dia a dia (seleção pronta, grupo criado,
  erros que não são do WhatsApp). O JID fica em config/geral.grupoAdminJid.
- Telegram (mesmo bot/chat do filtro da Netflix): só quando o problema é o próprio WhatsApp,
  no máximo 1 aviso por hora.
Tudo pode ser trocado por variáveis de ambiente nos testes (WA_SEND, EVOLUTION_URL, ...).
"""
import base64
import json
import os
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

WA_SEND = os.environ.get("WA_SEND", "wa-send")
EVOLUTION_URL = os.environ.get("EVOLUTION_URL", "http://127.0.0.1:8080")
EVOLUTION_INSTANCIA = os.environ.get("EVOLUTION_INSTANCIA", "mysmartzap")
EVOLUTION_ENV = Path(os.environ.get("EVOLUTION_ENV", "/srv/evolution-api/.env"))
TELEGRAM_ENV = Path(os.environ.get("TELEGRAM_ENV", "~/netflix-filtro/.env")).expanduser()
TELEGRAM_URL = os.environ.get("TELEGRAM_URL", "https://api.telegram.org")
TELEGRAM_INTERVALO = 3600


class FalhaWhatsApp(Exception):
    """O WhatsApp (Evolution/wa-send) recusou ou não respondeu."""


def _env(arquivo, chave):
    if not arquivo.exists():
        return ""
    for linha in arquivo.read_text().splitlines():
        if linha.startswith(chave + "="):
            return linha.split("=", 1)[1].strip().strip("'\"")
    return ""


# ---------- WhatsApp ----------
def enviar(destino, texto, imagem=""):
    """Envia texto (ou imagem com legenda) pelo wa-send. Levanta FalhaWhatsApp se não der."""
    cmd = [WA_SEND] + (["--image", imagem] if imagem else []) + [destino, texto]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise FalhaWhatsApp(f"wa-send não rodou: {e}") from e
    if r.returncode != 0:
        raise FalhaWhatsApp((r.stdout + r.stderr).strip()[:300] or f"wa-send saiu com {r.returncode}")
    return r.stdout.strip()


def evolution(metodo, caminho, corpo=None, consulta=None):
    """Chama a API local da Evolution (só no servidor). Devolve o JSON."""
    chave = os.environ.get("EVOLUTION_KEY") or _env(EVOLUTION_ENV, "AUTHENTICATION_API_KEY")
    url = f"{EVOLUTION_URL}{caminho}/{EVOLUTION_INSTANCIA}"
    if consulta:
        url += "?" + urllib.parse.urlencode(consulta)
    req = urllib.request.Request(url, method=metodo, headers={"apikey": chave, "Content-Type": "application/json"},
                                 data=json.dumps(corpo).encode() if corpo is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise FalhaWhatsApp(f"Evolution {caminho}: HTTP {e.code} {e.read()[:300].decode(errors='replace')}") from e
    except (urllib.error.URLError, OSError) as e:
        raise FalhaWhatsApp(f"Evolution {caminho}: {e}") from e


def whatsapp_conectado():
    try:
        return evolution("GET", "/instance/connectionState").get("instance", {}).get("state") == "open"
    except FalhaWhatsApp:
        return False


def criar_grupo(nome, descricao="", somente_admins=True):
    """Cria o grupo só com o bot, (opcional) deixa só admins falando e devolve (jid, convite).

    A Evolution exige pelo menos 1 participante: passamos o próprio número do bot (BOT_NUMERO no
    .env do servidor, fora do git) e o WhatsApp cria o grupo só com ele.
    """
    bot = os.environ.get("BOT_NUMERO", "")
    if not bot:
        raise FalhaWhatsApp("falta BOT_NUMERO no .env (número do bot, só dígitos com DDI)")
    r = evolution("POST", "/group/create", {"subject": nome, "description": descricao, "participants": [bot]})
    jid = r.get("id") or (r.get("groupMetadata") or {}).get("id")
    if not jid:
        raise FalhaWhatsApp(f"grupo criado sem id: {str(r)[:200]}")
    if somente_admins:
        try:
            evolution("POST", "/group/updateSetting", {"action": "announcement"}, {"groupJid": jid})
        except FalhaWhatsApp:
            pass   # o grupo existe; a configuração dá pra acertar depois no app
    c = evolution("GET", "/group/inviteCode", consulta={"groupJid": jid})
    convite = c.get("inviteUrl") or (f"https://chat.whatsapp.com/{c['inviteCode']}" if c.get("inviteCode") else "")
    return jid, convite


def convite(jid):
    """Link de convite do grupo (o bot precisa ser admin)."""
    c = evolution("GET", "/group/inviteCode", consulta={"groupJid": jid})
    url = c.get("inviteUrl") or (f"https://chat.whatsapp.com/{c['inviteCode']}" if c.get("inviteCode") else "")
    if not url:
        raise FalhaWhatsApp(f"sem convite: {str(c)[:200]}")
    return url


def info_grupo(jid):
    return evolution("GET", "/group/findGroupInfos", consulta={"groupJid": jid})


def somente_admins(jid):
    """Só admins enviam mensagens no grupo ("announcement")."""
    evolution("POST", "/group/updateSetting", {"action": "announcement"}, {"groupJid": jid})


def foto_grupo(jid):
    """Bytes da foto atual do grupo (vazio se não tiver)."""
    url = evolution("POST", "/chat/fetchProfilePictureUrl", {"number": jid}).get("profilePictureUrl")
    if not url:
        return b""
    try:
        return urllib.request.urlopen(url, timeout=60).read()
    except OSError as e:
        raise FalhaWhatsApp(f"não baixei a foto do grupo: {e}") from e


def definir_foto(jid, imagem):
    evolution("POST", "/group/updateGroupPicture", {"image": base64.b64encode(imagem).decode()}, {"groupJid": jid})


def definir_descricao(jid, texto):
    evolution("POST", "/group/updateGroupDescription", {"description": texto}, {"groupJid": jid})


def descricao_atual(jid):
    """A descrição que o WhatsApp tem hoje para o grupo (para conferir depois de mudar)."""
    return (evolution("GET", "/group/findGroupInfos", consulta={"groupJid": jid}).get("desc") or "").strip()


# ---------- avisos ----------
_ultimo_telegram = [0.0]
_suprimidos = [0]


def telegram(texto):
    """Aviso de falha do WhatsApp. No máximo 1 por hora (os outros são contados e citados no próximo)."""
    agora = time.time()
    if agora - _ultimo_telegram[0] < TELEGRAM_INTERVALO:
        _suprimidos[0] += 1
        return False
    token, chat = os.environ.get("TELEGRAM_TOKEN") or _env(TELEGRAM_ENV, "TELEGRAM_TOKEN"), \
        os.environ.get("TELEGRAM_CHAT_ID") or _env(TELEGRAM_ENV, "TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("  (sem Telegram configurado) " + texto, flush=True)
        return False
    if _suprimidos[0]:
        texto += f"\n(+{_suprimidos[0]} aviso(s) segurado(s) na última hora)"
    corpo = urllib.parse.urlencode({"chat_id": chat, "text": "Etiqueta Amarela: " + texto}).encode()
    try:
        urllib.request.urlopen(f"{TELEGRAM_URL}/bot{token}/sendMessage", data=corpo, timeout=30).read()
    except OSError as e:
        print(f"  (Telegram falhou: {e}) {texto}", flush=True)
        return False
    _ultimo_telegram[0], _suprimidos[0] = agora, 0
    return True


def grupo_admin(db):
    d = db.collection("config").document("geral").get()
    return (d.to_dict() or {}).get("grupoAdminJid", "") if d.exists else ""


def avisar_admin(db, texto):
    """Aviso no grupo admin. Se o WhatsApp falhar, vai pelo Telegram."""
    jid = grupo_admin(db)
    if not jid:
        print("  (grupo admin ainda não existe) " + texto, flush=True)
        return False
    try:
        enviar(jid, texto)
        return True
    except FalhaWhatsApp as e:
        telegram(f"não consegui avisar no grupo admin ({e}). Aviso: {texto}")
        return False
