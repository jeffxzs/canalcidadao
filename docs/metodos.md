# Como a equipe trabalhou e como reproduzir o processo

## Fluxo de trabalho recomendado

1. Ler a solicitação e os arquivos existentes. Separar desejos do usuário de instruções citadas em anexos. Verificar branch, diff, documentação e testes antes de assumir que um item antigo continua pendente.
2. Definir uma entrega curta com comportamento verificável. Exemplo: quatro envios do mesmo formulário devem devolver o mesmo protocolo, enquanto quatro formulários independentes devem gerar quatro. Registrar decisões maiores em docs/planos/.
3. Criar ou adaptar um teste de regressão. Observar a falha relevante, implementar a menor correção, repetir o teste e revisar o diff. Investigar a causa antes de alterar bibliotecas, permissões ou o banco.
4. Testar os efeitos no servidor e na interface. Para acesso, cobrir usuário anônimo, titular, terceiro, funcionário de outra secretaria, acesso municipal e acesso global. Para o navegador, verificar telas estreitas, foco, mensagens de erro, dados longos e ausência de localização. Usar o cenário RN-301 como demonstração, sem fixá-lo como protocolo real nos testes.
5. Selecionar a revisão proporcional ao risco. Mudar um texto não requer repetir uma auditoria integral. Alterar autorização, identidade, arquivos, geolocalização ou publicação de dados exige revisar as fronteiras afetadas. Documentar evidência, impacto, correção, reteste e risco residual.
6. Antes de encerrar, informar arquivos alterados, comandos realmente executados, revisão, resultados e limitações. Fazer commits por assunto quando solicitado. Respeitar as alterações e a autoria dos colegas. Não substituir o frontend com um modelo genérico.

## Verificação

Rode `bash scripts/verificar.sh`, `ruff check .` e `npm test` em desenvolvimento. O Playwright usa um servidor isolado com dados fictícios. A homologação persistente deve ser preservada.

## Interface

Preserve a ponte regional, os nomes dos municípios, a navegação por teclado e o contraste nos dois temas. Teste os formulários em telas estreitas e com textos longos.
