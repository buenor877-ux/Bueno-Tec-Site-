"""Testes do JavaScript, abrindo o site de verdade num Chrome (Playwright).

Se o Chrome ou o Playwright não estiverem instalados, estes testes são pulados.
"""

import json
import threading
from urllib.parse import unquote

import pytest

playwright_sync = pytest.importorskip("playwright.sync_api")
expect = playwright_sync.expect

from werkzeug.serving import make_server

from app import PRODUTOS, app

CHAVE = "carrinhoBuenoTec.v2"


@pytest.fixture(scope="module")
def endereco():
    servidor = make_server("127.0.0.1", 0, app, threaded=True)
    fio = threading.Thread(target=servidor.serve_forever, daemon=True)
    fio.start()
    yield f"http://127.0.0.1:{servidor.server_port}"
    servidor.shutdown()


@pytest.fixture(scope="module")
def navegador():
    with playwright_sync.sync_playwright() as p:
        try:
            chrome = p.chromium.launch(channel="chrome")
        except Exception as erro:
            pytest.skip(f"Chrome não encontrado: {erro}")
        yield chrome
        chrome.close()


@pytest.fixture
def pagina(navegador, endereco):
    contexto = navegador.new_context(viewport={"width": 390, "height": 800})
    aba = contexto.new_page()
    aba.base = endereco
    aba.erros = []
    aba.on("pageerror", lambda erro: aba.erros.append(str(erro)))
    # em vez de abrir o WhatsApp, guarda o endereço que seria aberto
    aba.add_init_script("window.__abertos = []; window.open = function (u) { window.__abertos.push(u); return null; };")
    yield aba
    assert aba.erros == []
    contexto.close()


def abrir_lista(pagina, caminho="/produtos"):
    pagina.goto(pagina.base + caminho)


def adicionar_primeiro(pagina):
    pagina.locator(".botao-adicionar").first.click()
    # espera pelo texto (wait_for_function com texto é bloqueado pela CSP do site)
    expect(pagina.locator(".contador-carrinho")).not_to_have_text("0")


def carrinho_salvo(pagina):
    return json.loads(pagina.evaluate(f"localStorage.getItem('{CHAVE}')") or "[]")


def mensagem_enviada(pagina):
    return unquote(pagina.evaluate("window.__abertos[0]"))


def test_adicionar_atualiza_contador_e_salva_so_codigo_e_quantidade(pagina):
    abrir_lista(pagina)
    adicionar_primeiro(pagina)

    assert pagina.inner_text(".contador-carrinho") == "1"
    assert carrinho_salvo(pagina) == [{"id": PRODUTOS[0]["id"], "quantidade": 1}]


def test_carrinho_continua_depois_de_recarregar(pagina):
    abrir_lista(pagina)
    adicionar_primeiro(pagina)
    pagina.reload()

    assert pagina.inner_text(".contador-carrinho") == "1"


def test_mais_menos_e_remover(pagina):
    abrir_lista(pagina)
    adicionar_primeiro(pagina)
    pagina.click("#botaoCarrinho")

    pagina.click("button[data-acao=aumentar]")
    assert pagina.inner_text(".contador-carrinho") == "2"

    pagina.click("button[data-acao=diminuir]")
    pagina.click("button[data-acao=remover]")
    assert pagina.inner_text(".contador-carrinho") == "0"
    assert carrinho_salvo(pagina) == []


def test_total_usa_o_preco_do_servidor(pagina):
    abrir_lista(pagina)
    adicionar_primeiro(pagina)
    pagina.click("#botaoCarrinho")

    esperado = f"{PRODUTOS[0]['preco']:.2f}".replace(".", ",")
    assert esperado in pagina.inner_text("#carrinhoTotal")


def test_produto_removido_do_catalogo_some_do_carrinho(pagina):
    abrir_lista(pagina)
    pagina.evaluate(
        f"localStorage.setItem('{CHAVE}', JSON.stringify([{{id: 'produto-que-nao-existe', quantidade: 2}}]))"
    )
    pagina.reload()
    expect(pagina.locator(".contador-carrinho")).to_have_text("0")

    assert carrinho_salvo(pagina) == []


def test_nome_com_aspas_nao_quebra_o_carrinho(pagina):
    com_aspas = next(p for p in PRODUTOS if '"' in p["nome"])
    abrir_lista(pagina, f"/produto/{com_aspas['id']}")
    adicionar_primeiro(pagina)
    pagina.click("#botaoCarrinho")

    assert com_aspas["nome"] in pagina.inner_text("#carrinhoItens")


def test_pedido_com_entrega_pessoal(pagina):
    abrir_lista(pagina)
    adicionar_primeiro(pagina)
    pagina.click("#botaoCarrinho")
    pagina.click("#botaoFinalizar")

    assert pagina.is_visible("#pagamentoLocal")
    pagina.fill("#pedidoNome", "Ana")
    pagina.fill("#pedidoCidade", "Medianeira")
    pagina.check("input[name=pagamento][value='Cartão de débito']")
    pagina.click("#formPedido button[type=submit]")

    texto = mensagem_enviada(pagina)
    assert PRODUTOS[0]["nome"] in texto
    for linha in ("Nome: Ana", "Cidade: Medianeira", "Entrega: pessoal", "Pagamento: Cartão de débito"):
        assert linha in texto


def test_pedido_para_outra_cidade_so_aceita_pix(pagina):
    abrir_lista(pagina)
    adicionar_primeiro(pagina)
    pagina.click("#botaoCarrinho")
    pagina.click("#botaoFinalizar")

    pagina.check("input[name=entrega][value=correios]")
    assert not pagina.is_visible("#pagamentoLocal")
    assert "Pix" in pagina.inner_text("#avisoEntrega")

    pagina.fill("#pedidoNome", "Bia")
    pagina.fill("#pedidoCidade", "Curitiba")
    pagina.click("#formPedido button[type=submit]")

    texto = mensagem_enviada(pagina)
    assert "Entrega: Correios (sem frete)" in texto
    assert "Pagamento: Pix" in texto
    assert "Dinheiro" not in texto


def test_finalizar_com_carrinho_vazio_so_avisa(pagina):
    abrir_lista(pagina)
    pagina.click("#botaoCarrinho")
    pagina.click("#botaoFinalizar")

    assert pagina.is_hidden("#formPedido")
    assert "vazio" in pagina.text_content("#aviso")


def test_ordenar_por_menor_preco(pagina):
    abrir_lista(pagina)
    pagina.select_option("#ordem", "menor")
    pagina.wait_for_url("**ordem=menor**")

    precos = [
        float(t.replace("R$", "").replace(".", "").replace(",", ".").strip())
        for t in pagina.locator(".card-produto .preco-produto").all_inner_texts()
    ]
    assert precos == sorted(precos)


def test_busca_sugere_produtos_e_abre_a_pagina(pagina):
    alvo = PRODUTOS[0]
    abrir_lista(pagina, "/sobre")
    pagina.fill("#campoBusca", alvo["nome"].split()[0].lower())
    pagina.wait_for_selector(".sugestoes li")

    assert 1 <= pagina.locator(".sugestoes li").count() <= 6
    pagina.locator(f".sugestoes li[data-id='{alvo['id']}']").first.click() if pagina.locator(
        f".sugestoes li[data-id='{alvo['id']}']"
    ).count() else pagina.locator(".sugestoes li").first.click()
    pagina.wait_for_url("**/produto/**")


def test_busca_sem_correspondencia_nao_mostra_sugestoes(pagina):
    abrir_lista(pagina, "/sobre")
    pagina.fill("#campoBusca", "xyzabc")
    pagina.wait_for_timeout(500)

    assert pagina.is_hidden(".sugestoes")
