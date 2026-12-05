# Aula 10.4 — Context map e camada anticorrupção

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~3,5 min de narração (≈ 616 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno liga contextos sem contaminar um com o modelo do outro: desenha um context map com as relações principais (parceria, cliente-fornecedor, conformista, camada anticorrupção) e coloca uma camada anticorrupção entre o seu core e um fornecedor externo. |
| Pré-requisito | Aulas 10.2 e 10.3 · Aula 2.1 (API como contrato) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `s8g32ePcPps` [06:00–13:30] (o serviço de pedidos chamando direto a biblioteca do gateway; a classe externa fora do nosso controle; a atualização que renomeia o método e quebra o código) · ponte: Renato Augusto, YouTube `Fg1kEjaaBrs` [12:00–13:30] (a interface como "tomada") · S3 L05 0:21:30–0:22:30, 0:32:00–0:32:30 (insights I2-14, I2-20) · Khononov, *Learning Domain-Driven Design*, cap. 4 (padrões de integração) · Evans, *Domain-Driven Design*, cap. 14 |
| Aplicação de referência | integração com um gateway de pagamento (Stripe, Mercado Pago), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a sala **Pagamento** do delivery com uma linha direta até uma caixa contornada "gateway externo". Um aviso genérico "biblioteca atualizada: versão 2.0" aparece na caixa externa. A linha fica vermelha e, dentro da sala, doze pontos acendem na cor de alerta, com o rótulo "12 arquivos para mudar".

**NARRAÇÃO:**
O seu checkout usa a biblioteca de um gateway de pagamento. Um dia, o fornecedor lança uma versão nova: um método muda de nome, um status muda de valor.
Você atualiza e o checkout quebra em doze lugares.
O problema não é a versão nova. É que o modelo do fornecedor estava espalhado pelo seu código.

### 2. O conceito: o mapa das relações (≈ 1 min 15 s)

**TELA:** as quatro salas da aula anterior (Pedidos, Pagamento, Cozinha, Entrega) e a caixa "gateway externo". Entre elas surgem ligações com etiquetas: entre Pedidos e Cozinha, **parceria**; entre Pedidos (fornecedor) e Entrega (cliente), **cliente-fornecedor**; entre Pagamento e o gateway, primeiro **conformista** e depois uma faixa grossa **camada anticorrupção**. O título do quadro: **Context map**.

**NARRAÇÃO:**
Quando o sistema tem vários contextos, eles precisam conversar. O **context map**, ou mapa de contextos, é o desenho de como cada par se relaciona. Ele mostra modelos e também times.
Quatro relações cobrem a maioria dos casos.
**Parceria**: dois times combinam mudanças juntos, como dois módulos que evoluem lado a lado.
**Cliente-fornecedor**: um contexto fornece dados e o outro consome. O fornecedor publica um contrato e leva em conta o que o cliente precisa.
**Conformista**: o cliente simplesmente adota o modelo do fornecedor, como ele vem. É barato, e faz sentido quando o modelo do outro é bom e estável.
**Camada anticorrupção**: o cliente coloca um tradutor na fronteira, para que o modelo de fora não entre no dele.
Existem outras relações nos livros, como caminhos separados, quando cada um resolve sozinho. Mas essas quatro já dão o raciocínio.

### 3. Exemplo real: o tradutor do pagamento (≈ 1 min 20 s)

**TELA:** dentro da faixa **camada anticorrupção**, duas colunas. À esquerda, "modelo do gateway (valores de exemplo)": "payment_intent", "status: succeeded / requires_action / canceled", "amount: 1099", "erro: card_declined". À direita, "nosso modelo": "Pagamento", "aprovado / aguardando cliente / recusado", "R$ 10,99 (centavos inteiros)", "Recusa: cartão recusado". Setas de tradução ligam cada linha. Depois, uma segunda caixa externa "outro gateway" se conecta à mesma faixa, e a sala Pagamento não muda.

**NARRAÇÃO:**
Veja o pagamento. Um gateway como o Stripe ou o Mercado Pago tem o modelo dele: uma cobrança, estados com nomes próprios, códigos de erro próprios, valores em centavos.
O seu core não deveria saber nada disso. Para o checkout, existe um **Pagamento**, que pode estar aprovado, aguardando o cliente ou recusado.
A **camada anticorrupção** é o único lugar do sistema que conhece os dois idiomas. Ela recebe o "succeeded" do fornecedor e entrega "aprovado". Recebe o código de cartão recusado e entrega uma recusa do seu domínio. Faz o mesmo com os avisos que o gateway manda de volta, os webhooks.
Resultado: quando a biblioteca muda, você mexe num lugar só. E se um dia você precisar de um segundo gateway, ele entra por trás da mesma camada. O checkout nem percebe.
**O modelo de fora para na fronteira. Para dentro, só passa o seu idioma.**

### 4. Adaptador e camada anticorrupção não são a mesma coisa (≈ 40 s)

**TELA:** à esquerda, uma tomada com um adaptador de pinos, com o rótulo **adaptador: muda a forma da chamada**. À direita, um intérprete entre dois balões com idiomas diferentes, com o rótulo **anticorrupção: traduz o significado**. Embaixo, a faixa da camada anticorrupção se abre e mostra dentro dela um adaptador e um tradutor de estados.

**NARRAÇÃO:**
Uma confusão comum. O **padrão adaptador**, do mundo de orientação a objetos, encaixa uma interface em outra: muda o nome do método e a forma dos parâmetros. É a tomada que aceita outro plugue.
A camada anticorrupção vai além: ela traduz **conceitos**. Estados, erros, regras, eventos. Normalmente ela usa adaptadores por dentro, mas o trabalho dela é proteger o modelo, não só encaixar chamadas.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma balança. Num prato, "código de tradução para manter" e "testes da tradução". No outro, "um lugar só para mudar" e "fornecedor trocável". Ao lado, um contexto interno bem feito ligado a outro como **conformista**, com ✓.

**NARRAÇÃO:**
A camada custa código: cada estado e cada erro precisam de uma tradução, e essa tradução precisa de testes.
Por isso ela não vai em toda fronteira. Use quando o modelo do outro é estranho ao seu, instável, ou fica fora do seu controle, e mesmo assim toca o seu core. Entre dois módulos seus, bem desenhados, ser conformista costuma bastar.

### 6. Da prática (≈ 45 s)

**TELA:** um trecho genérico de código: a classe "ProcessadorDePedidos" chamando "cobranças.criar(...)" de uma biblioteca externa. Um cartão de atualização da biblioteca troca "cobranças.criar" por "cobrança.criar". A linha fica na cor de alerta. Depois, a chamada passa por uma classe nossa, "PagamentoGateway", e só ela fica em alerta.

**NARRAÇÃO:**
O Renato Augusto mostra esse problema num exemplo de código. A classe que processa pedidos, que é a regra de negócio, chama direto a biblioteca do gateway. Ela sabe qual método chamar, que parâmetros montar, que campos ler na resposta.
Aí ele aponta o risco: essa classe externa não está no seu controle. Basta atualizar a dependência e o fornecedor renomear um método para o seu código de negócio quebrar.
A saída dele é embrulhar a biblioteca numa classe sua, que fala a língua do seu sistema. Esse embrulho é a semente da camada anticorrupção. Quando ele passa a traduzir também os estados e os erros, ele vira a camada inteira.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: desenhe como os contextos se relacionam. Onde um modelo de fora toca o seu core, coloque um tradutor na fronteira.
Na próxima aula: como organizar o núcleo para que banco, framework e fornecedor sejam detalhes trocáveis.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Qual é a diferença entre ser conformista e usar uma camada anticorrupção?
2. O gateway muda o nome de um status. Com uma camada anticorrupção, quantos lugares do seu código mudam?
3. Por que adaptador e camada anticorrupção não são a mesma coisa?

<details><summary>Respostas</summary>

1. O conformista adota o modelo do fornecedor como ele vem. A camada anticorrupção traduz o modelo de fora para o seu na fronteira, para que ele não se espalhe pelo seu código.
2. Um: a própria camada, que traduz o status novo para o mesmo estado do seu domínio.
3. O adaptador encaixa uma interface em outra (nome e forma da chamada). A camada anticorrupção traduz conceitos (estados, erros, regras, eventos) e costuma usar adaptadores por dentro.
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

Use os contextos que você propôs na aula 10.3, no seu projeto-espinha.

1. Desenhe o **context map**: cada contexto, cada sistema externo e uma etiqueta em cada ligação (parceria, cliente-fornecedor, conformista ou anticorrupção).
2. Escolha **um** sistema externo (pagamento, e-mail, mapas, login social) e escreva a tabela de tradução: os estados e erros dele, de um lado, e os do seu domínio, do outro.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para listar todos os arquivos do seu projeto que importam a biblioteca desse fornecedor. Se for mais de um, você já sabe onde a camada anticorrupção vai entrar.

## Frase-resumo

> **O modelo de fora para na fronteira. Para dentro, só passa o seu idioma.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Context map (mapa de contextos) | desenho de como cada par de contextos (e de times) se relaciona |
| Parceria | dois contextos que combinam e fazem mudanças juntos |
| Cliente-fornecedor | um contexto fornece e o outro consome; o fornecedor leva em conta o cliente |
| Conformista | o cliente adota o modelo do fornecedor como ele vem |
| Camada anticorrupção (ACL) | tradutor na fronteira que impede o modelo de fora de entrar no seu |
| Padrão adaptador (*Adapter*) | encaixa uma interface em outra, mudando a forma da chamada |
| Webhook | aviso que um sistema externo manda para o seu, por HTTP, quando algo acontece lá |
