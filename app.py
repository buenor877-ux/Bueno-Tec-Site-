"""Loja virtual da Bueno TEC (Flask).

Produtos: produtos.json   |   Categorias e busca: catalogo.py   |   Dados da loja: loja.py
"""
import os
import random

from flask import Flask, abort, jsonify, render_template, request, url_for

from catalogo import ICONES, carregar_produtos, categorias_com_produtos, filtrar, numeros_de_pagina
from loja import LOJA

app = Flask(__name__)

PRODUTOS = carregar_produtos()
PRODUTOS_POR_ID = {p["id"]: p for p in PRODUTOS}

# Nome e preço de cada produto, para o carrinho. O navegador baixa este arquivo
# só quando precisa (carrinho com itens ou clique em "Adicionar").
PRECOS = {p["id"]: [p["nome"], p["preco"]] for p in PRODUTOS}

# Quantos produtos aparecem em cada página da lista
PRODUTOS_POR_PAGINA = 24

# Formas de ordenar a lista: nome na URL -> (chave, inverso). Vazio = ordem do catálogo.
ORDENACOES = {
    "menor": (lambda p: p["preco"], False),
    "maior": (lambda p: p["preco"], True),
    "nome": (lambda p: p["nome"].lower(), False),
}

# Cabeçalhos de proteção enviados em todas as respostas.
# A "Content-Security-Policy" só deixa o navegador carregar arquivos do próprio
# site e as fontes do Google.
CABECALHOS_DE_SEGURANCA = {
    "Content-Security-Policy": (
        "default-src 'self'; "
        "style-src 'self' https://fonts.googleapis.com; "
        "font-src https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


@app.after_request
def proteger(resposta):
    for nome, valor in CABECALHOS_DE_SEGURANCA.items():
        resposta.headers.setdefault(nome, valor)
    return resposta


# Informações disponíveis em todos os templates
@app.context_processor
def dados_comuns():
    dados_carrinho = {
        "whatsapp": LOJA["whatsapp"],
        "precos": url_for("precos"),
        "produto": url_for("produto", id_produto="CODIGO").replace("CODIGO", ""),
    }
    return {"loja": LOJA, "dados_carrinho": dados_carrinho}


# TRANSFORMA 35.0 EM "R$ 35,00" (usado nos templates: {{ preco | brl }})
@app.template_filter("brl")
def formatar_real(valor):
    texto = f"{valor:,.2f}"
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


# PREÇOS ATUAIS (o carrinho confere nome e preço aqui antes de montar o pedido)
@app.route("/precos.json")
def precos():
    resposta = jsonify(PRECOS)
    resposta.headers["Cache-Control"] = "public, max-age=300"
    return resposta


# PÁGINA INICIAL (mostra 6 produtos mais vendidos, sorteados a cada visita)
@app.route("/")
def inicio():
    candidatos = [p for p in PRODUTOS if p.get("mais_vendido")] or PRODUTOS
    sorteados = random.sample(candidatos, min(6, len(candidatos)))
    return render_template(
        "index.html",
        vitrine=sorteados[:2],       # as duas fotos grandes do topo
        produtos=sorteados[2:],      # "Produtos em destaque"
        categorias=categorias_com_produtos(PRODUTOS),
        icones=ICONES,
    )


# PÁGINA DE PRODUTOS
# Aceita  /produtos?categoria=Casa  e  /produtos?busca=fone
@app.route("/produtos")
def produtos():
    categoria = request.args.get("categoria", "").strip()
    busca = request.args.get("busca", "").strip()

    encontrados = filtrar(PRODUTOS, categoria, busca)

    ordem = request.args.get("ordem", "")
    if ordem not in ORDENACOES:
        ordem = ""
    elif ORDENACOES[ordem]:
        chave, inverso = ORDENACOES[ordem]
        encontrados = sorted(encontrados, key=chave, reverse=inverso)

    total_paginas = max(1, -(-len(encontrados) // PRODUTOS_POR_PAGINA))
    pagina = min(max(request.args.get("pagina", 1, type=int), 1), total_paginas)
    inicio_da_pagina = (pagina - 1) * PRODUTOS_POR_PAGINA

    return render_template(
        "produtos.html",
        produtos=encontrados[inicio_da_pagina:inicio_da_pagina + PRODUTOS_POR_PAGINA],
        total=len(encontrados),
        categoria=categoria,
        busca=busca,
        ordem=ordem,
        categorias=categorias_com_produtos(PRODUTOS),
        pagina=pagina,
        numeros=numeros_de_pagina(pagina, total_paginas),
        total_paginas=total_paginas,
    )


# PÁGINA DE UM PRODUTO (dá para mandar o link para o cliente)
@app.route("/produto/<id_produto>")
def produto(id_produto):
    item = PRODUTOS_POR_ID.get(id_produto)
    if item is None:
        abort(404)

    parecidos = [
        p for p in PRODUTOS
        if p["categoria"] == item["categoria"] and p["id"] != item["id"]
    ][:4]

    return render_template("produto.html", p=item, parecidos=parecidos)


# PÁGINA SOBRE NÓS
@app.route("/sobre")
def sobre():
    return render_template("sobre.html")


# PÁGINA DE CONTATO
@app.route("/contato")
def contato():
    return render_template("contato.html")


# TROCAS, DEVOLUÇÕES E PRIVACIDADE
@app.route("/politicas")
def politicas():
    return render_template("politicas.html")


# PÁGINA 404 (endereço que não existe)
@app.errorhandler(404)
def pagina_nao_encontrada(erro):
    return render_template("404.html"), 404


# EXECUÇÃO DO SERVIDOR (no seu computador)
# O modo "debug" só liga se você pedir. Na internet ele fica DESLIGADO,
# porque mostra detalhes do código para qualquer visitante.
# Para ligar no seu PC: no PowerShell, rode  $env:FLASK_DEBUG="1"  e depois  python app.py
if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
