# CidadaOn 1.0 · decisão de liberação

**26/12/2026** — [Resultado da homologação acadêmica](homologacao-1.0.md). A liberação se limita a dados fictícios.

**Etapa 1 · 25/12/2026** — [Revisão do piloto acadêmico e 14 controles](revisao-piloto-academico.md). Os registros abaixo são históricos.

**Manter a homologação com dados fictícios. Adiar a abertura para denúncias reais.** O ensaio local passou. Ainda faltam evidências no servidor de destino e decisões do órgão responsável.
Guia de implantação e ensaio atualizado em [Operação do piloto público](operacao.md#piloto-público-com-postgresql). A matriz de auditoria e as medições de carga registram a rodada anterior ao merge do PR 10.

## Verificação local após o PR 10

Com Python 3.15.3 e PostgreSQL 18.3, a recuperação em outro cluster local passou com a origem desligada. Os totais coincidiram em 49 bairros, 300 denúncias, 225 históricos e 30 fotos. A prontidão e o CSS administrativo retornaram HTTP 200 pelo cliente Django. A conferência de totais não compara cada registro individualmente.

As suítes SQLite e PostgreSQL passaram com 146 aprovações e uma exclusão específica do motor por execução. Os 60 cenários Playwright passaram. Permanecem os avisos W005 e W021 e a necessidade de testar a recuperação em outra máquina.

## Critérios para abrir o piloto


1. **Gestão e privacidade** devem aprovar finalidades, acesso, retenção, descarte, atendimento de direitos e resposta a incidentes. Registrar quem pode consultar cada município e secretaria.
2. **Operações** deve configurar o domínio, TLS, segredos, PostgreSQL e e-mail institucional, comprovar a entrega, habilitar monitoramento e demonstrar a recuperação em outro servidor.
3. **Engenharia e secretaria piloto** devem repetir testes de capacidade na infraestrutura final, conferir permissões com contas institucionais e simular o atendimento completo, incluindo retorno à versão anterior.

## Escopo e limites

25/12/2026, relógio local do Fedora. Partida na main limpa em f9d3d9f. Revisão e correções em fix/validacao-1-0, código 2400061. Clone superficial com 55 commits visíveis na base. Desde be2bc67, o PR 9 incluiu a homologação local, tarefas de acompanhamento e documentação. A revisão antiga de 6ede827 e o ensaio histórico de dezembro não representam esta versão.

Revisão defensiva orientada pela matriz do projeto e pelas referências locais Cloudflare sobre modelo de ameaças, autenticação, padrões de framework, implantação, cadeia de entrega, isolamento, disponibilidade, navegador e validação. Foram usados testes funcionais e diagnósticos locais. Não houve teste de intrusão, análise integral de dependências, certificação jurídica ou acesso à produção.

A aplicação core usa Django 6.1.2, Pillow 13.0.0, 16 migrações, Admin, templates, JavaScript e Leaflet. O navegador envia dados ao Django, que grava no SQLite de desenvolvimento ou no PostgreSQL 18.3 do ensaio. Relato, endereço, coordenadas, foto e dados de conta podem identificar pessoas. Protocolo e links de recuperação devem ficar privados. O provedor cartográfico recebe IP e região ao abrir o mapa. A busca de CEP aciona a BrasilAPI. O correio local apenas captura mensagens.

## Acesso esperado

| Papel | Leitura e propriedade | Escrita e administração |
|---|---|---|
| Visitante | Status anônimo por protocolo e totais públicos | Registro anônimo, avaliação e reabertura elegíveis com protocolo |
| Cidadão conectado | Próprios registros identificados, avisos e fotos de resolução autorizadas | Pode também enviar sem vínculo. Sem gestão de terceiros |
| Atendente de consulta | Somente abrangência concedida. Foto, mapa e exportação exigem autorizações específicas | Consulta não concede alteração, exclusão ou administração |
| Atendente de atualização | Mesmo recorte, com acesso ao histórico da operação permitida | Status com justificativa. Atribuição e encaminhamento têm permissões distintas |
| Administrador | Abrangência global e permissões por operação. Superusuário possui todos os privilégios | Alterar e excluir dependem das permissões do modelo. Administrar contas exige autorização própria |

## Matriz dos 14 controles

P0 exige decisão antes de dados reais. P1 deve ser verificado na preparação do piloto. A prioridade considera o impacto da falta de evidência externa.

| Controle | Situação e evidência | Consequência | Responsável, ação e aceite |
|---|---|---|---|
| 08 Anonimato | parcial · core/test_contas.py:46, core/tests.py:221 e core/views.py:233. Consulta por POST, sem protocolo na URL e sem cache. Mostra status e ações elegíveis | Quem conhece o código pode agir. Foto e localização podem identificar o autor | P0 Privacidade · aprovar aviso, tratamento de metadados e registros externos sem protocolo |
| 14 Banco e fotos | parcial · core/forms.py:174 em diante, core/tests.py:97 e scripts/homologacao_local.py:47. JPEG/PNG regravados, teste de remoção de metadado e restauração local | Perda do disco afeta cópias locais. Regravar não oculta rostos | P0 Operações · restaurar cópia externa cifrada e conferir anexos, acessos, tempos e descarte |
| 03 Configuração | parcial · canalcidadao/production.py:28–46 e core/test_logs.py:22–34. Segredo e domínios explícitos, cookies seguros e logs restritos | Ambiente final desconhecido | P0 Operações · validar TLS, logs, rotação de chave e revogação de sessões no destino |
| 01 Gestão | parcial · core/admin.py:128–175, core/views.py:250 e core/test_contas.py:121. O servidor verifica permissões além dos menus | Grupos reais mal atribuídos podem ampliar acesso | P0 Gestão · aprovar matriz nominal e conferir menus, downloads, alteração, exclusão e contas em cada papel |
| 02 Propriedade | coberto no cenário testado · core/test_area_cidadao.py:38–53, core/test_escopo.py:28–65, core/test_retorno.py:40–55 | Exposição entre perfis ou municípios | P0 Equipe · repetir com dois titulares e operadores de municípios distintos, sem dados cruzados |
| 10 Login | parcial · core/views.py:38, core/test_identidade.py:56–88 e core/test_senhas.py:31–71. Sessão ao fechar ou prazo padrão, CSRF, revogação e TOTP | Recuperação real e suporte ao segundo fator dependem da operação | P0 TI · testar perda do dispositivo e recuperação pelo canal institucional |
| 13 Repositório | parcial · .gitignore e triagem histórica abaixo | Histórico anterior e credenciais externas não avaliados | P0 Mantenedores · conferir histórico completo, dependências, permissões da CI e segredos do servidor |
| 05 Limites | parcial · canalcidadao/common.py:95, core/tests.py:84–109, core/test_area_cidadao.py:75. Relato até 5.000, endereço 255, foto até 5 MiB e 16 MP, paginação, proxy 8 MB | Cota local por processo e IP compartilhado podem afetar demanda | P0 Infraestrutura · aprovar pico, latência e taxa de erros no destino, inclusive com fotos |
| 11 Integrações | parcial · core/test_alertas.py:58–66, core/test_mapas.py:22–77, core/admin.py:265. Notificação de status sem justificativa interna | Privacidade e disponibilidade dependem de terceiros | P0 Gestão · validar destinatários, entrega externa, GPS opcional, endereço manual e provedores |
| 06 Atendimento | parcial · core/admin.py:245–280, core/forms.py:257 em diante, core/tests.py:226–259. Status conhecido e diferente, justificativa, operador, horário e histórico em transação | Etapa diferente não comprova sequência municipal obrigatória | P1 Secretaria · aprovar transições e critérios de encerramento e reabertura |
| 07 Concorrência | parcial · scripts/ensaio_operacional.py:108, core/tests.py:55 e 97. Idempotência do mesmo formulário e foto | Disputas simultâneas de status e avisos não foram medidas sob carga | P1 Engenharia · comprovar uma mudança, um histórico e um aviso por ação confirmada |
| 09 Cadastro | coberto no cenário testado · core/views.py:47–118 e core/test_contas.py:65–88. Senha processada pelo Django, código, duplicidade e desativação | Conta inativa não deve operar | P1 TI · conferir desativação e revisão periódica de privilégios no piloto |
| 04 Registro | coberto no cenário testado · core/forms.py:132–174, core/views.py:151–179, core/tests.py:34. Titular e modalidade pelo fluxo, protocolo assinado no formulário, prioridade normal e status inicial no servidor | Integridade da fila | P1 Engenharia · manter testes de campos e reversão em falha |
| 12 Conteúdo | parcial · core/relatorios.py:55–97, core/static/core/mapa.js:15 e core/test_dashboard.py:73. Texto no DOM, tratamento de células CSV e escape de PDF | Diferentes leitores podem interpretar conteúdo de maneiras distintas | P1 QA · conferir documentos e mapas com nomes longos e caracteres especiais nos leitores usados pela equipe |

## Evidências e resultados

- O diagnóstico inicial reproduziu três falhas de requisito em testes locais. Agora o relato tem limite explícito de 5.000 caracteres e cada pedido aceita até um arquivo. Mantiveram-se as fotos opcionais. A resposta 400 orienta o usuário. Os limites de texto e quantidade são decisões técnicas desta rodada.
- O monitor passou a conferir também o arquivo da cópia, rejeitando ausência, link, arquivo vazio ou marcador inválido. Uma falha de cópia sinaliza pendência e agenda nova tentativa em cinco minutos. O teste simula falha de escrita. O monitor não comprova a integridade contínua dos bytes.
- O ensaio isolado disputava a porta 18443 com a homologação. Foi movido para 18444 e repetido com sucesso. O serviço original respondeu à prontidão por HTTPS e permaneceu rodando com a versão anterior. A versão corrigida foi exercitada separadamente.
- scripts/verificar.sh passou com 144 testes SQLite. A suíte PostgreSQL descartável passou em 143, com um teste exclusivo da cópia física SQLite ignorado. npm test passou em 60 cenários desktop e móvel, com axe nos fluxos cobertos. Sem migração pendente de geração. Os avisos W005 e W021 exigem decisão sobre subdomínios e preload após definição do domínio.
- scripts/homologar.sh e scripts/testar_proxy.sh passaram. HTTPS, estáticos, STARTTLS, entrega local, cotas distintas e substituição do cabeçalho foram verificados. SQLite e PostgreSQL sintéticos restauraram 300 denúncias, 225 históricos e 30 anexos em ambiente local. O PostgreSQL foi restaurado em outra base do mesmo cluster. Não houve recuperação externa.
- Foram examinados nomes de arquivos do histórico acessível e 497 objetos de texto entre 504 blobs antes das alterações. Nenhuma ocorrência nos padrões limitados de abertura de chaves privadas, tokens GitHub, IDs AWS e URLs PostgreSQL com credenciais. Arquivos binários, versões anteriores ao clone e registros externos ficam fora da conclusão. Ampliadas exclusões para chaves, certificados, mensagens, dumps e arquivos parciais. pip check e npm ls verificam consistência, sem atestar ausência de vulnerabilidades.

## Carga após as correções

Cada banco começou com 10.000 denúncias, 7.500 históricos e 1.000 anexos sintéticos. Medidas em milissegundos com uma chamada de aquecimento e 20 amostras por rota. Os dois ensaios finais compartilharam a máquina. Variação de carga local impede classificar um motor como mais rápido.

| Operação | SQLite mediana | SQLite p95 | PostgreSQL mediana | PostgreSQL p95 |
|---|---:|---:|---:|---:|
| Painel | 151,2 | 203,7 | 193,2 | 260,3 |
| CSV | 136,6 | 168,0 | 148,6 | 207,9 |
| PDF | 193,6 | 237,4 | 173,0 | 316,4 |

SQLite usou `python -m scripts.ensaio_operacional --total 10000 --amostras 20 --rodadas 100`. PostgreSQL usou as mesmas funções popular, medir e concorrencia em cluster temporário via socket, com migrações e sessão sintética. Em cada motor, 100 rodadas com quatro formulários distintos e quatro reenvios do mesmo formulário deram 800 envios e 500 protocolos. O cliente Django não inclui rede, renderização ou limitação por IP nesse teste.

Em outro ensaio, Caddy, Gunicorn e PostgreSQL isolados com 300 registros responderam 100 de 100 GETs com HTTP 200 em 1,62 s. Quatro clientes alternaram início, transparência, registro e consulta. TLS local verificado, mediana 56,7 ms e p95 142,2 ms. A amostra curta não determina capacidade sustentada ou número de usuários simultâneos em produção.

## Próxima decisão

Atualizar a homologação em janela controlada, repetir as verificações no destino e registrar aceite técnico e institucional antes de um piloto limitado. Proteger a versão anterior e a base compatível para retorno. A equipe deve decidir prazo de guarda por tipo de dado, acesso a fotos, política de transições, cotas compartilhadas e objetivos de recuperação. A publicação pública e o uso de relatos reais continuam pendentes.
