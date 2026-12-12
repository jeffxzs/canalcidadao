# CidadaOn · revisão de engenharia de 12/12/2026

**Decisão recomendada — manter em desenvolvimento com dados fictícios.** A publicação com dados reais depende de homologação, governança de privacidade, validação independente de segurança e recuperação operacional. O perfil de risco proposto é P3 pelo conteúdo potencialmente sensível de relatos, fotos e localizações. Essa classificação orienta o rigor, sem certificar maturidade.

## Escopo e evidência

Base local b326c40 na branch area-cidadao. Mudanças em 6bde80b e fac8524. Referência técnica Manual_Engenharia_Software_IA.md v1.0, especialmente capítulos 29, 31–33. Revisão de fluxos e configuração, testes Django, comparação SQLite e leitura dos artefatos de entrega. Não houve inspeção linha a linha de todo o histórico Git, pentest, avaliação jurídica ou acesso à infraestrutura de produção.

O cidadão pode registrar sem conta ou acompanhar registros vinculados. A equipe atende e registra transições. O protocolo dá acesso ao status anônimo. A conta limita o acesso ao histórico pessoal. A foto continua opcional. O texto e os pixels podem identificar o autor mesmo sem vínculo cadastral. O operador da implantação precisa decidir quem pode consultar dados pessoais, aprovar retenção e documentar o tratamento de pedidos de titulares.

## Arquitetura e decisões

Navegador → servidor HTTP a definir → Django WSGI/ASGI → middleware → urls → views e admin → forms e ORM → SQLite. Templates e CSS locais. Django Auth mantém identidade, Usuario guarda o perfil, Denuncia referencia bairro e categoria, Anexo guarda bytes, HistoricoStatus e Notificacao registram atendimento. SMTP configurável, sem comprovação de entrega. Nenhuma API de mapas foi adicionada.

Mantido o monólito e o banco local para evitar mudança simultânea de contratos, persistência e interface. A escrita de fotos disputa o mesmo arquivo do atendimento. Medir concorrência, tamanho, latência e tempo de restauração antes de decidir por PostgreSQL ou armazenamento separado. Os índices adicionais custam espaço e manutenção nas escritas. A reversão específica é voltar a core 0006 após cópia e ensaio, removendo apenas os índices de 0007, e retornar ao código compatível. Não reverter a proteção de anonimato de 0006.

## Achados e reavaliação

| Prioridade e confiança | Evidência inicial → intervenção | Critério verificado e risco residual |
|---|---|---|
| Alta, confirmada | CPF na listagem e ausência de política de cache comum às rotas da equipe → projeção reduzida, exclusão no admin de consulta, never_cache | core/test_engenharia.py verifica lista e detalhe. Edição autorizada ainda requer dados cadastrais. Rever acessos em operação. |
| Alta, confirmada no código | Formulário assinado sem prazo e POST sem cota local → validade de duas horas e limites por rota e origem em produção | Assinatura antiga recusada, 429, Retry-After, troca de minuto, IP e rota testados. Cache local pode ser reiniciado ou esvaziado. Proxy e múltiplos processos precisam de validação na borda. |
| Alta, lacuna operacional | Sem rotina versionada de recuperação → scripts/copia_sqlite.py e roteiro no README | Cópia privada, recusa de sobrescrita, recuperação e integridade testadas. Sem garantia contra perda do disco, cópias antigas ou comprometimento do servidor. |
| Média, confirmada | Listagens integrais → 12 denúncias, 10 avisos e 25 cadastros por página. Ordenação por chave de desempate | core/test_area_cidadao.py verifica 13 registros e 12 avisos em duas páginas. Mudanças simultâneas podem deslocar itens entre páginas. Histórico detalhado continua integral. |
| Média, confirmada | EXPLAIN das consultas de registros e avisos usava USE TEMP B-TREE FOR ORDER BY → índices denuncia_conta_data e aviso_conta_data | Os dois planos locais passaram a usar os novos índices sem aquela etapa. Não se inferiu ganho de latência ou capacidade. |
| Média, confirmada | Sem atalho para conteúdo e tabelas largas → foco visível, navegação semântica, regiões roláveis e links sublinhados | HTML do atalho verificado. Layout, contraste e experiência com teclado e leitor de tela ainda exigem validação humana. |
| Média, confirmada | Sem workflow versionado → dependências fixadas, workflow de leitura e script compartilhado | Execução local concluída. Pinos das Actions, instalação limpa e runner remoto precisam ser confirmados no GitHub. |

## Validação e ressalvas

- Python 3.15.2, Django 6.1.2, Pillow 13.0.0, SQLite local. Linha de base de 26 testes. Os cinco primeiros cenários adicionados falharam antes da correção. O módulo de cópia inicialmente estava ausente. Resultado final de 34 testes aprovados com banco de teste.
- RF1 envio, idempotência, limpeza da imagem e protocolo em core/tests.py. RF2 cadastro, login, desativação e permissões em core/test_contas.py. RF3 isolamento, notificações e paginação em core/test_area_cidadao.py. RF4 atendimento, histórico e fotos em core/tests.py. RNF de configuração, limites, privacidade e restauração em core/test_configuracao.py, core/test_engenharia.py e core/test_backup.py.
- bash scripts/verificar.sh executou pip check, check, makemigrations --check --dry-run, testes, check --deploy, migração de base nova, simulação de coleta de estáticos e migrate --check na restauração. W005 e W021 persistem. Confirmar HTTPS em todos os subdomínios e aprovar política de longo prazo antes de estender HSTS ou aderir ao preload.
- Banco local com 15 denúncias. A cópia restaurada coincidiu com a origem antes da migração. A primeira comparação após 0007 falhou e aquela cópia temporária foi descartada. Na repetição isolada 0006 → 0007, excluída a própria tabela de migrações, a única diferença foi o contador sqlite_sequence de django_migrations. Integridade local ok e nenhuma inconsistência de chaves estrangeiras. O ensaio não substitui comparação histórica da cópia descartada.
- Sem envio externo, publicação, carga, medição de RPO/RTO, testes em navegadores ou confirmação de TLS, DNS e SMTP reais. O roteiro de recuperação utiliza apenas arquivos temporários durante a verificação.

## Próximas decisões de liberação

Responsáveis propostos por função, ainda sem atribuição formal. Esforço relativo, sem compromisso de prazo.

1. Antes de dados reais, produto e privacidade (alto) devem aprovar finalidade, acesso a fotos, prazos de descarte inclusive em cópias, atendimento de titulares e comunicação de incidentes. Evidência esperada em política e ensaio de atendimento.
2. Antes de expor o serviço, infraestrutura e segurança (alto) devem validar IP efetivo, limites distribuídos, tamanho de upload, TLS, privilégios, autenticação reforçada da equipe, recuperação de conta, proteção dos logs e dependências. Exigir revisão independente e testes de homologação.
3. Antes do piloto, operação (alto) deve definir perda e indisponibilidade toleráveis, automatizar cópias cifradas externas, medir restauração e alertar sobre erros, armazenamento e atraso de cópias. Se houver suspeita de exposição, interromper o acesso afetado, preservar evidências restritas, acionar responsáveis e registrar a decisão de retorno.
4. Antes da liberação, engenharia e usuários representativos (médio) devem validar CI limpa, regressão em celular e desktop, teclado, leitor de tela, carga simultânea e retorno à versão anterior. Registrar metas e resultados e revisar os controles abaixo.

## Matriz do manual

Dos 68 itens, 8 conformes (C), 47 parciais (P), 5 não conformes (N), 7 não verificados (V) e 1 não aplicável (A). Cobertura de avaliação de 60 dos 67 aplicáveis, incluindo os parciais. A cobertura indica alcance da revisão e não equivale à aprovação.

| Controle | Critério do manual | Estado | Evidência ou lacuna |
|---|---|---|---|
| PRD-01 | Problema, público e valor definidos e validados. | P | Público definido no fluxo inicial, sem validação de campo. |
| PRD-02 | Escopo, MVP, não objetivos, roadmap, custos e prioridades definidos. | P | Escopo descrito no README, custos sem estimativa. |
| PRD-03 | Riscos, responsáveis, dependências e indicadores registrados. | P | Plano acima propõe funções, sem titular formal. |
| REQ-01 | RF, RNF e regras de negócio identificados e testáveis. | C | RF1 a RF4 ligados aos casos Django. |
| REQ-02 | Fluxos alternativos, erros, permissões e critérios de aceitação definidos. | C | Casos negativos de acesso e reenvio em core/tests.py e test_contas.py. |
| REQ-03 | Rastreabilidade requisito → implementação → teste → entrega. | P | Testes e commits locais rastreados, release pendente. |
| ARC-01 | Arquitetura proporcional ao domínio, escala e risco; decisões justificadas. | C | Monólito e decisão de persistência justificadas acima. |
| ARC-02 | Módulos, dados, interfaces, dependências e implantação mapeados. | P | Fluxos mapeados, topologia final desconhecida. |
| ARC-03 | Fronteiras de confiança e comportamento sob falhas definidos. | P | Separação de ambientes e transações, proxy ainda indefinido. |
| ARC-04 | Alternativas, custos, evolução e lock-in avaliados. | P | Critérios para evolução descritos, custos sem medição. |
| DEV-01 | Repositório, ambiente reproduzível, versões e lockfiles adequados. | P | requirements.lock local, instalação em máquina limpa pendente. |
| DEV-02 | Código coeso, organizado, sem duplicação de regras ou abstrações inúteis. | P | Forms e modelos separados, repetição em CRUDs de equipe. |
| DEV-03 | Formatação, lint, tipos e tratamento de erros adequados. | P | Tratamento de erros testado em parte, sem lint e análise de tipos. |
| DEV-04 | Validação no servidor e invariantes testados; concorrência considerada. | P | Transações e estado anterior testados sem concorrência real. |
| UX-01 | Fluxos, interface responsiva e estados de carregamento/erro/vazio/sucesso. | P | Estados vazios em templates e paginação testada, celular pendente. |
| UX-02 | Acessibilidade, teclado, foco, contraste e semântica avaliados. | P | Atalho e estilos de foco, sem ensaio assistivo. |
| UX-03 | Internacionalização/compatibilidade quando necessárias; testes com usuários. | V | Sem avaliação por usuários e navegadores. |
| API-01 | Contratos, formatos, status, erros e versão documentados. | P | URLs HTML e erros cobertos em testes, contrato incompleto. |
| API-02 | Paginação, limites, timeout, idempotência e retries conforme necessidade. | P | Páginas e reenvio cobertos, faltam limites na borda. |
| API-03 | Integrações externas e webhooks autenticados, validados e monitorados. | A | Não há API externa de negócio nem webhook ativo no fluxo avaliado. |
| DAT-01 | Modelo, tipos, constraints, relacionamentos e ownership coerentes. | P | Restrição de anonimato e FKs, perfis legados ainda coexistem. |
| DAT-02 | Transações, concorrência, precisão monetária e datas tratadas. | P | Atomicidade coberta, disputa entre escritores não medida. |
| DAT-03 | Migrações versionadas e testadas; plano para dados existentes. | C | Migração 0007 testada em base nova e ensaio reversível. |
| DAT-04 | Consultas, índices, retenção, qualidade e isolamento avaliados. | P | EXPLAIN verificado, retenção pendente. |
| SEC-01 | Threat model, ativos, fluxos e ameaças com risco/mitigação. | P | Ativos e fluxos descritos, falta revisão independente. |
| SEC-02 | Autenticação apropriada, senhas com hash seguro, recuperação e MFA conforme risco. | P | Django Auth presente, recuperação e MFA pendentes. |
| SEC-03 | Sessões/tokens, expiração, revogação e cookies configurados corretamente. | P | Expiração e cookies configurados, revogação operacional pendente. |
| SEC-04 | Autorização por objeto, ação, campo e tenant; testes negativos. | P | Testes negativos de contas e fotos, matriz de produção não exercitada. |
| SEC-05 | Injeções, XSS, CSRF, SSRF, traversal e deserialização avaliados. | P | CSRF testado, demais classes sem verificação abrangente. |
| SEC-06 | Upload, mass assignment, abuso, rate limits e concorrência protegidos. | P | Imagem e 429 testados, carga concorrente pendente. |
| SEC-07 | TLS, headers, CORS e exposição de serviços adequados. | P | production.py e check --deploy com dois avisos, TLS real desconhecido. |
| SEC-08 | Segredos protegidos, sem credenciais em Git, bundles, logs ou imagens. | P | Chave externa e arquivos ignorados, histórico e logs sem varredura. |
| SEC-09 | Hardening, menor privilégio, patching e segregação de ambientes. | P | Perfis distintos, sem inspeção do servidor. |
| SEC-10 | Logs de segurança, auditoria e processo de vulnerabilidades. | P | Histórico de atendimento existe, falta trilha de segurança operacional. |
| SEC-11 | Dependências, licenças, SCA e inventário/SBOM conforme risco. | P | Freeze e pip check não cobrem licenças ou vulnerabilidades. |
| SEC-12 | SAST/DAST/secret/container/IaC scans conforme aplicabilidade e triagem. | V | Sem relatório de ferramentas de análise independente. |
| SEC-13 | Pipeline, artefatos, credenciais e origem protegidos. | P | Workflow de leitura com referências fixadas, execução remota pendente. |
| PRIV-01 | Inventário, finalidade, base legal e minimização avaliados. | P | CPF reduzido, base legal sem avaliação. |
| PRIV-02 | Direitos dos titulares, retenção, exclusão e transparência implementados quando aplicáveis. | N | Sem política implementada de retenção e direitos. |
| PRIV-03 | Fornecedores, compartilhamento, incidentes e obrigações setoriais mapeados. | V | Fornecedores e obrigações ainda não confirmados. |
| PRIV-04 | Dados reais protegidos; exemplos, logs e testes não expõem dados indevidos. | P | Testes com exemplos sintéticos, operação não inspecionada. |
| QA-01 | Estratégia de testes orientada por risco e requisitos. | C | Cenários priorizados por sigilo e integridade no plano e na suíte. |
| QA-02 | Testes unitários e de integração dos comportamentos essenciais. | C | Testes locais de integração e componentes executados. |
| QA-03 | E2E, aceitação, regressão e fluxos negativos pertinentes. | P | Cliente Django e fluxos negativos, sem E2E de navegador. |
| QA-04 | Desempenho, compatibilidade, acessibilidade e recuperação quando requeridos. | P | Recuperação isolada, carga e tecnologia assistiva pendentes. |
| QA-05 | Resultados, ambiente, commit, falhas e limitações registrados. | C | Ambiente, commits, resultados e restrições registrados. |
| SCM-01 | Git, commits, revisão e proteção de branch proporcionais ao risco. | P | Git local com commits, revisão e regras remotas pendentes. |
| SCM-02 | Configuração, releases e mudanças rastreáveis. | P | Migrações e versões registradas, sem release validada. |
| CICD-01 | Build reproduzível e verificações automatizadas conforme projeto. | P | Roteiro local passou, runner externo não executado. |
| CICD-02 | Ambientes, credenciais e dados separados adequadamente. | C | Configurações separadas e teste em destino temporário. |
| CICD-03 | Artefato versionado, aprovação, migração, deploy e rollback planejados. | P | Reversão documentada, implantação não ensaiada no servidor. |
| INF-01 | Rede, DNS, HTTPS, proxy e configuração de runtime adequados. | V | DNS, rede e proxy fora da verificação local. |
| INF-02 | Banco e administração com exposição mínima; storage persistente. | P | Caminho externo obrigatório, permissões do host não verificadas. |
| INF-03 | Imagens, dependências, IaC e permissões revisadas quando usados. | V | Infraestrutura alvo não disponibilizada. |
| INF-04 | Capacidade, custos, quotas, backups e responsabilidade do fornecedor avaliados. | V | Sem métricas de capacidade ou custos do fornecedor. |
| PERF-01 | Metas mensuráveis, baseline, profiling e testes de carga conforme requisito. | N | Sem metas e teste de carga. |
| PERF-02 | Otimizações justificadas; cache e escala não comprometem consistência ou acesso. | P | Plano SQL melhorado, consistência sob carga pendente. |
| OBS-01 | Logs estruturados e sanitizados, métricas e correlação. | N | Sem correlação e telemetria estruturada no projeto. |
| OBS-02 | Healthchecks e alertas acionáveis com responsável. | N | Sem monitoramento ativo de disponibilidade e alertas. |
| SRE-01 | SLI/SLO, capacidade, comportamento em falhas e resiliência conforme risco. | P | Procedimento de falha descrito, faltam objetivos acordados. |
| BCK-01 | Backups automatizados, protegidos, com retenção e monitoramento. | P | Cópia privada implementada, sem agendamento ou retenção gerenciada. |
| BCK-02 | Restauração isolada testada e RPO/RTO avaliados. | P | Restauração ensaiada, tempos e perda aceitável não definidos. |
| DOC-01 | README, setup, execução e testes reproduzíveis. | P | README e script verificados no ambiente existente, instalação limpa pendente. |
| DOC-02 | Requisitos, ADRs, arquitetura, dados, APIs e segurança documentados. | P | Decisões e dados mapeados, documentação de contratos incompleta. |
| DOC-03 | Deploy, suporte, runbooks e recuperação documentados conforme risco. | P | Roteiro de recuperação, sem simulação de plantão. |
| OPS-01 | Suporte, incidentes, manutenção, atualizações e responsáveis definidos. | P | Resposta inicial proposta, responsáveis sem atribuição. |
| OPS-02 | Feedback, métricas, custos, dívida técnica e riscos revisados. | V | Sem evidência de rotina de revisão em operação. |
| EOL-01 | Plano de depreciação, exportação/migração, retenção e revogação quando pertinente. | N | Sem plano formal de descontinuação ou expurgo. |
