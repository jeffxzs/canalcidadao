# Servidor acadêmico no Fedora

O computador executa a aplicação e o PostgreSQL da homologação. A sessão do usuário precisa estar ativa e o computador acordado. A inicialização ocorre no login pelo arquivo local de início automático. O banco persistente e as cópias ficam fora do repositório em `../homologacao-rn/`. Use apenas dados fictícios.

Acesse [o portal](https://localhost:18443/) ou [a equipe](https://localhost:18443/admin/). O painel exige senha e código temporário do autenticador. A rede externa não tem acesso direto às portas locais.

## Conferência

Na raiz do repositório, execute `python3 -m scripts.verificar_servidor`. O diagnóstico confere a escuta TCP dos quatro serviços, o HTTPS com o certificado local, a prontidão e a presença de uma cópia recente. Use `bash scripts/homologacao_local.sh --backup` para gerar e restaurar uma cópia em banco temporário.

Se já houver uma conta de equipe reservada sem autenticador, conclua o primeiro acesso em terminal privado com `../homologacao-rn/venv/bin/python -m scripts.ativar_equipe USUARIO` usando as bibliotecas locais indicadas em `scripts/homologacao_local.sh`. O comando não substitui um autenticador já cadastrado. Não compartilhe a chave ou os códigos.

## Limites

O correio é de teste. Uma cópia no mesmo disco não protege contra perda do equipamento. Antes de uso externo, providencie domínio, certificado público, monitoramento e restauração testada fora da máquina. Mantenha o PostgreSQL privado. O uso municipal depende de autorização e das validações em [operação](operacao.md).
