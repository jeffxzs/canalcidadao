# CidadaOn · piloto acadêmico · 25/12/2026

**Recomendação — usar somente a demonstração estática com exemplos fictícios para o público.** Manter o Django em homologação restrita. O aviso nos formulários orienta o visitante, mas o servidor ainda pode receber e gravar conteúdo real.

1. Antes de divulgar, a equipe deve conferir no endereço final se a demonstração está isolada, sem envio de relatos, anexos ou localização ao servidor de atendimento.
2. Antes de expor uploads, a manutenção deve reavaliar o alerta do Pillow e registrar a mitigação ou atualização testada.
3. Antes de qualquer atendimento real, o responsável institucional deve definir quem acessa, por quanto tempo guarda e como descarta relatos e fotos.

## Escopo e limites

Revisão local de ca0bb3b a 5e21685. O visitante consulta por protocolo, o titular acompanha registros vinculados e a equipe opera por permissão e escopo territorial e de secretaria. Supervisores exigem atenção especial na atribuição de privilégios. Texto, foto, IP, localização, protocolo e códigos de autenticação precisam de proteção entre navegador, proxy, Django, banco, cópias e integrações de mapas e correio. O ambiente publicado ficou fora do ensaio.

P1 indica revisão antes de expor a função ao público. P2 indica trabalho antes de aceitar dados reais. As consequências são riscos possíveis. As evidências têm o alcance dos testes indicados.

| Controle | Situação | Evidência | Consequência | Responsável e critério de aceite |
|---|---|---|---|---|
| 08 · P1 Anonimato | parcial | core/test_contas.py:46 e core/test_engenharia.py:122, vínculo e aviso | Texto livre pode identificar pessoas | Equipe de demonstração verifica que os exemplos não transmitem dados pessoais e que o protocolo não aparece nos logs externos |
| 13 · P1 Repositório e dependências | parcial | pip-audit em requirements.lock apontou Pillow 13.0.0, CVE-2026-137940, sem versão corrigida indicada | Possível risco no processamento de imagens, aplicabilidade ainda incerta | Manutenção registra decisão sobre a dependência e revisa o histórico integral antes de liberar uploads |
| 01 · P1 Escopo | coberto no cenário testado | core/test_escopo.py:28,53,65 e core/test_engenharia.py:106 | Acesso entre setores | Gestão confere perfis de teste e confirma que rotas diretas respeitam as atribuições |
| 02 · P1 Acesso por objeto | coberto no cenário testado | core/test_area_cidadao.py:38 e core/tests.py:149 | Exposição de registros ou anexos de terceiros | Operação confirma bloqueio também no servidor de mídia de destino |
| 03 · P1 Configuração | parcial | canalcidadao/production.py:42–55 e check --deploy local | Configuração de destino pode divergir | Operação documenta rotação de chaves e confirma segregação de ambientes |
| 10 · P1 Sessões | parcial | core/test_identidade.py:92,98 e core/test_engenharia.py:40, segundo fator e CSRF | Uso indevido de sessão | Operação valida cookies HTTPS e recuperação do segundo fator com conta de teste no destino |
| 05 · P1 Limites | parcial | core/test_engenharia.py:71, core/tests.py:108–133 e scripts/testar_proxy.sh | Esgotamento de recursos | Infraestrutura confirma cotas por origem e conta na cadeia real de proxies |
| 11 · P1 Integrações | parcial | core/avisos.py:16–38 e core/test_mapas.py:22 | Destinatário ou provedor pode receber dados indevidos | Equipe confere tráfego de mapas, alternativa manual e mensagem sem notas internas em caixa de teste |
| 12 · P1 Conteúdo | parcial | core/test_dashboard.py:73 e core/relatorios.py:55, exportação | Interpretação indevida em planilha ou navegador | Desenvolvimento confirma exibição literal em mapas, HTML e relatórios com exemplos sintéticos |
| 09 · P2 Cadastro | parcial | core/test_engenharia.py:83 e core/test_contas.py:65,77 | CPF legado permanece armazenado | Gestão define política para registros antigos e valida concessão e revogação de privilégios |
| 14 · P2 Banco e fotos | parcial | scripts/ensaio_postgres.sh e core/tests.py:121 | Perda do host ou retenção indevida | Operação restaura cópia externa em outro host e registra prazo de descarte aprovado |
| 07 · P2 Concorrência | parcial | core/test_concorrencia_status.py:17 e core/tests.py:73 | Reenvio simultâneo pode duplicar avisos | Desenvolvimento testa envios simultâneos e confirma um protocolo e uma notificação por evento |
| 04 · P2 Integridade | coberto no cenário testado | core/tests.py:39,256, anonimato e campos iniciais | Atribuição incorreta | Produto ratifica valores iniciais e mantém testes de campos controlados pelo servidor |
| 06 · P2 Atendimento | parcial | core/tests.py:261,294, justificativa e resposta pública | Transição inconsistente ou divulgação de nota | Supervisão aprova transições e verifica a separação entre histórico interno e resposta pública |

## Verificações e decisões

A cópia Git é rasa, com 99 commits acessíveis antes deste relatório. A listagem de arquivos rastreados não encontrou .env nem extensões key, pem, dump, sqlite3 ou eml. Isso não comprova ausência de segredos no conteúdo ou no histórico. A busca por ImageMath em arquivos Python rastreados não encontrou uso direto. O alerta continua aberto.

HTTPS local respondeu 200 na página inicial, saúde, prontidão, CSS e fonte. O SMTP local aceitou uma mensagem com TLS sem autenticação. Caddy e Django confirmaram substituição do cabeçalho de origem e cotas independentes. W005 e W021 continuam para avaliação de HSTS em subdomínios e preload pelo responsável pelo domínio. Não houve validação de DNS, certificado público, entrega externa ou carga nesta rodada.

Na revisão de 5e21685, scripts/verificar.sh e scripts/ensaio_postgres.sh registraram 156 aprovações e uma exclusão por banco. A disputa de escrita roda só em PostgreSQL e a cópia física só em SQLite. A restauração em outro cluster local recuperou 49 bairros, 300 denúncias, 225 eventos e 30 fotos. Ruff passou nas regras mínimas. O npm test registrou 66 aprovações. O [ensaio de acessibilidade](acessibilidade-piloto.md) complementa a automação. Faltam avaliação humana com leitor de tela e aparelho físico.

A equipe e os docentes ainda precisam decidir se as rotas acadêmicas redundantes devem permanecer. Os autores e a instituição devem confirmar a licença antes de conceder direitos de reutilização. A publicação da demonstração e a autorização para receber denúncias reais são decisões separadas.

## Atualização do controle 07 na etapa 3

O ensaio PostgreSQL de `core/test_concorrencia_envio.py` sincroniza duas conexões imediatamente antes da inserção. Os dois pedidos usam o mesmo formulário identificado com foto e uma regra de triagem ativa. Ambos retornaram a mesma página de acompanhamento. A base registrou uma denúncia, uma foto, um encaminhamento e uma notificação interna para o titular. O cenário complementa o teste de mudança de status simultânea. Ele não mede capacidade de carga nem entrega SMTP externa.
