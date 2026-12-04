# Aula 1.6 — HTTP em 10 minutos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~3,9 min de narração (≈ 678 palavras a ~175 palavras/min), mais as pausas de interação; o exercício completa os "10 minutos" do título |
| Objetivo | Ao final, o aluno lê uma requisição e uma resposta HTTP: método, caminho, cabeçalhos, corpo, código de status e o cache HTTP (validade e revalidação). |
| Pré-requisito | Aula 1.5 |
| Fontes (internas, não narradas) | S3 L03 (fase 1, tópicos 11 e 13: HTTP, métodos, famílias de status) · S3 insights I1-30, I1-32, I1-39, I1-110 · RFC 9110 (semântica do HTTP: métodos, propriedades seguro e idempotente, status) · RFC 9111 (cache HTTP: `Cache-Control`, validação com `ETag` e `304`) · RFC 6585 (`429`) · MDN, "HTTP" |
| Aplicação de referência | a API pública de um app de vídeos (ex.: a lista de vídeos de um canal no YouTube), real; a requisição na tela é genérica, com domínio de exemplo (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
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
Uma propriedade importa muito: GET, PUT e DELETE são **idempotentes**. Repetir a mesma requisição deixa o servidor no mesmo estado que fazer uma vez só. POST não é: dois POSTs iguais podem criar dois pedidos. Guarde isso para quando falarmos de pagamentos.
Depois vêm os **cabeçalhos**, informações sobre o pedido: quem é você, que formato você aceita de volta, como JSON.
Por fim, o **corpo**, opcional: os dados que vão junto. Um GET normalmente não tem. Um POST que cria um comentário leva o texto do comentário.
Um detalhe: nas versões dois e três, o HTTP viaja num formato binário, mais compacto. Mas os métodos, os cabeçalhos e os status continuam os mesmos.

### 3. A resposta: o código de status (≈ 55 s)

**TELA:** a resposta aparece: `HTTP/1.1 200 OK`, `Content-Type: application/json`, `Cache-Control: max-age=60`, `ETag: "v7"`, e um corpo com uma lista curta de vídeos. Depois, quatro cartões de família, que acendem enquanto são narrados: **2xx** "deu certo" (200, 201) · **3xx** "vá a outro lugar, ou o que você tem ainda vale" (301, 304) · **4xx** "o problema está no pedido" (400, 401, 403, 404, 429) · **5xx** "o problema está no servidor" (500, 503). Uma seta liga 4xx a "corrija o pedido" e 5xx a "talvez tente de novo, com calma".

**NARRAÇÃO:**
A resposta começa com um **código de status**: três dígitos que dizem como foi. O primeiro dígito diz a família.
Começou com dois, deu certo: duzentos, tudo certo; duzentos e um, criado.
Começou com três, o servidor manda você a outro lugar, ou diz que a cópia que você já tem continua valendo.
Começou com quatro, o problema está no pedido. Quatrocentos: pedido mal formado. Quatrocentos e um: não sei quem você é. Quatrocentos e três: sei quem você é, mas você não pode. Quatrocentos e quatro: isso não existe.
Começou com cinco, o problema está no servidor. Quinhentos: um erro inesperado. Quinhentos e três: indisponível agora.
Essa diferença orienta o que fazer. Com um erro quatro, repetir igual não adianta: é preciso corrigir o pedido. A exceção mais conhecida é o quatrocentos e vinte e nove, "requisições demais", que pede para esperar. Com um erro cinco, pode valer tentar de novo, com calma.

### 4. O cache do HTTP (≈ 35 s)

**TELA:** o navegador recebe a lista e guarda uma cópia na peça **Cache**, com um relógio de 60 s. Um segundo pedido, dentro do minuto, nem sai do aparelho. Depois que o relógio zera, o navegador pergunta ao servidor: `If-None-Match: "v7"`. O servidor responde `304 Not Modified`, sem corpo; a seta de volta é fininha, comparada à primeira. Nota: "valores de exemplo".

**NARRAÇÃO:**
Agora, cabeçalhos que economizam muito: os de **cache**.
Se a resposta diz que vale por sessenta segundos, o navegador guarda uma cópia. Nesse minuto, pedir de novo nem sai do seu aparelho.
Quando o prazo vence, o navegador não precisa baixar tudo outra vez. A resposta original trouxe uma etiqueta de versão, a **ETag**. O navegador pergunta: a versão continua sendo esta? Se nada mudou, o servidor responde **trezentos e quatro**, "não modificado", sem corpo nenhum. Uma resposta minúscula no lugar da lista inteira.
É o mesmo cache das aulas anteriores, agora combinado entre cliente e servidor pelo próprio protocolo.

### 5. O que você abre mão (≈ 20 s)

**TELA:** três servidores iguais lado a lado; requisições chegam a qualquer um deles, e cada uma traz o cabeçalho de autorização. Depois, a cópia no Cache ganha o rótulo "pode estar velha por até 60 s".

**NARRAÇÃO:**
O HTTP é **sem estado**: cada requisição chega sozinha, e o servidor não lembra da anterior. Isso deixa fácil ter muitos servidores atendendo, porque qualquer um responde qualquer pedido. O preço é repetir, em toda requisição, quem você é.
E o cache cobra o preço de sempre: durante a validade, você pode ver uma versão velha.

### 6. Da prática (≈ 30 s)

**TELA:** um quadro branco com "GET × POST". Embaixo, três perguntas aparecem uma a uma: "muda o servidor?" · "pode repetir?" · "pode guardar em cache?". GET: não · sim · sim. POST: sim · cuidado · em geral, não.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: entrevistas de verdade começam pelo básico. "Qual a diferença entre GET e POST?" derruba mais gente do que parece.
E a resposta boa não é "um busca e o outro envia". É: o GET não deve mudar nada, pode ser repetido e pode ser guardado em cache. O POST muda o estado, e repetir pode duplicar.
Na sua API, use o código de status certo. É ele que diz a quem chama, e aos seus monitores, se é para tentar de novo ou para corrigir o pedido.

### 7. Fechamento (≈ 15 s)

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
| Sem estado (*stateless*) | o servidor não guarda memória entre uma requisição e outra |
