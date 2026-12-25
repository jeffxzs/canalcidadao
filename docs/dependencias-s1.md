# Dependências do portal

A conferência de requirements.lock com `pip-audit --no-deps --disable-pip -r requirements.lock` indicou 11 avisos para o Django 6.1.2. Após a atualização para 6.1.4, restou um aviso para Pillow 13.0.0. A consulta cobre as versões listadas no arquivo, sem resolver outras dependências.

O [aviso do Pillow](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) envolve operações de divisão ou resto com ImageMath. O portal não importa ImageMath. O tratamento de fotos em core/forms.py abre JPEG e PNG e aplica orientação com ImageOps. A auditoria não indicou uma versão corrigida. Manter o aviso aberto, reavaliar ao atualizar Pillow ou mudar o processamento de imagens e repetir os testes de upload.
