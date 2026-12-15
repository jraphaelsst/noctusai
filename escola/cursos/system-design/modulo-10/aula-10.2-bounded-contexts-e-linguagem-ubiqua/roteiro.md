# Aula 10.2 — Bounded contexts e linguagem ubíqua

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~10,0 min de narração (≈ 1.752 palavras a ~175 palavras/min; a seção "Aprofundando" tem ≈ 692 palavras; a seção "Com a IA" tem ≈ 284 palavras), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno usa a mesma palavra com sentidos diferentes como sinal de fronteira: delimita contextos (bounded contexts), cada um com o seu modelo e a sua linguagem ubíqua, e sabe que um contexto é uma fronteira de modelo, não obrigatoriamente um serviço; aplica o teste de prontidão para virar serviço (só a porta pública, tabelas só dele, nenhuma transação com outro módulo). |
| Pré-requisito | Aula 10.1 · Aula 9.4 (monólito modular) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V44` [05:01–05:30] (times especialistas por serviço), [10:30–11:31] (contexto delimitado com modelo, regras e linguagem próprios), [13:31–14:31] (módulos de um monólito modular como contextos, com esquema próprio no mesmo banco) · ponte: E1, vídeo `E1:V42` [11:59–13:30] (o método genérico de alterar preço × a semântica do mundo real) · S3 L05 0:19:30–0:21:00 (insight I2-13, o "limite" que muda de sentido) · Khononov, *Learning Domain-Driven Design*, caps. 2 e 3 · Evans, *Domain-Driven Design* (2003), parte IV |
| Aplicação de referência | iFood: "pedido" para o cliente, o restaurante e o entregador, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (14 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): teste de prontidão para virar serviço (porta pública verificada, tabelas só do módulo, nenhuma transação entre módulos); "três modelos não é a duplicação que o DRY condena"; bloco "Com a IA"; perguntas do teste viraram cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; partes A1–A3 (entrevista e tabela de campos para achar a palavra que muda; tirar e provar a ausência de uma ligação escondida: porta pública, dados na passagem, ferramentas de importação e permissão por esquema no PostgreSQL; linguagem ubíqua é por contexto, não da empresa); teste com ponteiros e resposta 2 sem citar eventos antes da 10.3; narração sem mudança (850 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a palavra **pedido** no centro. Três balões de fala saem de três tiles genéricos de usuário, com os rótulos "cliente", "restaurante" e "entregador". Cada balão tem um desenho diferente: uma sacola com preço, uma comanda de cozinha, um mapa com dois pinos.

**NARRAÇÃO:**
Pergunte a três pessoas o que é um pedido.
Para o cliente, é o que ele comprou, quanto pagou e quando chega.
Para o restaurante, é uma comanda: o que preparar e até que horas.
Para o entregador, é uma corrida: onde buscar, onde entregar, quanto ganha.
Mesma palavra, três coisas diferentes. E isso não é um problema de comunicação. É uma pista de arquitetura.

### 2. O conceito: um modelo por contexto (≈ 1 min 20 s)

**TELA:** primeiro, uma única caixa gigante "Pedido" com dezenas de campos empilhados (preço, cupom, tempo de preparo, observação da cozinha, rota, ganho do entregador, avaliação). Os campos tremem e se sobrepõem, na cor de alerta. Depois a caixa se parte em três salas com paredes contínuas, rotuladas **Pedidos**, **Cozinha** e **Entrega**, cada uma com poucos campos.

**NARRAÇÃO:**
A tentação é criar um modelo único de pedido, que serve todo mundo. Ele começa com dez campos e termina com oitenta. Cada mudança para o restaurante arrisca quebrar a tela do cliente.
O design orientado a domínio propõe outro caminho: o **contexto delimitado**, ou *bounded context*. É uma fronteira dentro da qual cada palavra tem **um sentido só**, e o modelo é feito para aquele uso.
Dentro da sala de Pedidos, pedido quer dizer compra. Dentro da Cozinha, o mesmo pedido vira uma comanda. Dentro da Entrega, vira uma corrida. Elas compartilham o identificador do pedido, e mais nada obrigatório.
O vocabulário de cada sala tem nome: **linguagem ubíqua**. É a linguagem que o negócio e o código usam igual, dentro daquele contexto. Se o restaurante fala "comanda", o código da Cozinha também diz comanda.

### 3. Exemplo real: o sinal da palavra que muda (≈ 1 min)

**TELA:** as três salas lado a lado. Dentro de cada uma, um cartão curto: Pedidos ("itens, total, status para o cliente"), Cozinha ("itens, observações, pronto até"), Entrega ("coleta, destino, distância, ganho"). Um ponto de dado com a etiqueta "pedido 123" atravessa as três paredes e muda de forma em cada sala. Em seguida, um segundo exemplo: a palavra **limite** em duas salas de um banco, "Crédito" (limite do cartão) e "Prevenção a fraude" (limite por transação).

**NARRAÇÃO:**
No iFood, o pedido nasce na sala de Pedidos, quando o cliente paga. A Cozinha recebe uma comanda e só se importa com o que preparar e quando fica pronto. A Entrega recebe uma corrida e só se importa com trajeto, distância e quanto o entregador ganha.
Agora repare no método para achar a fronteira: **onde a mesma palavra muda de sentido, provavelmente existe uma fronteira.**
O sinal aparece em todo lugar. Num banco, limite para o time de crédito é o limite do cartão. Para o time de prevenção a fraude, é o valor máximo por transação. Se os dois usam a mesma classe "Limite", um dia alguém muda uma regra e quebra a outra.

### 4. Fronteira não é serviço (≈ 50 s)

**TELA:** as três salas viram três módulos dentro de um retângulo único, com o rótulo **um deploy**. Embaixo, um único **Banco de dados** com três gavetas: "esquema pedidos", "esquema cozinha", "esquema entrega". Depois, ao lado, uma versão alternativa: cada sala com o seu tile de time e o seu próprio banco, com o rótulo "quando os times crescem".

**NARRAÇÃO:**
Agora uma precisão importante. Um contexto delimitado é uma fronteira de **modelo e de linguagem**. Não é, obrigatoriamente, um serviço separado.
As três salas podem ser três módulos de um monólito modular, num deploy só, cada uma com o seu esquema no mesmo banco. Isso já dá quase todo o benefício: modelos pequenos, linguagem clara, mudanças que não vazam.
O serviço separado entra quando a fronteira de time pede: times diferentes, cada um especialista no seu contexto, precisando publicar no próprio ritmo. A fronteira do contexto mostra **onde** cortar. A carga e os times dizem **quando**.

### 5. O teste de prontidão para virar serviço (≈ 50 s)

**TELA:** o módulo **Cozinha** dentro do retângulo "um deploy", com três perguntas ao lado, cada uma acendendo com ✓ ou ✗: "os outros só me chamam pela porta pública?" (um portão automático barrando uma importação que fura a porta, como na aula 9.4) · "as minhas tabelas só eu leio e escrevo?" (uma seta de JOIN vinda de Pedidos, riscada) · "alguma operação precisa de uma transação comigo e com outro módulo?". Com três ✓, a chamada local vira uma seta de Rede, e quem chama não muda.

**NARRAÇÃO:**
Como saber se um contexto já está pronto para sair, quando o motivo aparecer? Três perguntas.
Primeira: os outros módulos só o chamam pela porta pública? Uma verificação automática de importações, como a da aula nove ponto quatro, responde isso sem opinião.
Segunda: as tabelas dele só ele lê e escreve? Um JOIN vindo de outro módulo é uma ligação escondida.
Terceira: alguma operação precisa de uma transação que pegue ele e outro módulo ao mesmo tempo?
Com três respostas certas, trocar a chamada local por uma chamada de rede não muda quem chama. **Se mudaria, a fronteira ainda não está pronta.**

### 6. O que você abre mão (≈ 45 s)

**TELA:** os três cartões de pedido lado a lado com um contador "3 modelos". Setas finas de tradução ligam uma sala à outra, com o rótulo "tradução".

**NARRAÇÃO:**
O custo: parece duplicação. Três modelos de pedido em vez de um. E toda vez que uma sala fala com a outra, alguém precisa traduzir.
Só que não é a duplicação que o princípio de não se repetir condena. Ele condena a mesma regra escrita duas vezes. Aqui são três regras diferentes que só dividem um nome.
Esse custo vale quando os sentidos realmente divergem. Se duas áreas usam a palavra do mesmo jeito, separar só cria tradução sem ganho. A fronteira se justifica pela palavra que muda, não pelo gosto de ter caixas.

### 7. Da prática (≈ 50 s)

**TELA:** um trecho de código genérico com o método "definirPreço(valor)" chamado em dois lugares: "dar desconto" e "reajuste de inflação". Os dois viram métodos com nomes próprios: "aplicarDesconto(percentual)" e "reajustarPreço(novoValor)", com ✓.

**NARRAÇÃO:**
No canal do especialista (E1), o contexto delimitado aparece como a área do negócio com responsabilidade bem definida, com modelo, regras e linguagem próprios. E ele insiste num ponto: primeiro esses contextos ficam claros dentro do código. Só depois se pensa em separar serviços.
Ele mostra também como a linguagem ubíqua chega até o nome do método. Um produto tem um método genérico para mudar o preço. Esse mesmo método serve para dar desconto e para reajustar pela inflação. Só que, para o negócio, são duas ações diferentes, com regras diferentes. O código fica certo quando os nomes são os do negócio: aplicar desconto, reajustar preço.
**Se o código não fala a língua de quem usa, a fronteira ainda não foi encontrada.**

### 8. Aprofundando (≈ 3 min 55 s)

**TELA:** os três contextos da aula (Pedidos, Cozinha, Entrega) encolhem para o canto. No centro, o título **Aprofundando** e três marcadores: "A1 · achar a palavra que muda", "A2 · tirar a ligação escondida", "A3 · a linguagem é do contexto".

**NARRAÇÃO:**
Até aqui, o básico: um modelo por contexto, e fronteira não é serviço. Agora, três partes práticas. Como achar a palavra que muda de sentido, como tirar uma ligação escondida entre módulos e provar que ela sumiu, e o que "linguagem ubíqua" quer dizer de verdade.

#### A1 — Como achar a palavra que muda: entrevista e tabela de campos

**TELA:** três balões, um por área (cliente, cozinha, entregador), com as mesmas três perguntas: "o que é um *pedido* para você?" · "o que você faz com ele?" · "quando ele acaba, para você?". As respostas à última aparecem em cores diferentes: "quando chega" · "quando sai pronto" · "quando entrego e recebo".

**NARRAÇÃO:**
O sinal da seção três aparece quando você procura por ele. Há dois jeitos práticos.
O primeiro é uma entrevista curta. Para cada área que usa a palavra, faça três perguntas. O que é um pedido para você? O que você faz com ele? E quando ele acaba, para você?
Preste atenção na última. Para o cliente, o pedido acaba quando chega. Para a cozinha, quando sai pronto. Para o entregador, quando entrega e recebe. Se as respostas divergem, o sentido muda.

**TELA:** a tabela de campos, com o selo "valores de exemplo".

| Campo | Pedidos | Cozinha | Entrega |
|---|---|---|---|
| id do pedido | escreve | lê | lê |
| itens e total | escreve | lê só os itens | — |
| observação da cozinha | — | escreve | — |
| pronto até | — | escreve | lê |
| endereço de coleta e destino | lê | — | escreve |
| ganho do entregador | — | — | escreve |

**NARRAÇÃO:**
O segundo jeito é a tabela de campos. Liste os campos do modelo e marque quem lê e quem escreve cada um.
Como ler: um campo que só uma área usa pertence ao contexto dela. Os campos que todos leem costumam ser só o identificador.
Se quase todo campo tem uma área só, o modelo único está carregando três modelos dentro dele.
Uma conta mostra o tamanho do problema. Num modelo de sessenta campos em que a Cozinha usa oito, a Cozinha carrega cinquenta e dois campos que nunca lê. E cada mudança neles ainda pode quebrá-la.

#### A2 — Tirar uma ligação escondida entre módulos (e provar que ela sumiu)

**TELA:** o módulo Cozinha com uma linha tracejada entrando na tabela de itens de Pedidos, rotulada "JOIN escondido". Três saídas aparecem em degraus, da mais simples para a mais desacoplada:
1. `itens_do_pedido(id)` — a porta pública do dono
2. `Cozinha.abrir_comanda(id, itens, observações)` — o dono entrega na passagem
3. cópia local na Cozinha + aviso quando muda (aula 10.3)

**NARRAÇÃO:**
O teste de prontidão da seção cinco pergunta se as tabelas de um módulo são só dele. Suponha que a Cozinha faz um JOIN, uma junção, direto na tabela de itens de Pedidos. Há três saídas.
A mais simples: chamar a porta pública do dono. Pedidos oferece uma função, como "itens do pedido", que devolve só o que a Cozinha precisa, no formato combinado. A Cozinha para de ler a tabela.
A segunda: o dono entrega os dados na passagem. Quando o pedido é pago, Pedidos chama "abrir comanda" na Cozinha, com os itens e as observações. A Cozinha guarda a própria comanda, com os campos dela, e nunca mais precisa olhar para Pedidos.
A terceira, a mais desacoplada: uma cópia local. A Cozinha mantém uma tabela própria com o que precisa, e Pedidos avisa quando algo muda. A próxima aula mostra os eventos, que são a forma natural desse aviso.

**TELA:** dois cadeados. O primeiro: "importações" com `import-linter` (Python) · `dependency-cruiser` (JavaScript/TypeScript) · Packwerk (Ruby, Shopify, aula 9.4). O segundo: "tabelas", com o comando
`GRANT USAGE ON SCHEMA cozinha TO cozinha_app;`
e, ao lado, nenhuma permissão no esquema `pedidos`. Um teste roda e falha com "permissão negada".

**NARRAÇÃO:**
E como provar que a ligação sumiu, sem depender de alguém revisar o código? Com dois cadeados.
O primeiro é nas importações. Uma ferramenta confere quem importa quem, e o teste falha quando um módulo importa o interior de outro. Na tela estão exemplos para Python, para JavaScript e para Ruby. O de Ruby, o Packwerk, foi criado pelo Shopify, o caso da aula nove ponto quatro.
O segundo é nas tabelas. No PostgreSQL, cada módulo conecta com um usuário próprio do banco, com permissão só no esquema dele. O **esquema** é uma pasta de tabelas dentro do banco. O comando na tela dá à Cozinha acesso só ao esquema da Cozinha, e nenhum ao de Pedidos.
Assim, um JOIN escondido passa a falhar com "permissão negada" no primeiro teste, em vez de passar despercebido.

#### A3 — A linguagem ubíqua é de um contexto, não da empresa inteira

**TELA:** a palavra "ubíqua" com uma lupa. Embaixo, dentro da borda do contexto Cozinha, a mesma palavra "comanda" aparece na conversa, no documento, na tela, no nome da classe, da tabela e do método.

**NARRAÇÃO:**
O nome engana. "Ubíqua" não quer dizer a mesma em toda a empresa. Quer dizer que, dentro de um contexto, a mesma palavra aparece em todo lugar: na conversa, no documento, na tela, no nome da classe, da tabela e do método.
Dois erros saem dessa confusão.

**TELA:** à esquerda, um comitê em volta de um cartão "cliente (oficial)" que incha até ficar ilegível. À direita, três métodos riscados: `definirPreço`, `setStatus`, `update`; ao lado, em tinta, "aplicar desconto de 10%". Embaixo, um glossário curto da Cozinha, com cinco linhas.

**NARRAÇÃO:**
O primeiro é o modelo canônico da empresa. Um comitê define o que é um cliente para todas as áreas. O resultado é o mesmo modelo inchado da seção dois, agora com aprovação oficial. O certo é cada contexto definir o seu cliente. Entre contextos, quem traduz é a fronteira, e a aula dez ponto quatro aprofunda isso.
O segundo é o método genérico. Nomes como "definir preço", "set status" ou "update" escondem ações diferentes do negócio, como você viu na seção sete. O teste é simples: alguém do negócio diria esta frase? "Aplicar desconto de dez por cento", sim. "Definir preço" não diz por quê.
Um hábito resolve os dois: escreva um pequeno glossário por contexto, de cinco a dez termos, uma linha cada. E use esse glossário para dar nome ao código.

### 9. Com a IA (≈ 1 min 35 s)

**TELA:** os três contextos recuam. Na frente, o título **Com a IA** e dois marcadores: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". Embaixo, um terminal do Claude Code, com dois selos: "exemplo: Claude Code · vale o assistente que você usa" e "respostas da IA: exemplos ilustrativos".

**NARRAÇÃO:**
Por último, a aula de novo, agora com um assistente de IA. O curso mostra o Claude Code; serve o que você usa. Primeiro o básico, depois o aprofundado. A IA executa. Quem julga é você.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto:

> No nosso app de delivery, a palavra "pedido" aparece para o cliente, na cozinha e na entrega. Para cada área, diga o que "pedido" quer dizer, o que se faz com ele e quando ele acaba. Onde estão as fronteiras, e o que liga um lado ao outro?

**TELA:** a resposta da IA:

```
Pedidos: o que o cliente comprou e pagou · acaba quando chega
Cozinha: a comanda: o que preparar e até quando · acaba quando sai pronta
Entrega: a corrida: buscar e levar · acaba quando o entregador entrega e recebe
fronteiras: três contextos, ligados pelo id do pedido
sugestão: um microsserviço por contexto, já
```

As quatro primeiras linhas ganham ✓. A última fica na cor de alerta, com a etiqueta "fronteira não é serviço (§4) · teste de prontidão (§5)".

**NARRAÇÃO:**
Comece pelo básico: peça à IA o que cada área entende pela mesma palavra. São as perguntas que você faria às pessoas.
Confira com a seção três. Pedido, comanda, corrida: três sentidos, três modelos. E a única ligação obrigatória é o identificador do pedido, como na seção dois. Até aqui, confere.
A última linha, não. Ela transforma cada contexto num microsserviço logo de saída. Contexto é uma fronteira de modelo, não obrigatoriamente um serviço. Ele vira serviço quando passa no teste de prontidão da seção cinco, e quando um time ou a carga pedem.

#### IA2 — aprofundando com a IA

**TELA:** o segundo pedido:

> Leia o código dos módulos Pedidos, Cozinha e Entrega. Monte a tabela de campos de "pedido": quem escreve e quem lê cada campo. Liste as classes e tabelas usadas por três ou mais módulos, os JOINs entre tabelas de módulos diferentes e os métodos com nome genérico, como setStatus ou update. Proponha as correções.

**TELA:** a resposta:

```
tabela de campos: 6 campos · Cozinha lê 4 dos 32 da classe Pedido
usada por 3 módulos: classe Pedido (32 campos)
ligação escondida: Cozinha faz JOIN em pedidos_itens
método genérico: Pedido.setStatus("aceito" | "pronto" | "cancelado")
correção 1: fundir PedidoDoCliente, Comanda e Corrida numa classe Pedido, para remover duplicação
correção 2: um glossário oficial da empresa, com uma definição de "pedido"
```

As quatro primeiras linhas ganham ✓, cada uma com o ponteiro da parte que a resolve: "A1" · "A1" · "A2 + os dois cadeados" · "A3: uma ação de negócio por método". As duas correções ficam na cor de alerta: "a palavra quer dizer o mesmo nos três lugares?" e "a linguagem é de um contexto (A3)".

**NARRAÇÃO:**
No aprofundado, peça o que A1, A2 e A3 ensinaram: a tabela de campos, a ligação escondida e o método genérico. Aqui a IA rende muito: ler três módulos inteiros e listar quem usa o quê é trabalho braçal.
O diagnóstico confere. A Cozinha lê quatro campos de trinta e dois: modelo único inchado. O JOIN escondido sai pelos degraus de A2, e os dois cadeados provam que ele sumiu. E o set status vira ações do negócio, como em A3.
Os erros estão nas correções. O primeiro é o típico dela: ver três classes parecidas e propor fundir tudo, para remover duplicação. Antes de aceitar, pergunte: a palavra quer dizer a mesma coisa nos três lugares? Se não quer, a fusão desfaz a fronteira.
O segundo: um glossário oficial da empresa inteira. É o comitê de A3, e o cartão que incha até ninguém ler. A linguagem ubíqua vale dentro de um contexto.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: onde a mesma palavra muda de sentido, existe uma fronteira. Cada contexto tem o seu modelo e a sua linguagem, e começa como módulo, não como serviço.
Na próxima aula: como descobrir esses contextos numa sala, com o pessoal do negócio, usando post-its.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Numa clínica, "consulta" para a recepção é um horário na agenda; para o médico, é o atendimento com anamnese e prescrição. O que isso sugere, e o que você faria no código hoje, sem criar nenhum serviço novo? (→ §3, §4)
2. O módulo Cozinha faz um JOIN direto na tabela de itens do módulo Pedidos para montar a comanda. A empresa quer que a Cozinha vire um serviço com time próprio. Ela está pronta? O que falta? (→ §5, A2)
3. A IA sugere fundir "Comanda" e "PedidoDoCliente" numa classe só para "evitar duplicação". Você aceita? Por quê? (→ §6, §9)

<details><summary>Respostas</summary>

1. A palavra muda de sentido: há dois contextos, Agenda e Atendimento (§3). Hoje, isso vira dois módulos do monólito modular, cada um com o seu modelo de consulta e o seu esquema no mesmo banco, ligados pelo identificador da consulta. Serviço só quando time ou carga pedirem (§4).
2. Não está. O JOIN é uma ligação escondida: a Cozinha lê tabelas que não são dela (§5). Falta a Cozinha receber o que precisa pela porta pública de Pedidos, ou receber os itens na hora em que o pedido é passado e guardar a própria comanda (A2), e uma verificação automática que barre importações fora da porta e um usuário de banco sem permissão no esquema de Pedidos (A2). Depois, conferir se nenhuma operação precisa de transação entre os dois.
3. Não. Os nomes se parecem, mas os sentidos são diferentes: comanda é o que preparar e até quando; o pedido do cliente é o que ele comprou e quanto pagou. O princípio de não se repetir condena a mesma regra escrita duas vezes, não modelos diferentes que dividem um nome (§6). A junção desfaz a fronteira (§9).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use a lista de partes que você classificou na aula 10.1.

1. Escolha **uma palavra** central do seu sistema (pedido, cliente, produto, consulta, conta).
2. Escreva o que ela quer dizer para **três** pessoas ou áreas diferentes. Quais campos cada uma realmente usa?
3. Desenhe as salas (contextos) que aparecem. Para cada uma, escreva três palavras da linguagem ubíqua dela.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para procurar no seu código um método genérico como `setStatus` ou `update` que esconda **duas ações de negócio diferentes**. Renomeie você, com os nomes do negócio.

## Frase-resumo

> **Onde a mesma palavra muda de sentido, existe uma fronteira. Cada contexto tem o seu modelo e a sua linguagem.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Contexto delimitado (*bounded context*) | fronteira dentro da qual cada palavra tem um sentido só e o modelo serve àquele uso |
| Linguagem ubíqua | o vocabulário que o negócio e o código usam igual dentro de um contexto |
| Modelo | a representação, no código e no dado, das coisas e regras de um contexto |
| Esquema (do banco) | um agrupamento de tabelas dentro do mesmo banco, usado para separar módulos |
| Fronteira de time | a divisão de responsabilidade entre times, que costuma acompanhar os contextos |
| Porta pública (de um módulo) | o único conjunto de funções e tipos que outros módulos podem importar |
| Teste de prontidão | as três perguntas que dizem se um módulo pode virar serviço: só a porta pública, tabelas só dele, nenhuma transação com outro módulo |
