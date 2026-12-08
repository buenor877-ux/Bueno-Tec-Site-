import json
from pathlib import Path

import pytest

from catalogo import CATEGORIAS, carregar_produtos, categorias_com_produtos, filtrar

IMAGENS = Path(__file__).parent.parent / "static" / "imagens"
PRODUTOS = carregar_produtos()


def test_todo_produto_tem_foto():
    faltando = [p["imagem"] for p in PRODUTOS if not (IMAGENS / p["imagem"]).is_file()]
    assert faltando == []


def test_toda_categoria_tem_imagem():
    assert [img for _, img in CATEGORIAS if not (IMAGENS / img).is_file()] == []


def test_id_serve_para_endereco_do_site():
    for p in PRODUTOS:
        assert p["id"] == p["id"].lower()
        assert all(c.isascii() and (c.isalnum() or c == "-") for c in p["id"])


def test_busca_ignora_acentos_e_maiusculas():
    assert filtrar(PRODUTOS, busca="ELETRICA") == filtrar(PRODUTOS, busca="elétrica")
    assert filtrar(PRODUTOS, busca="eletrica")


def test_filtro_por_categoria():
    resultado = filtrar(PRODUTOS, categoria="casa")
    assert resultado
    assert {p["categoria"] for p in resultado} == {"Casa"}


def test_categoria_sem_produto_nao_aparece():
    so_casa = filtrar(PRODUTOS, categoria="Casa")
    assert [nome for nome, _ in categorias_com_produtos(so_casa)] == ["Casa"]


@pytest.mark.parametrize(
    "mudanca, mensagem",
    [
        ({"preco": 0}, "preço"),
        ({"preco": "35,00"}, "preço"),
        ({"categoria": "Cozinhaa"}, "categoria desconhecida"),
    ],
)
def test_erro_no_arquivo_de_produtos_e_explicado(tmp_path, mudanca, mensagem):
    arquivo = tmp_path / "produtos.json"
    arquivo.write_text(json.dumps([{**PRODUTOS[0], **mudanca}]), encoding="utf-8")

    with pytest.raises(ValueError, match=mensagem):
        carregar_produtos(arquivo)


def test_id_repetido_e_recusado(tmp_path):
    arquivo = tmp_path / "produtos.json"
    arquivo.write_text(json.dumps([PRODUTOS[0], PRODUTOS[0]]), encoding="utf-8")

    with pytest.raises(ValueError, match="id repetido"):
        carregar_produtos(arquivo)
