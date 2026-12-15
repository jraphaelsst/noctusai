# Aula 2.5 — REST, gRPC, GraphQL: quando cada um

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · APIs: o contrato do sistema |
| Duração-alvo | ~5,2 min de narração (≈ 904 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno escolhe o estilo de API pelo problema, não pela moda: sabe o que REST, GraphQL e gRPC resolvem e o que cada um cobra, e justifica a escolha pelo tipo de cliente, pelo formato dos dados da tela e pelo volume de chamadas. |
| Pré-requisito | Aulas 2.1 a 2.4 |
| Fontes (internas, não narradas) | S3 L03 (coluna 13: gRPC, GraphQL, HTTP/3 como itens opcionais para quem já tem experiência) · S3 insights I1-44, I1-111 · documentação oficial do GraphQL (graphql.org: esquema tipado, consultas que escolhem campos; criado no Facebook, aberto em 2015) · documentação oficial do gRPC (grpc.io: Protocol Buffers, HTTP/2, geração de código, streaming; gRPC-Web para navegadores; aberto pelo Google em 2015) · documentação pública do GitHub (API REST e API GraphQL lado a lado) · especificação GraphQL (seção "Response": `data` e `errors`, falha parcial) · documentação de segurança do GraphQL (limite de profundidade e de custo da consulta) · padrão *Backend for Frontend* (S. Newman) como o degrau intermediário dentro do REST |
| Aplicação de referência | GitHub (REST + GraphQL) · comunicação interna entre serviços (gRPC), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. Banco completo (15 perguntas, com mapa do assunto, objetivos e gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" marcado como experiência nossa (o material do especialista não cobre a aula; fonte substituta: docs oficiais do gRPC, especificação GraphQL e APIs REST e GraphQL do GitHub) · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): degrau do REST antes de trocar de estilo (incluir relacionados, endpoint sob medida para a tela); GraphQL responde 200 com falha parcial (monitorar a lista de erros); bloco novo "Com a IA" (moda sem medida, GraphQL sem limite de custo, N+1 nos relacionados); teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" com A1 (o mesmo pedido em REST, GraphQL e gRPC; `data`/`errors`/`path`; `.proto` e o número do campo), A2 (N+1 e a busca em lote, DataLoader), A3 (limitar uma consulta GraphQL: profundidade, custo, listas, consultas permitidas; limites públicos do GitHub) e A4 (medir antes de trocar: aba Rede, cascata, rede lenta); teste com ponteiros; narração sem mudança (904 palavras) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** a tela de perfil do clone de Twitter se monta. Do **Cliente** saem setas, uma por vez, até a peça **API**: "perfil", "últimos 10 posts", e então dez setinhas, "curtidas do post 1", "curtidas do post 2"... Um relógio soma o tempo de cada ida e volta: "100 ms cada" (valores de exemplo).

**NARRAÇÃO:**
A tela de perfil do nosso clone precisa de três coisas: os dados da pessoa, os últimos dez posts e as curtidas de cada post.
No REST, isso pode virar um pedido para o perfil, outro para os posts, e mais dez para as curtidas. Num celular, com cem milissegundos por ida e volta, a tela demora.
Existe outro jeito?

### 2. O REST, de novo, com o que ele tem de bom (≈ 45 s)

**TELA:** a peça API em modo REST, com várias portas, uma por recurso. Uma resposta chega com vinte campos e a tela usa só três; os outros dezessete ficam cinza. Ao lado, três selos: "funciona em qualquer lugar", "cache do HTTP", "fácil de testar".

**NARRAÇÃO:**
Primeiro, o que o REST tem de bom. Ele funciona em qualquer lugar: qualquer linguagem, qualquer navegador, qualquer ferramenta. Aproveita o cache do próprio HTTP. E é fácil de testar e de entender.
Mas ele tem dois incômodos conhecidos. Às vezes a resposta traz campos demais, que a tela não usa: isso se chama **excesso de dados**, em inglês *over-fetching*. E às vezes uma tela precisa de vários pedidos para juntar o que precisa: a **falta de dados** por pedido, *under-fetching*. A abertura desta aula foi exatamente isso.

### 3. GraphQL: o cliente pede o formato (≈ 1 min 15 s)

**TELA:** a API vira uma porta só. O Cliente manda uma consulta em forma de árvore: "usuário → nome, foto · posts (10) → texto, curtidas". Volta uma resposta com exatamente esse formato, nada a mais. Depois, três avisos aparecem ao lado da porta: "consulta pesada demais", "muitas idas ao banco", "cache mais difícil". Por fim, uma resposta "200" se abre: `data` com parte dos campos e `errors` com um item aceso, rotulado "o monitoramento precisa ler isto".

**NARRAÇÃO:**
O **GraphQL** foi criado no Facebook e aberto ao público em dois mil e quinze. A ideia: em vez de vários endereços, a API tem uma porta só, e o cliente manda uma consulta dizendo exatamente quais campos quer, inclusive os relacionados.
Na tela de perfil, um único pedido diz: do usuário, quero o nome e a foto; dos dez últimos posts, o texto e as curtidas. Volta isso, e só isso. Uma ida e volta. O contrato é um **esquema** com tipos, que diz tudo o que pode ser pedido.
O preço vem para o servidor. Como o cliente monta a consulta, alguém pode pedir algo pesado demais, e o servidor precisa limitar. Cada campo relacionado pode virar uma ida ao banco, e é fácil cair no problema do N mais um, que você vê no módulo três. E o cache do HTTP ajuda menos, porque os pedidos vão todos para o mesmo endereço.
Um detalhe que pega quem vem do REST: em geral, o GraphQL responde duzentos mesmo quando parte da consulta falhou, e o erro vem numa lista dentro do corpo. O monitoramento precisa ler essa lista, ou vai contar falhas como sucesso.
O GitHub oferece as duas coisas: uma API REST e uma API GraphQL, para quem precisa de muitos dados relacionados de uma vez.

### 4. gRPC: um serviço chamando outro (≈ 1 min)

**TELA:** dentro do sistema, longe do Cliente: duas peças **API** internas, "pedidos" e "estoque", conversando muito rápido. Entre elas, um arquivo de contrato ("contrato .proto") gera código para os dois lados. As mensagens passam como blocos binários pequenos ao lado de um bloco de texto maior, rotulado "o mesmo dado em texto". Um navegador tenta entrar direto e precisa de um tradutor no caminho.

**NARRAÇÃO:**
O **gRPC** foi aberto pelo Google em dois mil e quinze. Ele segue outra ideia: a **chamada de procedimento remoto**. Um serviço chama uma função de outro serviço quase como se fosse uma função local.
O contrato fica num arquivo que descreve as funções e as mensagens, usando um formato chamado Protocol Buffers. A partir dele, o código do cliente e do servidor é gerado em várias linguagens. As mensagens viajam em binário, menores e mais rápidas de ler que o texto do JSON. E ele roda sobre o HTTP dois, com suporte a fluxos contínuos nos dois sentidos.
Onde ele brilha: entre serviços internos, com muitas chamadas por segundo e times que querem tipos rígidos dos dois lados.
Onde ele cobra: o navegador não fala gRPC diretamente, então precisa de uma camada de tradução. E mensagem binária não se lê a olho nu, o que dificulta investigar um problema.

### 5. Como escolher (≈ 1 min 5 s)

**TELA:** primeiro, um degrau antes da tabela: `GET /usuarios/7?incluir=posts` e `GET /telas/perfil/7`, cada um com "1 ida e volta" e o rótulo "REST, sem nada novo para operar". Depois, uma tabela simples com três linhas, que se preenche enquanto a narração avança. "Muitos clientes que você não conhece" → REST. "Telas variadas que juntam dados relacionados" → GraphQL. "Serviço com serviço, muito volume" → gRPC. Por fim, o desenho de um sistema: REST ou GraphQL na borda, de frente para os apps; gRPC por dentro, entre os serviços.

**NARRAÇÃO:**
Então como escolher? Pelo problema. E, antes de trocar de estilo, tente o degrau mais barato do próprio REST. Um parâmetro que pede os relacionados junto, como "inclua os posts". Ou um endpoint feito sob medida para aquela tela, que junta tudo no servidor. Muitas vezes a tela de perfil se resolve assim, com uma ida e volta e nada novo para operar.
API pública, para muitos clientes que você não conhece? REST: é o que todo mundo sabe usar.
Apps com telas variadas, que juntam muitos dados relacionados, e um time que controla esses apps? GraphQL pode valer o preço.
Serviço conversando com serviço, dentro de casa, com muito volume e pouca tolerância a atraso? gRPC.
E misturar é normal. Muitos sistemas usam REST ou GraphQL na borda, de frente para os apps, e gRPC por dentro.

### 6. O que você abre mão (≈ 25 s)

**TELA:** a balança do curso. Num prato, "o problema que o estilo resolve". No outro, "ferramentas", "aprendizado", "monitoramento", em dobro quando há dois estilos.

**NARRAÇÃO:**
Cada estilo além do REST traz ferramentas novas, coisas novas para aprender e mais um jeito de monitorar e investigar erros. Dois estilos no mesmo sistema são dois conjuntos de tudo isso. O ganho precisa pagar essa conta.

### 7. Da prática (≈ 45 s)

**TELA:** um painel com uma medição: "tela de perfil: 12 pedidos, 1,4 s no 4G" (valores de exemplo). Só depois da medição aparece a seta "considerar GraphQL".

**NARRAÇÃO:**
Um conselho da nossa experiência: gRPC e GraphQL não são a primeira coisa a aprender, mas quem já tem experiência precisa saber quando eles cabem. É pergunta comum em entrevistas para vagas mais experientes.
E uma opinião nossa, no espírito deste curso: comece com um REST bem feito. Troque quando um problema medido aparecer: a tela que faz pedidos demais no celular, a chamada interna que é lenta demais. "É o que as empresas grandes usam" não é um problema medido.

### 8. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA": "defenda o estilo oposto ao que escolhi, com números". Ao lado, um cartão "confira" com três itens que se acendem um de cada vez: "estilo novo sem um problema medido ✗", "GraphQL sem limite de custo da consulta ✗" e "um acesso ao banco por item da lista ✗".

**NARRAÇÃO:**
Com a IA, um uso muito bom é pedir que ela defenda o estilo oposto ao seu, com números. Se o argumento dela não tem medida, o seu também pode não ter.
E fique atento a três coisas. A IA costuma sugerir o estilo da moda para um sistema pequeno, sem nenhum problema medido. Monta um GraphQL sem limite de profundidade e de custo da consulta. E escreve a busca dos campos relacionados com um acesso ao banco por item da lista, o N mais um de novo.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: REST para quem você não conhece, GraphQL para telas que juntam muitos dados, gRPC entre serviços com muito volume. Escolha pelo problema, não pela moda.
E assim fechamos o módulo dois. No próximo: os dados, o básico que ninguém pode pular.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (15 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A tela de perfil do seu app faz 12 pedidos e leva 1,4 s no 4G (valores de exemplo). O time propõe migrar a API inteira para GraphQL. Qual degrau você tentaria antes, e quando o GraphQL passaria a valer o preço? (→ §5, A4)
2. Por que o gRPC costuma ficar entre serviços internos e não de frente para o navegador? (→ §4)
3. Depois de adotar GraphQL, o painel de monitoramento mostra 100% de sucesso, mas os usuários reclamam de telas incompletas. O que pode estar acontecendo? (→ §3, A1)

<details><summary>Respostas</summary>

1. O degrau do próprio REST: um parâmetro para incluir os relacionados ou um endpoint feito para a tela de perfil, que junta tudo no servidor numa ida e volta. O GraphQL passa a valer quando há muitas telas variadas, que mudam com frequência e juntam dados relacionados de formas diferentes, e o time controla esses apps; aí criar um endpoint por tela vira trabalho sem fim (§5; como medir em A4).
2. Porque o navegador não fala gRPC diretamente (precisa de uma camada de tradução) e as mensagens binárias são difíceis de inspecionar; entre serviços internos, os tipos rígidos e as mensagens pequenas compensam (§4).
3. O GraphQL costuma responder 200 mesmo quando parte da consulta falhou, com os erros numa lista dentro do corpo. Se o monitoramento conta só o código de status, conta essas falhas como sucesso. É preciso medir a lista de erros (§3; o formato da resposta em A1).
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Escolha o estilo de API para cada caso e justifique com **o que ganha** e **o que paga**:

1. Uma API de pagamentos que milhares de lojas, que você não conhece, vão usar.
2. O app de celular de uma rede social, com dezenas de telas que juntam perfil, posts, comentários e curtidas.
3. O serviço de pedidos de um app de delivery consultando o serviço de estoque centenas de vezes por segundo.

Com IA: peça a uma IA (o Claude Code ou a que você usa) para defender o estilo **oposto** ao que você escolheu em um dos casos. O argumento dela muda a sua escolha? Por quê?

## Exercício: fechamento do módulo no projeto-espinha (≈ 50 min, fora do vídeo)

**Capacidade nova do módulo 2: o contrato da API.** Use o seu projeto do curso. Se não tem um, use o padrão, a loja do aluno, com o catálogo e o pedido.

1. **Recursos e métodos** (aulas 2.1 e 2.2): liste os recursos (ex.: produtos, pedidos) e, para cada um, os endpoints com método e caminho. Marque quais são seguros e quais são idempotentes.
2. **Códigos de status** (2.2): para cada endpoint, o código de sucesso e dois códigos de erro que ele pode devolver (ex.: 404, 409, 422).
3. **Paginação por cursor** (2.3): escreva a listagem do catálogo com cursor, filtro e ordenação. Diga o tamanho da página e o máximo por chamada.
4. **Uma mudança aditiva** (2.4): acrescente um campo novo à resposta do pedido sem quebrar quem já usa a API. Escreva por que ela não precisa de versão nova.
5. **O estilo** (esta aula): diga se o contrato é REST, GraphQL ou gRPC, pelo critério da aula.
6. **A decisão com número.** Feche com uma frase: "a listagem do catálogo devolve ___ itens por página, no máximo ___ por chamada, porque ___".

Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para escrever o contrato em OpenAPI a partir da sua lista. Antes de aceitar, explique cada código de status que ela escolheu.

## Frase-resumo

> **REST para quem você não conhece, GraphQL para telas que juntam muitos dados, gRPC entre serviços. Escolha pelo problema medido, não pela moda.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| *Over-fetching* (excesso de dados) | a resposta traz campos que o cliente não usa |
| *Under-fetching* (falta de dados) | o cliente precisa de vários pedidos para montar uma tela |
| GraphQL | estilo de API em que o cliente manda uma consulta dizendo exatamente os campos que quer |
| Esquema (GraphQL) | o contrato tipado que lista tudo o que pode ser pedido |
| gRPC | estilo de API em que um serviço chama funções de outro, com mensagens binárias e código gerado |
| Chamada de procedimento remoto (RPC) | chamar uma função de outro programa, pela rede, quase como se fosse local |
| Protocol Buffers | o formato binário e tipado que o gRPC usa para descrever e enviar mensagens |
| Endpoint sob medida para a tela | rota REST que junta, no servidor, tudo o que uma tela precisa; resolve muita falta de dados sem trocar de estilo |
| Borda | a parte do sistema de frente para os apps e para o mundo de fora |
| N+1 | uma consulta para a lista e mais uma para cada item; a saída é buscar em lote (A2; aula 1.7) |
| Consultas permitidas (*persisted queries*) | o servidor GraphQL só aceita consultas registradas antes pelos apps (A3) |

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional, para depois do vídeo. Também é conteúdo da aula: o banco de perguntas pode apontar para estes itens (A1, A2, A3, A4).

### A1 · O mesmo pedido nos três estilos

A tela de perfil, escrita de três jeitos (valores de exemplo).

**REST**, com o degrau do endpoint que inclui os relacionados:

```
GET /usuarios/7?incluir=posts&limite_posts=10
```

**GraphQL**: um único endereço (em geral `POST /graphql`), e no corpo uma consulta que tem a forma da resposta desejada:

```graphql
query {
  usuario(id: 7) {
    nome
    foto
    posts(primeiros: 10) {
      texto
      curtidas
    }
  }
}
```

A resposta tem exatamente essa forma, dentro de `data`. Se uma parte falhar, ela vem como `null` e o motivo aparece em `errors`, com o status HTTP ainda 200:

```json
{
  "data": { "usuario": { "nome": "Ana", "foto": "…", "posts": null } },
  "errors": [ { "message": "serviço de posts indisponível", "path": ["usuario", "posts"] } ]
}
```

O campo `path` diz **onde** na resposta está o buraco. É essa lista que o monitoramento precisa contar.

**gRPC**: o contrato fica num arquivo `.proto`, que descreve as funções do serviço e as mensagens:

```proto
service Estoque {
  rpc Reservar (PedidoDeReserva) returns (ResultadoDaReserva);
}

message PedidoDeReserva {
  string produto_id = 1;
  int32 quantidade = 2;
}
```

Os números (`= 1`, `= 2`) identificam cada campo na mensagem binária; é por eles, e não pelo nome, que o outro lado reconhece o campo. Por isso, num `.proto`, o número de um campo nunca é reaproveitado para outra coisa: seria a mudança de significado da aula 2.4, escondida.

### A2 · O problema N+1, e a saída

Você viu na aula 1.7 §7 a consulta ao banco dentro de um laço. No GraphQL ela aparece sozinha: o servidor resolve a consulta campo a campo. Para "dez posts e as curtidas de cada um", uma implementação ingênua faz **1** consulta para os posts e mais **1 por post** para as curtidas: 1 + 10 = 11 idas ao banco. Com 100 posts, 101. Daí o nome: N itens, N + 1 consultas.

A saída é **juntar em lote**: o servidor espera até saber todos os posts da resposta e busca as curtidas de todos numa consulta só ("as curtidas dos posts 1, 2, …, 10"). Assim, são 2 consultas, quantos posts houver. No mundo GraphQL, a ferramenta mais conhecida para isso se chama *DataLoader*, criada no próprio Facebook. No REST, o endpoint sob medida para a tela faz a mesma coisa, escrito à mão. A aula 3.5 volta ao assunto com o banco de dados.

### A3 · Como limitar uma consulta GraphQL

Como é o cliente quem monta a consulta, o servidor precisa de regras para recusar o que for caro demais antes de executar:

1. **Limite de profundidade**: recusar consultas muito aninhadas, como "usuário → seguidores → seguidores → seguidores → posts…".
2. **Limite de custo**: cada campo tem um custo; o servidor soma antes de executar e recusa acima do teto.
3. **Toda lista com tamanho**: como na aula 2.3, nenhum campo de lista sem limite.
4. **Consultas permitidas** (em inglês, *persisted queries*): quando o time controla os apps, o servidor pode aceitar só as consultas que os apps registraram antes.

Exemplo público: a API GraphQL do GitHub exige `first` ou `last` (de 1 a 100) em toda lista, recusa consultas que pediriam mais de 500 mil itens no total e calcula, para cada consulta, um custo em pontos, descontado de um orçamento por hora.

### A4 · Medir antes de trocar de estilo

"Problema medido" quer dizer um número, tirado do lado de quem usa. No navegador, abra as ferramentas de desenvolvedor (tecla F12), aba **Rede** (*Network*), e recarregue a tela. Anote três coisas:

1. **Quantos pedidos** a tela faz à sua API.
2. **Quais esperam pelos outros**: no gráfico em cascata da aba, pedidos um embaixo do outro, cada um começando quando o anterior termina, estão em sequência e somam; pedidos que começam juntos vão ao mesmo tempo e custam o do mais lento (aula 1.7 §3 e §6).
3. **Quanto tempo** até a tela ficar pronta, de preferência com a rede limitada a uma conexão de celular (a própria aba deixa simular uma rede mais lenta).

Com isso, a decisão vira conta: 12 pedidos em sequência, a 100 ms cada, são 1,2 s só de viagens; um endpoint sob medida para a tela faz 1 viagem. Se depois do degrau do REST o número ficou bom, não há problema medido para trocar de estilo.
