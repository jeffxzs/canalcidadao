# Método

Como a equipe do CidadaOn trabalha. Saiu de `docs/metodos-e-skills.md`, `docs/continuidade.md`, `README.md`, `CHANGELOG.md` e do histórico de PRs.

## Nome

`[A CONFIRMAR: nome do método]`

## Sete passos do trabalho

1. **Ler antes.** Ler a solicitação, a documentação, a branch e o diff. Separar o pedido do que foi citado em anexos.
2. **Definir uma entrega curta e verificável.** Registrar decisões maiores em `docs/superpowers/`.
3. **Escrever o teste primeiro.** Reproduzir a falha com um teste de regressão, fazer a menor correção, repetir o teste e revisar o diff.
4. **Testar servidor e interface.** Cobrir acesso anônimo, titular, terceiro, funcionário de outra secretaria, acesso municipal e global. No navegador, conferir telas estreitas, foco, erros e dados longos.
5. **Revisar proporcional ao risco.** Mudança de texto pede revisão simples. Mudança em autorização, identidade, arquivos, localização ou publicação de dados pede revisão das fronteiras afetadas.
6. **Verificar antes de encerrar.** Rodar `bash scripts/verificar.sh`, `ruff check .` e `npm test` em ambiente de desenvolvimento. Registrar comandos executados, resultados e limitações.
7. **Registrar e fechar.** Informar arquivos alterados, evidência, risco residual e próximos passos. Fazer commits por assunto, em branches, preservando a autoria coletiva.

## Decisões que o método protege

- Acesso anônimo sem vínculo com a conta conectada.
- Foto e localização opcionais.
- Atendimento nos três municípios.
- Triagem manual como padrão onde não há regra de destino.
- A resposta ao cidadão nunca expõe a justificativa interna.
- A transparência pública só publica totais agregados, com mínimos de publicação.
- A demonstração estática não se confunde com a aplicação Django.
- Nenhum teste usa dados pessoais reais.

## Como a verificação roda

`.github/workflows/qualidade.yml` executa em push e pull request: Ruff, `scripts/verificar.sh`, `scripts/homologar.sh`, Playwright com axe e a suíte no PostgreSQL 17. O workflow de dependências roda semanalmente o `pip-audit` e a auditoria do npm.

## Evidência mais recente

Homologação acadêmica de 26/12/2026, código 5af2186: 168 aprovações no SQLite, 169 no PostgreSQL, 78 aprovações no Playwright e Ruff aprovado. O alerta do Pillow 13.0.0 continua aberto.

## O que fica a confirmar

- `[A CONFIRMAR: nome do método]`
- `[A CONFIRMAR: quem decide o escopo de cada entrega]`
- `[A CONFIRMAR: rotina de revisão por outra pessoa da equipe]`
