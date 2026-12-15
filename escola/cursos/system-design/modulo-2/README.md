# Módulo 2 — APIs: o contrato do sistema

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 1 · Fundamentos |
| Objetivo do módulo | Ao final, o aluno trata a API como o contrato do sistema: desenha recursos, verbos e status corretos, devolve listas grandes sem derrubar o servidor, muda a API sem quebrar quem já usa e escolhe entre REST, GraphQL e gRPC pelo problema. |
| Pré-requisito | Módulo 1 (em especial 1.4 Cliente e servidor e 1.6 HTTP: ler uma requisição e uma resposta) |
| Aulas | 5 |
| Duração total de narração | ≈ 53,3 min de roteiro (soma das fichas: 1.800 + 1.944 + 1.799 + 1.942 + 1.845 = 9.330 palavras a ~175 palavras/min; sem teto de tempo, com a seção narrada "Aprofundando" em cada aula; era ≈ 50,0 min, 8.743 palavras, antes do Com a IA em IA1/IA2 (2026-12-15); ≈ 26,8 min, 4.683 palavras, antes de 2026-12-15), mais as pausas de interação |
| Aplicações de referência | Stripe / Mercado Pago · serviço de pedidos de um marketplace (simulado) · clone de Twitter do curso · encurtador, ingressos e arquivos (cartões de endpoint) · sincronização de arquivos (simulado) · Instagram (feed infinito) · Mercado Livre (lista de produtos) · GitHub (REST + GraphQL) · serviços internos (gRPC) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | S3 (S3 L03, coluna 13 "APIs & integrations"; lacuna G1; insights I1-39 a I1-44) · DDIA cap. 4 (S1, compatibilidade) · RFC 9110 (semântica do HTTP) · tese de R. Fielding (2000), cap. 5 · documentação oficial do Stripe, GitHub, GraphQL e gRPC · promessa de compatibilidade do Go 1 (go.dev) |
| Fontes do especialista (E1) | YouTube `E1:V21` · `E1:V01` (2.1) · `E1:V27` · `E1:V17` · `E1:V15` (2.2) · `E1:V15` (2.3) · `E1:V16` (2.4, ponte opcional); 2.5 sem material dele. Crédito só aqui e nas fichas, nunca na narração |
| Fio condutor | a API como **contrato** (2.1), aplicado em cada aula: o formato (2.2), o limite (2.3), a mudança (2.4) e o estilo (2.5); o clone de Twitter aparece em 2.2, 2.4 e 2.5 |
| Projeto-espinha | o exercício da 2.5 fecha o módulo: o projeto do aluno (padrão: a loja do aluno) ganha **o contrato da API do catálogo e do pedido** (recursos, métodos, códigos de status, paginação por cursor, uma mudança aditiva); fecha com uma frase de decisão e o tamanho da página e o máximo por chamada. Escada completa em `../APLICACOES-DE-REFERENCIA.md` |
| Próximo módulo | 3 · Dados: o básico que ninguém pode pular |
| Status | roteiros v1 das 5 aulas (2026-12-04), adaptados com o material do especialista (passo 6); revisão de conteúdo e enriquecimento em 2026-12-05 (aplicada por recomendação); revisão 2 (destrinchar antes de perguntar) em 2026-12-15: cada aula tem `banco-de-perguntas.md` e seção narrada "Aprofundando" (antes "Para aprofundar", leitura; convertida em 2026-12-15); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [2.1](aula-2.1-o-que-e-uma-api/roteiro.md) | O que é uma API e por que ela é um contrato | a API como fronteira: pedidos, entrada, resposta, erros (com código fixo); a unidade do valor é contrato; contrato escrito em OpenAPI; cada contrato conhecido é uma dependência | ~10,3 min | v1 | não produzida |
| [2.2](aula-2.2-rest-na-pratica/roteiro.md) | REST na prática | recursos com substantivos, método pelo efeito (seguro, idempotente), status que diz o que fazer (409, 422); cartões de endpoint dos casos; conferir o dono a cada pedido | ~11,1 min | v1 | não produzida |
| [2.3](aula-2.3-paginacao-filtro-e-ordenacao/roteiro.md) | Paginação, filtro e ordenação | toda lista tem limite (com teto no servidor); deslocamento (offset) × cursor pelo tipo de tela; cursor fechado, emitido pelo servidor, nunca o horário do cliente | ~10,3 min | v1 | não produzida |
| [2.4](aula-2.4-versionamento-de-api/roteiro.md) | Versionamento de API | aditiva primeiro (expandir e contrair); compatível × incompatível, inclusive o valor novo numa lista fechada; versão nova ao lado da antiga só quando a quebra é inevitável; medir e avisar antes de desligar | ~11,1 min | v1 | não produzida |
| [2.5](aula-2.5-rest-grpc-graphql/roteiro.md) | REST, gRPC, GraphQL: quando cada um | escolher o estilo pelo problema medido, não pela moda; antes, o degrau do próprio REST (endpoint sob medida para a tela) | ~10,5 min | v1 | não produzida |

## Termos que o módulo introduz

API · cliente · servidor · contrato de API · fronteira · menor unidade da moeda · REST ·
recurso · endpoint · método HTTP · seguro · idempotente · código de status · HATEOAS ·
paginação · tamanho máximo de página · paginação por deslocamento (*offset*) · paginação
por cursor · cursor · desempate · cursor emitido pelo servidor · índice (apresentado de passagem; aula própria em 3.4) ·
mudança incompatível (*breaking change*) · mudança compatível · aditiva primeiro · compatibilidade para trás ·
compatibilidade para frente · versionamento · descontinuação (*deprecation*) · versão
mínima · *over-fetching* · *under-fetching* · GraphQL · esquema · gRPC · chamada de
procedimento remoto (RPC) · Protocol Buffers · borda · código de erro · OpenAPI (2.1) · 409 e 422 ·
autorização por objeto (2.2) · cursor fechado (opaco) (2.3) · expandir e contrair · lista fechada (*enum*) ·
cabeçalhos de descontinuação (2.4) · endpoint sob medida para a tela (2.5). A definição de cada um está no
glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: o módulo usa a API como **contrato** do começo ao fim; cada aula volta a essa ideia (o formato, o limite, a mudança e o estilo são cláusulas do contrato).
- 2026-12-04: na 2.2, idempotência aparece já como propriedade dos métodos HTTP (RFC 9110), porque explica por que seguir alguém pode ser PUT; a idempotência de operações de negócio (o botão "pagar") fica na aula 7.5 Idempotência (movida da antiga 12.3 pela mudança G4 da GRADE).
- 2026-12-04: na 2.2, o REST é apresentado como estilo (Fielding), e o "Da prática" diz com precisão que a maioria das APIs chamadas de REST segue o estilo só em parte (HATEOAS); o conselho de devolver links em vez de aninhar tudo é tratado como escolha com custo, não como lei.
- 2026-12-04: na 2.3, o índice do banco aparece de passagem, explicado em uma frase, porque a paginação por cursor não se explica sem ele; a aula própria continua sendo a 3.4.
- 2026-12-04: na 2.4, versionamento é ensinado como último recurso; a regra principal é "acrescente em vez de mudar". A versão precisa vem de DDIA cap. 4 (compatibilidade nos dois sentidos), além do insight I1-43.
- 2026-12-04: na 2.5, a recomendação "comece com REST, troque quando houver um problema medido" é marcada como opinião nossa.

- 2026-12-04 (passo 6, adaptação com o material do especialista): 2.1 troca em parte o "Da prática" pelo caso do serviço de pedidos que conhece três contratos (e do coordenador de saga acoplado aos contratos), com a lei de Hyrum e os serviços de pagamento como fecho; 2.2 ganha cartões de endpoint dos casos de entrevista, refeitos com substantivos (o caso original usa um verbo no endereço do encurtador); 2.3 mantém o "Da prática" nosso e ganha o 2º exemplo, a sincronização por horário do cliente, ensinada na versão precisa: o cursor é um número crescente emitido pelo servidor na ordem de confirmação, nunca o relógio do cliente (relógios divergem, horários empatam, gravação confirmada tarde fica invisível); 2.4 mantém o nosso, põe "aditiva primeiro" como regra explícita e usa a promessa de compatibilidade do Go 1 na versão precisa (linha 1.x; não existe Go 2.0); 2.5 segue só com fonte nossa e o "Da prática" passa a dizer que é experiência nossa.
- 2026-12-05: **revisão de conteúdo e enriquecimento** (aplicada por recomendação, dono avalia). As 5 aulas cresceram de ~720–830 para ~900–970 palavras. Por aula: a unidade do valor faz parte do contrato (há serviços de pagamento com casas decimais), erro com código fixo × texto e o contrato escrito em OpenAPI (2.1); 409 e 422 e a autorização por objeto, o erro de segurança mais comum em APIs, com ponte para a 4.1 (2.2); cursor fechado (opaco) e teto de limite no servidor (2.3); valor novo numa lista fechada como mudança que engana, o ciclo expandir e contrair e os cabeçalhos `Deprecation`/`Sunset` (2.4); o degrau do próprio REST antes de trocar de estilo e a falha parcial do GraphQL com status 200 (2.5). Os testes passaram de perguntas de memória para cenários de decisão.
- 2026-12-05: **bloco "Com a IA"** (≈ 30–35 s, entre "Da prática" e "Fechamento") nas 5 aulas: contrato antes do código, tabela do banco como resposta, dinheiro sem unidade, erro sem código (2.1); verbo no endereço, erro com 200, rota por número sem conferir o dono (2.2); listas sem limite, ordem sem desempate, limite sem teto, número automático da tabela como cursor de mudanças (2.3); comparar contratos, renomear em refatoração, unidade trocada, enum novo (2.4); estilo da moda sem medida, GraphQL sem limite de custo, N+1 nos relacionados (2.5). Na 2.3, a dica "revise com a IA" saiu do "Da prática" para esse bloco. Aplicado por recomendação (dono avalia).
- 2026-12-04: **projeto-espinha, escada canônica** (revisão de estrutura, B1): a 2.5 ganha o bloco "Exercício: fechamento do módulo no projeto-espinha" (30 a 60 min, fecha com uma frase de decisão e um número). É só exercício: a narração não mudou. A escada completa está em `../APLICACOES-DE-REFERENCIA.md`.
- 2026-12-05: **coerência entre aulas** (aplicada por recomendação, dono avalia): 2.2 chama de volta a 1.6 nos códigos 4xx e no "200 com erro", sem reapresentar como novidade.
- 2026-12-15: **revisão 2, destrinchar antes de perguntar** (método aprovado pelo dono; skill `escola-conteudo-e-perguntas`). Cada aula ganhou `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, 14 a 15 perguntas com ponteiro, gabarito comentado e erro típico; 74 no módulo) e a seção "Para aprofundar (leitura, fora do vídeo)": 2.1 A1–A3 (ler a documentação de uma API, OpenAPI linha por linha, erro padrão RFC 9457); 2.2 A1–A3 (do caso de uso à tabela de endpoints, PUT × PATCH × POST, como conferir o dono); 2.3 A1–A3 (as duas paginações em SQL e a conta, a resposta paginada no contrato, defesas do deslocamento fundo); 2.4 A1–A3 (classificar a mudança pela direção, expandir e contrair passo a passo, medir e avisar com `Deprecation`/`Sunset`); 2.5 A1–A4 (o mesmo pedido nos três estilos, N+1 e busca em lote, limites de GraphQL, medir antes de trocar). Testes da aula com ponteiros. Precisões: 2.2 "409: conflita com o estado atual" (era "bate com") e o exercício tem quatro perguntas (dizia três); 2.4 o servidor mede quem chama, não quais campos o cliente lê (narração 914 → 919 palavras, a única que mudou). Lacunas fechadas: 2.3 cobrava "limite de profundidade" e SQL sem ensinar; 2.5 cobrava N+1 com ponteiro para o módulo 3. Os objetivos das aulas na GRADE não mudaram.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono: a aula tem o conteúdo inteiro, primeiro o básico e depois o aprofundamento, tudo narrado; sem leitura fora do vídeo e sem teto de 6 min; METODOLOGIA §2 e §3 item 4a). Cada roteiro ganhou a seção "Aprofundando" (TELA + NARRAÇÃO) com as mesmas partes A1, A2… (os ponteiros `→ An` dos bancos continuam valendo); a leitura foi apagada; durações novas na tabela. Nenhuma pergunta mudou; nenhuma mídia produzida (fase de conteúdo).
- 2026-12-15: **ordem da aula Da prática → Aprofundando → Com a IA, e o "Com a IA" vira demonstração** (decisão do dono; METODOLOGIA §3): em cada aula, IA1 (o básico feito com um assistente, o Claude Code como exemplo: o pedido, a resposta e o que conferir) e IA2 (partes do Aprofundando aplicadas com a IA, com os erros típicos que já existiam). Dependências: nenhuma parte A usava o Com a IA. Cada banco ganhou 1 pergunta de interpretar a saída da IA. Narração do módulo: 8.743 → 9.330 palavras.

## Peças novas propostas

Nenhuma. **Atualização (2026-12-04, linha de design v1.4):** as duas peças propostas abaixo
já estão no registro, como **Cliente** e **Servidor (API)**. Os roteiros escritos antes do
registro usam o rótulo "API" para a peça Servidor (API) quando o foco é o contrato; a 2.1
v1 já usa o nome registrado. A tabela fica como histórico.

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
| 2.1 | Stripe / Mercado Pago · serviço de pedidos de um marketplace | real · simulado | a API de pagamento como contrato público e estável; valor na menor unidade da moeda; erros previsíveis · o serviço que conhece três contratos (estoque, nota fiscal, entrega) e quebra quando um muda |
| 2.2 | clone de Twitter do curso | real (clone) | primeiro contato com a API do clone: posts, usuários, seguidores; seguir como PUT idempotente · cartões de endpoint do encurtador, da venda de ingressos e do serviço de arquivos |
| 2.3 | Instagram · Mercado Livre | real | feed infinito (cursor) · lista de produtos com páginas numeradas, filtro e ordenação (o caso típico do deslocamento) · sincronização de arquivos (simulado): cursor do servidor × horário do cliente |
| 2.4 | Stripe · linguagem Go (ponte) | real | versões por data; conta fixada na versão da primeira chamada; transformações para versões antigas · promessa de compatibilidade da linha 1.x |
| 2.5 | GitHub · serviços internos | real | API REST e GraphQL lado a lado · gRPC entre serviços (pedidos e estoque) |

Nos roteiros, os apps são citados na narração, mas desenhados como formas genéricas, sem
marca nem layout do original.
