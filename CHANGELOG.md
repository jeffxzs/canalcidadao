# CidadaOn 1.0.0

**26 de dezembro de 2026 • Edição acadêmica do IFRN, Campus Canguaretama**

Esta versão permite exercitar o ciclo de uma denúncia com dados fictícios em Goianinha, Canguaretama e Natal. O sistema Django grava o conteúdo enviado. Não use informações pessoais nem encaminhe denúncias reais.

## O que está disponível

- O cidadão pode registrar uma ocorrência anônima e guardar o protocolo ou QR Code. Quem cria uma conta confirma o e-mail e acompanha os próprios registros na área privada.
- O mapa é opcional. O portal permite informar o endereço manualmente e anexar uma foto JPEG ou PNG. O processamento verifica formato, tamanho e dimensões e recodifica a imagem.
- O atendente entra com segundo fator e atua dentro das permissões recebidas. A equipe pode encaminhar o caso, atribuir um responsável, registrar mudanças e separar a resposta pública das anotações internas.
- O cidadão pode avaliar uma resolução e pedir reabertura. A equipe acompanha prazos e indicadores no painel territorial e exporta relatórios em CSV ou PDF.

## Fechamento da versão

Desde o PR 13, a auditoria inclui o pacote binário do PostgreSQL. A gestão de perfis evita carregar CPF e senha legados nas consultas diretas. O contorno de foco dos formulários ganhou contraste e o teste de teclado verifica a associação dos erros ao campo de protocolo.

O fechamento não adiciona migrações ao PR 13. Em instalações anteriores, confira o plano de migração e verifique uma cópia restaurável antes de atualizar. Não substitua um banco existente por uma base de exemplos.

## Como conferir

Siga o [guia de instalação](README.md#como-executar). O [relatório de homologação](docs/homologacao-1.0.md) registra os testes e distingue a base persistente da temporária. Consulte também [operação e recuperação](docs/operacao.md) e [homologação local no Fedora](docs/homologacao-local.md).

A versão acadêmica mantém a triagem manual onde não há regra de destino. As rotas de gestão foram preservadas. A definição da licença permanece com os autores e a instituição.

## Limites de uso

O [aviso do Pillow](docs/dependencias-s1.md) permanece aberto. A validação humana com leitor de tela e em aparelho físico está pendente. O uso municipal exige infraestrutura externa verificada e autorização para receber, tratar e guardar dados reais. A identificação v1.0.0 não representa autorização de produção.
