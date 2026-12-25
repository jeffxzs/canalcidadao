# Operação do CidadaOn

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

Em Linux, com Python, OpenSSL, curl e as portas locais 15879 e 18443 livres, use um ambiente virtual descartável na raiz:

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

O arranjo proposto usa Linux, systemd, Gunicorn com um processo e quatro threads, WhiteNoise para arquivos estáticos e Caddy como proxy HTTPS. Use servidor com armazenamento persistente. O Django continua com SQLite. Não compartilhe o arquivo entre réplicas.

1. Instale o código em /opt/cidadaon e crie o ambiente .venv nesse diretório. Instale `python -m pip install -r deploy/requirements.txt`. O usuário de serviço cidadaon deve ler o código e escrever somente nos diretórios de dados necessários. Mantenha o diretório /var/lib/cidadaon privado (0700).
2. Configure /etc/cidadaon/aplicacao.env conforme o README, restrito ao administrador. Use um segredo próprio, domínio exato, e-mail institucional de teste e banco em /var/lib/cidadaon. O serviço seleciona canalcidadao.homologacao. Não sobrescreva essa variável no arquivo. Habilite DJANGO_TRUST_PROXY=1 somente atrás do proxy controlado. Restrinja o acesso direto à porta 8010.
3. Antes da atualização, recupere uma cópia em ambiente separado. Com a configuração carregada e umask 0077, rode `python manage.py migrate` como usuário do serviço e `python manage.py check --deploy`. Na preparação da versão, execute `python manage.py collectstatic --noinput` com permissão de escrita em staticfiles. Deixe os arquivos legíveis pelo serviço. Confira o relatório de `python manage.py verificar_triagem`.
4. Revise deploy/systemd/cidadaon-web.service e deploy/Caddyfile. Defina CIDADAON_DOMINIO para o processo do Caddy, valide o arquivo com `caddy validate --config deploy/Caddyfile --adapter caddyfile` e confira a unidade com `systemd-analyze verify deploy/systemd/cidadaon-web.service` no servidor preparado. Valide DNS, certificados, permissões SELinux, limite de upload e sanitização de logs antes de liberar o acesso.
5. Teste /saude/, /saude/prontidao/, CSS, cadastro, recuperação, segundo fator e acesso de contas de municípios distintos. O limitador atual usa REMOTE_ADDR. Atrás do proxy, usuários podem compartilhar a mesma cota. Meça o efeito e valide o limite por origem no proxy antes do piloto. Não confie em cabeçalhos fornecidos pelo navegador.
6. Configure os agendamentos e uma cópia protegida fora do servidor. Restaure em máquina separada. Em falha, suspenda as escritas e retorne à versão anterior com uma base compatível verificada, preservando o arquivo original. Registre o tempo de recuperação e confira as diferenças antes de reabrir.

O ensaio local não instala o serviço, não configura domínio nem valida o provedor externo. Não reutilize o certificado temporário.
