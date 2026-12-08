// ======================================================
// BUENO TEC: carrinho, "ver mais" e formulário de contato
// ======================================================

(function () {

    'use strict';

    const CHAVE = 'carrinhoBuenoTec.v2';
    const MAXIMO_POR_ITEM = 99;

    // Nome e preço atuais de cada produto, enviados pelo servidor
    const dados = JSON.parse(document.querySelector('#dadosLoja').textContent);

    const contador = document.querySelector('.contador-carrinho');
    const total = document.querySelector('#carrinhoTotal');
    const lista = document.querySelector('#carrinhoItens');
    const botaoCarrinho = document.querySelector('#botaoCarrinho');
    const menu = document.querySelector('#carrinhoMenu');
    const wrapper = document.querySelector('.carrinho-wrapper');
    const botaoFinalizar = document.querySelector('#botaoFinalizar');
    const aviso = document.querySelector('#aviso');


    // ------------------------------------------------------
    // ARMAZENAMENTO
    // O navegador guarda só o código e a quantidade. O preço
    // vem sempre do servidor, então nunca fica desatualizado.
    // ------------------------------------------------------

    function carregar() {

        try {

            const salvo = JSON.parse(localStorage.getItem(CHAVE));

            if (Array.isArray(salvo)) {

                return salvo.filter(function (item) {
                    return item
                        && Object.hasOwn(dados.produtos, item.id)
                        && Number.isInteger(item.quantidade)
                        && item.quantidade > 0
                        && item.quantidade <= MAXIMO_POR_ITEM;
                });

            }

        } catch (erro) {
            // sem armazenamento disponível: segue com carrinho vazio
        }

        return [];

    }

    function salvar() {

        try {
            localStorage.setItem(CHAVE, JSON.stringify(carrinho));
        } catch (erro) {
            // ignora
        }

    }

    let carrinho = carregar();


    // ------------------------------------------------------
    // CONTAS (em centavos, para não errar por arredondamento)
    // ------------------------------------------------------

    function centavos(item) {
        return Math.round(dados.produtos[item.id].preco * 100) * item.quantidade;
    }

    function totalEmCentavos() {
        return carrinho.reduce(function (soma, item) { return soma + centavos(item); }, 0);
    }

    function reais(valorEmCentavos) {
        return 'R$ ' + (valorEmCentavos / 100).toLocaleString('pt-BR', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }


    // ------------------------------------------------------
    // DESENHAR O CARRINHO
    // Os textos entram com textContent, então aspas ou "<"
    // no nome do produto não quebram a página.
    // ------------------------------------------------------

    function criar(tag, classe, texto) {

        const elemento = document.createElement(tag);

        if (classe) {
            elemento.className = classe;
        }

        if (texto !== undefined) {
            elemento.textContent = texto;
        }

        return elemento;

    }

    function criarBotao(classe, texto, acao, id, rotulo) {

        const botao = criar('button', classe, texto);

        botao.type = 'button';
        botao.dataset.acao = acao;
        botao.dataset.id = id;

        if (rotulo) {
            botao.setAttribute('aria-label', rotulo);
        }

        return botao;

    }

    function desenhar() {

        lista.replaceChildren();

        if (carrinho.length === 0) {
            lista.append(criar('p', '', 'Seu carrinho está vazio.'));
        }

        carrinho.forEach(function (item) {

            const produto = dados.produtos[item.id];
            const linha = criar('div', 'item-carrinho');
            const controles = criar('div', 'controles-quantidade');

            controles.append(
                criarBotao('', '-', 'diminuir', item.id, 'Diminuir ' + produto.nome),
                criar('span', '', String(item.quantidade)),
                criarBotao('', '+', 'aumentar', item.id, 'Aumentar ' + produto.nome)
            );

            linha.append(
                criar('p', 'nome-produto-carrinho', produto.nome),
                controles,
                criar('p', 'preco-unitario-carrinho', 'Preço: ' + reais(Math.round(produto.preco * 100))),
                criar('p', 'subtotal-carrinho', 'Subtotal: ' + reais(centavos(item))),
                criarBotao('remover-produto', 'Remover', 'remover', item.id)
            );

            lista.append(linha);

        });

        contador.textContent = carrinho.reduce(function (soma, item) {
            return soma + item.quantidade;
        }, 0);

        total.textContent = reais(totalEmCentavos());

    }


    // ------------------------------------------------------
    // MUDAR QUANTIDADES
    // ------------------------------------------------------

    function mudarQuantidade(id, diferenca) {

        let item = carrinho.find(function (i) { return i.id === id; });

        if (!item) {
            item = { id: id, quantidade: 0 };
            carrinho.push(item);
        }

        item.quantidade = Math.min(item.quantidade + diferenca, MAXIMO_POR_ITEM);

        if (item.quantidade <= 0) {
            carrinho = carrinho.filter(function (i) { return i.id !== id; });
        }

        salvar();
        desenhar();

    }

    function remover(id) {

        carrinho = carrinho.filter(function (i) { return i.id !== id; });

        salvar();
        desenhar();

    }


    // ------------------------------------------------------
    // AVISO "adicionado ao carrinho"
    // ------------------------------------------------------

    let esperaAviso;

    function avisar(texto) {

        aviso.textContent = texto;
        aviso.classList.add('visivel');

        clearTimeout(esperaAviso);

        esperaAviso = setTimeout(function () {
            aviso.classList.remove('visivel');
        }, 2500);

    }


    // ------------------------------------------------------
    // CLIQUES
    // ------------------------------------------------------

    function abrirCarrinho(abrir) {
        menu.classList.toggle('ativo', abrir);
        botaoCarrinho.setAttribute('aria-expanded', String(abrir));
    }

    document.querySelectorAll('.botao-adicionar').forEach(function (botao) {

        botao.addEventListener('click', function () {

            const id = botao.dataset.id;

            if (!Object.hasOwn(dados.produtos, id)) {
                return;
            }

            mudarQuantidade(id, 1);
            avisar('Adicionado ao carrinho: ' + dados.produtos[id].nome);

        });

    });

    lista.addEventListener('click', function (evento) {

        const botao = evento.target.closest('button[data-acao]');

        if (!botao) {
            return;
        }

        if (botao.dataset.acao === 'aumentar') {
            mudarQuantidade(botao.dataset.id, 1);
        } else if (botao.dataset.acao === 'diminuir') {
            mudarQuantidade(botao.dataset.id, -1);
        } else {
            remover(botao.dataset.id);
        }

    });

    botaoCarrinho.addEventListener('click', function () {
        abrirCarrinho(!menu.classList.contains('ativo'));
    });

    // Fecha o carrinho ao tocar fora dele ou apertar Esc
    document.addEventListener('click', function (evento) {
        if (!evento.composedPath().includes(wrapper)) {
            abrirCarrinho(false);
        }
    });

    document.addEventListener('keydown', function (evento) {
        if (evento.key === 'Escape') {
            abrirCarrinho(false);
        }
    });


    // ------------------------------------------------------
    // FINALIZAR PELO WHATSAPP
    // ------------------------------------------------------

    function abrirWhatsApp(texto) {
        window.open(
            'https://wa.me/' + dados.whatsapp + '?text=' + encodeURIComponent(texto),
            '_blank',
            'noopener'
        );
    }

    botaoFinalizar.addEventListener('click', function () {

        if (carrinho.length === 0) {
            avisar('Seu carrinho está vazio.');
            return;
        }

        const itens = carrinho.map(function (item) {
            return '• ' + item.quantidade + 'x ' + dados.produtos[item.id].nome +
                ' - ' + reais(centavos(item));
        });

        abrirWhatsApp(
            'Olá! Gostaria de fazer este pedido na Bueno TEC:\n\n' +
            itens.join('\n') +
            '\n\nTotal: ' + reais(totalEmCentavos()) +
            '\n\nPode me confirmar a disponibilidade e as formas de pagamento e entrega?'
        );

    });


    // ------------------------------------------------------
    // FORMULÁRIO DE CONTATO
    // ------------------------------------------------------

    const formulario = document.querySelector('#formContato');

    if (formulario) {

        formulario.addEventListener('submit', function (evento) {

            evento.preventDefault();

            const nome = document.querySelector('#contatoNome').value.trim();
            const mensagem = document.querySelector('#contatoMensagem').value.trim();

            abrirWhatsApp('Olá! Meu nome é ' + nome + '. ' + mensagem);

        });

    }


    // ------------------------------------------------------
    // "VER MAIS": mostra os produtos aos poucos
    // ------------------------------------------------------

    const grade = document.querySelector('[data-por-vez]');
    const botaoMais = document.querySelector('#botaoVerMais');

    if (grade && botaoMais) {

        const porVez = Number(grade.dataset.porVez);
        const cards = Array.from(grade.children);

        // ao voltar da página de um produto, mantém o que já estava aberto
        let mostrados = (history.state && history.state.mostrados) || porVez;

        const atualizar = function () {

            cards.forEach(function (card, posicao) {
                card.hidden = posicao >= mostrados;
            });

            botaoMais.hidden = mostrados >= cards.length;

        };

        botaoMais.addEventListener('click', function () {
            mostrados += porVez;
            history.replaceState({ mostrados: mostrados }, '');
            atualizar();
        });

        atualizar();

    }

    // no celular, deixa a categoria escolhida visível na fileira
    const chipAtivo = document.querySelector('.chip-categoria.ativo');

    if (chipAtivo) {
        const fileira = chipAtivo.parentElement;
        fileira.scrollLeft = chipAtivo.offsetLeft - fileira.offsetLeft - 16;
    }


    // ------------------------------------------------------
    // ESTADO INICIAL
    // ------------------------------------------------------

    // outra aba mudou o carrinho, ou a pessoa usou o botão "voltar"
    function recarregar() {
        carrinho = carregar();
        desenhar();
    }

    window.addEventListener('storage', recarregar);
    window.addEventListener('pageshow', recarregar);

    desenhar();

}());
