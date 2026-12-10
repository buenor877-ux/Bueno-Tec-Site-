// ======================================================
// BUENO TEC: carrinho e formulário de contato
// ======================================================

(function () {

    'use strict';

    const CHAVE = 'carrinhoBuenoTec.v2';
    const MAXIMO_POR_ITEM = 99;

    const config = JSON.parse(document.querySelector('#dadosLoja').textContent);

    const contador = document.querySelector('.contador-carrinho');
    const total = document.querySelector('#carrinhoTotal');
    const lista = document.querySelector('#carrinhoItens');
    const botaoCarrinho = document.querySelector('#botaoCarrinho');
    const menu = document.querySelector('#carrinhoMenu');
    const wrapper = document.querySelector('.carrinho-wrapper');
    const botaoFinalizar = document.querySelector('#botaoFinalizar');
    const aviso = document.querySelector('#aviso');


    // ------------------------------------------------------
    // PREÇOS
    // O navegador guarda só o código e a quantidade. Nome e
    // preço vêm do servidor e são baixados uma vez por visita,
    // só quando o carrinho precisa deles (assim as páginas
    // ficam leves). Então o preço nunca fica desatualizado.
    // ------------------------------------------------------

    let produtos = null;     // código -> [nome, preço]
    let baixando = null;

    function baixarPrecos() {

        if (produtos) {
            return Promise.resolve();
        }

        if (!baixando) {

            baixando = fetch(config.precos)
                .then(function (resposta) {

                    if (!resposta.ok) {
                        throw new Error('Falha ao baixar os preços');
                    }

                    return resposta.json();

                })
                .then(function (dados) {
                    produtos = dados;
                    carrinho = carrinho.filter(function (item) {
                        return Object.hasOwn(produtos, item.id);
                    });
                    salvar();
                    desenhar();
                })
                .catch(function (erro) {
                    baixando = null;
                    throw erro;
                });

        }

        return baixando;

    }


    // ------------------------------------------------------
    // ARMAZENAMENTO
    // ------------------------------------------------------

    function carregar() {

        try {

            const salvo = JSON.parse(localStorage.getItem(CHAVE));

            if (Array.isArray(salvo)) {

                return salvo.filter(function (item) {
                    return item
                        && typeof item.id === 'string'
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
        return Math.round(produtos[item.id][1] * 100) * item.quantidade;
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

        contador.textContent = carrinho.reduce(function (soma, item) {
            return soma + item.quantidade;
        }, 0);

        // carrinho com itens, mas os preços ainda estão chegando
        if (carrinho.length > 0 && !produtos) {
            lista.append(criar('p', '', 'Atualizando seu carrinho…'));
            total.textContent = '…';
            return;
        }

        if (carrinho.length === 0) {
            lista.append(criar('p', '', 'Seu carrinho está vazio.'));
        }

        carrinho.forEach(function (item) {

            const [nome, preco] = produtos[item.id];
            const linha = criar('div', 'item-carrinho');
            const controles = criar('div', 'controles-quantidade');

            controles.append(
                criarBotao('', '-', 'diminuir', item.id, 'Diminuir ' + nome),
                criar('span', '', String(item.quantidade)),
                criarBotao('', '+', 'aumentar', item.id, 'Aumentar ' + nome)
            );

            linha.append(
                criar('p', 'nome-produto-carrinho', nome),
                controles,
                criar('p', 'preco-unitario-carrinho', 'Preço: ' + reais(Math.round(preco * 100))),
                criar('p', 'subtotal-carrinho', 'Subtotal: ' + reais(centavos(item))),
                criarBotao('remover-produto', 'Remover', 'remover', item.id)
            );

            lista.append(linha);

        });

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

    function avisarFalhaDeConexao() {
        avisar('Não foi possível atualizar o carrinho. Confira sua internet e tente de novo.');
    }


    // ------------------------------------------------------
    // CLIQUES
    // ------------------------------------------------------

    function abrirCarrinho(abrir) {
        menu.classList.toggle('ativo', abrir);
        botaoCarrinho.setAttribute('aria-expanded', String(abrir));
    }

    // um só "ouvinte" para todos os botões "Adicionar" da página
    document.addEventListener('click', function (evento) {

        const botao = evento.target.closest('.botao-adicionar');

        if (!botao) {
            return;
        }

        baixarPrecos().then(function () {

            const id = botao.dataset.id;

            if (!Object.hasOwn(produtos, id)) {
                return;
            }

            mudarQuantidade(id, 1);
            avisar('Adicionado ao carrinho: ' + produtos[id][0]);

        }).catch(avisarFalhaDeConexao);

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
            'https://wa.me/' + config.whatsapp + '?text=' + encodeURIComponent(texto),
            '_blank',
            'noopener'
        );
    }

    // ------------------------------------------------------
    // PEDIDO: regras de entrega e pagamento
    //   Céu Azul até Medianeira: entrega pessoal (dinheiro, débito ou crédito)
    //   Outras cidades: Correios, sem frete, somente Pix
    // ------------------------------------------------------

    const formPedido = document.querySelector('#formPedido');
    const pagamentoLocal = document.querySelector('#pagamentoLocal');
    const avisoEntrega = document.querySelector('#avisoEntrega');

    const TEXTO_PESSOAL = 'Entrego pessoalmente. Você paga na entrega.';
    const TEXTO_CORREIOS = 'Envio pelos Correios, sem cobrar frete. Pagamento somente por Pix.';

    function entregaEscolhida() {
        return formPedido.elements.entrega.value;
    }

    function atualizarFormulario() {
        const pessoal = entregaEscolhida() === 'pessoal';
        pagamentoLocal.hidden = !pessoal;
        avisoEntrega.textContent = pessoal ? TEXTO_PESSOAL : TEXTO_CORREIOS;
    }

    function montarPedido(nome, cidade, entrega, pagamento) {

        const itens = carrinho.map(function (item) {
            return '• ' + item.quantidade + 'x ' + produtos[item.id][0] +
                ' - ' + reais(centavos(item));
        });

        const linhas = [
            'Olá! Gostaria de fazer este pedido na Bueno TEC:',
            '',
            itens.join('\n'),
            '',
            'Total: ' + reais(totalEmCentavos()),
            '',
            'Nome: ' + nome,
            'Cidade: ' + cidade
        ];

        if (entrega === 'pessoal') {
            linhas.push('Entrega: pessoal', 'Pagamento: ' + pagamento);
        } else {
            linhas.push('Entrega: Correios (sem frete)', 'Pagamento: Pix');
        }

        return linhas.join('\n');

    }

    botaoFinalizar.addEventListener('click', function () {

        if (carrinho.length === 0) {
            avisar('Seu carrinho está vazio.');
            return;
        }

        // confere os preços antes de abrir o pedido
        baixarPrecos().then(function () {

            if (carrinho.length === 0) {
                avisar('Os produtos do carrinho não estão mais à venda.');
                return;
            }

            botaoFinalizar.hidden = true;
            formPedido.hidden = false;
            atualizarFormulario();
            document.querySelector('#pedidoNome').focus();

        }).catch(avisarFalhaDeConexao);

    });

    formPedido.addEventListener('change', atualizarFormulario);

    formPedido.addEventListener('submit', function (evento) {

        evento.preventDefault();

        if (carrinho.length === 0 || !produtos) {
            avisar('Seu carrinho está vazio.');
            return;
        }

        abrirWhatsApp(montarPedido(
            document.querySelector('#pedidoNome').value.trim(),
            document.querySelector('#pedidoCidade').value.trim(),
            entregaEscolhida(),
            formPedido.elements.pagamento.value
        ));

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
    // SUGESTÕES NA BUSCA
    // Usa a mesma lista de nomes do carrinho (baixada só quando
    // a pessoa começa a digitar).
    // ------------------------------------------------------

    const campoBusca = document.querySelector('#campoBusca');

    function simplificar(texto) {
        return texto.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    }

    function palavrasDe(texto) {
        return simplificar(texto).split(/\s+/).filter(Boolean).map(function (p) {
            return p.length > 3 ? p.replace(/s$/, '') : p;
        });
    }

    if (campoBusca) {

        const caixa = criar('ul', 'sugestoes');
        let ativa = -1;

        caixa.id = 'sugestoesBusca';
        caixa.setAttribute('role', 'listbox');
        caixa.hidden = true;
        campoBusca.parentElement.append(caixa);
        campoBusca.setAttribute('aria-controls', 'sugestoesBusca');

        function fechar() {
            caixa.hidden = true;
            ativa = -1;
        }

        function marcar(indice) {
            const itens = caixa.children;
            ativa = (indice + itens.length) % itens.length;
            Array.from(itens).forEach(function (item, i) {
                item.classList.toggle('ativa', i === ativa);
                item.setAttribute('aria-selected', String(i === ativa));
            });
        }

        function mostrar() {

            const palavras = palavrasDe(campoBusca.value);

            caixa.replaceChildren();
            ativa = -1;

            if (!produtos || palavras.length === 0) {
                caixa.hidden = true;
                return;
            }

            Object.keys(produtos).filter(function (id) {
                const nome = simplificar(produtos[id][0]);
                return palavras.every(function (p) { return nome.includes(p); });
            }).slice(0, 6).forEach(function (id) {

                const item = criar('li', '', produtos[id][0]);

                item.setAttribute('role', 'option');
                item.dataset.id = id;
                caixa.append(item);

            });

            caixa.hidden = caixa.children.length === 0;

        }

        campoBusca.addEventListener('input', function () {
            baixarPrecos().then(mostrar).catch(fechar);
        });

        campoBusca.addEventListener('keydown', function (evento) {

            if (caixa.hidden) {
                return;
            }

            if (evento.key === 'ArrowDown') {
                evento.preventDefault();
                marcar(ativa + 1);
            } else if (evento.key === 'ArrowUp') {
                evento.preventDefault();
                marcar(ativa - 1);
            } else if (evento.key === 'Enter' && ativa >= 0) {
                evento.preventDefault();
                window.location.href = config.produto + caixa.children[ativa].dataset.id;
            } else if (evento.key === 'Escape') {
                fechar();
            }

        });

        // mousedown (e não click) para vencer o "perder o foco" do campo
        caixa.addEventListener('mousedown', function (evento) {

            const item = evento.target.closest('li');

            if (item) {
                evento.preventDefault();
                window.location.href = config.produto + item.dataset.id;
            }

        });

        document.addEventListener('click', function (evento) {
            if (!evento.composedPath().includes(campoBusca.parentElement)) {
                fechar();
            }
        });

    }


    // trocar a ordem da lista envia o formulário na hora
    // (o site não permite JavaScript escrito dentro do HTML)
    const campoOrdem = document.querySelector('#ordem');

    if (campoOrdem) {
        campoOrdem.addEventListener('change', function () {
            campoOrdem.form.submit();
        });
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

        if (carrinho.length > 0 && !produtos) {
            baixarPrecos().catch(avisarFalhaDeConexao);
        }

    }

    window.addEventListener('storage', recarregar);
    window.addEventListener('pageshow', recarregar);

    recarregar();

}());
