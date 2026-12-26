# Conferência de acessibilidade do piloto

No Chromium isolado, o zoom foi ajustado com chrome.tabs.setZoom e confirmado em 2,0 por chrome.tabs.getZoom. Em janela de 1360 px, a largura interna passou a 680 px, com devicePixelRatio 2. Nas sete páginas públicas (início, login, cadastro, registro anônimo, consulta, transparência e privacidade), nos temas claro e escuro, a largura do documento foi igual à da janela e Tab seguido de Enter transferiu o foco ao conteúdo. Conferência visual do início feita nas duas cores.

O Playwright repete os testes de foco, largura e axe nas mesmas páginas em computador e celular simulados. O zoom nativo foi conferido separadamente. Esses testes não avaliam a experiência sonora de um leitor de tela.

A tabela administrativa tem controles de rolagem, foco e acesso à última coluna em computador e celular. A transparência passou de margens de 144 e 576 px para 360 px de cada lado em uma janela de 1360 px.

## Verificação humana pendente

- Rodar `npm test` para repetir Playwright e axe. A análise automática cobre apenas as regras e os estados exercitados.
- Em cada tema, usar Tab, Shift+Tab, Enter e Escape sem mouse. Percorrer registro, erros, comprovante, consulta, filtros e tabela até a data. Conferir foco visível e ausência de armadilhas.
- Com Orca no Fedora, conferir título, regiões, rótulos, erros, status e alternativas ao mapa. Usar dados fictícios.
- Repetir com zoom real de 200% e em celular. Conferir contraste de texto, foco, erros e botões em ambos os temas. Registrar navegador, leitor, rota, passos, resultado observado e esperado.

## Revisão de 26/12/2026

Na consulta por protocolo, o contraste do contorno de foco com o fundo era de aproximadamente 1,13 no tema claro e 1,24 no escuro. O contorno agora usa a cor principal do tema, com espessura de 3 px e afastamento de 2 px. Em computador e celular simulados, o Playwright exige contraste de pelo menos 3 para esse contorno, percorre campo e botão com Tab e Shift+Tab, envia um código inválido por Enter e verifica a associação do erro ao campo pela descrição acessível. O axe também examina esse estado.

O ensaio do Chromium a 200% foi repetido nas sete rotas em ambos os temas. Em 14 de 14 combinações, a largura do documento ficou em 680 pixels CSS para uma janela de 1360 pixels e o atalho de teclado moveu o foco ao conteúdo. O teste de descrição acessível não ouviu a fala do Orca. O ensaio em aparelho físico e a avaliação humana continuam pendentes.
