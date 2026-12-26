# Dependências do portal

A conferência de requirements.lock com `pip-audit --no-deps --disable-pip -r requirements.lock` indicou 11 avisos para o Django 6.1.2. Após a atualização para 6.1.4, restou um aviso para Pillow 13.0.0. A consulta cobre as versões listadas no arquivo, sem resolver outras dependências.

O [aviso do Pillow](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) envolve operações de divisão ou resto com ImageMath. O portal não importa ImageMath. O tratamento de fotos em core/forms.py abre JPEG e PNG e aplica orientação com ImageOps. A auditoria não indicou uma versão corrigida. Manter o aviso aberto, reavaliar ao atualizar Pillow ou mudar o processamento de imagens e repetir os testes de upload.

## Reavaliação de 25/12/2026

Com pip-audit 2.10.1 e npm instalados, execute `bash scripts/auditar_dependencias.sh`. A rotina verifica versões explícitas do portal, da implantação e dos ensaios e o lock do npm. Não resolve dependências Python transitivas ausentes dos arquivos. O fluxo independente do GitHub Actions permite execução manual e semanal após integração na branch padrão. Um alerta ou erro de consulta resulta em saída não zero.

A execução local encontrou CVE-2026-137940 e nenhum aviso npm. O comunicado oficial acima indica Pillow 13.1.0 como versão corrigida, mas o índice consultado ainda não forneceu essa distribuição. Não houve supressão do alerta. Antes de liberar uploads em produção, conferir a disponibilidade, atualizar requirements.txt e requirements.lock em conjunto e repetir a auditoria e os testes de foto. A ausência de chamadas diretas a ImageMath não comprova ausência de risco em toda a cadeia.

## Conferência da versão acadêmica 1.0

Em 26/12/2026 a comparação por nome e versão com o ambiente de homologação encontrou o pacote psycopg-binary instalado pelo extra de psycopg e ausente na análise sem resolução. A declaração explícita em deploy/requirements-postgresql.txt inclui esse pacote na auditoria. Mantenha as duas versões sincronizadas. A ferramenta pip fica fora do inventário da aplicação.
