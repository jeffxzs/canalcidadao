# Ruff em avaliação

Diagnóstico local com Ruff 0.17.8, sem modificar arquivos. Para reproduzir em ambiente isolado, instale `ruff==0.17.8` e execute na raiz do projeto.

```bash
ruff check --isolated --no-cache --statistics core canalcidadao scripts e2e
ruff check --isolated --no-cache --select E9,F63,F7,F82 core canalcidadao scripts e2e
```

No commit 9a4fc26, a primeira execução retornou 111 ocorrências. Foram 58 RUF012, 29 I001, 12 C408, 5 SIM117, 4 UP017 e 3 PLW1510. A segunda não apontou ocorrências. O recorte é uma proposta para discussão, não uma política em vigor.

A equipe deve escolher regras, tratamento das migrações geradas, versão e se a CI deve bloquear entregas. Revisar atributos de classe do Django individualmente. Separar formatação de alterações funcionais. Não foram ativados Ruff na CI ou correção automática.
