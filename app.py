"""Loja virtual da Bueno TEC (Flask).

Produtos: produtos.json   |   Categorias e busca: catalogo.py   |   Dados da loja: loja.py
"""
import os
import random

from flask import Flask, abort, render_template, request

from catalogo import carregar_produtos, categorias_com_produtos, filtrar
from loja import LOJA

app = Flask(__name__)

PRODUTOS = carregar_produtos()
PRODUTOS_POR_ID = {p["id"]: p for p in PRODUTOS}

# Quantos produtos aparecem antes do botão "Ver mais"
PRODUTOS_POR_VEZ = 24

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
    # O carrinho busca nome e preço aqui, sempre atualizados
    dados_carrinho = {
        "whatsapp": LOJA["whatsapp"],
        "produtos": {p["id"]: {"nome": p["nome"], "preco": p["preco"]} for p in PRODUTOS},
    }
    return {"loja": LOJA, "dados_carrinho": dados_carrinho}


# TRANSFORMA 35.0 EM "R$ 35,00" (usado nos templates: {{ preco | brl }})
@app.template_filter("brl")
def formatar_real(valor):
    texto = f"{valor:,.2f}"
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


# PÁGINA INICIAL (mostra 4 produtos sorteados; mudam a cada visita)
@app.route("/")
def inicio():
    destaque = random.sample(PRODUTOS, min(4, len(PRODUTOS)))
    return render_template(
        "index.html",
        produtos=destaque,
        categorias=categorias_com_produtos(PRODUTOS),
    )


# PÁGINA DE PRODUTOS
# Aceita  /produtos?categoria=Casa  e  /produtos?busca=fone
@app.route("/produtos")
def produtos():
    categoria = request.args.get("categoria", "").strip()
    busca = request.args.get("busca", "").strip()

    return render_template(
        "produtos.html",
        produtos=filtrar(PRODUTOS, categoria, busca),
        categoria=categoria,
        busca=busca,
        categorias=categorias_com_produtos(PRODUTOS),
        por_vez=PRODUTOS_POR_VEZ,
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
