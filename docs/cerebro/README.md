# Cérebro Doug Demarco no Codex

O Cérebro Doug Demarco é um pacote de skills de terceiros para texto, posicionamento, oferta e divulgação. Aqui ele serve para comunicar o CidadaOn. Não é dependência da aplicação e não altera o Django, os testes, as migrações ou os dados.

Este diretório guarda só o que é do projeto: o contexto do CidadaOn nos arquivos canônicos e as regras de uso. As skills em si ficam instaladas no perfil do Codex de quem desenvolve, fora do repositório público.

## O que está instalado

As quatro skills ficam em `~/.codex/skills/` e espelhadas por link simbólico em `~/.agents/skills/`:

| Skill | Para que serve |
| --- | --- |
| `cerebro-doug-demarco` | Os 11 sistemas de execução, o diagnóstico, o plano de 30 dias e o placar da semana. |
| `doug-exe-12` | Mentor DOUG.EXE, direto e focado em execução e vendas. |
| `raya-sys` | Mentora Raya, focada em narrativa, presença e monetização. |
| `prompt-builder-cerebro` | Monta prompts para o Cérebro ou prompts comuns. |

As skills vieram de `cerebro-doug-demarco-2.0.zip`, `doug-exe-12-2.0.zip`, `raya-sys-2.0.zip` e `prompt-builder-cerebro.zip` do pacote da versão 2.0. O material das aulas cita a versão 2.8.2, mas os arquivos recebidos estão identificados como 2.0.

## Como instalar em outra máquina

1. Extraia os quatro pacotes.
2. Copie as pastas `cerebro-doug-demarco`, `doug-exe-12`, `raya-sys` e `prompt-builder-cerebro` para `~/.codex/skills/`.
3. Crie os links em `~/.agents/skills/` ou copie de novo para lá:

   ```bash
   mkdir -p ~/.agents/skills
   ln -s ~/.codex/skills/cerebro-doug-demarco ~/.agents/skills/cerebro-doug-demarco
   ln -s ~/.codex/skills/doug-exe-12 ~/.agents/skills/doug-exe-12
   ln -s ~/.codex/skills/raya-sys ~/.agents/skills/raya-sys
   ln -s ~/.codex/skills/prompt-builder-cerebro ~/.agents/skills/prompt-builder-cerebro
   ```

4. Reabra o Codex. Use `/skills` ou `$` para conferir se as quatro aparecem.

Não copie essas pastas para o repositório. O material é pago e o repositório é público.

## Como chamar no Codex

Com o repositório aberto no Codex:

- `$cerebro-doug-demarco` ou "Cérebro Doug Demarco: roda o Extrator de DNA do Negócio".
- `$doug-exe-12` ou "chama o DOUG.EXE".
- `$raya-sys` ou "chama a Raya".
- `$prompt-builder-cerebro` ou "quero um prompt pra...".

Antes de qualquer entrega, o Codex deve ler o `AGENTS.md` da raiz e os arquivos canônicos em `docs/cerebro/arquivos-canonicos/`.

Exemplo de pedido, para divulgar o projeto:

```text
Leia docs/cerebro/arquivos-canonicos/contexto.md, especialista.md, voz.md, avatar.md, metodo.md, posicionamento.md e oferta.md.
Cérebro Doug Demarco: roda o Magnetizador de Perfil.
Quero a bio, os destaques e o link do perfil do projeto para apresentar o CidadaOn a gestores municipais.
Use somente os dados dos arquivos canônicos. O que faltar vira [A CONFIRMAR].
```

## Onde ficam as saídas

- Arquivos canônicos: `docs/cerebro/arquivos-canonicos/`.
- Entregas dos sistemas: `docs/cerebro/entregaveis/<sistema>/`.
- Ficha do Cérebro: `docs/cerebro/ficha.md`, quando o sistema pedir para gravar.

Nenhuma entrega de divulgação deve ser importada pelo Django nem usada como prova de uso real.

## Regras

- Dados fictícios. Nenhum número de adoção, cliente, preço ou resultado é inventado. Falta virou `[A CONFIRMAR]`.
- A voz dos textos é a de `voz.md`, salvo pedido diferente.
- Divulgação não autoriza mudar código. Mudança de código segue `AGENTS.md`, `CLAUDE.md` e os testes do projeto.
- Os scripts auxiliares do Cérebro (`nucleos/saida/gerar_saida.py` e os scripts de `sistemas/`) geram HTML e PDF e podem consultar o Google Fonts ao montar a página. Revise antes de executar em ambiente com dados reais.

## Cérebro em sessão do Codex sem skills locais

Se a sessão não enxergar as skills em `~/.codex/skills`, use o Prompt Builder como base ou peça ao Codex para ler este diretório e montar o prompt. O material completo das skills não deve ser colado no repositório.

## Arquivos canônicos

| Arquivo | O que cobre |
| --- | --- |
| `contexto.md` | Mapa do negócio: o que é, estágio, stack, evidências e canais. |
| `especialista.md` | Quem é a equipe, trajetória e provas. |
| `voz.md` | Tom, vocabulário e trechos reais da documentação. |
| `avatar.md` | Quem usa o CidadaOn e o que ainda precisa ser confirmado em campo. |
| `metodo.md` | Como a equipe lê, testa, verifica e documenta cada entrega. |
| `posicionamento.md` | Bandeira, inimigo, pilares e propostas de bio. |
| `oferta.md` | O que existe hoje e o que não tem preço nem prazo definidos. |

Atualize os canônicos quando o projeto mudar. Preço, cliente, métrica e meta só entram com fonte e decisão da equipe.
