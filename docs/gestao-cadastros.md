# Decisão sobre cadastros

As rotas /categorias/, /bairros/ e /usuarios/ coexistem com o painel. Os atalhos da área da equipe levam ao painel. As duas entradas usam os mesmos formulários de validação para categorias, bairros e perfis.

Antes de decidir, os docentes devem confirmar se a avaliação exige formulários próprios. A equipe deve comparar, por perfil, permissões de consulta, inclusão, edição e remoção, campos protegidos, escopo municipal e registro de atividades. O cadastro de perfis de cidadãos não equivale à gestão das contas de autenticação.

Se houver exigência acadêmica ou diferença funcional relevante, manter as rotas e compartilhar as validações. Se a equipe aprovar a unificação, testar a equivalência, revisar menus, favoritos e documentação, e prever retorno à versão anterior. Não redirecionar automaticamente pedidos de escrita. Validar acesso direto, revogação e segundo fator antes de desativar qualquer rota.

A retirada definitiva das rotas aguarda confirmação dos docentes. Nenhuma tela foi apagada.

## Comparação da versão 1.0

O teste em core/test_gestao.py cobre as listas e os formulários de inclusão dos três recursos em ambas as entradas. Mesmo com permissões por operação, um funcionário sem abrangência global recebe 403. Nos perfis, as consultas diretas de listagem, edição e confirmação de remoção deixam CPF e senha legada fora do SELECT. O cabeçalho consulta apenas a existência de perfil quando a relação ainda não foi carregada.

A prévia de exclusão do Django faz consultas adicionais com junções para conferir dependências. Essas consultas podem carregar colunas legadas de registros relacionados. Os campos continuam fora dos formulários. Foram mantidas a proteção das relações e a revisão de exclusão do Django. Este teste não comprova a eliminação dos campos do banco nem a equivalência de todas as operações.
