"""Cadastra um produto novo: converte a foto e acrescenta a linha no produtos.json.

Uso (na pasta do site):  python cadastrar_produto.py
O programa faz as perguntas; no fim mostra o resumo e só grava se você confirmar.
"""

import json
import re
from pathlib import Path

from catalogo import ARQUIVO_PRODUTOS, CATEGORIAS, PASTA_STATIC, carregar_produtos, slug
from importar_catalogo import converter_foto


def proximo_codigo(produtos):
    """BT509 -> BT510 (usa o maior número que já existe)."""
    numeros = [int(m.group(1)) for p in produtos if (m := re.fullmatch(r"BT(\d+)", p.get("codigo", "")))]
    return f"BT{max(numeros, default=0) + 1:03d}"


def cadastrar(nome, categoria, descricao, preco, foto, arquivo=ARQUIVO_PRODUTOS,
              pasta_static=PASTA_STATIC, novo=True, mais_vendido=False):
    """Grava o produto e a foto. Devolve o produto criado."""
    produtos = carregar_produtos(arquivo)
    codigo = proximo_codigo(produtos)
    id_produto = f"{slug(nome)}-{codigo.lower()}"

    produto = {
        "id": id_produto,
        "codigo": codigo,
        "nome": nome,
        "categoria": categoria,
        "descricao": descricao,
        "preco": float(preco),
        "imagem": f"produtos/{id_produto}.webp",
    }
    largura, altura = converter_foto(Path(foto), pasta_static / produto["imagem"])
    produto.update(largura=largura, altura=altura, especificacoes=[], novo=novo, mais_vendido=mais_vendido)

    produtos.append(produto)
    linhas = ",\n ".join(json.dumps(p, ensure_ascii=False) for p in produtos)
    Path(arquivo).write_text(f"[\n {linhas}\n]\n", encoding="utf-8", newline="\n")

    carregar_produtos(arquivo)  # confere o arquivo depois de gravar
    return produto


def perguntar_categoria():
    for numero, nome in enumerate(CATEGORIAS, 1):
        print(f"  {numero}. {nome}")
    while True:
        resposta = input("Número da categoria: ").strip()
        if resposta.isdigit() and 1 <= int(resposta) <= len(CATEGORIAS):
            return CATEGORIAS[int(resposta) - 1]
        print("Digite um dos números da lista.")


def perguntar_preco():
    while True:
        try:
            preco = float(input("Preço de venda (ex.: 35,90): ").replace(",", "."))
            if preco > 0:
                return preco
        except ValueError:
            pass
        print("Digite um valor maior que zero, só números.")


def principal():
    nome = input("Nome do produto: ").strip()
    categoria = perguntar_categoria()
    descricao = input("Descrição curta: ").strip()
    preco = perguntar_preco()
    foto = input("Caminho da foto (pode arrastar o arquivo para cá): ").strip().strip('"')

    if not (nome and descricao and Path(foto).is_file()):
        raise SystemExit("Faltou nome, descrição ou a foto não foi encontrada. Nada foi gravado.")

    print(f"\nVai cadastrar: {nome} | {categoria} | R$ {preco:.2f}".replace(".", ",", 1))
    if input("Confirma? (s/n): ").strip().lower() != "s":
        raise SystemExit("Cancelado. Nada foi gravado.")

    produto = cadastrar(nome, categoria, descricao, preco, foto)
    print(f"Pronto! Código {produto['codigo']}. Reinicie o site para ver.")


if __name__ == "__main__":
    principal()
