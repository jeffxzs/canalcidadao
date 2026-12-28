# Foto da denúncia anônima

- Aceitar uma foto opcional em JPEG ou PNG de até 5 MiB e 16 megapixels. Validar pelo conteúdo e gerar uma nova imagem sem metadados.
- Gravar a foto e a denúncia na mesma transação usando a entidade Anexo. Preservar os anexos cadastrados por caminho e o protocolo em reenvios.
- Exibir o download na página da denúncia no painel do Django e aplicar a mesma permissão de consulta da denúncia. A consulta pública continua retornando apenas o status.
- Verificar upload válido, metadados, arquivo inválido, limites, reenvio e permissões de download.
