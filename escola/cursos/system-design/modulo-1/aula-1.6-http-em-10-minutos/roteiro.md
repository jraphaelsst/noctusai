# Aula 1.6 — HTTP: ler uma requisição e uma resposta

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~11,7 min de narração (≈ 2.048 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno lê uma requisição e uma resposta HTTP: método, caminho, cabeçalhos, corpo, código de status e o cache HTTP (validade e revalidação). |
| Pré-requisito | Aula 1.5 |
| Fontes (internas, não narradas) | S3 L03 (fase 1, tópicos 11 e 13: HTTP, métodos, famílias de status) · S3 insights I1-30, I1-32, I1-39, I1-110 · RFC 9110 (semântica do HTTP: métodos, propriedades seguro e idempotente, status) · RFC 9111 (cache HTTP: `Cache-Control`, validação com `ETag` e `304`) · RFC 6585 (`429`) · MDN, "HTTP" · E1, vídeo `E1:V27` [06:01–07:31] e [44:30–47:00] (201, Location, 301 × 302 no encurtador) · E1, vídeo `E1:V11` [09:00–11:00] (101 e resposta em fluxo) · E1, vídeo `E1:V20` [11:15–15:15] e `E1:V15` [13:30–16:31] (upload grande: 413, 408, tempo esgotado) · versões precisas: o argumento do 302 é medição e controle (expirar, editar, derrubar abuso), não desempenho; `Cache-Control` ajusta o cache de 301 e 302; 307 e 308 existem e preservam o método (RFC 9110 §15.4); 504 vem de um intermediário (gateway ou balanceador), 408 do próprio servidor (RFC 9110 §15.5.9, §15.6.5); WebSocket: RFC 6455 (upgrade com 101); SSE: especificação HTML (`text/event-stream`) · RFC 9110 §9.2.2 (idempotência é sobre o efeito, não sobre a resposta) · RFC 9111 §5.2.2.6–7 (`private`, `no-store`) · incidente público de cache da Steam (Valve, 25/12/2015: páginas de conta servidas a outros usuários por configuração de cache) · caixa de ferramentas #9 (credencial nunca no endereço) · OWASP (status 404 × 403 para não revelar existência) · checagem de fatos 2026-12-15: Valve, comunicado de 30/12/2015: em 25/12, entre 11h50 e 13h20 PST, configuração de cache errada fez cerca de 34 mil usuários terem páginas da loja vistas por outros, https://store.steampowered.com/news/19852/ (lido 2026-12-15) |
| Aplicação de referência | a API pública de um app de vídeos (ex.: a lista de vídeos de um canal no YouTube), real · encurtador de links (301 × 302) e upload de arquivo grande (413/408/504), simulados; a requisição na tela é genérica, com domínio de exemplo (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma aponta a seção que a ensina. Banco completo (15 perguntas, com mapa do assunto, objetivos e gabarito): `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): título "HTTP: ler uma requisição e uma resposta"; nova seção "Três respostas que mudam o desenho" (301 × 302 no encurtador, 101 e fluxo, 413/408/504 no upload grande); 201 com Location · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): idempotência é sobre o estado, não sobre a resposta (o segundo DELETE); "O que você abre mão" ganha o cache compartilhado servindo dado de outra pessoa (`private` / `no-store`, caso público da Steam, 2015); bloco novo "Com a IA" (200 com erro no corpo, dado pessoal sem cache privado, credencial no endereço); teste reescrito com cenários; exercício ganha a conferência do `Cache-Control` da própria conta · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" A1–A5 (ler a aba Rede; texto × binário no HTTP/2 e /3; 401 × 403 × 404 e o 404 que esconde; `no-cache` × `no-store` × `private`, `Last-Modified`; repetir ou não, com `Retry-After` e espera crescente); abertura diz "um pedido parecido com este" em vez de "um texto" (no HTTP/2 e /3 o pedido não viaja como texto); teste com ponteiros; banco de perguntas em `banco-de-perguntas.md` · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um texto puro aparece linha por linha, como numa máquina de escrever:
`GET /videos?canal=123 HTTP/1.1`
`Host: api.exemplo.com`
`Authorization: Bearer …`
`Accept: application/json`
Ao lado, um celular mostra a lista de vídeos de um canal.

**NARRAÇÃO:**
Toda vez que um app mostra os vídeos de um canal, ele manda para um servidor um pedido parecido com este. E recebe uma resposta de volta.
Os dois seguem regras: o **HTTP**, o protocolo que navegadores, apps e servidores usam para conversar. Saber lê-lo é saber o que está acontecendo de verdade.

### 2. A requisição: método, caminho, cabeçalhos e corpo (≈ 55 s)

**TELA:** a requisição da abertura é dissecada em cores: "método" (GET), "caminho" (/videos?canal=123), "cabeçalhos" (as linhas de baixo), "corpo" (vazio). Depois, uma tabela de cinco cartões: GET "buscar" · POST "criar ou disparar" · PUT "substituir" · PATCH "mudar uma parte" · DELETE "apagar". GET, PUT e DELETE ganham o selo "idempotente"; POST e PATCH ficam sem o selo; GET ganha também o selo "seguro". Por fim, um POST com corpo `{"texto": "Ótimo vídeo!"}`.

**NARRAÇÃO:**
Uma requisição tem quatro partes.
Primeiro, o **método** e o **caminho**: o que você quer fazer, e com o quê. Aqui: buscar os vídeos do canal cento e vinte e três.
Os métodos principais: **GET** busca, sem mudar nada no servidor. **POST** cria algo novo ou dispara uma ação. **PUT** substitui um recurso inteiro. **PATCH** muda só uma parte. **DELETE** apaga.
Uma propriedade importa muito: GET, PUT e DELETE são **idempotentes**. Repetir a mesma requisição deixa o servidor no mesmo estado que fazer uma vez só. A resposta pode mudar, o segundo DELETE recebe "não existe", mas o estado é o mesmo. POST não é: dois POSTs iguais podem criar dois pedidos.
Depois vêm os **cabeçalhos**, informações sobre o pedido: quem é você, que formato você aceita de volta, como JSON.
Por fim, o **corpo**, opcional: os dados que vão junto. Um POST que cria um comentário leva o texto do comentário.

### 3. A resposta: o código de status (≈ 55 s)

**TELA:** a resposta aparece: `HTTP/1.1 200 OK`, `Content-Type: application/json`, `Cache-Control: max-age=60`, `ETag: "v7"`, e um corpo com uma lista curta de vídeos. Depois, quatro cartões de família, que acendem enquanto são narrados: **2xx** "deu certo" (200, 201) · **3xx** "vá a outro lugar, ou o que você tem ainda vale" (301, 304) · **4xx** "o problema está no pedido" (400, 401, 403, 404, 429) · **5xx** "o problema está no servidor" (500, 503). Uma seta liga 4xx a "corrija o pedido" e 5xx a "talvez tente de novo, com calma".

**NARRAÇÃO:**
A resposta começa com um **código de status**: três dígitos que dizem como foi. O primeiro dígito diz a família.
Começou com dois, deu certo: duzentos, tudo certo; duzentos e um, criado, com um cabeçalho **Location** dizendo o endereço do que nasceu.
Começou com três, o servidor manda você a outro lugar, ou diz que a cópia que você já tem continua valendo.
Começou com quatro, o problema está no pedido. Quatrocentos: pedido mal formado. Quatrocentos e um: não sei quem você é. Quatrocentos e três: sei quem você é, mas você não pode. Quatrocentos e quatro: isso não existe.
Começou com cinco, o problema está no servidor. Quinhentos: um erro inesperado. Quinhentos e três: indisponível agora.
Essa diferença orienta o que fazer. Com um erro quatro, repetir igual não adianta, com uma exceção conhecida: o quatrocentos e vinte e nove, "requisições demais", que pede para esperar. Com um erro cinco, pode valer tentar de novo, com calma.

### 4. Três respostas que mudam o desenho (≈ 1 min 20 s)

**TELA:** duas linhas de vida lado a lado, Cliente e Servidor (API), num encurtador de links. À esquerda, "301": o primeiro clique chega ao servidor e volta com `Location: https://destino.exemplo/…`; o segundo e o terceiro cliques nem saem do navegador, e o contador de cliques do servidor fica parado em "1". À direita, "302": todos os cliques chegam ao servidor, e o contador sobe "1, 2, 3". Depois, uma linha de vida com `101 Switching Protocols` e a seta virando mão dupla, ao lado de outra com uma resposta `200` que fica aberta, pingando eventos. Por fim, um upload de "8 GB" atravessa Balanceador e Servidor (API); três marcas de falha com nome entram, uma por vez, onde cada uma acontece: "413: grande demais" no servidor, "408: demorou demais para chegar" no servidor, "504: quem estava atrás não respondeu a tempo" no Balanceador. Nota: "valores de exemplo".

**NARRAÇÃO:**
Alguns códigos mudam a arquitetura, não só a mensagem.
Num encurtador de links, o servidor redireciona com trezentos e um ou trezentos e dois. O **trezentos e um** diz "mudou para sempre", e o navegador pode guardar isso e nem voltar a perguntar. O **trezentos e dois** diz "por enquanto, está ali": cada clique passa pelo seu servidor. Por isso quase todo encurtador usa o trezentos e dois. Não por desempenho, mas por controle: contar cliques, expirar um link, derrubar um link abusivo. O cabeçalho de cache ajusta esse comportamento nos dois casos, e existem ainda o trezentos e sete e o trezentos e oito, que preservam o método do pedido.
Para tempo real, há dois caminhos. O **cento e um** troca o protocolo da conexão, como no WebSocket, que vira uma conversa de mão dupla. Ou a resposta continua sendo HTTP comum e simplesmente não termina: o servidor vai mandando eventos por ela.
E no upload de um arquivo enorme, três códigos aparecem. Quatrocentos e treze: grande demais para o servidor aceitar. Quatrocentos e oito: o pedido demorou demais para chegar. Quinhentos e quatro: um intermediário, como o balanceador, esperou o servidor de trás e desistiu. Os três dizem a mesma coisa: arquivo grande não deve atravessar o seu servidor.

### 5. O cache do HTTP (≈ 35 s)

**TELA:** o navegador recebe a lista e guarda uma cópia na peça **Cache**, com um relógio de 60 s. Um segundo pedido, dentro do minuto, nem sai do aparelho. Depois que o relógio zera, o navegador pergunta ao servidor: `If-None-Match: "v7"`. O servidor responde `304 Not Modified`, sem corpo; a seta de volta é fininha, comparada à primeira. Nota: "valores de exemplo".

**NARRAÇÃO:**
Agora, cabeçalhos que economizam muito: os de **cache**.
Se a resposta diz que vale por sessenta segundos, o navegador guarda uma cópia. Nesse minuto, pedir de novo nem sai do aparelho.
Quando o prazo vence, o navegador não precisa baixar tudo outra vez. A resposta original trouxe uma etiqueta de versão, a **ETag**. O navegador pergunta: a versão continua sendo esta? Se nada mudou, o servidor responde **trezentos e quatro**, "não modificado", sem corpo nenhum. Uma resposta minúscula no lugar da lista inteira.

### 6. O que você abre mão (≈ 45 s)

**TELA:** três servidores iguais lado a lado; requisições chegam a qualquer um deles, e cada uma traz o cabeçalho de autorização. Depois, a cópia no Cache ganha o rótulo "pode estar velha por até 60 s". Por fim, um Cache compartilhado no meio do caminho guarda a resposta "meus pedidos" da pessoa A e a entrega à pessoa B, com uma marca de falha; ao lado, o cabeçalho certo aceso: `Cache-Control: private` (só o aparelho da própria pessoa guarda) ou `no-store` (ninguém guarda).

**NARRAÇÃO:**
O HTTP é **sem estado**: cada requisição chega sozinha, e o servidor não lembra da anterior. Isso deixa fácil ter muitos servidores atendendo, porque qualquer um responde qualquer pedido. O preço é repetir, em toda requisição, quem você é.
E o cache cobra o preço de sempre: durante a validade, você pode ver uma versão velha.
Há um risco pior. Entre o aparelho e o servidor pode haver caches compartilhados, como uma CDN. Se uma resposta com dados de uma pessoa sai marcada como "pode guardar", esse cache pode entregá-la para outra pessoa. Aconteceu com uma grande loja de jogos, a Steam, em dois mil e quinze: usuários viram páginas de conta de outros. Resposta com dado de alguém sai como **privada**, ou com "não guarde".

### 7. Da prática (≈ 25 s)

**TELA:** um quadro branco com "GET × POST". Embaixo, três perguntas aparecem uma a uma: "muda o servidor?" · "pode repetir?" · "pode guardar em cache?". GET: não · sim · sim. POST: sim · cuidado · em geral, não.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: "qual a diferença entre GET e POST?" derruba mais gente em entrevista do que parece.
A resposta boa não é "um busca e o outro envia". É: o GET não deve mudar nada, pode ser repetido e pode ir para o cache. O POST muda o estado, e repetir pode duplicar.
E use o código de status certo: é ele que diz a quem chama se é para tentar de novo ou corrigir o pedido.

### 8. Aprofundando (≈ 5 min 07 s)

**TELA:** a requisição e a resposta da abertura voltam pequenas, lado a lado. Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico. Agora, cinco partes para ler e decidir de verdade: como ler a aba Rede do navegador, o texto da aula e o binário que viaja no fio, quando é quatrocentos e um, quatrocentos e três ou quatrocentos e quatro, os cabeçalhos de cache um por um, e quando repetir um pedido.

#### A1 — Como ler a aba "Rede" do navegador

**TELA:** um navegador genérico. "Chrome e Edge: F12 ou Ctrl+Shift+I · Mac: Cmd+Option+I" → aba **Rede** (*Network*) → recarregar: cada linha é uma requisição. As colunas acendem uma por vez: "Nome / caminho" · "Status" · "Método (botão direito no cabeçalho da tabela para ativar)" · "Tamanho" · "Tempo". Etiqueta pequena: "os nomes mudam um pouco de navegador para navegador".

**NARRAÇÃO:**
Abra as ferramentas de desenvolvedor. No Chrome e no Edge, F doze, ou Control, Shift e I. No Mac, Command, Option e I. Clique na aba Rede, em inglês Network, e recarregue a página. Cada linha é uma requisição.
Os nomes das colunas mudam um pouco de navegador para navegador. As que importam: o nome ou caminho, que é o que foi pedido. O status, o código da resposta. O método, GET, POST e os outros; se essa coluna não aparecer, clique com o botão direito no cabeçalho da tabela e ative. O tamanho, quanto veio pela rede. E o tempo, quanto a requisição levou.

**TELA:** a coluna Tamanho com três linhas de exemplo: "`(memory cache)`" e "`(disk cache)`" com a etiqueta "veio do cache: nem saiu do aparelho" · "`304` · poucos bytes" com a etiqueta "perguntou; o servidor disse 'não mudou'". Depois, uma linha clicada abre a aba **Cabeçalhos** (*Headers*): em cima, *Response Headers* com `cache-control` e `etag`; embaixo, *Request Headers*. A caixa **Desativar cache** (*Disable cache*) aparece marcada, e uma mão a desmarca.

**NARRAÇÃO:**
Repare no tamanho. No Chrome, quando aparece memory cache ou disk cache no lugar do tamanho, a resposta veio do cache e nem saiu do aparelho. Já um trezentos e quatro com poucos bytes quer dizer que o navegador perguntou, e o servidor respondeu "não mudou".
Clique numa linha e abra a aba Cabeçalhos, Headers. Em cima, os cabeçalhos da resposta, como cache control e etag. Embaixo, os do pedido.
E um detalhe que engana: a caixa Desativar cache faz o navegador ignorar o cache enquanto as ferramentas estão abertas. Desmarque para ver o cache funcionando.

#### A2 — Texto na aula, binário no fio

**TELA:** a requisição da abertura em texto, rotulada "HTTP/1.1 · texto". Ao lado, as mesmas partes viram blocos binários compactados, rotulados "HTTP/2 e HTTP/3 (aula 1.5) · binário". Em cima dos dois, a mesma tabela das ferramentas. Duas diferenças se destacam: "`Content-Type` → `content-type` (sempre minúsculas)" · "`200 OK` → `200` (sem a frase)".

**NARRAÇÃO:**
A requisição da abertura está no formato do HTTP um ponto um, que viaja como texto. O HTTP dois e o HTTP três, da aula passada, mandam as mesmas partes, método, caminho, cabeçalhos, corpo e status, num formato binário e compactado, mais rápido de processar.
O significado não muda. Muda o embrulho. Por isso as ferramentas mostram a mesma tabela em qualquer versão. E duas diferenças aparecem: no HTTP dois e no três, os nomes dos cabeçalhos vêm sempre em minúsculas, e não existe a frase depois do número. O duzentos OK vira só duzentos.

#### A3 — 401, 403 ou 404?

**TELA:** três cartões: "401 · não sei quem você é · faltou credencial, inválida ou vencida → faça login de novo e repita" · "403 · sei quem você é, mas você não pode · repetir não adianta" · "404 · isso não existe".

**NARRAÇÃO:**
Quatrocentos e um responde "não sei quem você é". Faltou a credencial, ou ela é inválida, ou venceu. O certo é o cliente se identificar, fazendo login de novo, e repetir.
Quatrocentos e três responde "sei quem você é, mas você não pode". A credencial é boa; a permissão não existe. Repetir não adianta.
Quatrocentos e quatro responde "isso não existe".

**TELA:** a pessoa A, logada, pede "pedido 9.120", que pertence à pessoa B. Duas respostas possíveis: "403 · literal: existe, mas não é seu" · "404 · não confirma a quem fuça que o 9.120 existe". Ambas com ✓ pequeno. Embaixo, dois ✗: "rotas parecidas respondendo de jeitos diferentes" · "devolver o pedido". No canto: "quem decide é o servidor, pela credencial verificada (aula 1.4 §3)".

**NARRAÇÃO:**
Há um caso em que quatrocentos e três e quatrocentos e quatro competem. A pessoa A, logada, pede o pedido nove mil cento e vinte, que é da pessoa B.
O quatrocentos e três é a resposta literal: existe, mas não é seu. Muitas APIs preferem o quatrocentos e quatro, para não confirmar a quem está fuçando que aquele pedido existe.
As duas escolhas são defensáveis. O que não é defensável é a API responder de jeitos diferentes em rotas parecidas, e muito menos devolver o pedido. Quem decide se a pessoa pode é o servidor, a partir da credencial verificada, como você viu na aula um ponto quatro.

#### A4 — Os cabeçalhos de cache, um por um

**TELA:** `Cache-Control: max-age=60` com um relógio de 60 s; dez aberturas da mesma lista em um minuto, e só a primeira seta chega ao servidor: "10 aberturas → 1 pedido". Depois, `ETag: "v7"`: vencido o prazo, o navegador pergunta `If-None-Match: "v7"` e recebe `304` sem corpo. Ao lado, o par antigo: "`Last-Modified` → `If-Modified-Since` (por data)".

**NARRAÇÃO:**
Agora, os cabeçalhos de cache, um por um.
Cache control, max age sessenta: a cópia vale por sessenta segundos. Dentro do prazo, o navegador usa a cópia sem perguntar. Faça a conta: se uma pessoa abre a mesma lista dez vezes num minuto, só a primeira chega ao servidor.
ETag, com o valor vê sete: é a etiqueta da versão. Vencido o prazo, o navegador pergunta com o cabeçalho if none match, levando o vê sete. Se nada mudou, volta trezentos e quatro, sem corpo. Existe um par mais antigo com a mesma ideia, por data: last modified na resposta, e if modified since na pergunta.

**TELA:** três cartões: "`no-cache` · PODE guardar, mas pergunta ao servidor TODA vez antes de usar · o nome engana" · "`no-store` · ninguém guarda: nem o navegador, nem caches no caminho · dado sensível" · "`private` · só o aparelho da pessoa · `public` · qualquer cache, inclusive a CDN". Embaixo: "dado de uma pessoa → `private` ou `no-store`".

**NARRAÇÃO:**
No cache: este nome engana. Ele não quer dizer "não guarde". Quer dizer: pode guardar, mas precisa perguntar ao servidor, revalidar, toda vez antes de usar.
No store: aí sim, ninguém guarda. Nem o navegador, nem caches no caminho. É o das respostas com dado sensível.
Private: só o aparelho da própria pessoa pode guardar; caches compartilhados, como a CDN, não. E public: qualquer cache pode guardar.
Para respostas com dado de uma pessoa, use private, para ficar só no aparelho dela, ou no store, para não ficar nem lá.

#### A5 — Repetir ou não repetir?

**TELA:** a tabela, linha por linha: "Situação · Repetir?".
- 400, 401, 403, 404 · não igual: corrija o pedido (no 401, identifique-se de novo)
- 429 "requisições demais" · sim, **depois de esperar** (`Retry-After: 30` → 30 s)
- 503 "indisponível" · pode, com calma; também pode vir com `Retry-After`
- 500, 502, 504 ou sem resposta, num **GET** · pode: o GET só lê
- 500, 502, 504 ou sem resposta, num **POST** · cuidado: é o "não sei" (aula 1.4 §5); repetir pode duplicar

**NARRAÇÃO:**
Por último: repetir ou não repetir? O status e o método decidem juntos.
Quatrocentos, quatrocentos e um, quatrocentos e três, quatrocentos e quatro: não repita igual. Corrija o pedido; no quatrocentos e um, identifique-se de novo.
Quatrocentos e vinte e nove, requisições demais: sim, mas depois de esperar. Se a resposta trouxer o cabeçalho retry after com trinta, espere trinta segundos.
Quinhentos e três, indisponível: pode repetir, com calma. Ele também pode vir com o retry after.
Quinhentos, quinhentos e dois, quinhentos e quatro, ou a resposta nem chegou, num GET: pode repetir. O GET só lê.
Os mesmos erros num POST: cuidado. É o resultado "não sei" da aula um ponto quatro. O pedido pode ter sido feito, e repetir pode duplicar.

**TELA:** tentativas espaçadas numa linha do tempo: "1 s → 2 s → 4 s → parar". Depois, mil clientes repetindo todos no mesmo instante contra um servidor que acabava de voltar, que cai de novo. Pequeno: "POST seguro para repetir: módulo 7".

**NARRAÇÃO:**
E "com calma" quer dizer esperar cada vez mais entre as tentativas, por exemplo um segundo, depois dois, depois quatro, e parar depois de algumas. Mil clientes repetindo na hora, todos juntos, derrubam de novo o servidor que estava voltando.
Como tornar seguro repetir um POST é assunto de uma aula própria, no módulo sete.

### 9. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Monte a tabela das rotas do carrinho: método, caminho, status de sucesso e status de erro." A resposta (exemplo), uma tabela: "GET /carrinho · 200 · 401" · "POST /carrinho/itens · 201 · 400, 401" · "POST /carrinho/finalizar · 200, com `{"erro": "sem estoque"}` no corpo quando falta estoque". As duas primeiras linhas ganham ✓. A última ganha o halo de alerta: "200 com erro no corpo → quem chama conta como sucesso".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça a tabela das rotas, com método, caminho, o status de sucesso e os de erro.
As duas primeiras linhas fazem sentido: o GET lê, o POST cria e responde duzentos e um. Confira a terceira. Quando falta estoque, ela responde duzentos, "deu certo", com o erro escrito no corpo. É o primeiro erro típico. Quem chama, e o monitoramento, vão contar isso como sucesso. O erro precisa estar no código de status.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Escreva a rota que devolve um pedido, GET /pedidos/{id}, e o cliente que a chama, com cache e novas tentativas." A resposta (exemplo): "pedido de outra pessoa → 401" · "`Cache-Control: public, max-age=300`" · "`GET /pedidos/9120?token=abc123`" · "se vier 504, tenta de novo na hora, 3 vezes". Marcas em tinta: "credencial boa, sem permissão → 403 ou 404 (A3)" · "dado pessoal → `private` ou `no-store` (A4)" · "credencial no endereço → vai no cabeçalho" · "GET pode repetir, mas com calma: 1 s, 2 s, 4 s (A5)".

**NARRAÇÃO:**
Agora, aprofundando. Peça a rota que devolve um pedido e o cliente que a chama, com cache e novas tentativas.
Leia com as partes do Aprofundando. A pessoa logada pede o pedido de outra, e ela responde quatrocentos e um. Pelo A três, a credencial é boa; o que falta é permissão: quatrocentos e três, ou quatrocentos e quatro.
A resposta, com dado pessoal, veio com cache público de cinco minutos. É o segundo erro típico: dado de uma pessoa leva private, ou no store, como no A quatro.
A credencial foi no endereço, depois do ponto de interrogação. É o terceiro erro típico: endereços ficam gravados em históricos e registros de servidor. Credencial vai no cabeçalho.
E, no quinhentos e quatro, ela repete na hora, três vezes. Num GET, repetir pode; mas, pelo A cinco, com calma, esperando cada vez mais entre as tentativas.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a requisição diz o que você quer, com o método e o caminho. A resposta diz como foi, com o status. Os cabeçalhos carregam o resto, inclusive o cache.
Na próxima aula: por que, mesmo com tudo certo, cada ida e volta custa tempo, e quanto.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.
>
> Banco completo (15 perguntas, com gabarito): `banco-de-perguntas.md`.

1. Uma pessoa logada tenta abrir o pedido de outra pessoa. A API deve responder 401, 403 ou 404? E se a pessoa nem enviou credencial? (→ §3, A3)
2. Um app chama `POST /pagamentos`, a conexão cai antes da resposta e o app repete o pedido automaticamente. O que pode dar errado? E se fosse `GET /pagamentos/123`? (→ §2, A5)
3. A rota `GET /minha-conta` responde com `Cache-Control: public, max-age=300`, e há uma CDN na frente da API. O que pode acontecer, e qual é a correção? (→ §6, A4)

<details><summary>Respostas</summary>

1. Sem credencial: 401 (não sei quem você é). Com credencial, mas sem permissão: 403 (sei quem você é, mas você não pode). Muitas APIs preferem 404 nesse caso, para não confirmar que o pedido existe; as duas escolhas são defensáveis, desde que a API seja coerente (§3, A3).
2. O POST não é idempotente: repetir pode cobrar duas vezes. O GET só lê, e repetir não muda nada. Se a resposta não chegou, o pagamento pode ter sido feito: é o "não sei" da aula 1.4. Como tornar uma repetição de POST segura é a aula 7.5 (§2, A5).
3. A CDN pode guardar a página de conta de uma pessoa e entregá-la a outra por até 5 minutos. Resposta com dado pessoal sai com `Cache-Control: private` (ou `no-store`), e a CDN não deve guardá-la (§6, A4).
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

1. Abra as ferramentas de desenvolvedor do navegador (aba "Rede" ou "Network") e abra a página de um canal num site de vídeos.
2. Escolha uma requisição e anote (a parte A1 do "Aprofundando" mostra onde fica cada coisa): método, caminho, código de status, três cabeçalhos da resposta e se há cabeçalhos de cache (`Cache-Control`, `ETag`).
3. Recarregue a página. Alguma requisição voltou com 304, ou veio do cache sem sair do aparelho?
4. Cole os cabeçalhos dessa resposta na IA que você usa (no piloto, o Claude Code) e peça que ela explique cada um. Confira pelo menos um deles no MDN.
5. Abra uma página da sua conta, logado, e procure o `Cache-Control` da resposta. Ela está marcada como `private` ou `no-store`?

## Frase-resumo

> **A requisição diz o que você quer (método e caminho); a resposta diz como foi (status). Os cabeçalhos carregam o resto, inclusive o cache.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| HTTP | o protocolo de pedido e resposta usado na web e entre serviços |
| Método | o tipo de pedido: GET, POST, PUT, PATCH, DELETE |
| Idempotente | repetir a mesma requisição deixa o servidor no mesmo estado que fazer uma vez |
| Seguro (método) | não muda nada no servidor (como o GET) |
| Cabeçalho | informação sobre o pedido ou a resposta, em pares nome: valor |
| Corpo | os dados que vão junto com o pedido ou a resposta |
| Código de status | três dígitos que dizem como foi: 2xx, 3xx, 4xx, 5xx |
| JSON | o formato de texto mais comum para trocar dados entre apps e APIs |
| `Cache-Control` | o cabeçalho que diz por quanto tempo uma resposta pode ser reaproveitada |
| ETag e 304 | a etiqueta de versão de uma resposta, e o "não modificado" que confirma que ela ainda vale |
| `Location` | o cabeçalho que aponta o endereço do recurso criado (201) ou do destino do redirecionamento (3xx) |
| 301 × 302 | redirecionamento permanente (o navegador pode guardar) × temporário (cada clique volta ao servidor) |
| 101 | "trocando de protocolo": a conexão HTTP vira outra coisa, como um WebSocket |
| 413 · 408 · 504 | grande demais · o pedido demorou para chegar · o intermediário esperou o servidor e desistiu |
| Cache compartilhado | um cache no meio do caminho (como uma CDN) que serve a mesma cópia a muitas pessoas |
| `private` e `no-store` | "só o aparelho da própria pessoa guarda" e "ninguém guarda"; obrigatórios em respostas com dado pessoal |
| Sem estado (*stateless*) | o servidor não guarda memória entre uma requisição e outra |
| `no-cache` | "pode guardar, mas pergunte ao servidor antes de usar"; não quer dizer "não guarde" (A4) |
| `Retry-After` | cabeçalho que diz quanto esperar antes de tentar de novo (429, 503) (A5) |
| Aba Rede (*Network*) | a parte das ferramentas do navegador que lista cada requisição, com status, tamanho e cabeçalhos (A1) |
| HTTP/1.1, HTTP/2, HTTP/3 | as versões do protocolo: as partes são as mesmas, muda o formato no fio (texto × binário) (A2) |
