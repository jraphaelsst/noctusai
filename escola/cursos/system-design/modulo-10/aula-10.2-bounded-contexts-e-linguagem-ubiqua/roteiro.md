# Aula 10.2 — Bounded contexts e linguagem ubíqua

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~4,9 min de narração (≈ 851 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno usa a mesma palavra com sentidos diferentes como sinal de fronteira: delimita contextos (bounded contexts), cada um com o seu modelo e a sua linguagem ubíqua, e sabe que um contexto é uma fronteira de modelo, não obrigatoriamente um serviço; aplica o teste de prontidão para virar serviço (só a porta pública, tabelas só dele, nenhuma transação com outro módulo). |
| Pré-requisito | Aula 10.1 · Aula 9.4 (monólito modular) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V44` [05:01–05:30] (times especialistas por serviço), [10:30–11:31] (contexto delimitado com modelo, regras e linguagem próprios), [13:31–14:31] (módulos de um monólito modular como contextos, com esquema próprio no mesmo banco) · ponte: E1, vídeo `E1:V42` [11:59–13:30] (o método genérico de alterar preço × a semântica do mundo real) · S3 L05 0:19:30–0:21:00 (insight I2-13, o "limite" que muda de sentido) · Khononov, *Learning Domain-Driven Design*, caps. 2 e 3 · Evans, *Domain-Driven Design* (2003), parte IV |
| Aplicação de referência | iFood: "pedido" para o cliente, o restaurante e o entregador, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): teste de prontidão para virar serviço (porta pública verificada, tabelas só do módulo, nenhuma transação entre módulos); "três modelos não é a duplicação que o DRY condena"; bloco "Com a IA"; perguntas do teste viraram cenários |
| Produção (vídeo) | não produzida |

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

### 8. Com a IA (≈ 30 s)

**TELA:** uma janela de conversa genérica. A IA propõe uma refatoração: três classes, "PedidoDoCliente", "Comanda" e "Corrida", se fundem numa só, "Pedido", com o rótulo "remover duplicação", na cor de alerta. O aluno responde com um cartão: "sentidos diferentes, modelos diferentes". As três classes voltam a se separar, ligadas só pelo identificador do pedido.

**NARRAÇÃO:**
Peça à IA para listar as classes e tabelas que três ou mais módulos usam, e os campos que cada módulo realmente lê. É um bom detector de modelo único inchado.
O erro típico dela vai no sentido oposto. Ela vê três classes parecidas e propõe juntar tudo numa só, para remover duplicação. Antes de aceitar, pergunte: a palavra quer dizer a mesma coisa nos três lugares? Se não quer, a junção desfaz a fronteira.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: onde a mesma palavra muda de sentido, existe uma fronteira. Cada contexto tem o seu modelo e a sua linguagem, e começa como módulo, não como serviço.
Na próxima aula: como descobrir esses contextos numa sala, com o pessoal do negócio, usando post-its.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Numa clínica, "consulta" para a recepção é um horário na agenda; para o médico, é o atendimento com anamnese e prescrição. O que isso sugere, e o que você faria no código hoje, sem criar nenhum serviço novo?
2. O módulo Cozinha faz um JOIN direto na tabela de itens do módulo Pedidos para montar a comanda. A empresa quer que a Cozinha vire um serviço com time próprio. Ela está pronta? O que falta?
3. A IA sugere fundir "Comanda" e "PedidoDoCliente" numa classe só para "evitar duplicação". Você aceita? Por quê?

<details><summary>Respostas</summary>

1. A palavra muda de sentido: há dois contextos, Agenda e Atendimento. Hoje, isso vira dois módulos do monólito modular, cada um com o seu modelo de consulta e o seu esquema no mesmo banco, ligados pelo identificador da consulta. Serviço só quando time ou carga pedirem.
2. Não está. O JOIN é uma ligação escondida: a Cozinha lê tabelas que não são dela. Falta a Cozinha receber o que precisa pela porta pública de Pedidos (ou por um evento) e guardar a própria cópia, e uma verificação automática que barre importações fora da porta. Depois, conferir se nenhuma operação precisa de transação entre os dois.
3. Não. Os nomes se parecem, mas os sentidos são diferentes: comanda é o que preparar e até quando; o pedido do cliente é o que ele comprou e quanto pagou. O princípio de não se repetir condena a mesma regra escrita duas vezes, não modelos diferentes que dividem um nome. A junção desfaz a fronteira.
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
