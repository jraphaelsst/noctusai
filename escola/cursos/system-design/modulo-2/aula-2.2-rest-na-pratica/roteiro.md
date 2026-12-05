# Aula 2.2 — REST na prática

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · APIs: o contrato do sistema |
| Duração-alvo | ~4,4 min de narração (≈ 765 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno modela recursos, verbos e status corretos para um caso real (o clone de Twitter): nomeia recursos com substantivos, escolhe o método HTTP pelo efeito (seguro, idempotente) e devolve o código de status que diz ao cliente o que fazer. |
| Pré-requisito | Aula 2.1 · Aula 1.6 (HTTP: ler uma requisição e uma resposta) |
| Fontes (internas, não narradas) | S3 L03 (coluna 13: REST vs RESTful, métodos, famílias de status, HATEOAS; lacuna G1) · S3 insights I1-39, I1-40, I1-111 · RFC 9110 (HTTP Semantics: métodos seguros e idempotentes, §9.2; códigos de status, §15) · R. Fielding, tese de doutorado (2000), cap. 5 (o estilo REST) · cartões de endpoint dos casos, refeitos com substantivos: Renato Augusto, YouTube `m_anIoKW7Jg` [06:01–07:31] (encurtador: criar e redirecionar, 201) · Renato Augusto, YouTube `3XSijmIZxXU` [12:31–14:00] (ingressos: ver e buscar evento) · Renato Augusto, YouTube `qMPfjCH3qQU` [09:30–11:30] (arquivos: pastas com pai, envio, download, mudanças) |
| Aplicação de referência | API do clone de Twitter do curso (posts, seguidores), real/clone; primeiro contato com o clone · encurtador, venda de ingressos e serviço de arquivos como cartões de endpoint (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): entram três cartões de endpoint dos casos de entrevista (encurtador, ingressos, arquivos), com recursos nomeados por substantivos |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** um esboço genérico do clone de Twitter (sem marca): uma caixa de post, um botão "Seguir", uma lista de seguidores. Ao lado, uma lista de tarefas: "publicar post", "ver post", "apagar post", "seguir alguém", "listar seguidores". Cada tarefa ganha um ponto de interrogação.

**NARRAÇÃO:**
Neste curso a gente vai construir um clone do Twitter. O app precisa publicar um post, mostrar um post, apagar, seguir alguém e listar seguidores.
Cada uma dessas ações vira um pedido para a API. A pergunta é: como dar nome a esses pedidos de um jeito que qualquer pessoa que programa entenda, sem ler um manual de cem páginas?

### 2. Recursos e endereços (≈ 1 min 20 s)

**TELA:** a peça **API** no centro. Saem dela três "gavetas" com rótulos: "posts", "usuários", "seguidores". Embaixo de cada gaveta, o endereço aparece letra por letra: `/posts`, `/posts/42`, `/usuarios/7/seguidores`. Um endereço riscado em vermelho: `/criarPost`.

**NARRAÇÃO:**
O jeito mais usado na web se chama **REST**. É um estilo de arquitetura descrito por Roy Fielding no ano dois mil.
A ideia central: a API expõe **recursos**, coisas que têm nome. Posts, usuários, seguidores. Cada recurso tem um endereço, a URL.
O endereço posts, sozinho, é a coleção de todos os posts. Posts barra quarenta e dois é um post específico. Usuários barra sete barra seguidores são os seguidores do usuário sete.
Repare na regra: o endereço nomeia **coisas**, com substantivos. Não nomeia ações. Um endereço chamado "criar post" é um sinal de que alguém fugiu do estilo.

**TELA:** três cartões de endpoint entram lado a lado, cada um com um título genérico. "Encurtador de links": `POST /links` · `GET /{codigo}`. "Venda de ingressos": `GET /eventos/{id}` · `GET /eventos?busca=show&de=…&ate=…`. "Arquivos na nuvem": `POST /pastas` · `POST /arquivos` · `GET /arquivos/{id}`. Um cartão riscado ao lado: `POST /encurtar`. Nota: "valores de exemplo".

**NARRAÇÃO:**
O mesmo molde serve para os casos clássicos de entrevista. Um encurtador de links tem dois pedidos: criar um link curto e abrir um link. Uma venda de ingressos: ver um evento e buscar eventos, com a busca como filtro na coleção. Um serviço de arquivos: criar pastas e enviar arquivos. Primeiro os recursos, depois o resto.
Então, quem diz a ação?

### 3. Os verbos: o método diz a ação (≈ 1 min 10 s)

**TELA:** os cinco métodos entram como etiquetas coloridas e encaixam nos endereços: `GET /posts/42` (ler), `POST /posts` (criar), `PUT` (substituir), `PATCH` (alterar uma parte), `DELETE /posts/42` (apagar). Depois, dois selos: "seguro" cola só no GET; "idempotente" cola no GET, no PUT e no DELETE. Por fim, o endereço `PUT /usuarios/7/seguindo/9` aparece; o botão "Seguir" é clicado duas vezes e a contagem de seguidores sobe só uma.

**NARRAÇÃO:**
Quem diz a ação é o **método** do HTTP, que você viu no módulo um.
GET lê. POST cria um item novo numa coleção. PUT substitui um recurso inteiro. PATCH altera só uma parte. DELETE apaga.
Dois conceitos fazem diferença aqui. Um método é **seguro** quando não muda nada no servidor: o GET é seguro. E um método é **idempotente** quando repetir o mesmo pedido tem o mesmo efeito que fazer uma vez só. PUT e DELETE são idempotentes: apagar o post quarenta e dois duas vezes deixa o post apagado do mesmo jeito.
O POST não é. Mande duas vezes e você cria dois posts.
Isso importa porque redes falham, e clientes tentam de novo. No nosso clone, seguir alguém pode ser um PUT no endereço "usuário sete segue o usuário nove". Se o botão for clicado duas vezes, ou o pedido for repetido, o resultado continua sendo um seguidor só.

### 4. Os status: a resposta diz o que fazer (≈ 1 min)

**TELA:** três faixas coloridas: "2xx · deu certo", "4xx · erro de quem pediu", "5xx · erro do servidor". Os códigos aparecem dentro de cada faixa com uma palavra cada: 200 ok, 201 criado, 204 sem conteúdo · 400 pedido inválido, 401 quem é você?, 403 proibido, 404 não existe, 409 conflito · 500 erro interno. Por último, um cartão "200 ok" com a palavra "erro" escondida dentro do corpo é riscado.

**NARRAÇÃO:**
A resposta também fala, pelo **código de status**.
Os que começam com dois dizem que deu certo. Duzentos é o sucesso comum. Duzentos e um diz que algo foi criado, e a resposta aponta o endereço do item novo. Duzentos e quatro diz que deu certo e não há nada para devolver, como depois de apagar.
Os que começam com quatro dizem que o erro é de quem pediu. Quatrocentos: pedido malformado. Quatrocentos e um: não sei quem é você. Quatrocentos e três: sei quem é você, mas você não pode. Quatrocentos e quatro: isso não existe.
Os que começam com cinco dizem que o erro é do servidor.
E isso não é detalhe. Com um erro quatro-alguma-coisa, o cliente sabe que precisa corrigir o pedido. Com um cinco-alguma-coisa, pode tentar de novo mais tarde. E o monitoramento conta os erros cinco como falhas suas. **Responder duzentos com a palavra "erro" escondida no corpo quebra tudo isso.**

### 5. O que você abre mão (≈ 30 s)

**TELA:** a tela de perfil do clone se monta com três setas separadas saindo do Cliente: "perfil", "posts", "contagem de seguidores". Cada seta tem um pequeno relógio.

**NARRAÇÃO:**
O REST pensa em recursos, e algumas ações não cabem direito nisso, como "repostar" ou "pagar". A saída comum é transformar a ação num recurso: criar um repost, criar um pagamento.
E uma tela que mistura vários recursos precisa de vários pedidos. O perfil, os posts e a contagem de seguidores podem virar três idas e voltas. Na aula dois ponto cinco você vê as alternativas.

### 6. Da prática (≈ 50 s)

**TELA:** um recurso "curso" com todas as aulas aninhadas dentro, uma resposta enorme. Ao lado, a versão enxuta: o curso com um link "aulas →". Uma balança pequena: "resposta menor" contra "mais uma ida e volta".

**NARRAÇÃO:**
Uma coisa que quem trabalha com isso nota: a maioria das APIs que se chamam REST segue o estilo só em parte. O REST completo, do Fielding, inclui uma regra que pouca gente aplica: a resposta traz **links** para os próximos passos, e o cliente navega por eles. O nome dessa regra é HATEOAS.
A ideia prática que vale levar é esta: em vez de aninhar tudo, como um curso com todas as aulas dentro, devolva o curso com um link para as aulas. A resposta fica pequena e o cliente busca só o que precisa. O custo é mais uma ida e volta, então é uma escolha, não uma lei.
Ah, e diferença entre GET e POST é pergunta clássica de entrevista. Agora você responde com segurança e idempotência.

### 7. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: no REST, o endereço nomeia o recurso, o método diz a ação, e o status diz ao cliente o que fazer em seguida.
Na próxima aula: o que fazer quando a lista tem um milhão de itens.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Qual endereço segue o estilo REST: `/apagarPost?id=42` ou `DELETE /posts/42`? Por quê?
2. Um cliente mandou um pedido, a rede caiu antes da resposta e ele mandou de novo. Com qual método isso é tranquilo: POST ou PUT? Por quê?
3. Um usuário logado tenta apagar o post de outra pessoa. Qual código de status a API devolve: 401 ou 403?

<details><summary>Respostas</summary>

1. `DELETE /posts/42`: o endereço nomeia a coisa (o post 42) e o método diz a ação (apagar).
2. PUT: ele é idempotente, repetir o pedido dá o mesmo resultado. Repetir um POST pode criar o item duas vezes.
3. 403: a API sabe quem é a pessoa (está logada), mas ela não tem permissão. O 401 é para quando a API não sabe quem está pedindo.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Modele a API do clone de Twitter para estas ações: publicar um post, ver um post, editar o texto de um post, apagar um post, seguir alguém, deixar de seguir, listar os seguidores de alguém.

Para cada ação, escreva: **método + endereço**, o **status de sucesso** e **um status de erro** possível.

Com IA: peça a uma IA (o Claude Code ou a que você usa) para propor essa mesma lista. Depois revise a proposta com três perguntas, item por item:
1. O endereço tem só substantivos?
2. O método combina com o efeito (seguro? idempotente?)?
3. O status diz ao cliente o que fazer?

Anote onde você e a IA discordaram, e quem estava certo.

## Frase-resumo

> **No REST, o endereço nomeia o recurso, o método diz a ação e o status diz ao cliente o que fazer.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| REST | estilo de arquitetura de APIs baseado em recursos com endereço, descrito por Roy Fielding em 2000 |
| Recurso | uma coisa que a API expõe e que tem nome e endereço (um post, um usuário) |
| Endpoint | a combinação de um método com um endereço (`GET /posts/42`) |
| Método HTTP | o verbo do pedido: GET, POST, PUT, PATCH, DELETE |
| Seguro | método que não muda nada no servidor (GET) |
| Idempotente | repetir o mesmo pedido tem o mesmo efeito que fazer uma vez (PUT, DELETE) |
| Código de status | o número da resposta que diz o que aconteceu (2xx certo, 4xx erro do cliente, 5xx erro do servidor) |
| HATEOAS | regra do REST completo: a resposta traz links para os próximos passos |
