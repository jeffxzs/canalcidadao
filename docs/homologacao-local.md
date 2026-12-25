# CidadaOn 1.0 no Fedora

O ambiente usa apenas dados fictícios. A produção e o banco SQLite do desenvolvimento permanecem separados. A pasta privada `../homologacao-rn` fica ao lado do repositório e contém as chaves, o banco, os e-mails e as cópias. Não publique essa pasta nem a inclua no Git.

## Abrir no VS Code

Abra o diretório do projeto. Em **Terminal → Executar Tarefa**, use as tarefas do CidadaOn.

- **Iniciar homologação local** mantém os serviços em primeiro plano. Uma trava impede outra instância na mesma pasta. Fechar o terminal da tarefa encerra os serviços que ela iniciou.
- **PostgreSQL ao vivo** atualiza a consulta a cada cinco segundos. Ctrl+C encerra apenas a consulta.
- **Criar e verificar backup PostgreSQL** cria uma cópia adicional e restaura em uma base temporária antes de publicar o arquivo.

Abra `../homologacao-rn/Painel.txt` sem editar. Confira a data e a hora para distinguir a atualização ao vivo de uma leitura antiga. O painel mostra as quantidades, a prontidão por HTTPS, o total de e-mails e a última restauração. A diferença entre o total, as abertas e as resolvidas corresponde às arquivadas.

A conexão local do SQLTools se chama **CidadaOn RN**. No Fedora configurado para o projeto, execute `bash ../homologacao-rn/abrir-banco.sh` para abrir o perfil local do banco com conexão automática. A janela usa um diretório de dados próprio e não exige login no GitHub. Execute [a consulta](../deploy/consulta-homologacao.sql) com essa conexão. A tarefa de terminal também funciona sem o SQLTools.

Em outra instalação, configure o driver PostgreSQL com o diretório absoluto de `../homologacao-rn` como servidor de socket Unix, porta 25489, base `cidadaon_teste` e usuário `painel`. A autenticação peer verifica o usuário do Linux. A consulta usa a visão `acompanhamento.fila`. O papel painel não recebe acesso direto às tabelas de relatos, anexos ou contas.

## Serviços locais

| Serviço | Destino |
| --- | --- |
| Portal e prontidão | https://localhost:18443/ e https://localhost:18443/saude/prontidao/ |
| Proxy e aplicação | Caddy em loopback e Gunicorn em 127.0.0.1:18010 |
| PostgreSQL | 127.0.0.1:25489 com TLS verificado pela aplicação |
| Correio de teste | 127.0.0.1:15889 com STARTTLS, mensagens em `../homologacao-rn/correio/*.eml` |
| Cópias | `../homologacao-rn/copias/*.dump` |

O certificado local é autoassinado. O navegador pode emitir um aviso. O inicializador gera outro quando faltar menos de um dia de validade na inicialização. Para validar sem alterar o repositório de confiança da máquina, use o certificado específico do ambiente.

```bash
curl --noproxy '*' --cacert ../homologacao-rn/local.pem https://localhost:18443/saude/prontidao/
```

Para testar o cadastro, use uma conta fictícia terminada em `@example.invalid`. Abra o arquivo .eml mais recente em um leitor de e-mail para ver o código. As mensagens ficam no disco e não são encaminhadas. A caixa não é um serviço de e-mail público. Não use senhas reais.

## Preparar novamente

Execute a partir da raiz do projeto. São necessários Python compatível com o projeto, OpenSSL, ferramentas de servidor e cliente PostgreSQL da mesma versão principal e Caddy. A instalação local usa os pacotes assinados do Fedora extraídos na pasta privada. O inicializador também aceita os binários no PATH.

```bash
umask 077
mkdir -p ../homologacao-rn
python3 -m venv ../homologacao-rn/venv
../homologacao-rn/venv/bin/python -m pip install -r deploy/requirements-ensaio.txt -r deploy/requirements-postgresql.txt
bash scripts/homologacao_local.sh
```

Em outro terminal, com o ambiente ativo, execute `bash scripts/fila_ao_vivo.sh` ou `bash scripts/homologacao_local.sh --backup`. A inicialização cria um cluster dedicado, aplica as migrações e inclui 300 ocorrências sintéticas na primeira carga. Não aponte o inicializador para outro cluster. A configuração de autenticação dessa instância é gerenciada pelo script.

## Continuidade

O processo verifica a idade da última cópia e se o arquivo está presente, é regular e tem conteúdo. Se a cópia falhar, o painel sinaliza a pendência e o supervisor tenta novamente em cinco minutos. A verificação periódica não detecta toda corrupção posterior. Na primeira execução e quando o prazo vencer, gera um arquivo PostgreSQL em formato custom, restaura em outra base temporária do mesmo cluster e consulta os totais de denúncias, históricos e anexos. A cópia é publicada depois da conferência. A restauração temporária é descartada. Os arquivos antigos permanecem no disco. Monitore espaço e idade das cópias. Na indisponibilidade dos serviços, confira o terminal e o horário do painel.

No Fedora configurado para o projeto, o KDE inicia o ambiente no login gráfico por meio de `~/.config/autostart/cidadaon-rn.desktop`. A entrada executa `../homologacao-rn/iniciar-login.sh` e registra a saída em `../homologacao-rn/inicio.log`. Esses arquivos são locais. Se mudar a pasta do projeto, ajuste o caminho absoluto na entrada. Para desativar os próximos inícios, desmarque **CidadaOn 1.0 — Homologação** em Inicialização automática no KDE.

Após entrar na sessão, confira se o relógio de `Painel.txt` está avançando e se o HTTPS exibe 200. A primeira inicialização pode levar alguns segundos. O processo não é iniciado antes do login. O agendamento só funciona com o processo em execução. Se o computador estiver desligado no vencimento, o processo confere a pendência na próxima inicialização. O ensaio local não substitui armazenamento externo cifrado, recuperação em outro servidor, política de retenção ou monitoramento de produção. Consulte o [manual de operação](operacao.md).
