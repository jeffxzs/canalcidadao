# Piloto público acadêmico

Use a pasta `piloto/` em um endereço separado do Django. Não exige conta, banco, API, mapas, correio ou instalação do Pillow. O visitante escolhe exemplos, simula o atendimento e acompanha o protocolo na mesma página. Ao reiniciar ou recarregar, voltam os três casos iniciais. Abas independentes não sincronizam. O tema é a única preferência persistida pela aplicação. O piloto não lê nem remove dados de sessões de versões antigas.

## Conferir localmente

Na raiz do repositório, execute `python -m http.server 8080 --bind 127.0.0.1 --directory piloto` e abra [a página local](http://127.0.0.1:8080/). Use Ctrl+C para encerrar.

1. Escolha Natal, Pavimentação e um endereço de exemplo. Registre e confira RN-004.
2. Simule o atendimento, inicie a análise e marque como resolvida. Em Indicadores, Natal deve mostrar 2 de 2.
3. Volte ao início, consulte RN-004 e avalie. Recarregue e confira que a equipe voltou a ter três casos.
4. Na aba Rede, confira que os cliques não enviam formulários e não há chamadas ao Django ou a provedores de mapas. Execute também `npm test -- piloto.spec.js` com o ambiente de testes do projeto ativo.

## Preparar uma entrega

Com as mudanças do piloto já registradas, execute `python scripts/pacote_piloto.py ../cidadaon-piloto.zip`. Escolha um nome novo a cada entrega. Guarde o commit, o SHA-256 e o ZIP anterior para poder voltar à versão anterior. Confira o conteúdo com `python -m zipfile -l ../cidadaon-piloto.zip`. Devem existir apenas index.html, app.js, demo.js e style.css na raiz.

Quando houver autorização, publique somente os quatro arquivos extraídos em hospedagem estática HTTPS, sem scripts injetados ou analytics. Não publique a raiz do projeto. Verifique a política da hospedagem para IP e logs de acesso. Repita o roteiro em janela privada no endereço definitivo antes de divulgar o QR Code. Se houver falha, retire a divulgação e restaure o pacote anterior verificado.

A versão hospedada pode divergir da local até nova publicação. O piloto não habilita o recebimento de denúncias reais.
