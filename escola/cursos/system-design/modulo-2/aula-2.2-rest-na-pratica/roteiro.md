# Aula 2.2 — REST na prática

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · APIs: o contrato do sistema |
| Duração-alvo | ~11,1 min de narração (≈ 1944 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando"), mais as pausas de interação |
| Objetivo | Ao final, o aluno modela recursos, verbos e status corretos para um caso real (o clone de Twitter): nomeia recursos com substantivos, escolhe o método HTTP pelo efeito (seguro, idempotente) e devolve o código de status que diz ao cliente o que fazer. |
| Pré-requisito | Aula 2.1 · Aula 1.6 (HTTP: ler uma requisição e uma resposta) |
| Fontes (internas, não narradas) | S3 L03 (coluna 13: REST vs RESTful, métodos, famílias de status, HATEOAS; lacuna G1) · S3 insights I1-39, I1-40, I1-111 · RFC 9110 (HTTP Semantics: métodos seguros e idempotentes, §9.2; códigos de status, §15) · R. Fielding, tese de doutorado (2000), cap. 5 (o estilo REST) · cartões de endpoint dos casos, refeitos com substantivos: E1, vídeo `E1:V27` [06:01–07:31] (encurtador: criar e redirecionar, 201) · E1, vídeo `E1:V17` [12:31–14:00] (ingressos: ver e buscar evento) · E1, vídeo `E1:V15` [09:30–11:30] (arquivos: pastas com pai, envio, download, mudanças) · RFC 9110 §15.5.10 (409) e §15.5.21 (422) · OWASP API Security Top 10 (2023), API1: Broken Object Level Authorization · caixa de ferramentas #10 (identificador não enumerável não substitui autorização) · checagem de fatos 2026-12-15: OWASP API Security Top 10 2023, API1:2023 Broken Object Level Authorization, https://owasp.org/API-Security/editions/2023/en/0x11-t10/ (lido 2026-12-15) |
| Aplicação de referência | API do clone de Twitter do curso (posts, seguidores), real/clone; primeiro contato com o clone · encurtador, venda de ingressos e serviço de arquivos como cartões de endpoint (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. Banco completo (15 perguntas, com mapa do assunto, objetivos e gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): entram três cartões de endpoint dos casos de entrevista (encurtador, ingressos, arquivos), com recursos nomeados por substantivos · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): 409 (conflito) e 422 (regra recusou) com a regra de coerência e código de erro fixo; bloco novo "Com a IA" (verbo no endereço, erro com 200 e, o principal, rota por número sem conferir o dono: autorização por objeto); teste reescrito com cenários; checklist do exercício ganha a pergunta do dono · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" com A1 (do caso de uso à tabela de endpoints, exemplo resolvido das quadras; ação que vira recurso), A2 (PUT × PATCH × POST; PATCH não é idempotente por garantia; tabela seguro × idempotente) e A3 (como conferir o dono: credencial, busca filtrada pelo dono, 401 × 403 × 404; OWASP API1:2023); precisões: 409 "conflita com" o estado atual (era "bate com", ambíguo) e o exercício tem quatro perguntas de revisão (dizia três); teste com ponteiros; narração 953 → 953 palavras · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 4. Os status: a resposta diz o que fazer (≈ 1 min 20 s)

**TELA:** três faixas coloridas: "2xx · deu certo", "4xx · erro de quem pediu", "5xx · erro do servidor". Os códigos aparecem dentro de cada faixa com uma palavra cada: 200 ok, 201 criado, 204 sem conteúdo · 400 pedido inválido, 401 quem é você?, 403 proibido, 404 não existe, 409 conflito, 422 regra recusou · 500 erro interno. O 409 acende com o exemplo "nome de usuário já existe"; o 422 com "data de entrega no passado". Por último, um cartão "200 ok" com a palavra "erro" escondida dentro do corpo é riscado.

**NARRAÇÃO:**
A resposta também fala, pelo **código de status**.
Os que começam com dois dizem que deu certo. Duzentos é o sucesso comum. Duzentos e um diz que algo foi criado, e a resposta aponta o endereço do item novo. Duzentos e quatro diz que deu certo e não há nada para devolver, como depois de apagar.
Os que começam com quatro, você viu na aula um ponto seis, dizem que o erro é de quem pediu: quatrocentos, malformado; quatrocentos e um, não sei quem é você; quatrocentos e três, sei quem é, mas não pode; quatrocentos e quatro, não existe.
Dois códigos de quatro ajudam muito o cliente. Quatrocentos e nove, **conflito**: o pedido conflita com o estado atual, como um nome de usuário que já existe. E quatrocentos e vinte e dois: o formato está certo, mas a regra do negócio recusa, como uma data de entrega no passado. Muitas APIs usam o quatrocentos para os dois casos. O importante é ser coerente e mandar junto um código de erro fixo.
Os que começam com cinco dizem que o erro é do servidor.
E isso não é detalhe. Com um erro quatro-alguma-coisa, o cliente sabe que precisa corrigir o pedido. Com um cinco-alguma-coisa, pode tentar de novo mais tarde. E o monitoramento conta os erros cinco como falhas suas. **Responder duzentos com a palavra "erro" escondida no corpo, o erro da aula um ponto seis, quebra tudo isso.**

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

### 7. Aprofundando (≈ 5 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Três cartões: "A1 · do caso de uso à tabela de endpoints", "A2 · PUT, PATCH e POST na prática", "A3 · como o servidor confere o dono".

**NARRAÇÃO:**
Até aqui, o básico: recursos com endereço, o método diz a ação e o status diz o que fazer. Agora, vamos aprofundar em três partes. Um exemplo completo, do zero até a tabela de endpoints. A diferença prática entre PUT, PATCH e POST. E como o servidor confere quem é o dono de cada item.

#### A1 — Do caso de uso à tabela de endpoints, passo a passo

**TELA:** o título "App de reserva de quadras de um clube". Um quadro de sete passos que se acendem um por vez. Passo 1: uma lista em linguagem de gente, "ver as quadras · ver os horários livres de uma quadra · reservar um horário · cancelar a reserva · ver as minhas reservas". Passo 2: os substantivos "quadras", "horários", "reservas" se destacam e viram cartões de recurso.

**NARRAÇÃO:**
Um exemplo completo, diferente do exercício: um app para **reservar quadras** num clube.
Passo um: liste as ações em linguagem de gente. Ver as quadras. Ver os horários livres de uma quadra. Reservar um horário. Cancelar a reserva. Ver as minhas reservas.
Passo dois: ache os substantivos. Quadras, horários e reservas. Esses são os recursos.

**TELA:** passo 3: `/quadras` (coleção) e `/quadras/{id}` (item); depois `/quadras/{id}/horarios`, com o rótulo "um nível de aninhamento". Um endereço longo, `/clubes/1/quadras/2/horarios/3/reservas/4`, aparece riscado. Passo 4: uma tabela pequena "efeito → método": ler → GET · criar item numa coleção → POST · substituir → PUT · mudar uma parte → PATCH · apagar → DELETE.

**NARRAÇÃO:**
Passo três: dê um endereço a cada recurso. A coleção, "barra quadras", e o item, "barra quadras barra o número". Quando um recurso só faz sentido dentro de outro, aninhe um nível: os horários ficam dentro de uma quadra. Evite aninhar fundo, com clube, quadra, horário e reserva tudo no mesmo endereço. Um nível costuma bastar.
Passo quatro: escolha o método pelo efeito. Ler é GET. Criar um item novo numa coleção é POST. Substituir é PUT. Mudar uma parte é PATCH. Apagar é DELETE.

**TELA:** passo 5: "cancelar a reserva" se divide em dois caminhos. À esquerda, `DELETE /reservas/{id}` com o rótulo "a reserva deixa de existir". À direita, `POST /reservas/{id}/cancelamento` com o rótulo "cria um registro: guarda o histórico". Um selo sobre os dois: "os dois são REST".

**NARRAÇÃO:**
Passo cinco: uma ação que não é um substantivo vira recurso. "Cancelar a reserva" pode ser um DELETE na reserva: ela deixa de existir. Ou, se o clube quer guardar o histórico, um POST que cria um "cancelamento" dentro da reserva. Os dois são REST. A escolha depende de o cancelamento precisar ser guardado.

**TELA:** passos 6 e 7 montam a tabela final:

| Ação | Método + endereço | Sucesso | Erro possível |
|---|---|---|---|
| ver quadras | `GET /quadras` | 200 | — |
| horários livres | `GET /quadras/{id}/horarios?data=2026-12-20` | 200 | 404 (quadra não existe) |
| reservar | `POST /reservas` (corpo: quadra, início) | 201 + `Location: /reservas/{id}` | 409 (horário já reservado) · 422 (horário no passado) |
| cancelar | `DELETE /reservas/{id}` | 204 | 404 (não existe ou não é sua) |
| minhas reservas | `GET /reservas` (o "minhas" vem da credencial) | 200 | 401 (sem credencial) |

A última linha se acende. Ao lado, um endereço riscado: `/usuarios/{id}/reservas`, com o rótulo "o número de quem pede, escrito pelo cliente".

**NARRAÇÃO:**
Passo seis: escreva o status de sucesso e os erros que o cliente consegue tratar. Passo sete: para cada endereço com um número, escreva quem pode ver ou mudar aquele item. Isso é a parte A3.
O resultado é a tabela na tela. Ver quadras, duzentos. Horários livres de uma quadra que não existe, quatrocentos e quatro. Reservar: duzentos e um, com o endereço da reserva nova no cabeçalho Location. E dois erros que o app sabe tratar: quatrocentos e nove, horário já reservado, e quatrocentos e vinte e dois, horário no passado. Cancelar: duzentos e quatro, sem corpo. Minhas reservas: sem credencial, quatrocentos e um.
Repare na última linha. O endereço não leva o número do usuário escrito pelo cliente. O servidor sabe quem é pela credencial, como na aula 1.4.

#### A2 — PUT, PATCH e POST: o que muda na prática

**TELA:** um post com dois campos, `texto` e `idioma`. Três trilhas lado a lado. PUT com só `{"texto": "novo"}`: o `idioma` some (ou volta ao padrão); o mesmo PUT de novo, nada muda. PATCH com `{"texto": "novo"}`: o `idioma` fica como estava. Embaixo do PATCH, dois exemplos: "defina o texto como X" (repetir: igual) e "some 1 às curtidas" (repetir: +2). POST: dois pedidos iguais criam dois itens; uma nota "botão pagar: proteção extra na aula 7.5".

**NARRAÇÃO:**
Agora, três métodos que confundem.
O **PUT substitui o recurso inteiro**. Se o post tem texto e idioma, e você manda um PUT só com o texto, pela regra o idioma deixa de existir, ou volta ao padrão. E repetir o mesmo PUT deixa tudo igual: ele é idempotente.
O **PATCH muda só os campos enviados**. Um PATCH só com o texto deixa o idioma como estava. Mas o PATCH não é idempotente por garantia: depende do que ele faz. "Defina o texto como X" pode ser repetido sem mudar o resultado. "Some um à contagem de curtidas" não pode: dois pedidos somam dois.
O **POST cria um item novo**, ou dispara uma ação. Dois POSTs iguais criam dois itens. Quando o cliente pode repetir, como no botão "pagar", é preciso uma proteção extra. Essa é a aula 7.5.

**TELA:** duas definições, com a fonte "RFC 9110": "**seguro**: não muda nada no servidor" e "**idempotente**: repetir tem o mesmo efeito que fazer uma vez". Depois, a tabela:

| Método | Seguro? | Idempotente? |
|---|---|---|
| GET | sim | sim |
| PUT | não | sim |
| DELETE | não | sim (o 2º pode responder 404, mas o estado é o mesmo: aula 1.6 §2) |
| POST | não | não |
| PATCH | não | não garantido |

**NARRAÇÃO:**
Duas palavras resumem isso, e as duas vêm da especificação do HTTP. **Seguro** quer dizer: não muda nada no servidor. **Idempotente** quer dizer: repetir tem o mesmo efeito que fazer uma vez.
O GET é seguro e idempotente. O PUT e o DELETE mudam o servidor, mas são idempotentes. O segundo DELETE pode responder quatrocentos e quatro, mas o estado é o mesmo: o item continua apagado. O POST não é nem um nem outro. E o PATCH não tem garantia.
Repare: todo método seguro é idempotente. Não mudar nada, repetido, continua não mudando nada. O contrário não vale: o DELETE é idempotente e muda o servidor.

#### A3 — Como o servidor confere o dono (autorização por objeto)

**TELA:** dois cartões. "Autenticar: **quem** pede (pela credencial)" e "Autorizar: essa pessoa **pode** mexer **neste item**?". Um selo: "OWASP API Security Top 10 (2023) · API1 · *Broken Object Level Authorization*".

**NARRAÇÃO:**
Por fim, o dono. Autenticar é saber **quem** pede, pela credencial. Autorizar é saber se essa pessoa **pode** mexer **neste item**. A falha mais comum é ter a primeira e esquecer a segunda, item por item.
Ela é tão comum que abre a lista de riscos de APIs da OWASP, uma organização aberta de segurança de aplicações. É o item um da edição de 2023, chamado, em inglês, falha de autorização no nível do objeto.

**TELA:** três regras, uma por vez. Regra 1: uma seta "dono" sai da credencial verificada; setas vindas de "campo do corpo" e "endereço" aparecem riscadas. Regra 2: duas buscas lado a lado, "busque o pedido 1002 → mostre" (riscada) e `WHERE id = 1002 AND dono_id = <pessoa da credencial>` (acesa), com o rótulo "não veio nada = para você, não existe". Regra 3: três respostas, "sem credencial → 401", "item de outra pessoa → 403 (sei quem você é, mas não pode) ou 404 (não confirmo que existe)", e o rótulo "escolha uma e use sempre".

**NARRAÇÃO:**
Como se faz, em três regras.
Um: quem pede sai da credencial verificada. Nunca de um campo do corpo nem do endereço.
Dois: a busca já filtra pelo dono. Em vez de "busque o pedido mil e dois" e depois mostre, o servidor busca "o pedido mil e dois cujo dono é a pessoa logada". No banco, é uma condição a mais na mesma busca. Se não vier nada, para quem pede o item não existe.
Três: responda sem revelar. Sem credencial, quatrocentos e um. Com credencial, mas o item é de outra pessoa: quatrocentos e três, que quer dizer "sei quem você é, mas você não pode", ou quatrocentos e quatro, para não confirmar que o item existe. As duas escolhas são defensáveis. Escolha uma e use sempre a mesma.

**TELA:** uma lista de rotas com identificador: "ler", "editar", "apagar", "baixar o anexo". Todas ganham o selo "filtra pelo dono", menos uma, que fica vermelha. Ao lado, um número sequencial vira um código aleatório; os rótulos "histórico do navegador", "prints", "registros" mostram o código vazando.

**NARRAÇÃO:**
E isso vale para **toda** rota com um identificador: ler, editar, apagar, baixar o anexo. Basta uma esquecida.
Trocar números sequenciais por códigos aleatórios dificulta adivinhar, mas não protege. Endereços vazam em histórico do navegador, em prints, em registros. A proteção é a regra dois.

### 8. Com a IA (≈ 1 min 15 s)

#### IA1 — o básico com a IA

**TELA:** o terminal com o Claude Code, como exemplo de assistente. O pedido, em texto: "Um app de pedidos de uma loja. Proponha a tabela de endpoints: recurso, método, endereço, status de sucesso e um status de erro. Use substantivos nos endereços." A resposta, curta, em tabela: `GET /pedidos` 200 · `GET /pedidos/{id}` 200 / 404 · `POST /pedidos` 201 / 422 · `POST /pedidos/{id}/cancelar` 200. Um cartão "confira" com as perguntas do básico: "o endereço é substantivo?", "o método bate com o efeito?", "o status diz o que fazer?". A última linha ganha um ponto de interrogação.

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Aqui, o Claude Code, como exemplo. Peça a tabela de endpoints de um app de pedidos e revise linha por linha, com as perguntas do básico: o endereço é um substantivo? O método bate com o efeito? O status diz ao cliente o que fazer?
Ela acerta muito do formato. Mas olhe a última linha: "barra cancelar" é um verbo no endereço. Você já sabe o que fazer: o cancelamento vira um recurso, ou um DELETE, se não precisar de histórico.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Para cada endpoint com um número no endereço, escreva quem pode ver ou mudar o item, e escreva o teste de duas contas." Depois: "Troque o PUT de editar o endereço de entrega por um PATCH e diga se ele é idempotente." Três itens que ganham ✗ um de cada vez: "POST para tudo, ou erro devolvido com 200", "`GET /pedidos/{id}` busca pelo número e só depois olha o dono, ou nem olha", "'o PATCH é sempre idempotente'". No segundo item, um ponto de dado troca `/pedidos/1001` por `/pedidos/1002` e abre o pedido de outra pessoa, com uma marca de falha.

**NARRAÇÃO:**
Agora, aprofundando. Peça a regra do dono para cada endereço com um número, e o PATCH no lugar do PUT. Confira três coisas.
Primeiro, POST para tudo, ou o erro devolvido com duzentos.
Segundo, e o mais grave: a rota que busca um pedido pelo número e devolve sem conferir se ele é de quem pediu. Basta trocar mil e um por mil e dois no endereço para ver o pedido de outra pessoa. É a falha de autorização no nível do objeto, a primeira da lista da OWASP. A correção é a regra dois: a busca já filtra pelo dono. A aula quatro ponto um volta a isso.
Terceiro, a IA às vezes afirma que o PATCH é sempre idempotente. Não é garantido: depende do que ele faz.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: no REST, o endereço nomeia o recurso, o método diz a ação, e o status diz ao cliente o que fazer em seguida.
Na próxima aula: o que fazer quando a lista tem um milhão de itens.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (15 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. No cadastro do clone, alguém tenta criar a conta com um nome de usuário que já existe. Que status a API devolve: 400, 409 ou 500? E o que mais a resposta deve levar para o app mostrar a mensagem certa? (→ §4)
2. Um cliente mandou um pedido, a rede caiu antes da resposta e ele mandou de novo. Com qual método isso é tranquilo: POST ou PUT? Por quê? (→ §3, A2)
3. Logada como cliente, uma pessoa abre `GET /pedidos/1001`, troca o número para 1002 e vê o pedido de outra pessoa. O que faltou no servidor? Trocar os números por códigos aleatórios resolve? (→ §8, A3)

<details><summary>Respostas</summary>

1. 409, conflito: o pedido está bem formado, mas conflita com o estado atual (o nome já existe). Não é 500, porque o servidor não falhou. A resposta leva um código de erro fixo (por exemplo, `usuario_ja_existe`) para o app decidir a mensagem (§4).
2. PUT: ele é idempotente, repetir o pedido tem o mesmo efeito. Repetir um POST pode criar o item duas vezes (§3; A2).
3. Faltou conferir, a cada pedido, se o pedido pertence a quem está logado; sem isso, responder 404 (ou 403). Códigos aleatórios dificultam adivinhar, mas não protegem: um endereço vaza em histórico, print ou registro. A proteção é a conferência do dono no servidor (§8; como se faz em A3).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Modele a API do clone de Twitter para estas ações: publicar um post, ver um post, editar o texto de um post, apagar um post, seguir alguém, deixar de seguir, listar os seguidores de alguém.

Para cada ação, escreva: **método + endereço**, o **status de sucesso** e **um status de erro** possível.

Com IA: peça a uma IA (o Claude Code ou a que você usa) para propor essa mesma lista. Depois revise a proposta com quatro perguntas, item por item (o passo a passo completo, com um exemplo resolvido, está em A1):
1. O endereço tem só substantivos?
2. O método combina com o efeito (seguro? idempotente?)?
3. O status diz ao cliente o que fazer?
4. Cada rota com um número no endereço confere se o item é de quem pede?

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
| 409 e 422 | conflito com o estado atual (o nome já existe) e regra do negócio que recusa um pedido bem formado |
| Autorização por objeto | conferir, a cada pedido, se aquele item específico pertence a quem pede; a falha mais comum em APIs |
| HATEOAS | regra do REST completo: a resposta traz links para os próximos passos |
| Autenticação × autorização | saber quem pede (pela credencial) × saber se essa pessoa pode mexer neste item (A3) |
| OWASP | organização aberta de segurança de aplicações; publica a lista dos riscos mais comuns em APIs (A3) |
