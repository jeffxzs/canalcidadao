# CPF e senha legada

O cadastro do cidadão usa a conta do Django. O formulário de gestão UsuarioForm ainda pede CPF. O administrador esconde senha_hash e restringe CPF. A listagem adia a leitura dessas colunas. Não foi identificado uso de senha_hash na autenticação. Verificar também integrações e relatórios externos com a equipe antes de concluir que os dados são dispensáveis.

1. A equipe e o órgão devem confirmar a finalidade de cada campo, eventuais obrigações de guarda e a autorização para deixar de coletar CPF.
2. Em uma entrega separada, após autorização para alterar telas, remover CPF da edição e das entradas administrativas. Impedir que a edição apague valores existentes. Testar criação, atualização, consulta e autenticação.
3. Conferir referências com `git grep -nE 'cpf|senha_hash' core`. Preservar migrações históricas. Remover referências de execução e atualizar os testes antes de retirar as colunas.
4. Em janela aprovada, suspender escritas, gerar cópia protegida e restaurá-la em ambiente separado. Conferir totais e vínculos sem imprimir dados pessoais. Ensaiar a migração de remoção somente em base descartável.
5. Só aplicar a migração destrutiva com autorização registrada e recuperação comprovada. Recriar colunas vazias não recupera valores. Para retorno, restaurar a base compatível e a versão anterior antes de reabrir escritas. Cumprir a política de descarte também nas cópias.

Nenhuma migração de remoção foi gerada.
