"""Catálogo da loja: categorias, leitura dos produtos, busca e páginas.

Os produtos ficam em produtos.json. Este arquivo só os lê e confere.
"""
import json
import re
import unicodedata
from pathlib import Path

ARQUIVO_PRODUTOS = Path(__file__).parent / "produtos.json"
PASTA_STATIC = Path(__file__).parent / "static"

# Ordem em que as categorias aparecem no site. A categoria só aparece
# quando existe pelo menos um produto nela.
CATEGORIAS = [
    "Eletrônicos",
    "Informática e Jogos",
    "Acessórios de celular",
    "Cozinha e Eletrodomésticos",
    "Utilidades domésticas",
    "Beleza e cuidados",
    "Saúde e bem-estar",
    "Moda e calçados",
    "Ferramentas",
    "Automotivo",
    "Pet",
    "Esporte e lazer",
]

# Campos que todo produto precisa ter. Os outros (marca, codigo, largura,
# altura, especificacoes, novo, mais_vendido) são opcionais.
CAMPOS = ("id", "nome", "categoria", "descricao", "preco", "imagem")


def normalizar(texto):
    """Tira acentos e maiúsculas, para a busca achar "eletronicos" = "Eletrônicos"."""
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return texto.casefold().strip()


def slug(texto, limite=60):
    """Transforma "Fone Bluetooth 5.3" em "fone-bluetooth-5-3" (para endereços)."""
    palavras = re.sub(r"[^a-z0-9]+", "-", normalizar(texto)).strip("-")
    if len(palavras) <= limite:
        return palavras
    return palavras[:limite].rsplit("-", 1)[0]


def carregar_produtos(arquivo=ARQUIVO_PRODUTOS):
    """Lê o produtos.json e para com uma mensagem clara se algo estiver errado."""
    produtos = json.loads(Path(arquivo).read_text(encoding="utf-8"))
    ids = set()

    for numero, produto in enumerate(produtos, start=1):
        onde = f"produtos.json, produto {numero} ({produto.get('nome', 'sem nome')})"

        faltando = [campo for campo in CAMPOS if campo not in produto]
        if faltando:
            raise ValueError(f"{onde}: faltam os campos {', '.join(faltando)}")
        if produto["id"] in ids:
            raise ValueError(f"{onde}: id repetido '{produto['id']}'")
        if produto["categoria"] not in CATEGORIAS:
            raise ValueError(f"{onde}: categoria desconhecida '{produto['categoria']}'")
        if not isinstance(produto["preco"], (int, float)) or produto["preco"] <= 0:
            raise ValueError(f"{onde}: preço precisa ser um número maior que zero")

        ids.add(produto["id"])

    return produtos


def filtrar(produtos, categoria="", busca=""):
    """Filtra por categoria e por busca. Na busca, todas as palavras digitadas
    precisam aparecer no produto, em qualquer ordem ("fones" acha "fone")."""
    if categoria:
        alvo = normalizar(categoria)
        produtos = [p for p in produtos if normalizar(p["categoria"]) == alvo]

    palavras = [
        palavra[:-1] if len(palavra) > 3 and palavra.endswith("s") else palavra
        for palavra in normalizar(busca).split()
    ]

    if palavras:
        def texto_do_produto(p):
            return normalizar(" ".join([p["nome"], p.get("marca", ""), p["categoria"], p["descricao"]]))

        produtos = [
            p for p in produtos
            if all(palavra in texto_do_produto(p) for palavra in palavras)
        ]

    return produtos


def categorias_com_produtos(produtos):
    """Lista de (nome, foto) das categorias que têm produto. A foto é a de um
    produto mais vendido da categoria (ou o primeiro dela)."""
    resultado = []

    for nome in CATEGORIAS:
        da_categoria = [p for p in produtos if p["categoria"] == nome]
        if not da_categoria:
            continue
        escolhido = next((p for p in da_categoria if p.get("mais_vendido")), da_categoria[0])
        resultado.append((nome, escolhido["imagem"]))

    return resultado


def numeros_de_pagina(atual, total, vizinhas=2):
    """Números para mostrar na paginação; None vira "…". Ex.: 1 … 4 5 6 … 21."""
    mostrar = {1, total} | set(range(atual - vizinhas, atual + vizinhas + 1))
    mostrar = sorted(n for n in mostrar if 1 <= n <= total)

    resultado = []
    anterior = 0
    for numero in mostrar:
        if numero - anterior > 1:
            resultado.append(None)
        resultado.append(numero)
        anterior = numero

    return resultado
