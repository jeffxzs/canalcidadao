# Cadastro, equipe e atividades

- Confirmar e-mail com código temporário na mesma sessão. Testar validade, limite de tentativas e criação única. Não guardar senha em claro.
- Verificar TOTP com django-otp no login público e administrativo. Exigir sessão verificada e provisionamento local confirmado. Testar reuso, revogação e permissões.
- Registrar ações por ID e operação sem conteúdo de denúncias ou dados de autenticação. Validar leitura restrita, negativa de alteração e registros de status e download.
- Repetir as suítes e ensaio de restauração antes de migrar a base local.
