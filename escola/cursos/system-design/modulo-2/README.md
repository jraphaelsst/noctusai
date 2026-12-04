# Módulo 2 — APIs: o contrato do sistema

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 1 · Fundamentos |
| Objetivo do módulo | Ao final, o aluno trata a API como o contrato do sistema: desenha recursos, verbos e status corretos, devolve listas grandes sem derrubar o servidor, muda a API sem quebrar quem já usa e escolhe entre REST, GraphQL e gRPC pelo problema. |
| Pré-requisito | Módulo 1 (em especial 1.4 Cliente e servidor e 1.6 HTTP em 10 minutos) |
| Aulas | 5 |
| Duração total de narração | ≈ 19,9 min de roteiro (3.477 palavras a ~175 palavras/min; soma das fichas), mais as pausas de interação |
| Aplicações de referência | Stripe / Mercado Pago · clone de Twitter do curso · Instagram (feed infinito) · Mercado Livre (lista de produtos) · GitHub (REST + GraphQL) · serviços internos (gRPC) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | Mapa do Arquiteto (S3 L03, coluna 13 "APIs & integrations"; lacuna G1; insights I1-39 a I1-44) · DDIA cap. 4 (S1, compatibilidade) · RFC 9110 (semântica do HTTP) · tese de R. Fielding (2000), cap. 5 · documentação oficial do Stripe, GitHub, GraphQL e gRPC |
| Fio condutor | a API como **contrato** (2.1), aplicado em cada aula: o formato (2.2), o limite (2.3), a mudança (2.4) e o estilo (2.5); o clone de Twitter aparece em 2.2, 2.4 e 2.5 |
| Próximo módulo | 3 · Dados: o básico que ninguém pode pular |
| Status | roteiros v0 das 5 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [2.1](aula-2.1-o-que-e-uma-api/roteiro.md) | O que é uma API e por que ela é um contrato | a API como fronteira: pedidos, entrada, resposta, erros; dentro muda, fronteira não | ~4,0 min | v0 | não produzida |
| [2.2](aula-2.2-rest-na-pratica/roteiro.md) | REST na prática | recursos com substantivos, método pelo efeito (seguro, idempotente), status que diz o que fazer | ~4,0 min | v0 | não produzida |
| [2.3](aula-2.3-paginacao-filtro-e-ordenacao/roteiro.md) | Paginação, filtro e ordenação | toda lista tem limite; deslocamento × cursor; filtro e ordem no servidor | ~4,0 min | v0 | não produzida |
| [2.4](aula-2.4-versionamento-de-api/roteiro.md) | Versionamento de API | compatível × incompatível; versão ao lado da antiga; medir antes de desligar | ~3,7 min | v0 | não produzida |
| [2.5](aula-2.5-rest-grpc-graphql/roteiro.md) | REST, gRPC, GraphQL: quando cada um | escolher o estilo pelo problema medido, não pela moda | ~4,1 min | v0 | não produzida |

## Termos que o módulo introduz

API · cliente · servidor · contrato de API · fronteira · menor unidade da moeda · REST ·
recurso · endpoint · método HTTP · seguro · idempotente · código de status · HATEOAS ·
paginação · tamanho máximo de página · paginação por deslocamento (*offset*) · paginação
por cursor · cursor · desempate · índice (apresentado de passagem; aula própria em 3.4) ·
mudança incompatível (*breaking change*) · mudança compatível · compatibilidade para trás ·
compatibilidade para frente · versionamento · descontinuação (*deprecation*) · versão
mínima · *over-fetching* · *under-fetching* · GraphQL · esquema · gRPC · chamada de
procedimento remoto (RPC) · Protocol Buffers · borda. A definição de cada um está no
glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: o módulo usa a API como **contrato** do começo ao fim; cada aula volta a essa ideia (o formato, o limite, a mudança e o estilo são cláusulas do contrato).
- 2026-12-04: na 2.2, idempotência aparece já como propriedade dos métodos HTTP (RFC 9110), porque explica por que seguir alguém pode ser PUT; a idempotência de operações de negócio (o botão "pagar") continua na aula 12.3.
- 2026-12-04: na 2.2, o REST é apresentado como estilo (Fielding), e o "Da prática" diz com precisão que a maioria das APIs chamadas de REST segue o estilo só em parte (HATEOAS); o conselho de devolver links em vez de aninhar tudo é tratado como escolha com custo, não como lei.
- 2026-12-04: na 2.3, o índice do banco aparece de passagem, explicado em uma frase, porque a paginação por cursor não se explica sem ele; a aula própria continua sendo a 3.4.
- 2026-12-04: na 2.4, versionamento é ensinado como último recurso; a regra principal é "acrescente em vez de mudar". A versão precisa vem de DDIA cap. 4 (compatibilidade nos dois sentidos), além do insight I1-43.
- 2026-12-04: na 2.5, a recomendação "comece com REST, troque quando houver um problema medido" é marcada como opinião nossa.

## Peças novas propostas

As aulas deste módulo precisam de dois conceitos recorrentes na tela que ainda não estão
no registro da `LINHA-DE-DESIGN.md` §3. Nenhuma cor foi inventada; os roteiros usam só o
nome. A cor e o ícone ficam para o registro, antes da primeira produção.

| Peça (nome usado nos roteiros) | O que representa | Onde aparece | Nota |
|---|---|---|---|
| **Cliente** | quem chama a API: app de celular, site ou outro sistema | 2.1, 2.2, 2.3, 2.5 | o módulo 1 (aula 1.4 Cliente e servidor) provavelmente estreia a mesma peça; se estrear lá, este módulo só reutiliza |
| **API** | a porta do servidor: a fronteira que expõe o contrato | 2.1 a 2.5 (em 2.1 desenhada como uma porta numa parede; em 2.4 dividida em "v1" e "v2"; em 2.5 também como serviços internos) | a `LINHA-DE-DESIGN.md` já prevê "servidor/API" como peça provável. Se o módulo 1 registrar "Servidor", a sugestão é que seja **uma peça só**, com o rótulo "API" quando o foco é o contrato |

Visuais recorrentes que **não** são peças (não precisam de cor própria): o documento do
contrato (2.1), a balança do curso (já usada no módulo 0), as faixas de status 2xx/4xx/5xx
(2.2).

## Aplicações de referência

| Aula | Aplicação | Tipo | Como aparece |
|---|---|---|---|
| 2.1 | Stripe / Mercado Pago | real | a API de pagamento como contrato público e estável; valor na menor unidade da moeda; erros previsíveis |
| 2.2 | clone de Twitter do curso | real (clone) | primeiro contato com a API do clone: posts, usuários, seguidores; seguir como PUT idempotente |
| 2.3 | Instagram · Mercado Livre | real | feed infinito (cursor) · lista de produtos com páginas numeradas, filtro e ordenação (o caso típico do deslocamento) |
| 2.4 | Stripe | real | versões por data; conta fixada na versão da primeira chamada; transformações para versões antigas |
| 2.5 | GitHub · serviços internos | real | API REST e GraphQL lado a lado · gRPC entre serviços (pedidos e estoque) |

Nos roteiros, os apps são citados na narração, mas desenhados como formas genéricas, sem
marca nem layout do original.
