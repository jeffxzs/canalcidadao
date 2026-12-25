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
    
        var anexo = document.querySelector('.relato .anexo');
        if (anexo) {
            var foto = anexo.querySelector('input[type=file]');
            var nome = anexo.querySelector('[data-arquivo]');
            var remover = anexo.querySelector('[data-remover-foto]');
            var escolher = anexo.querySelector('.anexo__escolher span');
            function atualizarFoto() {
                var arquivo = foto.files[0];
                nome.textContent = arquivo ? arquivo.name : 'Nenhuma foto selecionada';
                remover.hidden = !arquivo;
                escolher.textContent = arquivo ? 'Trocar foto' : 'Escolher foto';
            }
            foto.addEventListener('change', atualizarFoto);
            remover.addEventListener('click', function () {
                foto.value = '';
                atualizarFoto();
                foto.focus();
            });
            atualizarFoto();
            escolher.hidden = false;
            anexo.classList.add('anexo--ativo');
        }
        document.querySelectorAll('.auth #id_password, .auth #id_password1, .auth #id_password2').forEach(function (campo) {
            var linha = document.createElement('span');
            var alternar = document.createElement('button');
            linha.className = 'senha';
            campo.before(linha);
            linha.append(campo, alternar);
            alternar.type = 'button';
            alternar.setAttribute('aria-controls', campo.id);
            function atualizar() {
                var oculta = campo.type === 'password';
                alternar.textContent = oculta ? 'Mostrar' : 'Ocultar';
                alternar.setAttribute('aria-label', alternar.textContent +
                    (campo.id === 'id_password2' ? ' confirmação de senha' : ' senha'));
            }
            atualizar();
            alternar.addEventListener('click', function () {
                campo.type = campo.type === 'password' ? 'text' : 'password';
                atualizar();
            });
            window.addEventListener('pagehide', function () {
                campo.type = 'password';
                atualizar();
            });
        });
        const reenviar = document.querySelector('[data-espera]');
        if (reenviar && Number(reenviar.dataset.espera) > 0) {
            const prazo = document.getElementById('prazo-reenvio');
            const fim = Date.now() + Number(reenviar.dataset.espera) * 1000;
            reenviar.disabled = true;
            const intervalo = setInterval(() => {
                const segundos = Math.ceil((fim - Date.now()) / 1000);
                if (segundos > 0) {
                    prazo.textContent = 'Aguarde ' + segundos + ' s.';
                    return;
                }
                clearInterval(intervalo);
                reenviar.disabled = false;
                prazo.textContent = 'Disponível agora.';
            }, 1000);
        }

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