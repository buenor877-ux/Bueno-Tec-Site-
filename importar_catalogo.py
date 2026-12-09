"""Traz os produtos do catálogo antigo (produtos.js + fotos) para este site.

Uso (PowerShell, na pasta do site):
    python importar_catalogo.py "C:\\caminho\\da\\pasta\\catalogo\\site"

O que faz:
  - lê o produtos.js (só o preço de venda; custos nunca passam por aqui);
  - converte cada foto para WebP com no máximo 640 px (arquivo bem mais leve);
  - grava as fotos em static/produtos/ e a lista em produtos.json.

Pode rodar de novo quando o catálogo mudar: os arquivos são recriados.
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image

from catalogo import slug

RAIZ = Path(__file__).parent
LADO_MAXIMO = 640
QUALIDADE = 80


def ler_produtos_js(pasta):
    texto = (pasta / "produtos.js").read_text(encoding="utf-8")
    achado = re.search(r"PRODUTOS\s*=\s*(\[.*?\])\s*;", texto, re.S)
    if not achado:
        raise SystemExit("Não achei a lista PRODUTOS dentro do produtos.js")
    return json.loads(achado.group(1))


def converter_foto(origem, destino):
    foto = Image.open(origem).convert("RGB")
    foto.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
    destino.parent.mkdir(parents=True, exist_ok=True)
    foto.save(destino, "WEBP", quality=QUALIDADE, method=6)
    return foto.size


def principal(pasta):
    antigos = ler_produtos_js(pasta)
    resultado = []

    for antigo in antigos:
        id_produto = f"{slug(antigo['nome'])}-{antigo['cod'].lower()}"
        arquivo = f"produtos/{id_produto}.webp"
        largura, altura = converter_foto(pasta / antigo["img"], RAIZ / "static" / arquivo)

        resultado.append({
            "id": id_produto,
            "codigo": antigo["cod"],
            "nome": antigo["nome"],
            "categoria": antigo["cat"],
            "descricao": antigo["desc"],
            "preco": antigo["preco"],
            "imagem": arquivo,
            "largura": largura,
            "altura": altura,
            "especificacoes": antigo.get("specs", []),
            "novo": bool(antigo.get("novo")),
            "mais_vendido": bool(antigo.get("vend")),
        })

    # um produto por linha: fácil de ler e de comparar no Git
    linhas = ",\n".join(" " + json.dumps(p, ensure_ascii=False) for p in resultado)
    with open(RAIZ / "produtos.json", "w", encoding="utf-8", newline="\n") as arquivo:
        arquivo.write(f"[\n{linhas}\n]\n")
    print(f"{len(resultado)} produtos importados.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    principal(Path(sys.argv[1]))
