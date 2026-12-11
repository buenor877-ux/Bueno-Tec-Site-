import json
import re

import pytest

from app import PRODUTOS, PRODUTOS_POR_PAGINA, app, formatar_real
from loja import LOJA


@pytest.fixture
def cliente():
    return app.test_client()


def dados_da_pagina(html):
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


def test_precos_atuais_para_o_carrinho(cliente):
    resposta = cliente.get("/precos.json")

    assert resposta.status_code == 200
    assert resposta.get_json() == {p["id"]: [p["nome"], p["preco"]] for p in PRODUTOS}
    assert "max-age" in resposta.headers["Cache-Control"]


def test_pagina_aponta_para_os_precos_e_nao_leva_a_lista_inteira(cliente):
    html = cliente.get("/").text
    dados = dados_da_pagina(html)

    assert dados == {"whatsapp": LOJA["whatsapp"], "precos": "/precos.json", "produto": "/produto/"}
    assert len(html) < 60_000  # a página não carrega os 505 preços


def test_lista_mostra_so_uma_pagina_por_vez(cliente):
    html = cliente.get("/produtos").text

    assert html.count('class="card-produto"') == PRODUTOS_POR_PAGINA
    assert 'aria-label="Páginas de produtos"' in html


def test_paginacao_segue_para_a_proxima_pagina(cliente):
    primeira = cliente.get("/produtos").text
    segunda = cliente.get("/produtos?pagina=2").text

    assert PRODUTOS[0]["nome"] in primeira
    assert PRODUTOS[0]["nome"] not in segunda
    assert PRODUTOS[PRODUTOS_POR_PAGINA]["nome"] in segunda


@pytest.mark.parametrize("pagina", ["0", "-3", "abc", "9999"])
def test_pagina_invalida_nao_quebra(cliente, pagina):
    assert cliente.get("/produtos", query_string={"pagina": pagina}).status_code == 200


def test_filtro_continua_na_paginacao(cliente):
    html = cliente.get("/produtos", query_string={"categoria": "Eletrônicos"}).text

    assert "pagina=2" in html
    assert "categoria=Eletr%C3%B4nicos" in html


def test_busca_por_palavras_soltas(cliente):
    html = cliente.get("/produtos", query_string={"busca": "fone bluetooth"}).text

    assert "Resultados para" in html
    assert "produto(s) encontrado(s)" in html


def test_busca_nao_executa_codigo_digitado(cliente):
    html = cliente.get("/produtos", query_string={"busca": '"><script>x()</script>'}).text
    assert "<script>x()" not in html


def test_pagina_do_produto_mostra_ficha_tecnica(cliente):
    com_ficha = next(p for p in PRODUTOS if p.get("especificacoes"))
    html = cliente.get(f"/produto/{com_ficha['id']}").text

    assert 'class="especificacoes"' in html
    assert com_ficha["especificacoes"][0][0] in html


def test_cabecalhos_de_seguranca(cliente):
    cabecalhos = cliente.get("/").headers

    assert "default-src 'self'" in cabecalhos["Content-Security-Policy"]
    assert "Strict-Transport-Security" not in cabecalhos  # só em HTTPS
    assert cabecalhos["X-Content-Type-Options"] == "nosniff"
    assert cabecalhos["X-Frame-Options"] == "DENY"


def test_politica_informa_prazo_de_desistencia(cliente):
    assert "7 dias" in cliente.get("/politicas").text


def test_dados_legais_aparecem_quando_preenchidos(cliente, monkeypatch):
    monkeypatch.setitem(LOJA, "documento", "00.000.000/0000-00")
    assert "00.000.000/0000-00" in cliente.get("/politicas").text

    monkeypatch.setitem(LOJA, "documento", "")
    assert "CNPJ/CPF" not in cliente.get("/politicas").text


def test_cnpj_da_loja_aparece_no_rodape(cliente):
    assert LOJA["documento"] in cliente.get("/").text


def test_formato_de_preco():
    assert formatar_real(35) == "R$ 35,00"
    assert formatar_real(1234.5) == "R$ 1.234,50"


def test_carrinho_tem_formulario_de_pedido_com_as_regras(cliente):
    html = cliente.get("/").text

    assert 'id="formPedido"' in html
    for texto in ("Céu Azul até Medianeira", "Outra cidade", "Cartão de débito", "Cartão de crédito", "Dinheiro"):
        assert texto in html
    assert "Boleto" not in html


def test_ordenar_por_preco(cliente):
    from app import ORDENACOES

    html = cliente.get("/produtos", query_string={"ordem": "menor"}).text
    mais_barato = min(PRODUTOS, key=lambda p: p["preco"])

    assert mais_barato["nome"] in html
    assert 'value="menor" selected' in html
    assert "ordem=menor" in html  # a paginação mantém a ordem
    assert set(ORDENACOES) == {"menor", "maior", "nome"}


def test_ordem_invalida_e_ignorada(cliente):
    resposta = cliente.get("/produtos", query_string={"ordem": "xyz"})

    assert resposta.status_code == 200
    assert "ordem=xyz" not in resposta.text


def test_link_para_pular_ao_conteudo(cliente):
    html = cliente.get("/").text

    assert 'href="#conteudo"' in html
    assert 'id="conteudo"' in html


def test_nenhum_html_usa_javascript_dentro_da_tag(cliente):
    # a política de segurança (CSP) bloqueia onchange="..." e parecidos
    for endereco in ("/", "/produtos", "/contato"):
        assert not re.search(r"\son[a-z]+=", cliente.get(endereco).text)


def test_fontes_vem_do_proprio_site(cliente):
    html = cliente.get("/").text
    css = cliente.get("/static/css/style.css").text

    assert "fonts.googleapis" not in html and "fonts.gstatic" not in html
    assert "../fontes/inter.woff2" in css


def test_https_obrigatorio_quando_a_visita_vem_por_https(cliente):
    resposta = cliente.get("/", headers={"X-Forwarded-Proto": "https"})
    assert resposta.headers["Strict-Transport-Security"] == "max-age=31536000"


def test_arquivos_estaticos_ficam_guardados_e_tem_versao(cliente):
    html = cliente.get("/").text
    endereco = re.search(r'href="(/static/css/style\.css\?v=[0-9a-f]{10})"', html).group(1)

    resposta = cliente.get(endereco)
    assert "max-age=31536000" in resposta.headers["Cache-Control"]


def test_contador_de_visitas_desligado_por_padrao(cliente):
    resposta = cliente.get("/")

    assert "cloudflareinsights" not in resposta.text
    assert "cloudflareinsights" not in resposta.headers["Content-Security-Policy"]


def test_contador_de_visitas_ligado_libera_so_a_cloudflare(cliente, monkeypatch):
    monkeypatch.setitem(LOJA, "cloudflare_analytics", "abc123")
    resposta = cliente.get("/")

    assert '"token": "abc123"' in resposta.text
    assert "https://static.cloudflareinsights.com" in resposta.headers["Content-Security-Policy"]


def test_pagina_do_produto_mostra_prazo(cliente, monkeypatch):
    p = PRODUTOS[0]
    assert f"Envio em até {LOJA['prazo_padrao']} dias úteis" in cliente.get(f"/produto/{p['id']}").text

    monkeypatch.setitem(p, "prazo", 15)
    assert "Envio em até 15 dias úteis" in cliente.get(f"/produto/{p['id']}").text
