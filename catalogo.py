"""Catálogo da loja: categorias, leitura dos produtos, busca e páginas.

Os produtos ficam em produtos.json. Este arquivo só os lê e confere.
"""
import json
import re
import unicodedata
from pathlib import Path

from markupsafe import Markup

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

# Ícone de cada categoria (traços de um desenho de 24x24, estilo linha).
_ICONES = {
    "Eletrônicos": '<rect x="2" y="4" width="20" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "Informática e Jogos": '<path d="M6 11h4M8 9v4"/><circle cx="15" cy="12" r="1"/><circle cx="18" cy="10" r="1"/><path d="M17.3 5H6.7a4 4 0 0 0-3.9 3.1l-1.4 6.2A3 3 0 0 0 4.3 18c.9 0 1.7-.5 2.1-1.2L7.4 15h9.2l1 1.8c.4.7 1.2 1.2 2.1 1.2a3 3 0 0 0 2.9-3.7l-1.4-6.2A4 4 0 0 0 17.3 5z"/>',
    "Acessórios de celular": '<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M11 18h2"/>',
    "Cozinha e Eletrodomésticos": '<path d="M6 13h12v5a3 3 0 0 1-3 3H9a3 3 0 0 1-3-3z"/><path d="M4 13h16M9 13V9a3 3 0 0 1 6 0v4"/>',
    "Utilidades domésticas": '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
    "Beleza e cuidados": '<path d="M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z"/><path d="M19 3v4M17 5h4"/>',
    "Saúde e bem-estar": '<path d="M20.8 5.6a5.5 5.5 0 0 0-7.8 0L12 6.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 22l7.8-7.5 1-1.1a5.5 5.5 0 0 0 0-7.8z"/>',
    "Moda e calçados": '<path d="M8 3L3 6l2 4 3-1v12h8V9l3 1 2-4-5-3a4 4 0 0 1-8 0z"/>',
    "Ferramentas": '<path d="M14.5 6.5a4 4 0 0 0-5 5L4 17l3 3 5.5-5.5a4 4 0 0 0 5-5l-2.8 2.8-2.5-2.5z"/>',
    "Automotivo": '<path d="M3 17h18v-4l-2-6a2 2 0 0 0-2-1.5H7A2 2 0 0 0 5 7l-2 6z"/><circle cx="7.5" cy="17" r="1.8"/><circle cx="16.5" cy="17" r="1.8"/>',
    "Pet": '<circle cx="6" cy="10" r="1.8"/><circle cx="10" cy="6" r="1.8"/><circle cx="14" cy="6" r="1.8"/><circle cx="18" cy="10" r="1.8"/><path d="M12 12c-3 0-5 3-5 5.2C7 19 8.5 20 10 20c1 0 1.4-.4 2-.4s1 .4 2 .4c1.5 0 3-1 3-2.8C17 15 15 12 12 12z"/>',
    "Esporte e lazer": '<path d="M6 8v8M18 8v8M3 10v4M21 10v4M6 12h12"/>',
}
ICONES = {nome: Markup(desenho) for nome, desenho in _ICONES.items()}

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
    """Lista de (nome, quantidade de produtos) das categorias que têm produto."""
    resultado = []

    for nome in CATEGORIAS:
        quantidade = sum(1 for p in produtos if p["categoria"] == nome)
        if quantidade:
            resultado.append((nome, quantidade))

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
