import json

import pytest
from PIL import Image

from cadastrar_produto import cadastrar, proximo_codigo
from catalogo import carregar_produtos


@pytest.fixture
def loja(tmp_path):
    arquivo = tmp_path / "produtos.json"
    arquivo.write_text("[\n]\n", encoding="utf-8")
    foto = tmp_path / "foto.jpg"
    Image.new("RGB", (1200, 800), "red").save(foto)
    return arquivo, tmp_path / "static", foto


def test_cadastra_produto_e_foto(loja):
    arquivo, static, foto = loja

    produto = cadastrar("Fone Bluetooth", "Eletrônicos", "Fone sem fio.", 49.9, foto, arquivo, static)

    assert produto["codigo"] == "BT001"
    assert produto["id"] == "fone-bluetooth-bt001"
    assert (static / produto["imagem"]).is_file()
    assert max(produto["largura"], produto["altura"]) == 640
    assert [p["id"] for p in carregar_produtos(arquivo)] == [produto["id"]]


def test_codigo_continua_a_sequencia(loja):
    arquivo, static, foto = loja
    cadastrar("Primeiro", "Pet", "a", 10, foto, arquivo, static)
    segundo = cadastrar("Segundo", "Pet", "b", 20, foto, arquivo, static)

    assert segundo["codigo"] == "BT002"
    assert len(json.loads(arquivo.read_text(encoding="utf-8"))) == 2


def test_categoria_errada_nao_fica_no_arquivo_sem_aviso(loja):
    arquivo, static, foto = loja

    with pytest.raises(ValueError, match="categoria desconhecida"):
        cadastrar("Produto", "Categoria Que Nao Existe", "x", 10, foto, arquivo, static)


def test_proximo_codigo_sem_produtos():
    assert proximo_codigo([]) == "BT001"
