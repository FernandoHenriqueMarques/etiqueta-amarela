"""Serviço do MAC MINI SERVER: publica as mensagens aprovadas e cria os grupos no WhatsApp.

A cada minuto (`ciclo`):
1. Confere se o WhatsApp (Evolution) está conectado; se não, avisa no Telegram e espera.
2. Grupo admin: se ainda não existe, cria "Etiqueta Amarela · Admin" e manda o convite no
   privado do Fernando (`wa-send eu`). JID e convite ficam em config/geral.
3. Grupos com status "criar": cria no WhatsApp (só o bot, somente admins falam), grava
   jid/convite/status "pronto" (ou "erro") e avisa no grupo admin. Um por ciclo.
4. Mensagens "agendada" vencidas: com mais de 2 h de atraso viram "expirada" (o link de
   afiliado vence); das outras, envia UMA por ciclo (no máximo 1 por minuto no total):
   agendada -> enviando -> enviada | erro.
Com dry_run só lê e mostra o que faria.
"""
import time
from datetime import datetime, timedelta, timezone

from google.cloud.firestore_v1 import transactional
from google.cloud.firestore_v1.base_query import FieldFilter

from . import avisos
from pathlib import Path

from .descricao import descricao_para, nome_padrao
from .firestore import _cliente

ATRASO_MAX = timedelta(hours=2)
INTERVALO = 60
NOME_ADMIN = "Etiqueta Amarela · Admin"
_ultimo_envio = [0.0]


def _agora():
    return datetime.now(timezone.utc)


def _log(t):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {t}", flush=True)


# ---------- grupos ----------
def garantir_grupo_admin(db, dry_run=False):
    ref = db.collection("config").document("geral")
    cfg = (ref.get().to_dict() or {})
    if cfg.get("grupoAdminJid"):
        return
    if dry_run:
        _log(f"[dry-run] criaria o grupo {NOME_ADMIN} e mandaria o convite no privado")
        return
    jid, convite = avisos.criar_grupo(NOME_ADMIN, "Avisos do bot de ofertas.", somente_admins=False)
    ref.set({"grupoAdminJid": jid, "grupoAdminConvite": convite, "grupoAdminCriadoEm": _agora()}, merge=True)
    _log(f"grupo admin criado: {jid}")
    avisos.enviar("eu", f"Criei o grupo *{NOME_ADMIN}*, onde vou avisar sobre ofertas e problemas. "
                        f"Entre pelo convite: {convite}")
    avisos.enviar(jid, "Olá! Aqui vou avisar quando a seleção de ofertas estiver pronta e quando algo der errado.")


LOGO_CACHE = Path(__file__).resolve().parents[1] / "data" / "logo-grupos.jpg"


def logo_padrao(db):
    """A logo dos grupos = a foto atual do grupo Geral. Guarda uma cópia para quando não der para ler."""
    for i, g in grupos_prontos(db):
        if g.get("categoria") == "geral":
            try:
                img = avisos.foto_grupo(g["jid"])
            except avisos.FalhaWhatsApp as e:
                _log(f"não li a foto do Geral: {e}")
                break
            if img:
                try:
                    LOGO_CACHE.parent.mkdir(exist_ok=True)
                    LOGO_CACHE.write_bytes(img)
                except OSError:
                    pass
                return img
            break
    return LOGO_CACHE.read_bytes() if LOGO_CACHE.exists() else b""


def padronizar_grupo(db, jid, nome):
    """Padrão de todo grupo de ofertas: só admins enviam mensagens e a logo do Geral.
    Confere lendo de volta no WhatsApp. Devolve a lista do que não ficou certo."""
    problemas = []
    try:
        avisos.somente_admins(jid)
    except avisos.FalhaWhatsApp as e:
        _log(f"não restringi {nome!r}: {e}")
    logo = logo_padrao(db)
    if logo:
        try:
            avisos.definir_foto(jid, logo)
        except avisos.FalhaWhatsApp as e:
            _log(f"não apliquei a logo em {nome!r}: {e}")
    else:
        problemas.append("sem logo (o grupo Geral está sem foto)")
    time.sleep(ESPERA_CONFERIR)
    try:
        info = avisos.info_grupo(jid)
        if not info.get("announce"):
            problemas.append("não ficou só admins enviando mensagens")
        if (info.get("subject") or "") != nome:
            problemas.append(f"nome ficou {info.get('subject')!r}")
        if logo and not avisos.foto_grupo(jid):
            problemas.append("a logo não foi aplicada")
    except avisos.FalhaWhatsApp as e:
        problemas.append(f"não consegui conferir o grupo ({e})")
    return problemas


def criar_grupos_pedidos(db, dry_run=False):
    """Cria (no máximo) um grupo pedido no painel. Devolve o id do grupo criado, ou None."""
    pedidos = list(db.collection("grupos").where(filter=FieldFilter("status", "==", "criar")).limit(1).stream())
    for d in pedidos:
        g = d.to_dict()
        nome = nome_padrao(g.get("categoria")) or g.get("nome", "")   # padrão: "Etiqueta Amarela <categoria>"
        if dry_run:
            _log(f"[dry-run] criaria o grupo {nome!r} (categoria {g.get('categoria')})")
            continue
        # o grupo novo já nasce com a descrição final (texto padrão + menu dos outros grupos)
        cfg = db.collection("config").document("geral").get().to_dict() or {}
        desc = descricao_para(d.id, grupos_prontos(db)) if cfg.get("descricoesAtivas") else "Ofertas selecionadas pelo Etiqueta Amarela."
        try:
            jid, convite = avisos.criar_grupo(nome, desc, somente_admins=False)
        except avisos.FalhaWhatsApp as e:
            d.reference.update({"status": "erro", "nome": nome, "erro": "O WhatsApp recusou a criação do grupo.", "erroDetalhe": str(e)[:300]})
            _log(f"erro ao criar grupo {nome!r}: {e}")
            avisos.avisar_admin(db, f"⚠️ Não consegui criar o grupo *{nome}*. No painel, dá pra tentar de novo.")
            continue
        problemas = padronizar_grupo(db, jid, nome)
        d.reference.update({"status": "pronto", "nome": nome, "jid": jid, "convite": convite, "erro": "",
                            "criadoNoWhatsAppEm": _agora(), "padraoProblemas": problemas})
        _log(f"grupo criado: {nome!r} {jid}" + (f" (atenção: {'; '.join(problemas)})" if problemas else ""))
        avisos.avisar_admin(db, f"✅ Grupo *{nome}* criado no WhatsApp (só admins enviam, com a logo).\nConvite: {convite}"
                            + (f"\n⚠️ Atenção: {'; '.join(problemas)}." if problemas else ""))
        return d.id
    return None


# ---------- descrições ----------
def grupos_prontos(db):
    return [(d.id, d.to_dict()) for d in db.collection("grupos").stream()
            if (d.to_dict() or {}).get("status") == "pronto" and d.to_dict().get("jid")]


def completar_convites(db, prontos, dry_run=False):
    """Busca o convite de grupo pronto sem link (ex.: o bot virou admin depois). Tenta de novo a cada hora."""
    agora = _agora()
    for i, g in prontos:
        if g.get("convite"):
            continue
        ultima = g.get("conviteTentativaEm")
        if ultima and agora - ultima < timedelta(hours=1):
            continue
        if dry_run:
            _log(f"[dry-run] buscaria o convite de {g.get('nome')!r}")
            continue
        ref = db.collection("grupos").document(i)
        try:
            g["convite"] = avisos.convite(g["jid"])
            ref.update({"convite": g["convite"], "conviteErro": ""})
            _log(f"convite obtido: {g.get('nome')!r}")
        except avisos.FalhaWhatsApp as e:
            ref.update({"conviteTentativaEm": agora, "conviteErro": str(e)[:200]})
            _log(f"sem convite para {g.get('nome')!r} (o bot é admin?): {e}")


PAUSA_DESCRICAO = 3          # segundos entre um grupo e outro
ESPERA_CONFERIR = 2          # segundos antes de ler a descrição de volta
NOVA_TENTATIVA = timedelta(minutes=10)


def atualizar_descricoes(db, dry_run=False, forcar=False, novo=None):
    """Deixa a descrição de TODOS os grupos prontos igual ao texto padrão + menu dos outros grupos.

    Roda a cada ciclo (com config/geral.descricoesAtivas = true): atualiza no mesmo ciclo todos os
    grupos cujo texto mudou (os antigos primeiro, o grupo recém-criado por último), confere lendo
    de volta no WhatsApp e só então marca como aplicada. Se falhar, tenta de novo em 10 minutos.
    """
    cfg = db.collection("config").document("geral").get().to_dict() or {}
    if not (cfg.get("descricoesAtivas") or forcar):
        return
    prontos = grupos_prontos(db)
    completar_convites(db, prontos, dry_run)
    inicio = datetime.min.replace(tzinfo=timezone.utc)
    ordem = sorted(prontos, key=lambda x: (x[0] == novo, x[1].get("criadoNoWhatsAppEm") or inicio))
    agora = _agora()
    feitos, falhas = [], []
    for i, g in ordem:
        texto = descricao_para(i, prontos)
        if g.get("descricaoAplicada") == texto:
            continue
        ultima = g.get("descricaoTentativaEm")
        if g.get("descricaoErro") and ultima and agora - ultima < NOVA_TENTATIVA:
            continue
        nome = g.get("nome", i)
        if dry_run:
            _log(f"[dry-run] atualizaria a descrição de {nome!r} ({len(texto)} caracteres)")
            continue
        ref = db.collection("grupos").document(i)
        try:
            if avisos.descricao_atual(g["jid"]) != texto.strip():
                if feitos:
                    time.sleep(PAUSA_DESCRICAO)
                avisos.definir_descricao(g["jid"], texto)
                time.sleep(ESPERA_CONFERIR)
                if avisos.descricao_atual(g["jid"]) != texto.strip():
                    raise avisos.FalhaWhatsApp("o WhatsApp aceitou o pedido, mas a descrição não mudou")
        except avisos.FalhaWhatsApp as e:
            erro = str(e)[:200]
            _log(f"erro ao mudar a descrição de {nome!r}: {erro}")
            if g.get("descricaoErro") != erro:   # avisa uma vez por erro novo, não a cada tentativa
                falhas.append(nome)
            ref.update({"descricaoErro": erro, "descricaoTentativaEm": agora})
            continue
        ref.update({"descricaoAplicada": texto, "descricaoEm": _agora(), "descricaoErro": "", "descricaoTentativaEm": None})
        _log(f"descrição atualizada: {nome!r}")
        feitos.append(nome)
    if feitos:
        avisos.avisar_admin(db, "📝 Descrição atualizada (com o menu de grupos) em: " + ", ".join(feitos) + ".")
    if falhas:
        avisos.avisar_admin(db, "⚠️ Não consegui atualizar a descrição de: " + ", ".join(falhas) +
                            ". Vou tentar de novo a cada 10 minutos (o bot precisa ser admin ou o grupo precisa permitir).")


# ---------- mensagens ----------
def _reservar(db, ref):
    """agendada -> enviando numa transação: garante que ninguém envia a mesma mensagem duas vezes."""
    @transactional
    def passo(tx):
        snap = ref.get(transaction=tx)
        if not snap.exists or snap.get("status") != "agendada":
            return False
        tx.update(ref, {"status": "enviando", "enviandoEm": _agora()})
        return True
    return passo(db.transaction())


def publicar(db, dry_run=False):
    agora = _agora()
    vencidas = []
    for d in db.collection("mensagens").where(filter=FieldFilter("status", "==", "agendada")).stream():
        m = d.to_dict()
        quando = m.get("agendadaPara")
        if quando and quando <= agora:
            vencidas.append((quando, d, m))
    vencidas.sort(key=lambda x: x[0])
    for quando, d, m in [v for v in vencidas if agora - v[0] > ATRASO_MAX]:
        _log(f"{'[dry-run] ' if dry_run else ''}expirada ({(agora - quando).total_seconds() / 3600:.1f} h de atraso): {m.get('titulo', '')[:50]}")
        if not dry_run:
            d.reference.update({"status": "expirada", "expiradaEm": agora})
    n_exp = sum(1 for v in vencidas if agora - v[0] > ATRASO_MAX)
    if n_exp and not dry_run:
        avisos.avisar_admin(db, f"⏰ {n_exp} oferta(s) aprovada(s) passaram mais de 2 h da hora marcada e não foram enviadas "
                                "(o link pode ter vencido). Se ainda valer, aprove de novo no painel.")
    fila = [v for v in vencidas if agora - v[0] <= ATRASO_MAX]
    if not fila:
        return
    if time.time() - _ultimo_envio[0] < INTERVALO:
        return
    quando, d, m = fila[0]
    g = db.collection("grupos").document(m.get("grupoId", "-")).get()
    gd = g.to_dict() or {}
    if dry_run:
        _log(f"[dry-run] enviaria agora em {gd.get('nome', '?')}: {m.get('titulo', '')[:50]} (e mais {len(fila) - 1} na fila)")
        return
    if not _reservar(db, d.reference):
        return
    _ultimo_envio[0] = time.time()
    if gd.get("status") != "pronto" or not gd.get("jid"):
        d.reference.update({"status": "erro", "erro": "grupo sem WhatsApp pronto"})
        avisos.avisar_admin(db, f"⚠️ Não enviei *{m.get('titulo', '')[:60]}*: o grupo de destino não está pronto.")
        return
    try:
        avisos.enviar(gd["jid"], m.get("texto", ""), m.get("imagem", ""))
    except avisos.FalhaWhatsApp as e:
        d.reference.update({"status": "erro", "erro": str(e)[:300]})
        _log(f"erro ao enviar {d.id}: {e}")
        avisos.telegram(f"o WhatsApp recusou o envio de uma oferta no grupo {gd.get('nome')}: {e}")
        return
    d.reference.update({"status": "enviada", "enviadaEm": _agora()})
    _log(f"enviada em {gd.get('nome')}: {m.get('titulo', '')[:50]}")


# ---------- laço ----------
def ciclo(db, dry_run=False):
    if not avisos.whatsapp_conectado():
        _log("WhatsApp desconectado: nada enviado neste ciclo")
        if not dry_run:
            avisos.telegram("o WhatsApp do bot está desconectado (Evolution). Ofertas e grupos estão parados.")
        return
    try:
        garantir_grupo_admin(db, dry_run)
    except avisos.FalhaWhatsApp as e:
        _log(f"não consegui criar o grupo admin: {e}")
        avisos.telegram(f"não consegui criar o grupo admin no WhatsApp: {e}")
    novo = criar_grupos_pedidos(db, dry_run)
    atualizar_descricoes(db, dry_run, novo=novo)
    publicar(db, dry_run)


def servir(uma_vez=False, dry_run=False):
    db = _cliente()
    _log("serviço iniciado" + (" (dry-run)" if dry_run else ""))
    ultimo_erro = ["", 0.0]
    while True:
        try:
            ciclo(db, dry_run)
        except Exception as e:   # o serviço não pode morrer por um erro pontual
            _log(f"erro no ciclo: {e!r}")
            texto = str(e)[:200]
            if not dry_run and (texto != ultimo_erro[0] or time.time() - ultimo_erro[1] > 3600):
                ultimo_erro[:] = [texto, time.time()]
                try:
                    avisos.avisar_admin(db, f"⚠️ Erro no serviço do bot: {texto}")
                except Exception:
                    pass
        if uma_vez:
            return
        time.sleep(INTERVALO)
