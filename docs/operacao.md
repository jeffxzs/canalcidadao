# Operação do CidadaOn

Para o ambiente acadêmico no Fedora, consulte o [servidor local](servidor-local.md).

As rotinas são opcionais. Use dados sintéticos e caixas institucionais de teste na homologação. Os horários e caminhos abaixo são sugestões para Linux com systemd. Nenhum serviço é instalado pelo Django.

## Cópia e restauração

Execute os comandos na raiz da aplicação, com o ambiente virtual ativo. Prepare uma pasta privada e exclusiva, pertencente ao usuário do serviço, com modo 0700 em um volume protegido. O banco de origem deve ficar fora dela. O sistema de arquivos precisa suportar links físicos e travas locais. Reserve espaço para pelo menos duas cópias temporárias além do acervo. Não exponha o volume pela web.

```bash
python -m scripts.backup_verificado "$DJANGO_DB_PATH" "$CIDADAON_BACKUPS"
python -m scripts.verificar_backup "$CIDADAON_BACKUPS" --horas 26
```

A primeira rotina copia o SQLite, valida integridade e referências, restaura a cópia em outra base descartável e repete as verificações. Só então publica um arquivo privado com data UTC. A trava na pasta evita duas publicações simultâneas. Os anexos binários gravados no SQLite acompanham a base. Arquivos externos referenciados por caminho, configurações e chaves exigem proteção separada.

Sem a opção `--manter`, nenhuma cópia antiga é removida. Após aprovação da política de retenção, a opção aceita pelo menos duas cópias. A exclusão alcança arquivos regulares anteriores com o padrão reservado `cidadaon-AAAAMMDDThhmmssffffffZ.sqlite3` na pasta dedicada. Não misture bancos, ambientes ou arquivos manuais nesse diretório. Não há criptografia própria. Use volume cifrado e outra cópia protegida em destino independente. Configure monitoramento de espaço livre.

A segunda rotina lê o arquivo mais recente e reprova ausência, permissões abertas, data futura, atraso, corrupção ou referência inválida. A janela padrão é 26 horas. Monitore a saída diferente de zero e a ausência de execução no sistema externo de operações. O painel público de saúde não divulga o estado das cópias.

### Exercício de recuperação

1. Escolha uma cópia íntegra e um caminho novo em uma pasta privada isolada. Desabilite envios no ambiente de recuperação. Nunca sobrescreva a base em uso.
2. Execute `python scripts/copia_sqlite.py "$COPIA" "$RESTAURADO"` e depois `DJANGO_SETTINGS_MODULE=canalcidadao.production DJANGO_DB_PATH="$RESTAURADO" python manage.py migrate --check` sob as configurações de homologação compatíveis com a versão restaurada.
3. Confira prontidão, contagens, histórico e leitura de um anexo sintético. Registre horário da cópia, tempo de recuperação e perda máxima observada. Trate dados restaurados com o mesmo sigilo da origem.
4. Antes de uma troca real, interrompa gravações e temporizadores, preserve a base anterior, valide o ponto de recuperação e reconcilie os envios já aceitos pelo provedor após o snapshot. Uma restauração também reverte o controle diário de envios.

## Avisos diários da equipe

Faça backup e aplique `python manage.py migrate` no ambiente escolhido. A migração 0016 cria a tabela de reservas diárias. Nenhuma conta é inscrita automaticamente.

Configure o ambiente de [produção](../README.md) e acrescente a variável abaixo ao arquivo privado de ambiente da aplicação. Os exemplos são fictícios. A chave é o ID da conta de autenticação Django, não o ID do perfil cidadão. Use uma caixa institucional diferente por conta.

```sh
CIDADAON_ALERTAS='{"42":"equipe@example.invalid"}'
```

Execute primeiro em homologação com as variáveis carregadas no processo.

```bash
python manage.py migrate --check
python manage.py alertas_prazo
python manage.py verificar_smtp
```

A simulação conta destinatários com pendências sem reservar o dia nem enviar. O teste de SMTP conecta ao servidor configurado com TLS, autentica quando configurado e encerra a conexão sem transmitir mensagem. A entrega precisa ser conferida separadamente com caixa autorizada. O transporte de console do desenvolvimento não permite disparar os resumos.

Somente com autorização para enviar, execute `python manage.py alertas_prazo --enviar`. A rotina exige equipe ativa, endereço idêntico ao cadastro, dispositivo TOTP confirmado e permissão de leitura ou edição de denúncias. A abrangência é a mesma da lista administrativa. Escopo vazio ou fila sem pendências não gera e-mail. Os totais são de casos abertos vencidos, a vencer em até 24 horas e sem encaminhamento. O destinatário não recebe descrições, fotos, links privados ou protocolos. Os avisos dos cidadãos no portal permanecem separados.

O comando informa totais de previstos, aceitos pelo transporte, repetidos, sem alertas, bloqueados e incertos. Configuração malformada interrompe a execução antes de enviar. A revogação de uma conta bloqueia seu envio e sinaliza falha ao final, permitindo processar as demais. Para suspender avisos de uma pessoa, remova o par da configuração. Revogue também o vínculo administrativo quando couber.

A reserva única vale por conta e dia local. Se o processo cair entre a reserva e a confirmação, ou o SMTP falhar, o registro fica sem `aceito_em`. Execuções posteriores no mesmo dia não repetem a tentativa. Confira o provedor e informe a equipe por canal aprovado se necessário. O próximo dia gera um resumo atualizado. A aceitação SMTP não comprova entrega. O registro guarda conta, dia e horários, sem cópia do conteúdo. A política institucional deve definir a retenção desses registros.

## Agendamento opcional no Fedora

Modelos em [deploy/systemd](../deploy/systemd). O serviço usa conta de sistema dedicada `cidadaon`, aplicação em `/opt/cidadaon`, Python em `/opt/cidadaon/.venv/bin/python`, SQLite em `/var/lib/cidadaon` e cópias em `/var/backups/cidadaon`. Ajuste caminhos, permissões, montagem e política SELinux no destino. Restrinja os arquivos de ambiente ao administrador do sistema, com modo 0600.

- `/etc/cidadaon/backup.env` contém apenas `DJANGO_DB_PATH=/var/lib/cidadaon/db.sqlite3` e `CIDADAON_BACKUPS=/var/backups/cidadaon`, uma variável por linha.
- `/etc/cidadaon/aplicacao.env` contém a configuração de produção e os destinatários aprovados. O caminho do banco deve coincidir com o da rotina de backup.

Após validar manualmente as rotinas e revisar as unidades, um administrador pode instalar os modelos e habilitar somente as rotinas aprovadas. Os timers usam America/Fortaleza e recuperam execuções perdidas ao iniciar. A verificação das 05h pode sinalizar atraso após indisponibilidade prolongada. Confirme a nova cópia antes de encerrar o incidente.

```bash
systemd-analyze verify deploy/systemd/*
sudo install -m 0644 deploy/systemd/* /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now cidadaon-backup.timer cidadaon-conferir.timer
systemctl list-timers 'cidadaon-*'
```

O backup roda às 02h e a conferência às 05h. Habilitar `cidadaon-alertas.timer` separadamente com `sudo systemctl enable --now cidadaon-alertas.timer` autoriza disparos às 07h e pode executar imediatamente após perda do horário. Monitore `systemctl --failed` e o diário das unidades em canal privado. Para suspender, use `sudo systemctl disable --now cidadaon-alertas.timer cidadaon-backup.timer cidadaon-conferir.timer`. Verifique serviços já em andamento antes de qualquer intervenção.

## Ensaio repetível

```bash
python -m scripts.ensaio_operacional --total 10000 --amostras 20 --rodadas 100
```

O processo configura seu próprio SQLite temporário e usa o cliente de teste Django. Cria casos nos três municípios, três secretarias, históricos, pequenos JPEGs sintéticos e prazos. Faz um aquecimento por rota, mede mediana e percentil 95, confere indicadores e o total do CSV, verifica a assinatura PDF e executa grupos de quatro envios independentes e quatro reenvios do mesmo formulário. Cada rodada deve produzir cinco protocolos. Depois ensaia backup e recuperação.

O cenário desabilita os limites por IP, simula sessão de equipe e não mede rede, TLS, renderização, entrega real, fotos grandes ou carga distribuída. O pipeline roda uma versão pequena para validar o funcionamento, sem exigir meta de latência dependente da máquina.

## Registros de aplicação

Os canais Django de servidor, requisição, segurança e autenticação usam um formato restrito com data, gravidade, canal, código HTTP, nome estático da rota e classe de exceção quando disponíveis. O formato omite argumentos, caminho, termo de busca, mensagem da exceção e pilha de chamadas. Isso reduz o contexto de diagnóstico. Reproduza falhas com dados sintéticos em ambiente isolado. Se houver alertas que dependiam de mensagens completas ou do envio automático de erros desses canais, configure o monitoramento do novo formato antes do piloto.

Configure também a camada que recebe tráfego e o provedor de observabilidade. Evite guardar URLs de recuperação, parâmetros, cookies, cabeçalhos de autorização e corpos das requisições. O formato do Django não afeta esses serviços ou registros antigos. O backend de e-mail do desenvolvimento imprime o conteúdo da correspondência no console e deve receber somente dados fictícios.

## Permissões do banco no servidor

Execute `python manage.py check --deploy` com a conta de serviço, o ambiente de produção carregado e o volume da base montado. Rode antes e depois da migração. O arquivo pode estar ausente antes da criação. Use `umask 0077` ao criar o banco e configure a mesma máscara no processo web. A verificação não altera arquivos.

| Código | Ação |
| --- | --- |
| cidadaon.E001 | Verificar se o banco é arquivo regular com leitura e escrita, sem link simbólico. |
| cidadaon.E002 | Disponibilizar uma pasta gravável e acessível para o banco e os arquivos de transação. |
| cidadaon.E003 | Conferir montagem, acesso e disponibilidade do volume. |
| cidadaon.W001 | Revisar as permissões da pasta dedicada. O modo recomendado é 0700. |
| cidadaon.W002 | Revisar a propriedade e as permissões do arquivo. O modo recomendado é 0600. |

Os avisos de modo não comprovam acesso indevido. Revise também diretórios superiores, ACLs, contexto SELinux e proteção do volume. Não aplique mudanças recursivas em diretórios compartilhados.

## Homologação local com HTTPS e correio de teste

Em Linux, com Python, OpenSSL, curl e as portas locais 15879 e 18444 livres, use um ambiente virtual descartável na raiz:

```bash
python3 -m venv .venv-ensaio
source .venv-ensaio/bin/activate
python -m pip install -r deploy/requirements-ensaio.txt
python -m pip check
bash scripts/homologar.sh
```

O script usa um diretório temporário protegido e substitui as configurações de banco e correio. Cria 300 denúncias sintéticas, publica uma cópia no diretório temporário, verifica a integridade e a idade e restaura em outro arquivo. A aplicação lê o arquivo recuperado. A conferência exige 300 denúncias, 225 alterações de situação e 30 anexos. O ensaio não acessa o banco de desenvolvimento ou uma caixa real.

O servidor SMTP temporário exige STARTTLS. O primeiro diagnóstico abre e fecha a conexão sem entrega. O segundo precisa entregar uma única mensagem à caixa em memória. O Gunicorn responde apenas em loopback com um certificado temporário verificado pelo curl. O teste exige HTTP 200 na página inicial, nas rotas de saúde e em dois recursos estáticos. O script encerra os serviços e remove os dados temporários ao sair. A automação de qualidade inclui este ensaio.

Para homologar um provedor externo, configure as variáveis SMTP descritas no README em ambiente privado. Execute primeiro `python manage.py verificar_smtp`. Só com uma caixa autorizada, defina `CIDADAON_EMAIL_TESTE` e execute `python manage.py verificar_smtp --enviar-teste`. A mensagem tem assunto “CidadaOn | Teste de entrega” e não contém informações sobre denúncias. Confirme o recebimento com o titular antes de habilitar avisos. A confirmação SMTP sozinha não comprova a chegada à caixa.

## Servidor de homologação municipal

O arranjo proposto usa Linux, systemd, Gunicorn com um processo e quatro threads, WhiteNoise para arquivos estáticos e Caddy como proxy HTTPS. Use servidor com armazenamento persistente. Por padrão, o Django usa SQLite. Para PostgreSQL, consulte as instruções abaixo. Não compartilhe o arquivo entre réplicas.

1. Instale o código em /opt/cidadaon e crie o ambiente .venv nesse diretório. Instale `python -m pip install -r deploy/requirements.txt`. O usuário de serviço cidadaon deve ler o código e escrever somente nos diretórios de dados necessários. Mantenha o diretório /var/lib/cidadaon privado (0700).
2. Configure /etc/cidadaon/aplicacao.env conforme o README, restrito ao administrador. Use um segredo próprio, domínio exato, e-mail institucional de teste e banco em /var/lib/cidadaon. O serviço seleciona canalcidadao.homologacao. Não sobrescreva essa variável no arquivo. Habilite DJANGO_TRUST_PROXY=1 somente atrás do proxy controlado. Restrinja o acesso direto à porta 8010.
3. Antes da atualização, recupere uma cópia em ambiente separado. Com a configuração carregada e umask 0077, rode `python manage.py migrate` como usuário do serviço e `python manage.py check --deploy`. Na preparação da versão, execute `python manage.py collectstatic --noinput` com permissão de escrita em staticfiles. Deixe os arquivos legíveis pelo serviço. Confira o relatório de `python manage.py verificar_triagem`.
4. Revise deploy/systemd/cidadaon-web.service e deploy/Caddyfile. Defina CIDADAON_DOMINIO para o processo do Caddy, valide o arquivo com `caddy validate --config deploy/Caddyfile --adapter caddyfile` e confira a unidade com `systemd-analyze verify deploy/systemd/cidadaon-web.service` no servidor preparado. Valide DNS, certificados, permissões SELinux, limite de upload e sanitização de logs antes de liberar o acesso.
5. Teste /saude/, /saude/prontidao/, CSS, cadastro, recuperação, segundo fator e acesso de contas de municípios distintos. Valide a separação das cotas conforme o ensaio do proxy local.
6. Configure os agendamentos e uma cópia protegida fora do servidor. Restaure em máquina separada. Em falha, suspenda as escritas e retorne à versão anterior com uma base compatível verificada, preservando o arquivo original. Registre o tempo de recuperação e confira as diferenças antes de reabrir.

O ensaio local não instala o serviço, não configura domínio nem valida o provedor externo. Não reutilize o certificado temporário.

## Privacidade e liberação

Antes de atualizar o serviço web e a rotina de alertas, configure no ambiente de ambos os valores públicos obrigatórios `CIDADAON_RESPONSAVEL`, `CIDADAON_CONTATO` e `CIDADAON_RETENCAO`. O perfil de produção e o de homologação recusam valores ausentes e e-mail inválido. Em desenvolvimento, o aviso identifica o ambiente de testes. Nunca coloque segredos nesses campos.

1. O órgão responsável aprova finalidades, destinatários, canal de atendimento, prazos para registros, anexos, logs e cópias. Registre a decisão, o responsável e a data da próxima revisão. O aviso publicado em `/privacidade/` informa os critérios. A configuração não executa exclusões.
2. Confira os links no cadastro e na denúncia. Faça uma denúncia anônima autenticado com uma conta de teste. Confira a ausência de vínculo na área do cidadão e a consulta por protocolo. O protocolo também permite avaliação e pedido de reabertura nas etapas previstas. Trate-o como informação confidencial.
3. Confira o acesso de dois operadores de municípios diferentes, inclusive às fotos e aos relatórios. Valide a triagem com cada secretaria. Confirme a ausência de CPF nos formulários e revise os privilégios globais. O cadastro público pede nome e e-mail, além da senha.
4. Teste o preenchimento manual sem GPS ou mapa. Verifique com o órgão os provedores de CEP, mapas, hospedagem e correio. Confira os registros do proxy e da infraestrutura para evitar guardar protocolos, tokens, formulários e imagens.
5. Em incidente, restrinja o fluxo afetado, preserve as evidências com acesso limitado, acione os responsáveis técnico e institucional e registre datas, impacto, mitigação e decisões de comunicação. Revalide permissões e recuperação antes de reabrir.
6. Só inicie o piloto após aprovar essas decisões, testar entrega e recuperação de e-mail, monitorar a prontidão e demonstrar a restauração externa. Cadastre dados reais em base separada da demonstração.

## Proxy local

Use o [Caddyfile](../deploy/Caddyfile) com Caddy como primeiro ponto de entrada e Gunicorn ouvindo somente em 127.0.0.1:8010. Restrinja o acesso local a processos confiáveis. Ative `DJANGO_TRUST_PROXY=1` depois de publicar a configuração. O proxy substitui o protocolo e o IP da conexão. Django só aceita o cabeçalho de IP de 127.0.0.1 e ignora listas e X-Forwarded-For. Um IP inválido ou ausente compartilha a cota do proxy. Não replique essa configuração atrás de CDN ou balanceador sem rever a cadeia de confiança.

Com Caddy, Gunicorn e as dependências de homologação disponíveis, rode `bash scripts/testar_proxy.sh` no Linux. O ensaio usa HTTP em loopback, portas 18680 e 18681 e SQLite temporário. Cinco POSTs sem token recebem 403, o sexto recebe 429 e outro IP recebe 403. Não cria contas. O ensaio de HTTPS com certificado temporário é separado e usa `bash scripts/homologar.sh`.

A janela de um minuto é local a cada processo. Reiniciar limpa os contadores. Uma rede com NAT pode reunir várias pessoas no mesmo IP. Para múltiplos processos ou réplicas, dimensione e valide uma cota compartilhada antes da expansão. Monitore a frequência de 429 por rota sem guardar identificadores pessoais.

## PostgreSQL

SQLite permanece como padrão. Para um banco PostgreSQL novo, instale `python -m pip install -r deploy/requirements.txt -r deploy/requirements-postgresql.txt`. Use um usuário restrito à base da aplicação. Separe a função de migração da conta do serviço quando a infraestrutura permitir.

| Configuração | Valor |
| --- | --- |
| DJANGO_DB_ENGINE | postgresql |
| PGHOST | Nome do servidor presente no certificado |
| PGPORT | Porta TCP, por padrão 5432 |
| PGDATABASE | Base dedicada a este ambiente |
| PGUSER e PGPASSWORD | Credenciais fornecidas por armazenamento protegido |
| PGSSLROOTCERT | Caminho absoluto da autoridade certificadora, legível pelo serviço |

O perfil exige TLS com `verify-full`. Use também `PGSSLMODE=verify-full` nos clientes de administração. Em uma base descartável, confirme o destino, execute `python manage.py check --deploy`, `python manage.py migrate --plan`, `python manage.py migrate` e `python manage.py migrate --check` com o perfil escolhido. Confira prontidão, anexos, históricos, autenticação e relatórios.

A suíte de integração usa um cluster isolado com usuário `portal`, permissão de criar bases e banco de testes reservado `test_cidadaon`. Use apenas um cluster descartável. Configure `CIDADAON_TEST_PGHOST` e `CIDADAON_TEST_PGPASSWORD` e execute `python manage.py test --settings=scripts.config_postgres_teste`. O trabalho postgres no GitHub Actions cria o serviço temporário. O teste de cópia física SQLite roda somente na suíte SQLite.

### Dados existentes e retorno

Trocar o motor não transfere registros. Para dados existentes, faça uma cópia verificada, ensaie a carga em ambiente privado e confira colisões com os bairros criados pelas migrações. Compare totais, vínculos, identificadores, sequências, históricos, anexos e permissões. Não importe a demonstração no atendimento real. Meça concorrência de criação, atualização e exportação.

Antes da troca, suspenda as escritas e os alertas, repita a carga validada e registre o ponto de corte. Preserve a base anterior. Se houver divergência antes de reabrir, restaure a configuração anterior e verifique a prontidão. Após novas escritas, reconcilie as alterações antes de qualquer retorno.

### Cópias PostgreSQL

Os timers de cópia e conferência do SQLite não protegem o PostgreSQL. Configure cópias externas cifradas pelo provedor ou com ferramentas PostgreSQL e monitore falhas e idade. Para ensaio com credenciais e TLS previamente configurados, use um diretório privado e uma base de restauração nova e vazia em servidor separado.

```bash
umask 077
pg_dump --format=custom --file="$ARQUIVO" --dbname="$PGDATABASE"
pg_restore --exit-on-error --no-owner --no-privileges --host="$HOST_RESTAURACAO" --dbname="$BASE_RESTAURACAO" "$ARQUIVO"
```

Reaplique os privilégios do ambiente de teste, faça as conferências de integridade e teste a aplicação apontada à cópia. Registre tempo de recuperação, perda máxima tolerada e responsável. O ensaio local de restauração SQLite não valida essa rotina.

## Atualização do piloto acadêmico

Em base isolada de testes, confirme o destino, faça uma cópia verificada e use `python manage.py migrate --plan`. A migração 0017 separa resposta pública e justificativa interna. A 0018 cria os contadores temporários. A 0019 guarda a preferência de avisos de e-mail, desligada por padrão. A retirada da coleta do CPF não exige apagar colunas. Confira a versão das dependências, aplique `migrate`, execute `migrate --check`, colete os estáticos e reinicie o processo. Valide a consulta sem dados pessoais e o envio de avisos somente em caixa de teste.

O escopo atual é uma demonstração acadêmica. Para acesso aberto, prefira a demo estática isolada. A publicação do Django com formulários graváveis exige controles próprios de acesso, exclusão e retenção. Não reutilize contas, anexos ou credenciais da homologação. Antes de um atendimento oficial, revise os avisos de piloto em todas as telas e obtenha aceite institucional.

## Piloto público com PostgreSQL

### Antes da abertura

O perfil público tenta carregar o certificado de confiança do PostgreSQL antes de iniciar. Também recusa subdomínios de example.org, example.com e example.net nos endereços do portal e do correio. Informe SMTP_HOST sem protocolo nem porta. A verificação local não substitui a conexão com o banco, a validação do domínio nem a confirmação de recebimento de uma mensagem no destino.

1. Defina um responsável pelo atendimento, prazo de guarda, descarte inclusive das cópias, tratamento de fotos, canais de contato e resposta a incidentes. Registre o aceite do órgão e os acessos por município e secretaria. Use dados fictícios até o aceite.
2. Prepare uma base nova, separada da homologação. Use contas distintas para aplicação, migração e leitura de backup. Instale as dependências de `deploy/requirements.txt` e `deploy/requirements-postgresql.txt` na mesma venv. Revise as versões e avisos de segurança antes de liberar.
3. Configure as variáveis da [operação](#postgresql) e do README em arquivo privado do servidor. Use `DJANGO_SETTINGS_MODULE=canalcidadao.publico` nos comandos de implantação. Deixe essa variável fora de aplicacao.env para preservar a escolha das unidades systemd. Configure `DJANGO_TRUST_PROXY=1` somente com Gunicorn em loopback e o Caddy do projeto como único ingresso direto. Restrinja o acesso local à porta 8010. Não adicione CDN sem rever o tratamento do IP. O perfil rejeita SQLite, CA ausente e alguns endereços de exemplo. Confirme domínio, DNS, certificado, remetente e destinatários manualmente.
4. Execute `python manage.py check --deploy`, confira `migrate --plan`, aplique `migrate --noinput`, confira `migrate --check` e execute `collectstatic --noinput`. Instale a unidade web de deploy/systemd e o arquivo deploy/postgresql/publico.conf em /etc/systemd/system/cidadaon-web.service.d/publico.conf. Confira a configuração efetiva após daemon-reload. A unidade exige o CSS administrativo. Teste também a página inicial e o fluxo pelo domínio externo. Decida HSTS para subdomínios e preload apenas após verificar o domínio completo.
5. Faça cadastro, confirmação por e-mail, login com segundo fator da equipe, envio anônimo, consulta, distribuição e encerramento. Confira o isolamento entre secretarias, a privacidade de fotos e a entrega de avisos. Teste a carga prevista com fotos e IPs compartilhados. No PostgreSQL, processos com a mesma chave secreta e relógios sincronizados compartilham o cache de contadores. O padrão é dez envios por identificador por minuto entre os dois logins, além da cota por origem. A janela não se estende com novas tentativas. SQLite mantém contagem local.
6. Monitore externamente /saude/prontidao/, erros HTTP, espaço, expiração de TLS, falhas SMTP e das unidades. Simule uma indisponibilidade e confirme recebimento do alerta. Preserve a versão anterior e registre quem pode suspender escritas e executar o [retorno](#dados-existentes-e-retorno).

### Agenda PostgreSQL

Em servidor systemd, use as quatro unidades cidadaon-pg-* de deploy/postgresql em lugar dos timers SQLite. Instale pg_dump e pg_restore compatíveis. Crie a conta de sistema cidadaon-backup com leitura da aplicação e venv, sem acesso aos segredos da aplicação. Reserve /var/backups/cidadaon para essa conta com modo 0700 em volume cifrado. O arquivo /etc/cidadaon/postgres-backup.env deve ser privado de root, modo 0600, com as seguintes variáveis.

- CIDADAON_BACKUPS=/var/backups/cidadaon
- PGHOST, PGPORT, PGDATABASE e PGUSER exclusivos do destino, com permissão de leitura dos dados necessários
- PGPASSFILE apontando para arquivo 0600 da conta de backup
- PGSSLMODE=verify-full e PGSSLROOTCERT com o caminho absoluto da CA

Após instalar as unidades em /etc/systemd/system, valide no destino antes de agendar.

```bash
systemctl daemon-reload
systemctl start cidadaon-pg-backup.service
systemctl start cidadaon-pg-conferir.service
systemctl enable --now cidadaon-pg-backup.timer cidadaon-pg-conferir.timer
systemctl list-timers 'cidadaon-pg-*'
```

Às 02h de Fortaleza a rotina gera um arquivo temporário e lê o conteúdo com pg_restore antes de publicar a cópia. Às 05h a conferência verifica proprietário, permissões, idade máxima de 26 horas e SHA-256. O resumo detecta corrupção acidental. Quem altera arquivo e nome pode alterar ambos. A rotina não cifra, transfere nem exclui cópias. Configure armazenamento externo cifrado, imutabilidade, retenção, monitoramento de espaço e alertas antes do uso real. Preserve também os papéis e privilégios do servidor em configuração separada. Restaure em ambiente independente e meça perda e tempo de recuperação conforme os objetivos aprovados.

### Ensaio repetível

Com Python 3.14, dependências de implantação, OpenSSL e binários cliente e servidor PostgreSQL no PATH, execute como usuário comum `bash scripts/ensaio_postgres.sh`. Reserve a porta local 25497. O script cria um cluster temporário com TLS e senha aleatória, migra, cria 300 denúncias sintéticas, copia e desliga a origem. Em um segundo cluster na mesma máquina, verifica que o identificador do servidor mudou, confere a cópia, restaura e compara totais de bairros, denúncias, históricos e fotos. Em seguida, testa prontidão e CSS pelo cliente Django e roda a suíte PostgreSQL. Não acessa a base da homologação. O teste de disputa sincroniza duas gravações de status. O ensaio não mede disponibilidade externa, nem substitui o teste de restauração fora do servidor.
