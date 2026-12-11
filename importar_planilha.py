"""Importação em lote: cadastra produtos novos e atualiza preços a partir de uma planilha Excel.

A planilha tem CUSTO e o LINK DO FORNECEDOR, então ela fica no seu computador e
NUNCA vai para o GitHub. Custo, markup e link são guardados só em
privado/fornecedores.json (também fora do GitHub); o site nunca os vê.

Preço: preencha "preco" OU "custo" + "markup" (ex.: 70 = 70% sobre o custo).
Com markup, o preço é calculado e arredondado para cima terminando em ,90.

Comandos (na pasta do site):

  python importar_planilha.py modelo   "C:/caminho/produtos.xlsx"
      Cria uma planilha vazia, com a lista de categorias.

  python importar_planilha.py exportar "C:/caminho/catalogo.xlsx"
      Cria uma planilha com todos os produtos do site, para atualizar preços.

  python importar_planilha.py conferir "C:/caminho/produtos.xlsx" "C:/pasta/das/fotos"
      Mostra o que vai mudar e as margens baixas. NÃO grava nada.

  python importar_planilha.py gravar   "C:/caminho/produtos.xlsx" "C:/pasta/das/fotos"
      Faz a importação de verdade.

Opção: --margem-minima 30   (em %, padrão 30)
"""

import argparse
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from cadastrar_produto import proximo_codigo
from catalogo import ARQUIVO_PRODUTOS, CATEGORIAS, PASTA_STATIC, carregar_produtos, slug
from importar_catalogo import converter_foto

COLUNAS = ["codigo", "nome", "categoria", "descricao", "custo", "markup", "preco", "foto",
           "especificacoes", "novo", "mais_vendido", "prazo", "link_fornecedor"]

# Dados que nunca vão ao site nem ao GitHub (a pasta "privado/" está no .gitignore)
ARQUIVO_PRIVADO = Path(__file__).parent / "privado" / "fornecedores.json"

EXPLICACAO = {
    "codigo": "Vazio = produto novo. Preenchido (ex.: BT123) = atualiza esse produto.",
    "nome": "Nome que aparece no site.",
    "categoria": "Escolha da lista.",
    "descricao": "Descrição curta.",
    "custo": "Quanto você paga ao fornecedor, com o frete até você (privado).",
    "markup": "Lucro sobre o custo, em % (ex.: 70). Com custo + markup, o preço é calculado (privado).",
    "preco": "Preço de venda. Deixe vazio para calcular pelo custo + markup.",
    "foto": "Nome do arquivo na pasta de fotos (ex.: fone.jpg). Obrigatória em produto novo.",
    "especificacoes": "Opcional. Ex.: Cor: Preto; Voltagem: 110V",
    "novo": "sim ou não",
    "mais_vendido": "sim ou não",
    "prazo": "Prazo de envio deste produto, em dias úteis (ex.: 12). Vazio = prazo padrão da loja.",
    "link_fornecedor": "Link do anúncio do fornecedor (privado; serve para conferir preço e estoque).",
}


@dataclass
class Resultado:
    novos: list = field(default_factory=list)
    calculados: list = field(default_factory=list)
    atualizados: list = field(default_factory=list)
    margens_baixas: list = field(default_factory=list)
    erros: list = field(default_factory=list)


# ------------------------------------------------------------------
# LER A PLANILHA
# ------------------------------------------------------------------

def _texto(valor):
    return "" if valor is None else str(valor).strip()


def _numero(valor):
    """Aceita 35.9, "35,90", "R$ 1.234,50"."""
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = _texto(valor).replace("R$", "").strip()
    if not texto:
        return None
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        raise ValueError(f'"{valor}" não é um número') from None


def preco_com_markup(custo, markup):
    """Custo + markup %, arredondado para cima até um valor terminado em ,90."""
    bruto = round(custo * (1 + markup / 100), 2)
    preco = math.floor(bruto) + 0.90
    if preco < bruto:
        preco += 1
    return round(preco, 2)


def _inteiro(valor):
    numero = _numero(valor)
    if numero is None:
        return None
    if numero != int(numero) or numero <= 0:
        raise ValueError(f'prazo "{valor}" deve ser um número inteiro de dias')
    return int(numero)


def carregar_privado(arquivo=None):
    arquivo = Path(arquivo or ARQUIVO_PRIVADO)
    if arquivo.is_file():
        return json.loads(arquivo.read_text(encoding="utf-8"))
    return {}


def salvar_privado(dados, arquivo=None):
    arquivo = Path(arquivo or ARQUIVO_PRIVADO)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def _sim(valor):
    return _texto(valor).lower() in ("sim", "s", "x", "1", "true", "verdadeiro")


def _especificacoes(texto):
    pares = []
    for parte in _texto(texto).split(";"):
        if ":" in parte:
            nome, valor = parte.split(":", 1)
            if nome.strip() and valor.strip():
                pares.append([nome.strip(), valor.strip()])
    return pares


def ler_planilha(arquivo):
    """Devolve uma lista de (número da linha, dicionário com as colunas)."""
    folha = load_workbook(arquivo, data_only=True).worksheets[0]
    linhas = folha.iter_rows(values_only=True)
    cabecalho = [_texto(c).lower() for c in next(linhas)]
    faltando = [c for c in ("nome", "categoria") if c not in cabecalho]
    if faltando:
        raise SystemExit(f"A planilha não tem as colunas: {', '.join(faltando)}")

    resultado = []
    for numero, valores in enumerate(linhas, start=2):
        dados = dict(zip(cabecalho, valores))
        if not any(_texto(v) for v in valores):
            continue  # linha vazia
        resultado.append((numero, dados))
    return resultado


def _guardar_privado(privado, codigo, dados):
    """Atualiza custo/markup/link do produto, sem apagar o que veio vazio."""
    atual = privado.setdefault(codigo, {})
    for campo, valor in dados.items():
        if valor not in (None, ""):
            atual[campo] = valor


# ------------------------------------------------------------------
# PROCESSAR
# ------------------------------------------------------------------

def processar(planilha, pasta_fotos, gravar=False, margem_minima=30.0,
              arquivo=ARQUIVO_PRODUTOS, pasta_static=PASTA_STATIC, arquivo_privado=None):
    produtos = carregar_produtos(arquivo)
    privado = carregar_privado(arquivo_privado)
    por_codigo = {p.get("codigo", "").upper(): p for p in produtos}
    pasta_fotos = Path(pasta_fotos) if pasta_fotos else None
    resultado = Resultado()
    fotos_a_converter = []

    for linha, dados in ler_planilha(planilha):
        try:
            codigo = _texto(dados.get("codigo")).upper()
            nome = _texto(dados.get("nome"))
            categoria = _texto(dados.get("categoria"))
            preco = _numero(dados.get("preco"))
            custo = _numero(dados.get("custo"))
            markup = _numero(dados.get("markup"))
            prazo = _inteiro(dados.get("prazo"))

            if not nome:
                raise ValueError("falta o nome")
            if categoria not in CATEGORIAS:
                raise ValueError(f'categoria "{categoria}" não existe')
            if preco is None and custo and markup is not None:
                preco = preco_com_markup(custo, markup)
                resultado.calculados.append(
                    f"linha {linha}: {nome} - custo {custo:.2f} + {markup:g}% = R$ {preco:.2f}")
            if preco is None or preco <= 0:
                raise ValueError("preço inválido (preencha o preço, ou o custo e o markup)")
        except ValueError as erro:
            resultado.erros.append(f"linha {linha}: {erro}")
            continue

        if custo:
            margem = (preco - custo) / preco * 100
            if margem < margem_minima:
                resultado.margens_baixas.append(
                    f"linha {linha}: {nome} - custo {custo:.2f}, preço {preco:.2f}, margem {margem:.0f}%"
                )

        foto = _texto(dados.get("foto"))
        caminho_foto = (pasta_fotos / foto) if (foto and pasta_fotos) else None
        if foto and not (caminho_foto and caminho_foto.is_file()):
            resultado.erros.append(f"linha {linha}: foto não encontrada ({foto})")
            continue

        campos = {"nome": nome, "categoria": categoria, "preco": round(preco, 2)}
        for marcador in ("novo", "mais_vendido"):
            if _texto(dados.get(marcador)):   # vazio = não mexe
                campos[marcador] = _sim(dados.get(marcador))
        if _texto(dados.get("descricao")):
            campos["descricao"] = _texto(dados.get("descricao"))
        if _texto(dados.get("especificacoes")):
            campos["especificacoes"] = _especificacoes(dados.get("especificacoes"))
        if prazo:
            campos["prazo"] = prazo

        dados_privados = {"custo": custo, "markup": markup, "link_fornecedor": _texto(dados.get("link_fornecedor"))}

        if codigo:
            existente = por_codigo.get(codigo)
            if existente is None:
                resultado.erros.append(f"linha {linha}: código {codigo} não existe no site")
                continue
            mudancas = [c for c, v in campos.items() if existente.get(c) != v]
            if caminho_foto:
                mudancas.append("foto")
                fotos_a_converter.append((existente, caminho_foto))
            _guardar_privado(privado, codigo, dados_privados)
            if mudancas:
                antes = existente["preco"]
                existente.update(campos)
                texto = f"{codigo} {nome}: {', '.join(mudancas)}"
                if "preco" in mudancas:
                    texto += f" (R$ {antes:.2f} -> R$ {preco:.2f})"
                resultado.atualizados.append(texto)
        else:
            if not caminho_foto:
                resultado.erros.append(f"linha {linha}: produto novo precisa de foto")
                continue
            if not campos.get("descricao"):
                resultado.erros.append(f"linha {linha}: produto novo precisa de descrição")
                continue
            codigo = proximo_codigo(produtos)
            id_produto = f"{slug(nome)}-{codigo.lower()}"
            novo = {"id": id_produto, "codigo": codigo, "descricao": "", "especificacoes": [],
                    "novo": True, "mais_vendido": False, **campos, "imagem": f"produtos/{id_produto}.webp"}
            produtos.append(novo)
            por_codigo[codigo] = novo
            fotos_a_converter.append((novo, caminho_foto))
            _guardar_privado(privado, codigo, dados_privados)
            resultado.novos.append(f"{codigo} {nome} - R$ {preco:.2f}")

    if gravar and not resultado.erros:
        for produto, origem in fotos_a_converter:
            largura, altura = converter_foto(origem, pasta_static / produto["imagem"])
            produto.update(largura=largura, altura=altura)
        ordem = ["id", "codigo", "nome", "categoria", "descricao", "preco", "imagem",
                 "largura", "altura", "especificacoes", "novo", "mais_vendido"]
        limpos = [{**{c: p[c] for c in ordem if c in p}, **{c: v for c, v in p.items() if c not in ordem}}
                  for p in produtos]
        linhas = ",\n ".join(json.dumps(p, ensure_ascii=False) for p in limpos)
        Path(arquivo).write_text(f"[\n {linhas}\n]\n", encoding="utf-8", newline="\n")
        carregar_produtos(arquivo)  # confere o arquivo gravado
        salvar_privado(privado, arquivo_privado)

    return resultado


# ------------------------------------------------------------------
# PLANILHAS PRONTAS (modelo vazio e catálogo atual)
# ------------------------------------------------------------------

def _preparar_folha(folha, linhas_validacao):
    folha.append(COLUNAS)
    negrito = Font(bold=True, color="FFFFFF")
    for celula in folha[1]:
        celula.font = negrito
        celula.fill = PatternFill("solid", fgColor="0096C7")
    larguras = {"codigo": 10, "nome": 45, "categoria": 26, "descricao": 50, "custo": 10, "markup": 9,
                "preco": 10, "foto": 22, "especificacoes": 40, "novo": 8, "mais_vendido": 13,
                "prazo": 8, "link_fornecedor": 40}
    for i, coluna in enumerate(COLUNAS):
        folha.column_dimensions[chr(65 + i)].width = larguras[coluna]
    folha.freeze_panes = "B2"

    lista = DataValidation(type="list", formula1="=Categorias!$A$1:$A$%d" % len(CATEGORIAS), allow_blank=False)
    lista.add(f"C2:C{linhas_validacao}")
    folha.add_data_validation(lista)


def _pasta_de_trabalho():
    livro = Workbook()
    folha = livro.active
    folha.title = "Produtos"
    categorias = livro.create_sheet("Categorias")
    for nome in CATEGORIAS:
        categorias.append([nome])
    ajuda = livro.create_sheet("Como preencher")
    for coluna in COLUNAS:
        ajuda.append([coluna, EXPLICACAO[coluna]])
    ajuda.column_dimensions["A"].width = 16
    ajuda.column_dimensions["B"].width = 90
    return livro, folha


def criar_modelo(destino):
    livro, folha = _pasta_de_trabalho()
    _preparar_folha(folha, 1000)
    livro.save(destino)


def exportar_catalogo(destino, arquivo=ARQUIVO_PRODUTOS, arquivo_privado=None):
    produtos = carregar_produtos(arquivo)
    privado = carregar_privado(arquivo_privado)
    livro, folha = _pasta_de_trabalho()
    _preparar_folha(folha, len(produtos) + 500)
    for p in produtos:
        especificacoes = "; ".join(f"{a}: {b}" for a, b in p.get("especificacoes", []))
        extra = privado.get(p.get("codigo", ""), {})
        linha = {
            "codigo": p.get("codigo", ""), "nome": p["nome"], "categoria": p["categoria"],
            "descricao": p["descricao"], "custo": extra.get("custo"), "markup": extra.get("markup"),
            "preco": p["preco"], "especificacoes": especificacoes,
            "novo": "sim" if p.get("novo") else "não", "mais_vendido": "sim" if p.get("mais_vendido") else "não",
            "prazo": p.get("prazo"), "link_fornecedor": extra.get("link_fornecedor"),
        }
        folha.append([linha.get(c) for c in COLUNAS])
    livro.save(destino)
    return len(produtos)


# ------------------------------------------------------------------
# LINHA DE COMANDO
# ------------------------------------------------------------------

def mostrar(resultado, gravou):
    print(f"\nProdutos novos: {len(resultado.novos)}")
    for t in resultado.novos:
        print("  +", t)
    if resultado.calculados:
        print(f"Preços calculados pelo markup: {len(resultado.calculados)}")
        for t in resultado.calculados:
            print("  =", t)
    print(f"Produtos alterados: {len(resultado.atualizados)}")
    for t in resultado.atualizados:
        print("  ~", t)
    if resultado.margens_baixas:
        print(f"\nATENÇÃO, margem abaixo do mínimo: {len(resultado.margens_baixas)}")
        for t in resultado.margens_baixas:
            print("  !", t)
    if resultado.erros:
        print(f"\nERROS ({len(resultado.erros)}). Corrija a planilha; nada foi gravado:")
        for t in resultado.erros:
            print("  x", t)
    elif gravou:
        print("\nGravado. Reinicie o site para ver as mudanças.")
    else:
        print('\nNada foi gravado. Se estiver certo, rode de novo trocando "conferir" por "gravar".')


def principal(argumentos=None):
    leitor = argparse.ArgumentParser(description="Importação de produtos por planilha.")
    leitor.add_argument("acao", choices=["modelo", "exportar", "conferir", "gravar"])
    leitor.add_argument("planilha")
    leitor.add_argument("fotos", nargs="?", default=None)
    leitor.add_argument("--margem-minima", type=float, default=30.0)
    a = leitor.parse_args(argumentos)

    if a.acao == "modelo":
        criar_modelo(a.planilha)
        print(f"Planilha modelo criada: {a.planilha}")
    elif a.acao == "exportar":
        total = exportar_catalogo(a.planilha)
        print(f"{total} produtos exportados para {a.planilha}")
    else:
        resultado = processar(a.planilha, a.fotos, gravar=a.acao == "gravar", margem_minima=a.margem_minima)
        mostrar(resultado, a.acao == "gravar")
        if resultado.erros:
            raise SystemExit(1)


if __name__ == "__main__":
    principal()
