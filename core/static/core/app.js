(function () {
    'use strict';
    var CHAVE = 'cc-tema';
    var TEMAS = ['claro', 'escuro', 'sistema'];
    var raiz = document.documentElement;
    raiz.classList.add('js');
    function lerTema() {
        try {
            return localStorage.getItem(CHAVE);
        } catch (erro) {
            return null;
        }
    }

    function salvarTema(tema) {
        try {
            localStorage.setItem(CHAVE, tema);
        } catch (erro) {
        }
    }
    function aplicarTema(tema) {
        if (TEMAS.indexOf(tema) === -1) {
            tema = 'sistema';
        }
        raiz.setAttribute('data-theme', tema);
        return tema;
    }

    function marcarBotoes(tema) {
        var botoes = document.querySelectorAll('[data-tema]');
        for (var i = 0; i < botoes.length; i++) {
            botoes[i].setAttribute('aria-pressed', botoes[i].getAttribute('data-tema') === tema ? 'true' : 'false');
        }
    }
    var temaAtual = aplicarTema(lerTema());
    function copiarTexto(texto) {
        if (navigator.clipboard && window.isSecureContext) {
            return navigator.clipboard.writeText(texto);
        }
        return new Promise(function (resolver, rejeitar) {
            var campo = document.createElement('textarea');
            campo.value = texto;
            campo.setAttribute('readonly', '');
            campo.style.position = 'absolute';
            campo.style.left = '-9999px';
            document.body.appendChild(campo);
            campo.select();
            try {
                document.execCommand('copy') ? resolver() : rejeitar();
            } catch (erro) {
                rejeitar(erro);
            } finally {
                document.body.removeChild(campo);
            }
        });
    }

    document.addEventListener('DOMContentLoaded', function () {
    
        var imprimir = document.querySelector('[data-imprimir]');
        if (imprimir && typeof window.print === 'function') {
            imprimir.hidden = false;
            imprimir.addEventListener('click', function () { window.print(); });
        }
        marcarBotoes(temaAtual);
        document.addEventListener('click', function (evento) {
            var botaoTema = evento.target.closest('[data-tema]');
            if (botaoTema) {
                temaAtual = aplicarTema(botaoTema.getAttribute('data-tema'));
                salvarTema(temaAtual);
                marcarBotoes(temaAtual);
                return;
            }

            var botaoCopiar = evento.target.closest('[data-copiar]');
            if (botaoCopiar) {
                var rotulo = botaoCopiar.querySelector('[data-rotulo]') || botaoCopiar;
                var original = rotulo.textContent;
                copiarTexto(botaoCopiar.getAttribute('data-copiar')).then(function () {
                    rotulo.textContent = 'Copiado';
                }, function () {
                    rotulo.textContent = 'Não foi possível copiar';
                }).then(function () {
                    setTimeout(function () {
                        rotulo.textContent = original;
                    }, 2000);
                });
            }
        });
    });
})();