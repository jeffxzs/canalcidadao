# Continuidade do CidadaOn

O projeto reúne as disciplinas de Projeto de Desenvolvimento de Software e Programação para Internet do IFRN, Campus Canguaretama. A turma Informática 4 (2023.1) desenvolveu o portal para registro e acompanhamento de demandas municipais.

- Projeto Django: https://github.com/jeffxzs/canalcidadao
- Demonstração pública registrada: https://gleidsonxsz.github.io/cidadaon-demo/
- Estado recomendado: homologação isolada com dados sintéticos. O piloto municipal depende de validações técnicas e institucionais. Ainda não há evidência de atendimento real, ganho de eficiência pública ou aceitação pelos moradores.

## Histórico de integração

A tabela cobre os PRs integrados até o fechamento acadêmico. As [notas da versão 1.0.0](../CHANGELOG.md) detalham os ajustes posteriores ao PR 13.

| PR | Merge | Entrega |
|---|---|---|
| 1 | 88c64fe | Denúncia anônima, evidências, contas e permissões iniciais |
| 2 | b2a4d48 | Área do cidadão e evolução da engenharia |
| 3 | 33308a5 | Mapas, inteligência territorial e concorrência |
| 4 | 6ede827 | Atendimento, controle de acesso, retorno e transparência |
| 5 | fd82604 | Operação, cópias, alertas e homologação |
| 6 | 388ec7a | Início com cobertura municipal, ponte do RN, navegação móvel e teste |
| 7 | ebffbe5 | Portal, fila de atendimento, indicadores territoriais e ensaio operacional |
| 8 | be2bc67 | Estabilização da versão 1.0 |
| 9 | f9d3d9f | Homologação em PostgreSQL |
| 10 | 351d953 | Validação da versão 1.0 |
| 11 | 036670c | Preparação para implantação |
| 12 | ca0bb3b | Plano de melhorias e interfaces |
| 13 | 3c761fc | Privacidade, escopo municipal e atendimento completo |

Na preparação da versão 1.0, consulte o [manual de operação](operacao.md#privacidade-e-liberação). O serviço exige três configurações públicas de privacidade. Atualize o ambiente antes de reiniciar. As rotinas de cópia SQLite não cobrem PostgreSQL.

## Instalação e testes

Execute os comandos na raiz do repositório. A integração contínua usa Python 3.14 e Node 22. O README indica Python 3.12 ou superior. Use um ambiente novo e confira a disponibilidade das versões fixadas. Não reutilize ambientes copiados entre máquinas.

    python3 -m venv ../venv-cidadaon
    source ../venv-cidadaon/bin/activate
    python -m pip install -r requirements.lock -r requirements.txt
    python manage.py check
    python manage.py makemigrations --check --dry-run
    bash scripts/verificar.sh
    npm ci --ignore-scripts
    npm run browser
    npm test

Em uma instalação nova de desenvolvimento, execute python manage.py migrate e python manage.py runserver. Acesse http://127.0.0.1:8000/. Antes de migrar qualquer base existente, confirme o ambiente e faça uma cópia recuperável. O desenvolvimento usa canalcidadao.settings, banco db.sqlite3, chave .django-local-key e correio no console. Não compartilhe o console. Para equipe local, crie uma conta própria com python manage.py createsuperuser e cadastre o segundo fator com python manage.py configurar_2fa NOME_DO_USUARIO, seguindo o README. Para validar restrições, use também contas sem privilégios globais.

A CI fica em .github/workflows/qualidade.yml. scripts/verificar.sh inclui pip check, Django, migrações, ensaio curto, configuração simulada de produção, arquivos estáticos em modo de simulação, cópia e recuperação. O Playwright sobe e2e/servidor.py em 127.0.0.1:8765, com dados e e-mails de teste separados. O Chromium é instalado pelo projeto. Em Linux, confira as dependências nativas conforme a CI.

## Mapa do sistema

| Responsabilidade | Onde começar | Regra a preservar |
|---|---|---|
| Configuração e rotas | canalcidadao/common.py, settings.py, production.py, urls.py, logs.py | Separar desenvolvimento de implantação e evitar conteúdo privado em logs |
| Registro e consulta | core/forms.py, views.py, models.py | Foto opcional. A denúncia anônima não se vincula à conta, mesmo com sessão ativa |
| Conta e equipe | core/senhas.py, atividades.py, middleware.py, admin.py | Confirmação por e-mail, recuperação, TOTP da equipe e registro de atividades |
| Controle territorial | core/escopo.py, admin.py, test_escopo.py | A permissão para realizar a ação e a abrangência são controles distintos |
| Atendimento | core/encaminhamento.py, retorno.py, models.py | Triagem, prazos, atribuições, encaminhamentos e histórico |
| Mapa | core/geografia.py, dados/municipios.geojson | Goianinha, Canguaretama e Natal, RN. Localização opcional, coordenadas verificadas no servidor |
| Dados e relatórios | core/territorio.py, relatorios.py | Filtros, calor, indicadores, desempenho por secretaria e exportação CSV/PDF |
| Interface | core/templates/, core/static/, especialmente index.html, paisagem_rn.html e style.css | Preservar trabalho colaborativo, atalhos, navegação móvel e acessibilidade |
| Operação | core/saude.py, verificacoes.py, management/commands/, scripts/, deploy/ | Saúde, prontidão, alertas, SMTP, backup e restauração |

O servidor usa Python e Django, com SQLite, Pillow, django-otp, Shapely e ReportLab. A interface usa templates HTML, CSS, JavaScript e Leaflet. As geometrias municipais ficam no projeto. O uso de uma chave do Google Maps não é requisito do fluxo atual. Verifique licenças, disponibilidade e privacidade dos serviços externos de mapa e CEP antes do piloto.

### Decisões que evitam regressões

1. O identificador assinado do formulário tem validade de duas horas. Isso não define a validade do protocolo. O protocolo anônimo deve ser tratado como informação reservada. O usuário cadastrado pode acompanhar os casos associados à sua conta.
2. Em core/views.py, transaction.atomic e get_or_create distinguem o reenvio do mesmo formulário de dois pedidos independentes. A triagem e o anexo são criados apenas no primeiro registro. Não deduplicar indiscriminadamente por endereço.
3. Categoria e Bairro contextualizam Denuncia. Usuario pode estar ausente no caso anônimo. Anexo, HistoricoStatus, Notificacao e Avaliacao preservam evidências e retorno. Secretaria, RegraTriagem, Atribuicao e Encaminhamento organizam o atendimento. AcessoMunicipal, Atividade e ResumoPrazo apoiam controle e operação. Confira as migrações até 0016 antes de mexer no esquema.
4. Sem abrangência global, o filtro de denúncias considera os municípios concedidos OU as secretarias ativas vinculadas. Testar transferências e revogação em sessões abertas, inclusive em consultas e relatórios. Ocultar um botão não protege a rota.
5. Na aplicação Django, o cidadão pode reabrir uma resolução mesmo depois de avaliá-la. A nota anterior fica no histórico e sai da média vigente. A conclusão administrativa não comprova que o reparo ocorreu. Fotos, texto livre e coordenadas podem identificar pessoas mesmo sem conta.
6. Em /transparencia/ a aplicação publica totais municipais, sem consulta individual. O README registra mínimos de 10 casos, 5 resolvidos e 5 em outras situações para a taxa e 10 notas válidas para satisfação. Esses limites dependem da validação da gestão e não asseguram anonimato isoladamente.

## Roteiro de demonstração

A demonstração pública simula contas e atendimento na própria aba. Ela não compartilha o SQLite do Django. Abra uma simulação limpa com 300 casos, 100 por município. Registre o exemplo de iluminação no Centro de Goianinha, guarde RN-301, simule o atendimento, inicie a análise, marque como resolvida, consulte como cidadão e avalie. Confira 301 casos e 101 em Goianinha. O protocolo é um exemplo da simulação. Não use dados reais.

## Evidências e limites

- Em 15/12, a versão d6b0ab5 passou em scripts/verificar.sh, com 123 testes Django, sem migrações pendentes de geração, cópia restaurada e leitura verificada. O check de implantação simulada sinalizou security.W005 e security.W021. Decidir sobre HSTS para subdomínios e preload apenas depois de validar a infraestrutura e os domínios envolvidos.
- Em 15/12, os 48 testes do Playwright passaram em 33,3 s na execução local em desktop e celular. A automação com axe-core não substitui testes manuais de teclado, leitor de tela, zoom e contraste.
- O ensaio histórico em [ensaio-operacional-10k.json](ensaio-operacional-10k.json) usou 10.000 denúncias, 7.500 entradas de histórico e 1.000 anexos. Em 20 amostras, medianas de 117,5 ms para painel, 103,6 ms para CSV e 124,5 ms para PDF. Não inclui rede ou renderização. Em 100 rodadas de quatro formulários distintos e quatro envios de um mesmo formulário, 800 envios produziram 500 protocolos. Reproduzir com python -m scripts.ensaio_operacional --total 10000 --amostras 20 --rodadas 100. O ensaio curto atual não substitui o histórico.
- A auditoria de 14 controles da equipe se refere a 6ede827. docs/auditoria-engenharia.md registra outra revisão. Não considerar essas avaliações uma certificação da versão atual.

## Ordem sugerida de continuidade

1. Conferir a CI e repetir os testes de navegador após mudanças. Conferir o comportamento em celular e com teclado.
2. Preparar homologação isolada. Execute `python manage.py verificar_triagem` e confirme com cada secretaria quais categorias devem ficar na fila manual. Seguir docs/operacao.md e README.md para canalcidadao.production, domínio, HTTPS, armazenamento persistente privado, correio, proteção de segredos e logs. Verificar SMTP, cadastro, segundo fator, recuperação, alertas e monitoramento de /saude/ e /saude/prontidao/. Os exemplos de systemd não provam ativação.
3. Restaurar uma cópia externa em máquina separada, conferir integridade, histórico e anexos, medir o tempo de recuperação e registrar o resultado. Dimensionar concorrência real antes de mudar o SQLite.
4. Validar com a gestão municipal as regras de acesso, retenção, fotos, textos, prazos e indicadores. Fazer piloto controlado com uma secretaria somente após aprovação. Medir tempo de resposta, reabertura e capacidade de consulta por protocolo. Adiar o redesign amplo até definição da equipe.
