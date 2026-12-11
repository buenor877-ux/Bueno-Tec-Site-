import json

import pytest
from openpyxl import Workbook, load_workbook
from PIL import Image

from catalogo import CATEGORIAS, carregar_produtos
from importar_planilha import COLUNAS, carregar_privado, criar_modelo, exportar_catalogo, preco_com_markup, processar

PRODUTO = {
    "id": "fone-bt001", "codigo": "BT001", "nome": "Fone", "categoria": "Eletrônicos",
    "descricao": "Fone sem fio.", "preco": 50.0, "imagem": "produtos/fone-bt001.webp",
    "especificacoes": [], "novo": False, "mais_vendido": True,
}


@pytest.fixture
def loja(tmp_path):
    arquivo = tmp_path / "produtos.json"
    arquivo.write_text(json.dumps([PRODUTO], ensure_ascii=False), encoding="utf-8")
    fotos = tmp_path / "fotos"
    fotos.mkdir()
    Image.new("RGB", (1000, 1000), "blue").save(fotos / "caneca.jpg")
    return arquivo, tmp_path / "static", fotos, tmp_path


def planilha(pasta, linhas):
    livro = Workbook()
    livro.active.append(COLUNAS)
    for linha in linhas:
        livro.active.append([linha.get(c) for c in COLUNAS])
    caminho = pasta / "entrada.xlsx"
    livro.save(caminho)
    return caminho


def rodar(loja, linhas, gravar=True, **extra):
    arquivo, static, fotos, pasta = loja
    return processar(planilha(pasta, linhas), fotos, gravar=gravar, arquivo=arquivo, pasta_static=static,
                     arquivo_privado=pasta / "privado.json", **extra)


NOVO = {"nome": "Caneca Térmica", "categoria": "Utilidades domésticas", "descricao": "Caneca de inox.",
        "custo": 20, "preco": "39,90", "foto": "caneca.jpg", "especificacoes": "Cor: Preto; Capacidade: 500 ml"}


def test_cadastra_produto_novo_com_foto_e_ficha(loja):
    resultado = rodar(loja, [NOVO])
    produtos = carregar_produtos(loja[0])
    novo = produtos[-1]

    assert resultado.erros == []
    assert novo["codigo"] == "BT002"
    assert novo["preco"] == 39.9
    assert novo["especificacoes"] == [["Cor", "Preto"], ["Capacidade", "500 ml"]]
    assert novo["novo"] is True
    assert (loja[1] / novo["imagem"]).is_file()


def test_custo_nunca_vai_para_o_site(loja):
    rodar(loja, [NOVO])
    assert "custo" not in loja[0].read_text(encoding="utf-8")


def test_atualiza_preco_sem_mexer_no_resto(loja):
    resultado = rodar(loja, [{"codigo": "bt001", "nome": "Fone", "categoria": "Eletrônicos", "preco": 55}])
    fone = carregar_produtos(loja[0])[0]

    assert fone["preco"] == 55
    assert fone["descricao"] == "Fone sem fio."
    assert fone["mais_vendido"] is True
    assert "50.00 -> R$ 55.00" in resultado.atualizados[0]


def test_conferir_nao_grava_nada(loja):
    antes = loja[0].read_text(encoding="utf-8")
    resultado = rodar(loja, [NOVO], gravar=False)

    assert len(resultado.novos) == 1
    assert loja[0].read_text(encoding="utf-8") == antes
    assert not loja[1].exists()


def test_avisa_margem_baixa(loja):
    resultado = rodar(loja, [{**NOVO, "custo": 35}], gravar=False, margem_minima=30)

    assert len(resultado.margens_baixas) == 1
    assert "12%" in resultado.margens_baixas[0]


@pytest.mark.parametrize(
    "mudanca, erro",
    [
        ({"categoria": "Cozinhaa"}, "categoria"),
        ({"preco": "abc"}, "não é um número"),
        ({"preco": 0, "custo": None}, "preço"),
        ({"foto": "nao-existe.jpg"}, "foto não encontrada"),
        ({"foto": None}, "precisa de foto"),
        ({"codigo": "BT999"}, "não existe"),
    ],
)
def test_erro_em_qualquer_linha_nao_grava_nada(loja, mudanca, erro):
    antes = loja[0].read_text(encoding="utf-8")
    resultado = rodar(loja, [NOVO, {**NOVO, **mudanca}])

    assert any(erro in e for e in resultado.erros)
    assert loja[0].read_text(encoding="utf-8") == antes


def test_modelo_tem_colunas_e_lista_de_categorias(tmp_path):
    destino = tmp_path / "modelo.xlsx"
    criar_modelo(destino)
    livro = load_workbook(destino)

    assert [c.value for c in livro["Produtos"][1]] == COLUNAS
    assert [l[0].value for l in livro["Categorias"].iter_rows()] == CATEGORIAS


def test_exportar_e_importar_de_volta_nao_muda_nada(loja):
    destino = loja[3] / "catalogo.xlsx"
    exportar_catalogo(destino, loja[0], loja[3] / "privado.json")
    resultado = processar(destino, loja[2], gravar=False, arquivo=loja[0], pasta_static=loja[1],
                          arquivo_privado=loja[3] / "privado.json")

    assert resultado.erros == [] and resultado.atualizados == [] and resultado.novos == []


@pytest.mark.parametrize(
    "custo, markup, esperado",
    [(20, 70, 34.90), (20, 50, 30.90), (10, 90, 19.90), (33.33, 60, 53.90), (12.5, 80, 22.90)],
)
def test_preco_pelo_markup_termina_em_90(custo, markup, esperado):
    assert preco_com_markup(custo, markup) == esperado


def test_preco_vazio_e_calculado_pelo_custo_e_markup(loja):
    resultado = rodar(loja, [{**NOVO, "preco": None, "custo": 20, "markup": 70}])

    assert resultado.erros == []
    assert carregar_produtos(loja[0])[-1]["preco"] == 34.90
    assert "34.90" in resultado.calculados[0]


def test_sem_preco_e_sem_markup_e_erro(loja):
    resultado = rodar(loja, [{**NOVO, "preco": None, "markup": None}], gravar=False)
    assert any("preço inválido" in e for e in resultado.erros)


def test_custo_markup_e_link_ficam_so_no_arquivo_privado(loja):
    link = "https://shopee.com.br/produto-exemplo"
    rodar(loja, [{**NOVO, "markup": 70, "link_fornecedor": link}])
    site = loja[0].read_text(encoding="utf-8")
    privado = carregar_privado(loja[3] / "privado.json")

    assert "shopee" not in site and "markup" not in site and "custo" not in site
    assert privado["BT002"] == {"custo": 20.0, "markup": 70.0, "link_fornecedor": link}


def test_exportar_traz_de_volta_custo_e_link(loja):
    rodar(loja, [{**NOVO, "markup": 70, "link_fornecedor": "https://shopee.com.br/x"}])
    destino = loja[3] / "catalogo.xlsx"
    exportar_catalogo(destino, loja[0], loja[3] / "privado.json")

    folha = load_workbook(destino)["Produtos"]
    linhas = {l[0]: dict(zip(COLUNAS, l)) for l in folha.iter_rows(min_row=2, values_only=True)}
    assert linhas["BT002"]["link_fornecedor"] == "https://shopee.com.br/x"
    assert linhas["BT002"]["custo"] == 20


def test_prazo_do_produto(loja):
    rodar(loja, [{**NOVO, "prazo": 12}])
    assert carregar_produtos(loja[0])[-1]["prazo"] == 12


def test_prazo_invalido(loja):
    resultado = rodar(loja, [{**NOVO, "prazo": "1,5"}], gravar=False)
    assert any("prazo" in e for e in resultado.erros)
