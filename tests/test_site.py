import json
import re

import pytest

from app import PRODUTOS, app, formatar_real
from loja import LOJA


@pytest.fixture
def cliente():
    return app.test_client()


def dados_do_carrinho(html):
    trecho = re.search(r'id="dadosLoja">(.*?)</script>', html, re.S).group(1)
    return json.loads(trecho)


@pytest.mark.parametrize(
    "endereco", ["/", "/produtos", "/sobre", "/contato", "/politicas"]
)
def test_paginas_abrem(cliente, endereco):
    assert cliente.get(endereco).status_code == 200


def test_todas_as_paginas_de_produto_abrem(cliente):
    for p in PRODUTOS:
        assert cliente.get(f"/produto/{p['id']}").status_code == 200, p["id"]


@pytest.mark.parametrize("endereco", ["/nao-existe", "/produto/nao-existe"])
def test_endereco_errado_da_404(cliente, endereco):
    assert cliente.get(endereco).status_code == 404


def test_carrinho_recebe_nome_e_preco_atuais(cliente):
    dados = dados_do_carrinho(cliente.get("/").text)

    assert dados["whatsapp"] == LOJA["whatsapp"]
    assert dados["produtos"] == {
        p["id"]: {"nome": p["nome"], "preco": p["preco"]} for p in PRODUTOS
    }


def test_busca_nao_executa_codigo_digitado(cliente):
    html = cliente.get("/produtos", query_string={"busca": '"><script>x()</script>'}).text
    assert "<script>x()" not in html


def test_cabecalhos_de_seguranca(cliente):
    cabecalhos = cliente.get("/").headers

    assert "default-src 'self'" in cabecalhos["Content-Security-Policy"]
    assert cabecalhos["X-Content-Type-Options"] == "nosniff"
    assert cabecalhos["X-Frame-Options"] == "DENY"


def test_politica_informa_prazo_de_desistencia(cliente):
    assert "7 dias" in cliente.get("/politicas").text


def test_dados_legais_aparecem_quando_preenchidos(cliente, monkeypatch):
    assert "CNPJ/CPF" not in cliente.get("/politicas").text

    monkeypatch.setitem(LOJA, "documento", "00.000.000/0000-00")

    assert "00.000.000/0000-00" in cliente.get("/politicas").text


def test_formato_de_preco():
    assert formatar_real(35) == "R$ 35,00"
    assert formatar_real(1234.5) == "R$ 1.234,50"
