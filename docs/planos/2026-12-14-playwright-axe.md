# Testes de navegador sem alteração visual

1. Validar fluxo anônimo, protocolo e persistência do tema em Chromium desktop e celular emulado.
2. Servir o Django apenas em loopback, com SQLite temporário e dados sintéticos. Bloquear requisições externas.
3. Executar axe-core nos dois temas. Registrar eventuais problemas existentes por regra, página e elemento. Falhar em regressões.
4. Integrar à verificação do GitHub, repetir testes Django e confirmar que templates e estáticos não mudaram.
