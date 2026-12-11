import json
from pathlib import Path

import pytest

from catalogo import (
    CATEGORIAS,
    ICONES,
    PASTA_STATIC,
    carregar_produtos,
    categorias_com_produtos,
    filtrar,
    numeros_de_pagina,
    slug,
)

PRODUTOS = carregar_produtos()


def test_catalogo_nao_perdeu_produtos():
    # O catálogo só cresce: 505 produtos originais + os cadastrados depois.
    assert len(PRODUTOS) >= 505
    codigos = [p["codigo"] for p in PRODUTOS if p.get("codigo")]
    assert len(codigos) == len(set(codigos))


def test_todo_produto_tem_foto():
    faltando = [p["imagem"] for p in PRODUTOS if not (PASTA_STATIC / p["imagem"]).is_file()]
    assert faltando == []


def test_fotos_sao_leves():
    # a foto de um produto não deve passar de 120 KB
    pesadas = [p["imagem"] for p in PRODUTOS if (PASTA_STATIC / p["imagem"]).stat().st_size > 120_000]
    assert pesadas == []


def test_todo_produto_esta_em_uma_categoria_conhecida():
    assert {p["categoria"] for p in PRODUTOS} <= set(CATEGORIAS)


def test_id_serve_para_endereco_do_site():
    for p in PRODUTOS:
        assert p["id"] == p["id"].lower()
        assert all(c.isascii() and (c.isalnum() or c == "-") for c in p["id"])


def test_slug():
    assert slug("Fone Bluetooth 5.3 — Ação!") == "fone-bluetooth-5-3-acao"
    assert len(slug("palavra " * 30)) <= 60


def test_busca_ignora_acentos_e_maiusculas():
    assert filtrar(PRODUTOS, busca="TELEFONE") == filtrar(PRODUTOS, busca="telefone")
    assert filtrar(PRODUTOS, busca="eletronicos") == filtrar(PRODUTOS, busca="Eletrônicos")


def test_busca_por_varias_palavras_em_qualquer_ordem():
    a = filtrar(PRODUTOS, busca="fone bluetooth")
    b = filtrar(PRODUTOS, busca="bluetooth fone")
    assert a and {p["id"] for p in a} == {p["id"] for p in b}


def test_busca_no_plural_acha_o_singular():
    assert {p["id"] for p in filtrar(PRODUTOS, busca="fones")} == {
        p["id"] for p in filtrar(PRODUTOS, busca="fone")
    }


def test_busca_sem_resultado():
    assert filtrar(PRODUTOS, busca="xyzabc") == []


def test_filtro_por_categoria():
    resultado = filtrar(PRODUTOS, categoria="pet")
    assert resultado
    assert {p["categoria"] for p in resultado} == {"Pet"}


def test_categoria_sem_produto_nao_aparece():
    so_pet = filtrar(PRODUTOS, categoria="Pet")
    assert [nome for nome, _ in categorias_com_produtos(so_pet)] == ["Pet"]


def test_categoria_traz_a_quantidade_de_produtos():
    for nome, quantidade in categorias_com_produtos(PRODUTOS):
        assert quantidade == sum(1 for p in PRODUTOS if p["categoria"] == nome)


def test_toda_categoria_tem_icone():
    assert set(ICONES) == set(CATEGORIAS)


@pytest.mark.parametrize(
    "atual, total, esperado",
    [
        (1, 1, [1]),
        (1, 3, [1, 2, 3]),
        (1, 10, [1, 2, 3, None, 10]),
        (5, 10, [1, None, 3, 4, 5, 6, 7, None, 10]),
        (10, 10, [1, None, 8, 9, 10]),
    ],
)
def test_numeros_de_pagina(atual, total, esperado):
    assert numeros_de_pagina(atual, total) == esperado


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


def test_campo_faltando_e_explicado(tmp_path):
    arquivo = tmp_path / "produtos.json"
    arquivo.write_text(json.dumps([{"id": "x", "nome": "Sem preço"}]), encoding="utf-8")

    with pytest.raises(ValueError, match="faltam os campos"):
        carregar_produtos(arquivo)
