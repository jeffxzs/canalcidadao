# CPF e senha legada

O cadastro do cidadão usa a conta do Django. Os formulários de gestão e o painel excluem CPF e senha_hash. A edição preserva valores antigos. A listagem adia a leitura dessas colunas. Não foi identificado uso de senha_hash na autenticação. Verificar também integrações e relatórios externos com a equipe antes de concluir que os dados são dispensáveis.

1. A equipe e o órgão devem confirmar a finalidade de cada campo, eventuais obrigações de guarda e a autorização para remover os dados antigos.
2. Manter o teste de criação e edição em core.test_engenharia para confirmar que campos enviados manualmente são ignorados.
3. Conferir referências com `git grep -nE 'cpf|senha_hash' core`. Preservar migrações históricas. Remover referências de execução e atualizar os testes antes de retirar as colunas.
4. Em janela aprovada, suspender escritas, gerar cópia protegida e restaurá-la em ambiente separado. Conferir totais e vínculos sem imprimir dados pessoais. Ensaiar a migração de remoção somente em base descartável.
5. Só aplicar a migração destrutiva com autorização registrada e recuperação comprovada. Recriar colunas vazias não recupera valores. Para retorno, restaurar a base compatível e a versão anterior antes de reabrir escritas. Cumprir a política de descarte também nas cópias.

Nenhuma migração de remoção foi gerada.
