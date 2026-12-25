# Conferência de acessibilidade do piloto

No Chromium automatizado, início, entrada, cadastro, registro anônimo, consulta, transparência e privacidade ocuparam 680 px de largura com janela de 680 × 400 nos temas claro e escuro, sem rolagem horizontal na raiz. Essa largura simula o espaço disponível em 1360 × 800 com ampliação de 200%. Não substitui o zoom real.

Na entrada, aguardar o foco automático e pressionar Tab levou à senha nos dois temas. Conferir com leitor de tela se o contexto do formulário é anunciado e se o atalho para conteúdo continua fácil de encontrar. Nas demais páginas o primeiro Tab chegou a #conteudo na sondagem inicial.

Com 1360 px, a tabela administrativa mediu 1210 px para um contêiner de 1008 px. A regra de quebra permite dividir palavras em qualquer ponto. Na transparência, o bloco de 640 px teve margens de 144 e 576 px. Ajustes visuais aguardam decisão.

## Verificação humana pendente

- Rodar `npm test` para repetir Playwright e axe. A análise automática cobre apenas as regras e os estados exercitados.
- Em cada tema, usar Tab, Shift+Tab, Enter e Escape sem mouse. Percorrer registro, erros, comprovante, consulta, filtros e tabela até a data. Conferir foco visível e ausência de armadilhas.
- Com Orca no Fedora, conferir título, regiões, rótulos, erros, status e alternativas ao mapa. Usar dados fictícios.
- Repetir com zoom real de 200% e em celular. Conferir contraste de texto, foco, erros e botões em ambos os temas. Registrar navegador, leitor, rota, passos, resultado observado e esperado.
