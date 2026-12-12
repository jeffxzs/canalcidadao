# Revisão incremental do CidadaOn

Base b326c40, 26 testes verdes. Manter Django, SQLite, URLs e identidade visual.

1. SEC-03/06, PRIV-01. Testar sigilo de CPF, cache, tempo de assinatura e limites de requisição em core/test_engenharia.py. Corrigir no admin, views, formulários e middleware. Verificar 429 e isolamento por origem.
2. PERF-02, UX-02. Paginar registros e avisos separadamente, medir consultas e conferir navegação por teclado nos templates. Conferir índices com EXPLAIN em cópia.
3. BCK-02, CICD-01. Testar cópia e restauração isoladas e automatizar os comandos locais de validação.
4. QA-05. Repetir a suíte integral, registrar controles e condições de publicação em docs.
