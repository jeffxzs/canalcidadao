# CidadaOn

**Versão acadêmica 1.0.0** — [Notas da versão](CHANGELOG.md) e [resultados da homologação](docs/homologacao-1.0.md).

Canal de atendimento e participação cidadã desenvolvido com Django no IFRN, Campus Canguaretama.

**Piloto acadêmico.** Use apenas dados fictícios. Nenhum registro vai para a prefeitura. Para apresentação aberta, prefira a demonstração estática com dados de exemplo. O servidor Django grava os envios, inclusive texto e fotos. O aviso na interface não impede o envio de dados reais.

A escolha da licença geral permanece com os autores e o IFRN. As licenças das fontes e bibliotecas de terceiros continuam nos seus diretórios.

## Documentação

- [Arquitetura, testes e continuidade](docs/continuidade.md)
- [Métodos de desenvolvimento e skills](docs/metodos-e-skills.md)
- [Operação e restauração](docs/operacao.md)
- [Ensaio de hospedagem, e-mail e recuperação](docs/operacao.md#homologação-local-com-https-e-correio-de-teste)
- [Piloto acadêmico local, testes e pacote para hospedagem](docs/piloto/estatico.md)
- [Demonstração com dados fictícios](https://gleidsonxsz.github.io/cidadaon-demo/)

## Funcionalidades

O CidadaOn simula o atendimento em Goianinha, Canguaretama e Natal, no Rio Grande do Norte. O piloto usa dados fictícios.

**Para quem mora na cidade.** Registre uma denúncia anônima sem login, escolha o bairro e a categoria e descreva o problema. A foto e a localização pelo mapa são opcionais. Guarde o protocolo em sigilo para consultar o andamento. Com uma conta confirmada, use “Minhas denúncias” para acompanhar os registros identificados.

**Para a equipe.** O painel reúne a fila de atendimento, a triagem por categoria e município, o encaminhamento à secretaria, a atribuição de responsáveis e os prazos. O histórico separa as etapas visíveis ao cidadão das justificativas internas. A equipe gerencia bairros, categorias e usuários conforme as permissões.

**Para acompanhar o atendimento.** A transparência pública apresenta indicadores agregados. O painel restrito de inteligência territorial oferece filtros, mapa de calor e exportação em CSV e PDF.

As capturas abaixo foram feitas no Django com uma base descartável. A demonstração estática é separada.

![Início do portal com atalhos para registrar e consultar uma denúncia](docs/telas/inicio.png)

![Painel territorial com filtros, indicadores e gráficos de dados fictícios](docs/telas/territorio.png)

## Como executar

1. Ative um ambiente virtual com Python 3.12 ou superior.
2. Na pasta do projeto, rode `python -m pip install -r requirements.lock -r requirements.txt`.
3. Crie as tabelas do banco de dados:

   ```powershell
   python manage.py migrate
   ```

4. Inicie o servidor:

   ```powershell
   python manage.py runserver
   ```

5. Acesse `http://127.0.0.1:8000/` no navegador.


## Ambientes do Django

O comando `manage.py` usa `canalcidadao.settings` no desenvolvimento. O banco fica em
`db.sqlite3`, os e-mails aparecem no console e uma chave aleatória é criada em
`.django-local-key` no primeiro uso. Mantenha esse arquivo privado. A troca da chave
invalida sessões assinadas e formulários abertos. Em um diretório somente leitura,
forneça `DJANGO_LOCAL_SECRET_KEY` no ambiente.

Os pontos de entrada WSGI e ASGI usam `canalcidadao.production` por padrão.
Para os comandos administrativos no servidor, defina também
`DJANGO_SETTINGS_MODULE=canalcidadao.production`. Configure as seguintes variáveis
no ambiente do serviço. O projeto não carrega arquivos .env automaticamente.

| Variável | Valor esperado |
| --- | --- |
| DJANGO_SECRET_KEY | Chave aleatória exclusiva e persistente, com pelo menos 50 caracteres. Gere uma vez com `python -c "import secrets; print(secrets.token_urlsafe(64))"` e guarde no gerenciador de segredos. |
| DJANGO_ALLOWED_HOSTS | Domínios separados por vírgulas, sem protocolo, porta ou curinga. |
| CIDADAON_RESPONSAVEL | Nome público do órgão responsável pelo tratamento dos dados. |
| CIDADAON_CONTATO | E-mail público válido para solicitações de privacidade. |
| CIDADAON_RETENCAO | Texto aprovado com prazos e critérios de retenção e descarte, incluindo fotos e cópias. |
| DJANGO_DB_ENGINE | `sqlite` por padrão ou `postgresql` com [configuração específica](docs/operacao.md#postgresql). |
| DJANGO_DB_PATH | Apenas no SQLite. Caminho absoluto para o SQLite persistente fora do repositório, em diretório privado gravável pelo serviço. |
| DEFAULT_FROM_EMAIL | Endereço de remetente autorizado pelo provedor. |
| SMTP_HOST | Servidor SMTP com STARTTLS. A porta padrão é 587, ajustável por SMTP_PORT. |
| SMTP_USER e SMTP_PASSWORD | Forneça ambos quando o provedor exigir autenticação. |
| DJANGO_TRUST_PROXY | Opcional. Use 1 somente quando o Caddy em 127.0.0.1 substituir X-Forwarded-Proto e X-CidadaOn-IP e o acesso direto ao aplicativo estiver restrito. |

Antes de liberar tráfego, confirme o destino do banco, faça backup e valide a restauração.
Execute `python manage.py check --deploy`, `python manage.py migrate` e
`python manage.py collectstatic --noinput` com o perfil de produção. Sirva a pasta
`staticfiles/` em `/static/`. Verifique o certificado, o redirecionamento HTTPS,
os cookies e a entrega de e-mail no ambiente de homologação.

O HSTS inicial dura 300 segundos e vale apenas para o domínio acessado.
Os avisos W005 e W021 ficam pendentes até a validação dos subdomínios e da
política de longo prazo para pré-carregamento. As notificações ficam no portal.
Em “Minhas denúncias”, o titular pode ativar ou desativar avisos por e-mail.
O aviso opcional leva ao primeiro domínio de DJANGO_ALLOWED_HOSTS e não inclui o relato.
Confira o endereço do portal antes de habilitar o correio.

## Privacidade e permissões das denúncias

O relato aceita até 5.000 caracteres. Cada pedido de registro ou resolução aceita no máximo uma foto. O envio anônimo aceita uma foto opcional e não associa a conta conectada. O banco rejeita o vínculo de uma denúncia anônima com um usuário. O painel bloqueia a edição do vínculo e da modalidade após o cadastro. A consulta por protocolo mostra status, categoria, datas e respostas públicas da equipe. A justificativa interna não deve aparecer. O titular do protocolo pode avaliar ou pedir reabertura após a resolução. Guarde também o QR Code em sigilo. Ele contém o protocolo e é gerado localmente.

Os formulários de gestão não coletam CPF. Os valores antigos permanecem no banco até decisão sobre sua [retirada](docs/retirada-cpf.md). Os atalhos da equipe usam o painel. As [rotas próprias](docs/gestao-cadastros.md) continuam disponíveis para avaliação acadêmica.

Para contas de equipe com acesso ao admin, configure os grupos conforme a função.

| Acesso | Permissões |
| --- | --- |
| Consultar a ocorrência, datas e mudanças de status | `core.view_denuncia` |
| Atualizar status e ver operadores e justificativas | Consulta e `core.atualizar_status`, ou edição global |
| Baixar a foto pelo detalhe da ocorrência | Consulta ou edição, mais `core.baixar_foto` |

A migração 0006 não concede acesso a fotos a nenhum grupo. Superusuários têm todas as permissões. Os anexos deixam de ter tela administrativa independente.

A descrição, a localização e a imagem podem identificar pessoas. Antes do piloto com dados reais, revise os acessos ao banco, a retenção de arquivos e os registros de requisições do servidor e do proxy.

## Verificação e operação

Com o ambiente virtual ativo, instale as versões utilizadas com
`python -m pip install -r requirements.lock -r requirements.txt` e execute
`bash scripts/verificar.sh`. O script usa configurações locais para os testes e
uma base temporária para ensaiar a configuração de implantação. O workflow
em `.github/workflows/qualidade.yml` executa esse roteiro em push e pull request.

O [Ruff](docs/ruff.md) verifica regras mínimas na CI. Instale a versão indicada no guia e execute `ruff check .`.

O perfil de produção limita POSTs por origem e rota em janelas de um minuto.
No PostgreSQL os contadores são compartilhados entre processos. No SQLite são locais.
Os dois logins compartilham ainda o limite de 10 envios por identificador por minuto. Os valores iniciais em `canalcidadao/common.py` são 15 por login,
5 cadastros, 10 por tipo de envio e 30 consultas. O retorno 429 inclui Retry-After.
No desenvolvimento os limites ficam desativados. O identificador do formulário
vale duas horas. O protocolo de acompanhamento não usa esse prazo.

Sem proxy, a origem é REMOTE_ADDR. Com DJANGO_TRUST_PROXY=1, somente conexões
de 127.0.0.1 podem usar o IP único enviado pelo Caddy. Valores inválidos
recaem na cota do próprio proxy. Veja o [ensaio do proxy](docs/operacao.md#proxy-local).
O middleware ignora X-Forwarded-For. Aplique também limites de corpo, tempo e
taxa na borda, incluindo múltiplos processos. Dimensione para redes compartilhadas.
Teste com a foto máxima de 5 MiB mais os campos e o envelope multipart.

### Concorrência no SQLite

Quando o banco é SQLite, as transações explícitas usam `IMMEDIATE`. Assim, dois envios concorrentes aguardam a reserva de escrita antes de consultar o protocolo. O SQLite continua com um escritor por vez. Mantenha transações curtas, inclusive a leitura consistente dos indicadores. A geração de PDF e CSV ocorre fora da transação. Sob carga, monitore a latência e erros de bloqueio antes de ampliar o uso.

### Cópia e recuperação do SQLite

Use um diretório privado, criptografado e externo ao Git. Cada destino precisa ser
novo em sistema de arquivos com suporte a hard links. As cópias contêm dados
pessoais, sessões e fotos. Exemplo com variáveis definidas pelo operador.

```bash
python scripts/copia_sqlite.py "$DJANGO_DB_PATH" "$COPIA"
python scripts/copia_sqlite.py "$COPIA" "$RESTAURADO"
DJANGO_SETTINGS_MODULE=canalcidadao.production DJANGO_DB_PATH="$RESTAURADO" python manage.py migrate --check
```

Confira versão da aplicação, contagens por tabela, histórico e anexos no ambiente
isolado. Em incidente, interrompa escritas, preserve o banco atual e compare as
alterações posteriores à cópia. Só altere o caminho do serviço para a base
restaurada após conciliação e aprovação. Reinicie, confira login, consulta e
permissões. Em caso de erro, mantenha as escritas suspensas e retorne ao caminho
anterior se íntegro. O utilitário rejeita sobrescrita e testa integridade e chaves
estrangeiras. Agendamento, armazenamento externo e expurgo cabem à operação.

Consulte o [relatório técnico e a matriz de controles](docs/auditoria-engenharia.md).

## Testes de navegador e acessibilidade

Com o ambiente virtual Python ativo, as dependências Django instaladas e Node.js 22
com npm em Linux, execute na raiz do projeto:

```bash
npm ci --ignore-scripts
npm run browser
npm test
```

O Chromium sem interface gráfica fica em `node_modules`. Repita a instalação do
navegador após cada `npm ci`. No GitHub Actions, o passo de instalação também
solicita as bibliotecas do sistema com `--with-deps`.

O Playwright sobe um servidor próprio em 127.0.0.1:8765, sem reaproveitar
processos. Deixe a porta livre. O servidor cria uma chave e uma base SQLite
temporárias com bairro e categoria fictícios. As cotas de POST ficam desativadas
somente nesse servidor. O navegador bloqueia recursos externos, inclusive Google
Fonts. Assim, a tipografia usada nos testes pode diferir da visualização normal.

- Desktop 1366 × 768 e celular emulado 375 × 812 com toque, ambos no Chromium.
- Início, login, cadastro, envio anônimo e consulta nos temas claro e escuro.
- Persistência do tema, atalho por teclado, envio sem foto, recibo e consulta,
  cadastro com código de e-mail e sessão após confirmação, área pessoal e bloqueio depois da saída.
- axe-core com regras marcadas WCAG A e AA até 2.2. O teste falha quando encontra
  violações e informa regra e seletor. Para reproduzir só no celular, use
  `npm test -- --project=celular`.

A suíte não atesta conformidade integral. Continuam necessárias verificações
manuais com leitores de tela, dispositivos físicos e outros navegadores.

## Senhas dos cidadãos

Em **Entrar → Esqueci minha senha**, informe o e-mail de cadastro. A tela de
confirmação é a mesma para qualquer endereço válido. Apenas perfis ativos com
conta ativa e senha utilizável recebem a mensagem. Equipe e superusuários não
utilizam esse fluxo. O link expira em 30 minutos e deixa de funcionar após
redefinir a senha. Depois da redefinição é preciso entrar novamente.

Em **Minhas denúncias → Alterar senha**, a senha atual é obrigatória. A sessão
que fez a troca continua ativa e as demais perdem acesso no próximo pedido.

O desenvolvimento imprime a mensagem no console do servidor. Use somente
contas fictícias. Nos testes Django a mensagem fica em memória. No Playwright é usada uma pasta temporária privada. Em produção configure
SMTP e HTTPS, valide a entrega em homologação e omita caminhos de redefinição
dos logs HTTP, inclusive no proxy. O envio é síncrono e pode causar diferenças
de tempo de resposta. A confirmação exibida não comprova entrega de e-mail.
As cotas por minuto em produção são 5 pedidos de recuperação, 10 confirmações
e 10 alterações por origem.

## Disponibilidade

O monitor pode consultar por GET ou HEAD, sem autenticação e sem cache:

- `/saude/` confirma que o processo responde sem consultar o banco.
- `/saude/prontidao/` faz uma leitura mínima na tabela de denúncias, sem
  retornar registros. HTTP 503 indica falha de acesso. Uma tabela vazia é válida.

Em produção use HTTPS. Em caso de 503 persistente, suspenda o encaminhamento
para a instância afetada, verifique montagem, permissões e migrações do banco.
Evite reiniciar a aplicação em loop quando apenas o banco estiver indisponível.
Essas sondas não verificam escrita, envio de e-mail ou integridade completa.
O roteiro de CI verifica as duas rotas com o cliente Django na base restaurada.
O teste de restauração com dados fictícios também compara protocolo, ausência
de identificação, status, histórico e conteúdo binário de anexo.

## Confirmação do cadastro

Cadastros novos recebem um código de oito dígitos. Confirme no navegador em
que iniciou o pedido, em até dez minutos. Após cinco códigos incorretos ou
expiração, refaça o cadastro. O reenvio admite duas tentativas por cadastro pendente com intervalo de 60 segundos. Um novo código enviado com sucesso substitui o anterior sem renovar a validade ou o número de tentativas. O mesmo fluxo de confirmação atende e-mails já cadastrados, mas o titular recebe um aviso, sem novo código.
A conta só é criada após confirmar. Os cidadãos existentes permanecem como
estavam, sem confirmação retroativa. O envio anônimo não exige conta.

No desenvolvimento, use apenas endereços de teste e consulte o terminal do
runserver. Em produção valide o SMTP antes de abrir o cadastro. O estado
pendente contém nome, e-mail, hash de senha e assinatura do código nas sessões
do servidor. Agende `python manage.py clearsessions` para expurgar sessões
vencidas. Não use o backend de sessões em cookies para esse fluxo.

## Segundo fator da equipe

Instale os requisitos atualizados e execute `python manage.py migrate`. O portal
e o Django Admin exigem TOTP da equipe, inclusive superusuários. Sessões antigas
sem segundo fator válido são encerradas. Cidadãos deixam o campo vazio.

Para cada operador, em terminal privado no host de confiança, confirme a
identidade do titular e execute com o ambiente virtual e banco corretos:

```bash
python manage.py configurar_2fa NOME_DO_USUARIO
```

No aplicativo autenticador do titular, adicione manualmente a chave exibida
em modo baseado em tempo, SHA1, 6 dígitos e 30 segundos. Digite o código no
terminal. Aguarde um novo código para entrar. O comando exige conta ativa
da equipe e só grava o vínculo depois de confirmar. Não envie a chave por chat,
não grave a tela e não salve a saída em logs. Use relógios sincronizados.

Para perda ou troca do dispositivo, o responsável pelo servidor deve validar
a identidade por canal independente e executar o mesmo comando com
`--substituir`. A confirmação revoga o dispositivo anterior e as sessões que
dependem dele. Em caso de comprometimento, desative a conta imediatamente
até concluir a recuperação. O banco do django-otp contém segredos TOTP
recuperáveis. Restrinja acesso ao SQLite e proteja disco e backups com
criptografia. Restaurar uma cópia antiga pode reativar vínculos revogados.

## Atividades administrativas

No painel, conceda `core.view_atividade` apenas a revisores autorizados.
A tela **Atividades administrativas** permite consulta e filtros, sem inclusão,
edição ou exclusão. Os eventos novos guardam data, ID do operador, ação,
recurso e ID do alvo quando aplicável. A configuração local do autenticador
não tem operador web e identifica somente a conta de destino.

A trilha cobre entrada com TOTP, saída explícita, negativas HTTP 403 da equipe
nas rotas administrativas, consulta individual de denúncia, autorização de
download, alteração de status e gravações pelos formulários de gestão.
Não guarda a justificativa, conteúdo, IP, código, protocolo ou parâmetros da
requisição. O histórico de status e o log nativo do Django são separados.
Não há retroatividade, garantia de imutabilidade contra acesso direto ao banco
ou captura de alterações por SQL externo. Defina retenção e custódia antes do piloto.

## Cobertura territorial e mapa opcional

O formulário aceita denúncias em Goianinha, Canguaretama e Natal (RN). Instale
os requisitos atualizados e aplique as migrações 0009 e 0010. A primeira inclui
município no bairro, restringe o par latitude/longitude e cria a permissão de
mapas. A segunda cadastra uma lista inicial de localidades, sem atribuir os bairros
fictícios antigos a municípios reais. A reversão de 0010 mantém os cadastros para
evitar perda de vínculos. Guarde uma cópia antes de migrar.

Selecione **Bairro e município**. Se necessário, escolha **Outra localidade**
do município e informe o bairro no endereço. A lista é inicial e pode ser
ampliada pela equipe. Sem GPS, JavaScript ou mapas, o fluxo de texto continua
disponível. Para anexar uma posição, abra o mapa, aproxime até ver a rua, ajuste
a mira com toque ou teclado e pressione **Confirmar ponto**. Mover o mapa
sozinho não muda uma marcação confirmada. Confira o ponto antes de enviar.

O servidor usa Shapely para verificar a cobertura da geometria do município
do bairro escolhido. Coordenadas decimais têm seis casas. A validação inclui
as bordas dos polígonos. Não confirma bairro, número de porta, presença física
nem veracidade do relato. Há incerteza perto de divisas. Sem ponto, o município
é apenas o declarado. As geometrias ficam em `core/dados/municipios.geojson`
e não são consultadas em serviços externos durante o envio.

Fontes e dependências:

- IBGE, API de Malhas v3, GeoJSON com qualidade máxima, consultada em 14/12/2026.
  [Goianinha](https://servicodados.ibge.gov.br/api/v3/malhas/municipios/2404200?formato=application/vnd.geo+json&qualidade=maxima),
  [Canguaretama](https://servicodados.ibge.gov.br/api/v3/malhas/municipios/2402204?formato=application/vnd.geo+json&qualidade=maxima)
  e [Natal](https://servicodados.ibge.gov.br/api/v3/malhas/municipios/2408102?formato=application/vnd.geo+json&qualidade=maxima).
  Para atualizar, confira os códigos, preserve o campo nome e repita os testes.
- [Leaflet 1.9.4](https://leafletjs.com/) distribuído localmente em
  `core/static/vendor/leaflet`, licença BSD-2-Clause incluída.
- [OpenStreetMap](https://www.openstreetmap.org/copyright) fornece a cartografia
  ao abrir o mapa. O provedor recebe IP e região visualizada, que pode ser
  sensível. Antes de ampliar o uso, revise privacidade, disponibilidade e
  [política de uso](https://operations.osmfoundation.org/policies/tiles/).
  Considere um servidor de mapas próprio para implantação sensível.
- [BrasilAPI CEP v2](https://brasilapi.com.br/docs) recebe o CEP na busca
  voluntária. O resultado pode indicar o centro da cidade. Não substitui
  endereço ou bairro já preenchido. O GPS só é solicitado por ação explícita
  em HTTPS ou localhost. Nenhum desses serviços recebe o texto da denúncia
  pelo componente de mapa.

No painel, conceda **core.ver_mapa** além do acesso a denúncias somente a
operadores autorizados. O mapa usa os filtros e a ordem da lista e mostra
até 300 pontos, com agrupamento opcional. O envio dos pontos ao painel gera
um evento de consulta a `core.denuncia.mapa`. Pessoas autorizadas podem abrir
o registro pelo marcador. Não há mapa público. O titular autenticado pode
ver o próprio ponto e a consulta por protocolo não divulga pontos ou anexos.

Os testes de navegador usam uma sessão de equipe descartável e simulam
GPS, CEP, falhas de rede e blocos de cartografia. Não precisam de chaves
externas. Testes com dispositivos físicos e validação municipal das localidades
ficam para a homologação.

## Inteligência territorial

Após instalar as dependências atualizadas e executar `python manage.py migrate`, acesse **Administração → Denúncias → Inteligência territorial** em `/admin/core/denuncia/territorio/`. A equipe utiliza a autenticação de dois fatores do painel e precisa poder consultar denúncias. A permissão `core.ver_mapa` libera o mapa e `core.exportar_relatorio` libera os downloads CSV (UTF-8 com BOM, separado por ponto e vírgula) e PDF. A migração não concede permissões a grupos. Consultas e exportações geram eventos administrativos.

- Selecione município, categoria e datas de cadastro inclusivas e clique em **Aplicar filtros**. As exportações recalculam o recorte aplicado no instante do download. Mudanças posteriores ao carregamento podem alterar os totais.
- A taxa divide as resolvidas pelo total, incluindo arquivadas. Em aberto exclui ambas. O tempo médio em horas considera apenas resolvidas com registro de resolução desde o cadastro e usa o último evento. O painel mostra o tamanho da amostra.
- A evolução mostra os últimos 12 meses do intervalo, até o mês atual quando não há data final. Os demais indicadores cobrem todo o período. A lista de localidades mostra as dez mais frequentes. Registros antigos sem município permanecem nos totais.
- O mapa usa os limites locais do IBGE e Leaflet.heat 1.0.1 (licença em `core/static/vendor/leaflet-heat/`). Somente pontos cadastrados alimentam a concentração relativa, agrupada em células de 0,01 grau. A intensidade depende do recorte e do zoom, sem ajuste por população ou gravidade. O OpenStreetMap recebe solicitações das imagens da região ao abrir o mapa.
- Os relatórios contêm agregados, sem coordenadas, relatos ou dados de contato. Mantenha o uso interno, pois filtros muito específicos podem formar grupos pequenos.

## Secretarias, encaminhamento e prazos

Aplique a migração 0012 com `python manage.py migrate`. Em **Administração → Secretarias**, cadastre os destinos de cada município e defina prazos de 1 a 365 dias corridos. O município fica fixo após o cadastro. Desative destinos antigos para impedir novos envios e preservar as referências.

- Para encaminhar, o operador precisa poder consultar a denúncia e ter `core.encaminhar_denuncia`. Essa permissão também libera o histórico interno de destinos, operadores e motivos. O cadastro de secretarias usa as permissões próprias do Django. A transferência altera imediatamente a visibilidade das equipes de secretaria.
- Abra **Denúncias → Sem encaminhamento**, escolha uma ocorrência e informe destino e motivo. Apenas secretarias ativas do município do bairro aparecem. Registros antigos sem município exigem correção do bairro. Nenhuma denúncia é distribuída automaticamente.
- O primeiro encaminhamento fixa o vencimento. Transferir a denúncia ou alterar o prazo da secretaria não renova a contagem. A situação da denúncia é atualizada separadamente. Resolvidas e arquivadas saem das filas de prazo. Ao reabrir, volta a valer o prazo original.
- Os contadores são recalculados ao abrir ou atualizar a lista e respeitam a busca e os filtros. O alerta de vencimento próximo cobre as próximas 24 horas. O [resumo diário opcional](docs/operacao.md) usa as mesmas faixas e permissões.
- O titular de uma denúncia identificada recebe o destino nas notificações do portal. O motivo interno fica fora da mensagem. Denúncias anônimas continuam com acompanhamento por protocolo.

### Desempenho das secretarias

Em **Inteligência territorial → Prazos por secretaria**, o período seleciona a data de cadastro. A tabela usa a secretaria atual de cada denúncia e ordena os destinos pela quantidade de pendências vencidas, seguida das que vencem em até 24 horas. Abertas sem destino aparecem separadamente. Os mesmos indicadores estão no PDF e nas cinco colunas adicionais do CSV.

A taxa de cumprimento divide as resolvidas até o vencimento (inclusive) pelas resolvidas com prazo e histórico válido. Em caso de reabertura, vale a última resolução registrada a partir do cadastro. Arquivadas e casos sem base de cálculo não entram na taxa. O painel indica “Sem base” quando não há casos avaliáveis.

### Triagem automática e servidores responsáveis

Após `python manage.py migrate`, em **Administração → Regras de triagem**, selecione município, categoria e uma secretaria do mesmo município. Marque **Ativa** para habilitar o encaminhamento. Existe uma regra por par de município e categoria. A migração não instala regras nem distribui registros antigos.

Para conferir a cobertura antes de uma homologação, execute na raiz do projeto:

```bash
python manage.py verificar_triagem
python manage.py verificar_triagem --municipio Goianinha --exigir-automatica
```

O primeiro comando mostra quantas categorias têm destino automático em cada município. Para as demais, identifica a categoria e o motivo (regra ausente ou inativa, secretaria inativa ou de outro município). A consulta não lê denúncias nem modifica regras. O relatório verifica a configuração atual, sem avaliar a disponibilidade de servidores ou o andamento dos casos anteriores.

Use `--exigir-automatica` quando a operação exigir cobertura total. Nesse modo, qualquer combinação que dependa de triagem manual produz código de saída diferente de zero. Sem categorias cadastradas, ambos os modos retornam erro. O filtro `--municipio` limita a conferência ao município escolhido.

O portal e o cadastro pelo painel aplicam a regra na criação de uma denúncia aberta. Se não houver regra válida ou a secretaria estiver inativa, a denúncia permanece disponível para triagem manual. O reenvio do mesmo protocolo não cria novo encaminhamento. Edições posteriores de categoria e regras não alteram o destino. O histórico identifica a triagem automática e o prazo começa no encaminhamento. Importações diretas pelo ORM ou por SQL não executam essa etapa.

1. Em **Secretarias**, vincule as contas ativas da equipe no campo **Servidores**. O vínculo não concede acesso ao painel ou às denúncias.
2. Para definir ou remover um responsável, o operador precisa consultar a denúncia e possuir `core.atribuir_denuncia`. Abra a ocorrência encaminhada, selecione um servidor com acesso de leitura ou a opção **Sem responsável** e salve. A alteração fica no histórico interno.
3. Transferir a denúncia remove a atribuição e mantém o prazo. O novo setor escolhe seu responsável. O cidadão identificado recebe somente o aviso de destino.
4. Em **Denúncias → Atribuição**, filtre por **Minhas em aberto**, **Encaminhadas sem responsável** ou **Revisar vínculo da equipe**. A última fila sinaliza denúncias abertas cujo responsável perdeu o vínculo, deixou de ser da equipe ou foi desativado, ou cuja secretaria foi desativada. A revisão é manual.

A atribuição individual organiza a fila. A visibilidade depende da abrangência territorial da conta.

## Abrangência territorial e retorno do cidadão

Faça backup e execute `python manage.py migrate` (0014 e 0015). A migração não concede vínculos nem privilégios globais. Antes de liberar o acesso, revise os vínculos de servidores já cadastrados.

- **Equipe de secretaria**. Em **Secretarias**, inclua o servidor no setor. Uma secretaria ativa permite consultar somente os casos destinados a ela, desde que a conta tenha permissão de consulta. Ao transferir, a equipe anterior perde a visibilidade se não tiver outro vínculo válido.
- **Equipe municipal**. Em **Acessos municipais**, associe conta e município. A conta pode atender todos os setores desse município, inclusive casos sem encaminhamento. Os vínculos se somam. Sem vínculo, a consulta não retorna registros.
- **Gestão central**. Superusuários têm abrangência global. A permissão `core.abrangencia_global` permite a outras contas atuar em todos os municípios e nos registros legados sem município, respeitando as permissões de cada operação. Reserve-a à gestão central. Os cadastros administrativos, a edição livre, a exclusão, os perfis e a gestão de permissões ficam restritos a essa abrangência.
- O recorte das denúncias também vale para mapas, relatórios, fotos, atribuições e mudanças de status. A equipe local precisa de `core.atualizar_status` para resolver casos. Transferências autorizadas continuam limitadas a destinos ativos do município.

### Resolução

Ao resolver uma denúncia, a equipe pode anexar uma foto estática JPEG ou PNG de até 5 MiB e 16 megapixels. O sistema recodifica a imagem e remove metadados. Revise o conteúdo antes do envio. Além da equipe com permissão para baixar fotos, o titular identificado poderá baixar essa evidência. A consulta anônima nunca retorna anexos.

O titular identificado ou quem possui o protocolo anônimo pode avaliar de 1 a 5 uma única vez por resolução. O formulário expira em 15 minutos. A reabertura exige selecionar um motivo e devolve o caso para **Em análise** com o prazo original. O registro de avaliações anteriores permanece no banco. Apenas a nota da resolução vigente entra na média.

### Transparência

A página pública `/transparencia/` apresenta totais municipais desde o início da série, sem pesquisa individual, fotos, mapas, nomes ou filtros livres. O mínimo de publicação é 10 denúncias por município. A taxa exige 5 resolvidas e 5 em outras situações. A satisfação exige ainda 10 notas válidas. Os limites são parâmetros de produto e devem ser revistos antes do piloto. Agregação e supressão de pequenos grupos não garantem anonimização contra cruzamentos ao longo do tempo. Em desenvolvimento, a página sinaliza o uso de dados de demonstração.

## Operação e homologação

O [guia operacional](docs/operacao.md) descreve as reservas diárias (0016), as mudanças 0017 a 0019, os avisos diários por escopo, a validação de SMTP sem envio, backups com restauração automática, o monitoramento do último snapshot e as unidades opcionais do systemd. O código não instala serviços nem habilita envios sozinho.

Para medir localmente o painel, relatórios, gravações simultâneas e restauração em um banco descartável, execute `python -m scripts.ensaio_operacional` com o ambiente virtual ativo.

### Ambiente local integrado

Para iniciar PostgreSQL, HTTPS, caixa SMTP de testes e cópias verificadas no Fedora, siga o [guia de homologação local](docs/homologacao-local.md).
