# Contexto

O mapa do negócio em uma página. Este arquivo é a fonte da verdade do que existe hoje no repositório. O que veio de fora dele está marcado como `[A CONFIRMAR]`.

## O que é

- **Nome:** CidadaOn (Canal de atendimento e participação cidadã).
- **Repositório:** https://github.com/jeffxzs/canalcidadao
- **Demonstração estática:** https://gleidsonxsz.github.io/cidadaon-demo/
- **Origem:** projeto acadêmico das disciplinas de Projeto de Desenvolvimento de Software e Programação para Internet do IFRN, Campus Canguaretama, turma Informática 4 (2023.1). A autoria é coletiva. Fonte: `docs/continuidade.md`.
- **Estágio:** versão acadêmica 1.0.0, fechada em 26/12/2026. Piloto acadêmico em homologação com dados fictícios. Não recebe denúncias reais e não tem autorização de produção. Fonte: `README.md` e `CHANGELOG.md`.
- **Licença:** em definição com os autores e o IFRN. Fonte: `README.md`.

## O que existe hoje

- **Portal do cidadão:** registro anônimo sem login; protocolo sigiloso com QR Code; foto e localização opcionais; consulta por protocolo; conta opcional com confirmação por e-mail; área Minhas denúncias; avaliação da resolução de 1 a 5 e pedido de reabertura.
- **Painel da equipe:** login com segundo fator TOTP; fila de atendimento; triagem automática por regra de município e categoria, com triagem manual como padrão; encaminhamento para secretaria; prazos por secretaria; atribuição de responsáveis; histórico interno separado do que o cidadão vê; resposta ao cidadão; notificações no portal e aviso opcional por e-mail.
- **Gestão:** cadastros de bairros, categorias, secretarias, regras de triagem e usuários; abrangência por secretaria, por município ou global; trilha de atividades administrativas.
- **Inteligência territorial:** filtros, indicadores, evolução de 12 meses, mapa de calor, CSV e PDF, restritos à equipe autorizada.
- **Transparência pública:** totais agregados por município em `/transparencia/`, com mínimos de publicação para evitar grupos pequenos.
- **Operação:** sondas `/saude/` e `/saude/prontidao/`, cópia e restauração verificada do SQLite, backup do PostgreSQL, alertas de prazo, exemplos de systemd e Caddy.
- **Municípios atendidos:** Goianinha, Canguaretama e Natal, no Rio Grande do Norte.

## Stack

Python 3.12 ou superior (a CI usa 3.14), Django 6.1.4, SQLite ou PostgreSQL, Pillow 13.0.0, django-otp 1.8.1, Shapely 2.2.0, ReportLab 5.1.3, Leaflet 1.9.4, Leaflet.heat 1.0.1, Playwright com axe-core e Ruff. Fontes: `README.md`, `requirements.lock`, `package.json`.

## Evidência verificável

Homologação acadêmica de 26/12/2026, no código 5af2186:

- `bash scripts/verificar.sh`: 168 aprovações no SQLite e dois testes exclusivos do PostgreSQL ignorados.
- `bash scripts/ensaio_postgres.sh`: 169 aprovações no PostgreSQL, com restauração em outro cluster local.
- `npm test`: 78 aprovações no Chromium, incluindo axe.
- `ruff check --no-cache .`: regras aprovadas.
- Limites declarados: o alerta do Pillow 13.0.0 continua aberto; a validação manual com leitor de tela e em aparelho físico está pendente; não há evidência de atendimento real nem de ganho de eficiência pública.

Fonte: `docs/homologacao-1.0.md`, `CHANGELOG.md` e `docs/dependencias-s1.md`.

## Canais

- GitHub, demonstração estática e documentação em `docs/`.
- Redes sociais, newsletter ou lista de contatos: `[A CONFIRMAR]`.
- Métricas públicas de adoção: `[A CONFIRMAR]`.

## Público

- Cidadãos dos três municípios que querem relatar um problema sem se identificar e acompanhar a resposta.
- Equipes de atendimento e secretarias municipais que recebem, triam, encaminham e respondem.
- Gestão municipal e órgãos de controle que precisam de indicadores agregados.
- Professores, avaliadores e comunidade acadêmica que acompanham o projeto.

Prioridade entre esses públicos: `[A CONFIRMAR]`.

## Objetivo dos próximos 12 meses

`[A CONFIRMAR]`

## Mapa rápido dos outros seis arquivos

- **Especialista:** quem é a equipe do CidadaOn, a trajetória do projeto e as provas que ela consegue mostrar.
- **Voz:** como a equipe escreve na documentação, com exemplos tirados do repositório.
- **Avatar:** quem precisa do CidadaOn, com as dores descritas até aqui e o que ainda precisa ser confirmado em campo.
- **Método:** como a equipe desenvolve, testa, verifica e documenta cada mudança.
- **Posicionamento:** a bandeira, o inimigo e os pilares que a documentação sustenta, mais o que ainda depende de aprovação.
- **Oferta:** o que existe hoje para oferecer e o que ainda não tem preço, prazo nem cliente definido.

## De onde veio cada informação

- `README.md`, `CHANGELOG.md`, `docs/continuidade.md`, `docs/metodos-e-skills.md`, `docs/homologacao-1.0.md`, `docs/operacao.md`, `requirements.lock`, `package.json` e o histórico de PRs citado em `docs/continuidade.md`.
- Nenhuma informação foi inventada. Campos sem fonte no repositório estão como `[A CONFIRMAR]`.

## O que ficou a confirmar

- `[A CONFIRMAR: prioridade de público]`
- `[A CONFIRMAR: canais e presença digital]`
- `[A CONFIRMAR: números de adoção, se existirem]`
- `[A CONFIRMAR: objetivo dos próximos 12 meses]`
