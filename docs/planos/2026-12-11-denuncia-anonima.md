# Plano de implementação da denúncia anônima

O cidadão descreve a ocorrência, informa o endereço, escolhe o bairro e a categoria e recebe um protocolo. Na consulta, o protocolo dá acesso ao status da denúncia. O fluxo dispensa conta e login.

- Adicionar um protocolo UUID único e opcional à denúncia e tornar o vínculo com usuário opcional. A migração preserva registros existentes.
- Criar formulário público com os campos da ocorrência. O servidor atribui anonimato, status Recebida e prioridade Normal. O identificador assinado do formulário reaproveita o mesmo protocolo em reenvios.
- Receber o protocolo por formulário POST e exibir apenas o status da denúncia. Marcar as respostas que exibem protocolo ou status para evitar armazenamento em cache.
- Adicionar os dois acessos à página inicial e verificar migrações, envio, reenvio, validação e consulta com o cliente de testes do Django.
