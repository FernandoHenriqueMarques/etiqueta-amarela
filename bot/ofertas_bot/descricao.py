"""Descrição padrão dos grupos de ofertas, com um menu de convites para os outros grupos.

O serviço (servidor.py) recalcula a descrição de cada grupo pronto a cada ciclo e só aplica no
WhatsApp quando o texto muda: grupo novo criado/pronto, convite novo, nome ou categoria trocados.
"""
TEXTO = """🟡 COMO FUNCIONA A ETIQUETA AMARELA?

Nosso grupo é um espaço para compartilhar ofertas, promoções, cupons e oportunidades de economia em diversas lojas e categorias.

🛍️ Como aproveitar?
Publicamos os produtos com fotos, preços, descontos e links para compra. Basta clicar no link para ser direcionado à loja oficial ou ao marketplace e finalizar sua compra por lá.

🔗 E os links?
Alguns são links de afiliados. Isso significa que, quando você realiza uma compra por meio deles, podemos receber uma pequena comissão, sem nenhum custo adicional para você.

⚠️ Os preços e estoques podem mudar a qualquer momento. Por isso, confira as condições diretamente na loja antes de comprar.

💛 Nosso compromisso é simples: encontrar boas ofertas para você economizar!

Etiqueta Amarela – Sua oportunidade de comprar melhor!"""

CATEGORIAS = {"geral": ("🛍️", "Geral"), "casa": ("🏠", "Casa"), "tenis": ("👟", "Tênis"), "perfumes": ("🧴", "Cosméticos e perfumaria")}
LIMITE = 2048   # tamanho máximo da descrição de grupo no WhatsApp


def nome_padrao(categoria):
    """Nome padrão do grupo: "Etiqueta Amarela <categoria>" (ex.: Etiqueta Amarela Tênis)."""
    rotulo = CATEGORIAS.get(categoria or "geral")
    return f"Etiqueta Amarela {rotulo[1]}" if rotulo else ""


def _rotulo(g):
    emoji, nome = CATEGORIAS.get(g.get("categoria") or "geral", ("📦", g.get("nome", "")))
    return emoji, nome


def _ordem(g):
    cat = g.get("categoria") or "geral"
    return (0 if cat == "geral" else 1, _rotulo(g)[1])


def descricao_para(grupo_id, grupos):
    """grupos: [(id, dados)] dos grupos prontos. Menu com os OUTROS grupos que têm convite."""
    outros = sorted((g for i, g in grupos if i != grupo_id and g.get("convite")), key=_ordem)
    if not outros:
        return TEXTO
    linhas = [f"{e} {n}: {g['convite']}" for g in outros for e, n in [_rotulo(g)]]
    texto = TEXTO + "\n\n📌 Conheça nossos outros grupos:\n" + "\n".join(linhas)
    return texto[:LIMITE]
