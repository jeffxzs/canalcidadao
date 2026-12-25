# Conferência de acessibilidade do piloto

No Chromium automatizado, início, entrada, cadastro, registro anônimo, consulta, transparência e privacidade ocuparam 680 px de largura com janela de 680 × 400 nos temas claro e escuro, sem rolagem horizontal na raiz. Essa largura simula o espaço disponível em 1360 × 800 com ampliação de 200%. Não substitui o zoom real.

O foco automático do login levava o primeiro Tab à senha. Após a correção, o primeiro Tab chegou ao atalho #conteudo nas sete páginas, em ambos os temas. A suíte também confirma que Enter transfere o foco ao conteúdo da entrada.

A tabela administrativa tem controles de rolagem, foco e acesso à última coluna em computador e celular. A transparência passou de margens de 144 e 576 px para 360 px de cada lado em uma janela de 1360 px.

## Verificação humana pendente

- Rodar `npm test` para repetir Playwright e axe. A análise automática cobre apenas as regras e os estados exercitados.
- Em cada tema, usar Tab, Shift+Tab, Enter e Escape sem mouse. Percorrer registro, erros, comprovante, consulta, filtros e tabela até a data. Conferir foco visível e ausência de armadilhas.
- Com Orca no Fedora, conferir título, regiões, rótulos, erros, status e alternativas ao mapa. Usar dados fictícios.
- Repetir com zoom real de 200% e em celular. Conferir contraste de texto, foco, erros e botões em ambos os temas. Registrar navegador, leitor, rota, passos, resultado observado e esperado.
