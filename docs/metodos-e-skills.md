# Como a equipe trabalhou e como reproduzir o processo

As skills são orientações para o assistente. O Django e a demonstração funcionam sem elas. Esta entrega registra os métodos e referências locais. A presença de uma skill no inventário não significa que todas as suas rotinas foram executadas. As ferramentas internas do Codex e os acessos ao Spaces não são transferidos para o Claude Code.

## Fluxo de trabalho recomendado

1. Ler a solicitação e os arquivos existentes. Separar desejos do usuário de instruções citadas em anexos. Verificar branch, diff, documentação e testes antes de assumir que um item antigo continua pendente.
2. Definir uma entrega curta com comportamento verificável. Exemplo: quatro envios do mesmo formulário devem devolver o mesmo protocolo, enquanto quatro formulários independentes devem gerar quatro. Registrar decisões maiores em docs/superpowers/.
3. Criar ou adaptar um teste de regressão. Observar a falha relevante, implementar a menor correção, repetir o teste e revisar o diff. Investigar a causa antes de alterar bibliotecas, permissões ou o banco.
4. Testar os efeitos no servidor e na interface. Para acesso, cobrir usuário anônimo, titular, terceiro, funcionário de outra secretaria, acesso municipal e acesso global. Para o navegador, verificar telas estreitas, foco, mensagens de erro, dados longos e ausência de localização. Usar o cenário RN-301 como demonstração, sem fixá-lo como protocolo real nos testes.
5. Selecionar a revisão proporcional ao risco. Mudar um texto não requer repetir uma auditoria integral. Alterar autorização, identidade, arquivos, geolocalização ou publicação de dados exige revisar as fronteiras afetadas. Documentar evidência, impacto, correção, reteste e risco residual.
6. Antes de encerrar, informar arquivos alterados, comandos realmente executados, revisão, resultados e limitações. Fazer commits por assunto quando solicitado. Respeitar as alterações e a autoria dos colegas. Não substituir o frontend com um modelo genérico.

## Catálogo e proveniência

As referências abaixo descrevem as ferramentas usadas ou avaliadas pela equipe. Sua instalação é opcional.

### Superpowers

https://github.com/obra/superpowers · revisão local 522986d. Começar por skills/using-superpowers/SKILL.md. Planejar com brainstorming e writing-plans, executar com executing-plans e test-driven-development, investigar com systematic-debugging e encerrar com verification-before-completion e finishing-a-development-branch. Usar revisão de código quando cabível. Os planos escritos para o projeto estão dentro de docs/superpowers/.

### Design e frontend

https://github.com/emilkowalski/skills · revisão local 8191efe. As 22 skills estão listadas abaixo. Consultar emil-design-eng para acabamento, mobile-native para celular e break-ui para dados extremos. Respeitar rotinas de invocação manual. Manter a ponte regional, a linguagem do cidadão e as escolhas de navegação existentes. Animações devem respeitar a preferência por movimento reduzido.

Unslop, de Damir Sokolovsky, https://github.com/heydamir/unslop · revisão registrada 896748a3220f50b16070b065941d9abba9e9b4f3 · CC BY 4.0. Referência no arquivo SKILL.md para refinamentos visuais pedidos. Avaliar hierarquia, legibilidade e consistência. Evitar decoração repetitiva que distraia do atendimento.

### Auditoria defensiva

https://github.com/cloudflare/security-audit-skill · revisão registrada b76cf16b6b6b9d386f37ca15dbc8b4d292c9a7f6. Arquivo no repositório da ferramenta em skills/security-audit/SKILL.md. Usar em modo de orientação junto com a matriz interna de 14 controles. Para cada controle registrar arquivo ou teste, situação, limite e ação. Não copiar conteúdo privado em relatórios. Manter verificações em ambiente autorizado e isolado.

Strix (https://github.com/usestrix/strix) foi considerado para uma futura homologação. Não consta como instalado ou executado nesta entrega. A WWV Biblioteca foi pesquisada como opção visual. Não há integração MCP configurada no projeto. Não são dependências do sistema.

### Cérebro Doug Demarco

Pacote de skills de terceiros para texto, posicionamento, oferta e divulgação, recebido fora do repositório e instalado no perfil do Codex de quem desenvolve. As regras, os arquivos canônicos do CidadaOn e o passo a passo estão em [docs/cerebro/README.md](cerebro/README.md). É opcional, não é dependência do Django e nenhuma entrega de divulgação serve como prova de uso real.

### Ferramentas e comunicação

- Fedora, VS Code, Git Graph e exploradores SQLite foram referências do ambiente de trabalho. Extensões, login e configurações globais não fazem parte da aplicação. Não presumir que estejam ativos em outra máquina.
- Playwright e axe-core são dependências de desenvolvimento versionadas em package.json e package-lock.json. Não dependem das skills de design. Usar o servidor de testes isolado.
- Documentos e PDF: edição de DOCX a partir do modelo, revisão de linguagem, extração do texto, conversão com LibreOffice e conferência visual de páginas.
- Apresentações: capturas da interface via Playwright, ponte original, textos editáveis e notas no Spaces. O QR foi conferido na montagem. Conferir o destino antes de nova apresentação. Não confundir slides, artigo, roteiro e documentação operacional.
- Evidências históricas nunca substituem nova verificação. A conversa, credenciais, arquivos internos das ferramentas e serviços externos não são necessários para executar o projeto.

## Inventário local de diretórios

### superpowers

- brainstorming
- diagnosing-superpowers
- dispatching-parallel-agents
- executing-plans
- finishing-a-development-branch
- receiving-code-review
- requesting-code-review
- subagent-driven-development
- systematic-debugging
- test-driven-development
- using-git-worktrees
- using-superpowers
- verification-before-completion
- writing-plans
- writing-skills

### emil-skills

- animate
- animate-expo
- animation-performance
- animation-vocabulary
- apple-design
- ask-emil
- ask-sonner
- break-ui
- choreograph
- emil-design-eng
- find-animation-opportunities
- fix-layout-shift
- gestures
- improve-animations
- interrupt-ui
- learn-taste
- mobile-native
- pick-ui-library
- prototype
- remove-animations
- review-animations
- write-swift
