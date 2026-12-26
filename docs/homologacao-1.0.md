# Homologação acadêmica de 26/12/2026

**Resultado do código 5af2186 — aprovado para exercícios locais com dados fictícios.** As verificações abaixo não autorizam atendimento municipal. A versão pública da aplicação e o recebimento de denúncias reais ficam fora deste aceite.

## Aplicação e dados

O serviço do Fedora reiniciou com o código desta revisão. A conferência de migrações no PostgreSQL da homologação não apontou operações pendentes. Antes e depois do reinício, a restauração de cada cópia temporária confirmou 301 denúncias, 225 eventos e 30 fotos. O painel contabilizou 100 denúncias de Canguaretama, 100 de Goianinha e 101 de Natal.

Com o certificado local validado, as onze rotas consultadas responderam HTTP 200. Foram verificadas a página inicial, saúde, prontidão, CSS, registro anônimo, consulta, entrada da equipe, transparência, privacidade, cadastro e login. A folha de estilos servida coincidiu byte a byte com o arquivo do projeto.

O comando verificar_triagem encontrou somente a categoria fictícia “Teste”, sem regra automática nos três municípios. Esses pedidos aguardam triagem manual. Nos testes isolados, as regras com destino válido geraram encaminhamento. A equipe local precisa confirmar os responsáveis de cada categoria antes de cadastrar rotas oficiais.

## Ensaios reproduzíveis

| Comando na raiz do projeto | Resultado observado |
|---|---|
| `bash scripts/verificar.sh` | SQLite com 168 aprovações e dois testes exclusivos do PostgreSQL ignorados. Nenhuma migração nova |
| `bash scripts/ensaio_postgres.sh` | PostgreSQL com 169 aprovações e um teste exclusivo do SQLite ignorado. Restauração em outro cluster local com 49 bairros, 300 denúncias, 225 históricos e 30 fotos |
| `npm test` | 78 aprovações no Chromium, incluindo os cenários com axe e as sessões de atendente e cidadão |
| `bash scripts/homologar.sh` | Prontidão HTTPS 200 e mensagem aceita pelo servidor SMTP local com TLS, sem autenticação externa |
| `bash scripts/testar_proxy.sh` | Caddy e Django validaram a substituição do cabeçalho de origem e as cotas independentes |
| `ruff check --no-cache .` | Regras configuradas aprovadas |

Use as dependências e os binários descritos no [manual de operação](operacao.md). O ambiente descartável com 300 registros é independente da homologação persistente com 301. Os testes específicos dos bancos estão em core/test_concorrencia_envio.py, core/test_concorrencia_status.py e core/test_restauracao.py.

## Desempenho local

Execute `python -m scripts.ensaio_operacional --total 10000 --amostras 20 --rodadas 100`. O cliente interno do Django usou SQLite temporário, 10.000 denúncias, 7.500 históricos e 1.000 anexos. A medição exclui o aquecimento e o trânsito de rede.

| Operação | Mediana | Percentil 95 |
|---|---:|---:|
| Painel territorial | 119,1 ms | 121,3 ms |
| CSV | 107,7 ms | 110,8 ms |
| PDF | 129,4 ms | 144,3 ms |

Cada rodada reuniu quatro pedidos distintos e quatro repetições de um mesmo formulário. Os 800 envios geraram os 500 protocolos esperados. A cópia e a conferência levaram 144 ms. Estes números descrevem esta execução local e não estimam a capacidade de um servidor público.

## Limites do aceite

- O [alerta do Pillow](dependencias-s1.md) continua ativo. A auditoria retorna código 1. O npm não indicou vulnerabilidades.
- Faltam [verificação humana com Orca e uso em aparelho físico](acessibilidade-piloto.md). O teste automatizado não substitui essas verificações.
- Os avisos W005 e W021 sobre HSTS dependem da cobertura dos subdomínios e da decisão de preload. Permanecem pendentes o domínio definitivo, entrega externa de e-mail, monitoramento e recuperação de uma cópia externa em outra máquina.
- A instituição deve decidir atribuições, licença, guarda e descarte de dados, regras de atendimento e uso real. As [duas entradas de gestão](gestao-cadastros.md) foram preservadas.
