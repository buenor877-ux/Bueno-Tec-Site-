"""Catálogo da loja: categorias, leitura dos produtos e busca.

Os produtos ficam em produtos.json. Este arquivo só os lê e confere.
"""
import json
import unicodedata
from pathlib import Path

ARQUIVO_PRODUTOS = Path(__file__).parent / "produtos.json"

# (nome, imagem em static/imagens). A categoria só aparece no site
# quando existe pelo menos um produto nela.
CATEGORIAS = [
    ("Roupas", "roupas.jpg"),
    ("Calçados", "calcados.jpg"),
    ("Acessórios", "acessorios.jpg"),
    ("Bolsas", "bolsas.jpg"),
    ("Eletrônicos", "eletronicos.jpg"),
    ("Casa", "casa.jpg"),
    ("Ferramentas", "ferramentas.jpg"),
    ("Brinquedos", "jogos.jpg"),
    ("Beleza", "beleza.jpg"),
    ("Informática", "informatica.jpg"),
    ("Áudio e Vídeo", "audio.jpg"),
    ("Livros", "livros.jpg"),
    ("Móveis", "moveis.jpg"),
    ("Esportes", "esportes.jpg"),
    ("Automotivo", "carros.jpg"),
    ("Infantil", "infantil.jpg"),
]

CAMPOS = ("id", "nome", "marca", "categoria", "descricao", "preco", "imagem")


def carregar_produtos(arquivo=ARQUIVO_PRODUTOS):
    """Lê o produtos.json e para com uma mensagem clara se algo estiver errado."""
    produtos = json.loads(Path(arquivo).read_text(encoding="utf-8"))
    nomes_categorias = {nome for nome, _ in CATEGORIAS}
    ids = set()

    for numero, produto in enumerate(produtos, start=1):
        onde = f"produtos.json, produto {numero} ({produto.get('nome', 'sem nome')})"

        faltando = [campo for campo in CAMPOS if campo not in produto]
        if faltando:
            raise ValueError(f"{onde}: faltam os campos {', '.join(faltando)}")
        if produto["id"] in ids:
            raise ValueError(f"{onde}: id repetido '{produto['id']}'")
        if produto["categoria"] not in nomes_categorias:
            raise ValueError(f"{onde}: categoria desconhecida '{produto['categoria']}'")
        if not isinstance(produto["preco"], (int, float)) or produto["preco"] <= 0:
            raise ValueError(f"{onde}: preço precisa ser um número maior que zero")

        ids.add(produto["id"])

    return produtos


def normalizar(texto):
    """Tira acentos e maiúsculas, para a busca achar "eletronicos" = "Eletrônicos"."""
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return texto.casefold().strip()


def filtrar(produtos, categoria="", busca=""):
    if categoria:
        alvo = normalizar(categoria)
        produtos = [p for p in produtos if normalizar(p["categoria"]) == alvo]

    if busca:
        termo = normalizar(busca)
        produtos = [
            p for p in produtos
            if termo in normalizar(
                " ".join([p["nome"], p["marca"], p["categoria"], p["descricao"]])
            )
        ]

    return produtos


def categorias_com_produtos(produtos):
    usadas = {p["categoria"] for p in produtos}
    return [(nome, imagem) for nome, imagem in CATEGORIAS if nome in usadas]
