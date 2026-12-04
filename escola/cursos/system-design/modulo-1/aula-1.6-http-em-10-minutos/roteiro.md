# Aula 1.6 — HTTP: ler uma requisição e uma resposta

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~4,7 min de narração (≈ 826 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno lê uma requisição e uma resposta HTTP: método, caminho, cabeçalhos, corpo, código de status e o cache HTTP (validade e revalidação). |
| Pré-requisito | Aula 1.5 |
| Fontes (internas, não narradas) | S3 L03 (fase 1, tópicos 11 e 13: HTTP, métodos, famílias de status) · S3 insights I1-30, I1-32, I1-39, I1-110 · RFC 9110 (semântica do HTTP: métodos, propriedades seguro e idempotente, status) · RFC 9111 (cache HTTP: `Cache-Control`, validação com `ETag` e `304`) · RFC 6585 (`429`) · MDN, "HTTP" · Renato Augusto, YouTube `m_anIoKW7Jg` [06:01–07:31] e [44:30–47:00] (201, Location, 301 × 302 no encurtador) · Renato Augusto, YouTube `uiT4oK19hu4` [09:00–11:00] (101 e resposta em fluxo) · Renato Augusto, YouTube `JBivKeZVex0` [11:15–15:15] e `qMPfjCH3qQU` [13:30–16:31] (upload grande: 413, 408, tempo esgotado) · versões precisas: o argumento do 302 é medição e controle (expirar, editar, derrubar abuso), não desempenho; `Cache-Control` ajusta o cache de 301 e 302; 307 e 308 existem e preservam o método (RFC 9110 §15.4); 504 vem de um intermediário (gateway ou balanceador), 408 do próprio servidor (RFC 9110 §15.5.9, §15.6.5); WebSocket: RFC 6455 (upgrade com 101); SSE: especificação HTML (`text/event-stream`) |
| Aplicação de referência | a API pública de um app de vídeos (ex.: a lista de vídeos de um canal no YouTube), real · encurtador de links (301 × 302) e upload de arquivo grande (413/408/504), simulados; a requisição na tela é genérica, com domínio de exemplo (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): título "HTTP: ler uma requisição e uma resposta"; nova seção "Três respostas que mudam o desenho" (301 × 302 no encurtador, 101 e fluxo, 413/408/504 no upload grande); 201 com Location |
| Produção (vídeo) | não produzida |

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
Toda vez que um app mostra os vídeos de um canal, ele manda para um servidor um texto parecido com este. E recebe outro texto de volta.
Esse texto segue regras: o **HTTP**, o protocolo que navegadores, apps e servidores usam para conversar. Saber lê-lo é saber o que está acontecendo de verdade.

### 2. A requisição: método, caminho, cabeçalhos e corpo (≈ 1 min)

**TELA:** a requisição da abertura é dissecada em cores: "método" (GET), "caminho" (/videos?canal=123), "cabeçalhos" (as linhas de baixo), "corpo" (vazio). Depois, uma tabela de cinco cartões: GET "buscar" · POST "criar ou disparar" · PUT "substituir" · PATCH "mudar uma parte" · DELETE "apagar". GET, PUT e DELETE ganham o selo "idempotente"; POST e PATCH ficam sem o selo; GET ganha também o selo "seguro". Por fim, um POST com corpo `{"texto": "Ótimo vídeo!"}`.

**NARRAÇÃO:**
Uma requisição tem quatro partes.
Primeiro, o **método** e o **caminho**: o que você quer fazer, e com o quê. Aqui: buscar os vídeos do canal cento e vinte e três.
Os métodos principais: **GET** busca, sem mudar nada no servidor. **POST** cria algo novo ou dispara uma ação. **PUT** substitui um recurso inteiro. **PATCH** muda só uma parte. **DELETE** apaga.
Uma propriedade importa muito: GET, PUT e DELETE são **idempotentes**. Repetir a mesma requisição deixa o servidor no mesmo estado que fazer uma vez só. POST não é: dois POSTs iguais podem criar dois pedidos.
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

### 6. O que você abre mão (≈ 20 s)

**TELA:** três servidores iguais lado a lado; requisições chegam a qualquer um deles, e cada uma traz o cabeçalho de autorização. Depois, a cópia no Cache ganha o rótulo "pode estar velha por até 60 s".

**NARRAÇÃO:**
O HTTP é **sem estado**: cada requisição chega sozinha, e o servidor não lembra da anterior. Isso deixa fácil ter muitos servidores atendendo, porque qualquer um responde qualquer pedido. O preço é repetir, em toda requisição, quem você é.
E o cache cobra o preço de sempre: durante a validade, você pode ver uma versão velha.

### 7. Da prática (≈ 25 s)

**TELA:** um quadro branco com "GET × POST". Embaixo, três perguntas aparecem uma a uma: "muda o servidor?" · "pode repetir?" · "pode guardar em cache?". GET: não · sim · sim. POST: sim · cuidado · em geral, não.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: "qual a diferença entre GET e POST?" derruba mais gente em entrevista do que parece.
A resposta boa não é "um busca e o outro envia". É: o GET não deve mudar nada, pode ser repetido e pode ir para o cache. O POST muda o estado, e repetir pode duplicar.
E use o código de status certo: é ele que diz a quem chama se é para tentar de novo ou corrigir o pedido.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a requisição diz o que você quer, com o método e o caminho. A resposta diz como foi, com o status. Os cabeçalhos carregam o resto, inclusive o cache.
Na próxima aula: por que, mesmo com tudo certo, cada ida e volta custa tempo, e quanto.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Qual a diferença entre o status 401 e o 403?
2. Por que repetir um POST pode ser perigoso, e repetir um GET não?
3. O servidor respondeu 304. O que isso quer dizer, e por que a resposta é tão pequena?

<details><summary>Respostas</summary>

1. 401: o servidor não sabe quem você é (falta credencial válida). 403: ele sabe quem você é, mas você não tem permissão.
2. Porque o POST muda o estado do servidor e não é idempotente: repetir pode criar duas vezes. O GET não muda nada; repetir dá o mesmo resultado.
3. "Não modificado": a cópia que o navegador já tem continua valendo. A resposta não traz corpo, só a confirmação.
</details>

---

## Exercício (≈ 5 min, fora do vídeo)

1. Abra as ferramentas de desenvolvedor do navegador (aba "Rede" ou "Network") e abra a página de um canal num site de vídeos.
2. Escolha uma requisição e anote: método, caminho, código de status, três cabeçalhos da resposta e se há cabeçalhos de cache (`Cache-Control`, `ETag`).
3. Recarregue a página. Alguma requisição voltou com 304, ou veio do cache sem sair do aparelho?
4. Cole os cabeçalhos dessa resposta na IA que você usa (no piloto, o Claude Code) e peça que ela explique cada um. Confira pelo menos um deles no MDN.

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
| Sem estado (*stateless*) | o servidor não guarda memória entre uma requisição e outra |
