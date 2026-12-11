# Bueno TEC

Loja virtual de artigos de informática e utilidades para casa, desenvolvida com **Python e Flask**.
Os pedidos são finalizados pelo **WhatsApp** da loja.

> **Status:** versão 1.0 concluída em 01/11/2026. Funciona localmente; ainda sem domínio próprio e sem hospedagem.

---

## Sumário

1. [Visão geral](#1-visão-geral)
2. [Tecnologias](#2-tecnologias)
3. [Funcionalidades](#3-funcionalidades)
4. [Estrutura do projeto](#4-estrutura-do-projeto)
5. [Como executar](#5-como-executar)
6. [Como adicionar produtos](#6-como-adicionar-produtos)
7. [Desenvolvimento](#7-desenvolvimento)
8. [Problemas e bugs corrigidos](#8-problemas-e-bugs-corrigidos)
9. [Próximos passos](#9-próximos-passos)
10. [Autor](#10-autor)

---

## 1. Visão geral

A Bueno TEC é uma loja especializada em artigos de informática e uso geral para casa. O proprietário atua com vendas há mais de dois anos e, com o negócio sólido e em crescimento, criou este site para preparar a loja para uma etapa maior: levar os produtos a um público mais amplo, com interface simples, acessível e fluida.

O projeto começou como prática e teste de conhecimentos. Ao longo do desenvolvimento, tornou-se uma ferramenta real para expandir a imagem e as vendas da loja.

**Como o cliente compra hoje:** escolhe os produtos e as quantidades no carrinho e clica em "Comprar". O pedido é enviado ao WhatsApp da loja, onde a venda é finalizada.

| Item | Informação |
|---|---|
| Início do projeto | 19/08/2026 |
| Conclusão da versão 1.0 | 01/11/2026 |
| Catálogo atual | 505 produtos em 12 categorias (arquivo `produtos.json`), vindos do catálogo online da loja em 09/12/2026 |
| Hospedagem | Ainda não publicado |

---

## 2. Tecnologias

| Camada | Tecnologia | Uso no projeto |
|---|---|---|
| Servidor | Python 3 + Flask | Rotas, páginas, busca e filtro por categoria |
| Páginas | HTML5 + Jinja2 | Modelos reutilizáveis (`base.html`, componentes) |
| Estilo | CSS3 (Grid e Flexbox) | Layout responsivo e identidade visual |
| Interatividade | JavaScript | Carrinho, busca, quantidades e envio ao WhatsApp |
| Produção | Gunicorn | Servidor preparado para a futura hospedagem |
| Versionamento | Git e GitHub | Histórico e backup do código |

As dependências estão em `requirements.txt` (Flask e Gunicorn). Para testar, `requirements-dev.txt` acrescenta o pytest.

---

## 3. Funcionalidades

- **Catálogo** com 505 produtos em 12 categorias, com selos "Novo" e "Mais vendido" e ficha técnica em cada produto.
- **Filtro por categoria** e **busca** que ignora maiúsculas e acentos (por exemplo, "eletronicos" encontra "Eletrônicos").
- **Página inicial** com produtos em destaque sorteados a cada visita.
- **Carrinho de compras:** adicionar, aumentar e diminuir quantidades, total calculado automaticamente. O carrinho fica salvo no navegador e não esvazia ao trocar de página.
- **Finalização pelo WhatsApp:** o pedido segue com os itens, as quantidades e o total.
- **Páginas institucionais:** Sobre, Contato e página de erro 404 personalizada.
- **Responsivo:** funciona em computador, tablet e celular, com cabeçalho fixo e produtos em duas colunas no celular.
- **Página de cada produto**, com link próprio para enviar ao cliente.
- **Lista paginada** (24 produtos por página), que deixa as páginas leves.
- **Fotos em WebP** (cerca de 34 KB cada).
- **Busca por palavras soltas**, em qualquer ordem e no plural ("fones bluetooth").
- **Trocas, devoluções e privacidade** em uma página própria.
- **Cabeçalhos de segurança** em todas as respostas.
- **SEO básico:** títulos e descrições por página, textos alternativos nas imagens e idioma `pt-BR`.
- **Preços no formato brasileiro** (R$ 35,00) por um filtro próprio do Flask.

---

## 4. Estrutura do projeto

```
Bueno-Tec-Site/
├── app.py                 # Rotas e cabeçalhos de segurança
├── catalogo.py            # Categorias, leitura dos produtos e busca
├── loja.py                # Telefone, e-mail e dados legais da loja
├── produtos.json          # Os produtos (um por linha)
├── importar_catalogo.py   # Traz produtos e fotos do catálogo antigo
├── cadastrar_produto.py   # Cadastra um produto novo, com perguntas
├── importar_planilha.py   # Cadastra e atualiza preços em lote por planilha Excel
├── tests/test_javascript.py # Testa o carrinho e o pedido num Chrome de verdade (Playwright)
├── .github/workflows/     # Testes automáticos no GitHub (a cada push e Pull Request)
├── requirements.txt       # Dependências do site
├── requirements-dev.txt   # Dependências para testar
├── tests/                 # Testes automáticos (pytest)
├── templates/
│   ├── base.html          # Estrutura comum (cabeçalho, carrinho, rodapé)
│   ├── _componentes.html  # Card de produto
│   ├── index.html         # Página inicial
│   ├── produtos.html      # Lista de produtos
│   ├── produto.html       # Página de um produto
│   ├── politicas.html     # Trocas, devoluções e privacidade
│   ├── sobre.html
│   ├── contato.html
│   └── 404.html
└── static/
    ├── css/style.css      # Estilos
    ├── js/script.js       # Carrinho e interações
    ├── produtos/          # Fotos dos produtos (WebP)
    └── imagens/           # Logo e imagens do site
```

---

## 5. Como executar

Requisitos: Python 3 instalado.

```bash
# 1. Entrar na pasta do projeto
cd Bueno-Tec-Site

# 2. (Opcional) criar ambiente virtual
python -m venv .venv
.venv\Scripts\activate          # Windows

# 3. Instalar as dependências
pip install -r requirements.txt

# 4. Iniciar o servidor
python app.py
```

Abra no navegador o endereço exibido no terminal (normalmente `http://127.0.0.1:5000`).

Para rodar os testes:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

**Importante:** o site só funciona enquanto o terminal com `python app.py` estiver aberto. Após alterar o código, pare o servidor (`Ctrl+C`), inicie de novo e atualize a página com `Ctrl+F5`.

---

## 6. Como adicionar produtos

**Muitos produtos de uma vez (planilha):** use `importar_planilha.py`. A planilha tem o custo, então fica no seu computador (o `.gitignore` impede que vá ao GitHub); o custo serve só para avisar margens abaixo do mínimo.

```text
python importar_planilha.py modelo   "C:/Bueno/produtos.xlsx"                     # planilha vazia
python importar_planilha.py exportar "C:/Bueno/catalogo.xlsx"                     # catálogo atual, para mudar preços
python importar_planilha.py conferir "C:/Bueno/produtos.xlsx" "C:/Bueno/fotos"    # mostra o que muda, não grava
python importar_planilha.py gravar   "C:/Bueno/produtos.xlsx" "C:/Bueno/fotos"    # grava
```

Linha sem código = produto novo (precisa de foto e descrição). Linha com código = atualiza esse produto. Se houver qualquer erro, nada é gravado.

- **Preço pelo markup:** deixe `preco` vazio e preencha `custo` (com o frete até você) e `markup` (ex.: 70 = 70% sobre o custo). O preço é calculado e termina em ,90.
- **Prazo:** coluna `prazo` em dias úteis, por produto. Vazio = `prazo_padrao` do `loja.py` (10). Aparece na página do produto.
- **Fornecedor:** `custo`, `markup` e `link_fornecedor` ficam só em `privado/fornecedores.json`, que está no `.gitignore`. O `exportar` traz esses dados de volta para a planilha.

**Um produto só:** na pasta do site, rode `python cadastrar_produto.py`. O programa pergunta nome, categoria, descrição, preço e a foto, converte a foto e grava o produto. Só grava depois do seu "s".

**Jeito manual:** os produtos ficam em `produtos.json`. Para cadastrar um novo:

1. Salve a foto em `static/produtos/` (de preferência WebP, até 640 px de lado).
2. Copie um bloco `{ ... }`, cole no fim da lista e coloque uma vírgula depois do bloco anterior.
3. Troque os dados:

```json
{"id": "nome-do-produto", "nome": "Nome do produto", "categoria": "Utilidades domésticas", "descricao": "Descrição curta e clara.", "preco": 35.0, "imagem": "produtos/nome-do-produto.webp"}
```

- `id`: único, sem acentos nem espaços. É o endereço da página do produto; não mude depois de divulgado.
- `categoria`: uma das que estão em `catalogo.py`.
- `preco`: com ponto, sem "R$".
- Opcionais: `marca`, `novo` e `mais_vendido` (`true`), `largura` e `altura` da foto, `especificacoes` (lista de pares `["Cor", "Preto"]`).

Para trazer de uma vez os produtos do catálogo antigo (e converter as fotos), use `python importar_catalogo.py "<pasta do catálogo>"`.

4. Reinicie o servidor. Se algo estiver errado no arquivo, o erro diz qual produto corrigir.

---

## 7. Desenvolvimento

O projeto evoluiu em fases, sempre de forma gradual e sem copiar templates prontos.

| Fase | Período | O que foi feito |
|---|---|---|
| 1. Base visual | 19/08/2026 | Layout inicial em HTML5 e CSS Grid: menu, banner de inauguração e grade de categorias responsiva |
| 2. Melhorias e SEO | Ago/2026 | Ícones no lugar de emojis, hierarquia de títulos, tags semânticas, textos alternativos, paleta de cores e logomarca |
| 3. Interatividade | 29/08/2026 | Busca em tempo real, "Ver todas" nas categorias, botões de compra, newsletter, rodapé, seções Sobre, diferenciais e Ofertas |
| 4. Migração para Flask | 05/09/2026 | Separação em `templates`, `static/css`, `static/js` e `static/imagens`; `style.css` refeito; responsividade |
| 5. Carrinho | 08/09/2026 | Contador, total, quantidade por produto, abertura e fechamento do menu do carrinho |
| 6. Visual de loja profissional | 09/09/2026 | Reorganização do cabeçalho e das categorias, inspirada em grandes lojas virtuais |
| 7. Catálogo real e fechamento da v1.0 | Out–Nov/2026 | Cadastro de 65 produtos reais com descrição, preço de venda e foto tratada; carrinho com envio ao WhatsApp; revisão geral |

### Decisões de projeto

- **Paleta de cores preservada** em todas as etapas, mantendo a identidade da loja.
- **Produtos em um arquivo JSON** (sem banco de dados), separado do código.
- **O carrinho guarda só o código e a quantidade;** nome e preço vêm sempre do servidor (`/precos.json`), baixados só quando o carrinho precisa.
- **Fotos padronizadas** em 600×600 px, fundo branco, sem marca d'água de outros vendedores.
- **Modo debug desligado** por padrão, para não expor o código quando o site estiver na internet.

---

## 8. Problemas e bugs corrigidos

| # | Problema | Causa | Solução |
|---|---|---|---|
| 1 | CSS não carregava (erro 404) após a migração para Flask | Caminho do arquivo incorreto; o Flask serve arquivos pela pasta `static` | Ajuste dos caminhos para `static/css/style.css`; confirmado o funcionamento |
| 2 | Imagens e links quebrados | Caminhos absolutos do computador no HTML | Caminhos relativos e uso das pastas do Flask |
| 3 | Carrinho esvaziava ao trocar de página | O carrinho existia só na memória da página | Carrinho salvo no navegador |
| 4 | Produtos duplicados no carrinho | Cada clique criava um item novo | Produto repetido passa a aumentar a quantidade (`find` + contador) |
| 5 | Busca não encontrava palavras com acento | Comparação literal de texto | Função que ignora acentos e maiúsculas |
| 6 | Produtos novos não apareciam no site | O servidor antigo continuava ativo com o código anterior | Parar o servidor, reiniciar e usar `Ctrl+F5` (ou janela anônima) |
| 7 | Fotos de fornecedores com marcas d'água, faixas e mãos | Imagens copiadas direto dos anúncios | Escolha de fotos limpas, recorte e remoção das áreas com marca |
| 8 | Modo debug exposto | Servidor iniciava sempre em debug | Debug só liga por variável de ambiente (`FLASK_DEBUG=1`) |
| 9 | Produto com aspas no nome não saía do carrinho | O nome era colado direto no HTML | Carrinho montado com `textContent` e identificado por `id` |
| 10 | Carrinho antigo enviava preço desatualizado | O preço ficava salvo no navegador | O navegador guarda só `id` e quantidade |

> **Revisão:** os itens 1 a 5 e 8 foram montados a partir do diário de desenvolvimento e do código atual. Confirme se descrevem o que aconteceu e ajuste a causa ou a data, se necessário.

---

## 9. Próximos passos

**Curto prazo**
- Apagar de `static/imagens/` as fotos dos 65 produtos antigos e das categorias, que o site não usa mais.
- Preencher os dados legais em `loja.py`.
- Atualizar o texto da página **Sobre** com a história real da loja.
- Botão que leve direto ao **grupo do WhatsApp** da loja.

**Médio prazo**
- Publicar o site em um servidor (opções avaliadas: PythonAnywhere ou Render) e registrar um **domínio próprio**.
- Divulgar nas redes sociais da loja.
- Deixar o site mais leve e estável (otimização de imagens e carregamento).

**Longo prazo**
- Ampliar muito o catálogo.
- Melhorar o carrinho e o fluxo de pedidos.
- Evoluir a interface para um visual mais sofisticado e profissional.
- Migrar os produtos de `produtos.json` para um **banco de dados** e criar uma área administrativa para cadastrar itens sem editar código.

---

## 10. Autor

**Leonardo Henrique Bueno**, administrador e estudante de Engenharia de Software.
Projeto desenvolvido como loja real e como portfólio de programação (Python, Flask, HTML, CSS e JavaScript).

GitHub: [buenor877-ux](https://github.com/buenor877-ux)
