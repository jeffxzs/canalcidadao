# Verificação com Ruff

A etapa Django da integração contínua executa as regras mínimas antes dos testes. Na raiz do projeto, execute os comandos em um ambiente virtual.

```bash
python -m pip install ruff==0.17.8
ruff check .
```

O arquivo ruff.toml seleciona E9, F63, F7 e F82. O objetivo é detectar erros de sintaxe, comparações e estruturas inválidas e nomes indefinidos. O teste também cobre as migrações. Não há formatação automática ou alteração dos arquivos.

Para levantar oportunidades de manutenção, execute `ruff check --isolated --no-cache --statistics core canalcidadao scripts e2e`. Esse levantamento mais amplo não bloqueia entregas. Revisar atributos de classe do Django individualmente e separar formatação de correções funcionais.
