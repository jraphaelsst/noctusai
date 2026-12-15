# Aula 10.4 — Context map e camada anticorrupção

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~4,9 min de narração (≈ 854 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno liga contextos sem contaminar um com o modelo do outro: desenha um context map com as relações principais (parceria, cliente-fornecedor, conformista, camada anticorrupção) e coloca uma camada anticorrupção entre o seu core e um fornecedor externo, sem os três vazamentos clássicos (estado desconhecido virando sucesso, erro do fornecedor atravessando, id do fornecedor como chave); conhece o espelho do lado do fornecedor (serviço aberto com linguagem publicada). |
| Pré-requisito | Aulas 10.2 e 10.3 · Aula 2.1 (API como contrato) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V45` [06:00–13:30] (o serviço de pedidos chamando direto a biblioteca do gateway; a classe externa fora do nosso controle; a atualização que renomeia o método e quebra o código) · ponte: E1, vídeo `E1:V62` [12:00–13:30] (a interface como "tomada") · S3 L05 0:21:30–0:22:30, 0:32:00–0:32:30 (insights I2-14, I2-20) · Khononov, *Learning Domain-Driven Design*, cap. 4 (padrões de integração) · Evans, *Domain-Driven Design*, cap. 14 |
| Aplicação de referência | integração com um gateway de pagamento (Stripe, Mercado Pago), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (13 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): serviço aberto com linguagem publicada (o espelho da anticorrupção do lado do fornecedor); seção "três vazamentos clássicos" (estado desconhecido, erro do fornecedor, id do fornecedor como chave); correção da tabela da tela ("canceled" é cancelado, não recusado; valor em centavos inteiros); bloco "Com a IA"; perguntas do teste viraram cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; "Para aprofundar" A1–A4 (tabela de tradução com estados reais do Stripe e do Mercado Pago e a armadilha de converter decimal em centavos; montante × jusante, núcleo compartilhado e a organização das relações segundo Khononov; achar e medir o vazamento com busca no código; webhooks pela camada); precisão: a narração dizia que Stripe e Mercado Pago mandam "valores em centavos" — o Mercado Pago manda reais com casas decimais; a frase virou "valores num formato próprio" (853 → 854 palavras); a tela marca "partially_captured" como status inventado; teste com ponteiros |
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

### 2. O conceito: o mapa das relações (≈ 1 min 35 s)

**TELA:** as quatro salas da aula anterior (Pedidos, Pagamento, Cozinha, Entrega) e a caixa "gateway externo". Entre elas surgem ligações com etiquetas: entre Pedidos e Cozinha, **parceria**; entre Pedidos (fornecedor) e Entrega (cliente), **cliente-fornecedor**; entre Pagamento e o gateway, primeiro **conformista** e depois uma faixa grossa **camada anticorrupção**. O título do quadro: **Context map**.

**NARRAÇÃO:**
Quando o sistema tem vários contextos, eles precisam conversar. O **context map**, ou mapa de contextos, é o desenho de como cada par se relaciona. Ele mostra modelos e também times.
Quatro relações cobrem a maioria dos casos.
**Parceria**: dois times combinam mudanças juntos, como dois módulos que evoluem lado a lado.
**Cliente-fornecedor**: um contexto fornece dados e o outro consome. O fornecedor publica um contrato e leva em conta o que o cliente precisa.
**Conformista**: o cliente simplesmente adota o modelo do fornecedor, como ele vem. É barato, e faz sentido quando o modelo do outro é bom e estável.
**Camada anticorrupção**: o cliente coloca um tradutor na fronteira, para que o modelo de fora não entre no dele.
A anticorrupção protege quem consome. Do lado de quem fornece existe o espelho dela: o **serviço aberto com linguagem publicada**. O fornecedor publica um modelo público, estável e versionado, separado do modelo interno, como o contrato de API do módulo dois. Muitos clientes consomem esse modelo, e o interno pode mudar à vontade.
Existem outras relações nos livros, como caminhos separados, quando cada um resolve sozinho. Mas essas já dão o raciocínio.

### 3. Exemplo real: o tradutor do pagamento (≈ 1 min 20 s)

**TELA:** dentro da faixa **camada anticorrupção**, duas colunas. À esquerda, "modelo do gateway (valores de exemplo)": "payment_intent", "status: succeeded / requires_action / canceled", "amount: 1099", "erro: card_declined". À direita, "nosso modelo": "Pagamento", "aprovado / aguardando cliente / cancelado", "1099 centavos = R$ 10,99 (inteiro, nunca ponto flutuante)", "Recusa: cartão recusado". Setas de tradução ligam cada linha. Depois, uma segunda caixa externa "outro gateway" se conecta à mesma faixa, e a sala Pagamento não muda.

**NARRAÇÃO:**
Veja o pagamento. Um gateway como o Stripe ou o Mercado Pago tem o modelo dele: uma cobrança, estados com nomes próprios, códigos de erro próprios, valores num formato próprio.
O seu core não deveria saber nada disso. Para o checkout, existe um **Pagamento**, que pode estar aprovado, aguardando o cliente, recusado ou cancelado.
A **camada anticorrupção** é o único lugar do sistema que conhece os dois idiomas. Ela recebe o "succeeded" do fornecedor e entrega "aprovado". Recebe o código de cartão recusado e entrega uma recusa do seu domínio. Faz o mesmo com os avisos que o gateway manda de volta, os webhooks.
Resultado: quando a biblioteca muda, você mexe num lugar só. E se um dia você precisar de um segundo gateway, ele entra por trás da mesma camada. O checkout nem percebe.
**O modelo de fora para na fronteira. Para dentro, só passa o seu idioma.**

### 4. Adaptador e camada anticorrupção não são a mesma coisa (≈ 40 s)

**TELA:** à esquerda, uma tomada com um adaptador de pinos, com o rótulo **adaptador: muda a forma da chamada**. À direita, um intérprete entre dois balões com idiomas diferentes, com o rótulo **anticorrupção: traduz o significado**. Embaixo, a faixa da camada anticorrupção se abre e mostra dentro dela um adaptador e um tradutor de estados.

**NARRAÇÃO:**
Uma confusão comum. O **padrão adaptador**, do mundo de orientação a objetos, encaixa uma interface em outra: muda o nome do método e a forma dos parâmetros. É a tomada que aceita outro plugue.
A camada anticorrupção vai além: ela traduz **conceitos**. Estados, erros, regras, eventos. Normalmente ela usa adaptadores por dentro, mas o trabalho dela é proteger o modelo, não só encaixar chamadas.

### 5. Três vazamentos clássicos (≈ 55 s)

**TELA:** a faixa da camada anticorrupção com três furos, cada um na cor de alerta e depois tapado com ✓. Furo 1: um status desconhecido (inventado para o exemplo), "partially_captured", entra e sai como "aprovado"; depois sai como "em análise" e toca um alarme. Furo 2: um erro do fornecedor atravessa a faixa até o checkout; depois vira "Recusa: tente outro cartão". Furo 3: a tabela "pagamentos" com a chave primária "pi_3Nx… (id do fornecedor)"; depois, a chave é nossa e o id do fornecedor vira uma coluna "id_externo".

**NARRAÇÃO:**
Uma camada anticorrupção pode existir e mesmo assim vazar. Três furos aparecem muito.
Primeiro: o **estado desconhecido**. O fornecedor cria um status novo, e a tradução cai no caso padrão, que alguém escreveu como "aprovado". Estado que você não conhece nunca vira sucesso: vira "em análise", com um alarme.
Segundo: o **erro do fornecedor** atravessa a fronteira. O checkout passa a tratar códigos de erro de outra empresa. A camada traduz os erros também.
Terceiro: o **identificador do fornecedor** vira a chave primária da sua tabela. No dia em que entra o segundo gateway, a chave não serve. Guarde o id de fora como um atributo, e a chave é sua.

### 6. O que você abre mão (≈ 30 s)

**TELA:** uma balança. Num prato, "código de tradução para manter" e "testes da tradução". No outro, "um lugar só para mudar" e "fornecedor trocável". Ao lado, um contexto interno bem feito ligado a outro como **conformista**, com ✓.

**NARRAÇÃO:**
A camada custa código: cada estado e cada erro precisam de uma tradução, e essa tradução precisa de testes.
Por isso ela não vai em toda fronteira. Use quando o modelo do outro é estranho ao seu, instável, ou fica fora do seu controle, e mesmo assim toca o seu core. Entre dois módulos seus, bem desenhados, ser conformista costuma bastar.

### 7. Da prática (≈ 45 s)

**TELA:** um trecho genérico de código: a classe "ProcessadorDePedidos" chamando "cobranças.criar(...)" de uma biblioteca externa. Um cartão de atualização da biblioteca troca "cobranças.criar" por "cobrança.criar". A linha fica na cor de alerta. Depois, a chamada passa por uma classe nossa, "PagamentoGateway", e só ela fica em alerta.

**NARRAÇÃO:**
Esse problema aparece muito em código real. A classe que processa pedidos, que é a regra de negócio, chama direto a biblioteca do gateway. Ela sabe qual método chamar, que parâmetros montar, que campos ler na resposta.
Aí ele aponta o risco: essa classe externa não está no seu controle. Basta atualizar a dependência e o fornecedor renomear um método para o seu código de negócio quebrar.
A saída dele é embrulhar a biblioteca numa classe sua, que fala a língua do seu sistema. Esse embrulho é a semente da camada anticorrupção. Quando ele passa a traduzir também os estados e os erros, ele vira a camada inteira.

### 8. Com a IA (≈ 30 s)

**TELA:** uma janela de conversa genérica gera uma função de tradução de status. Duas linhas acendem na cor de alerta: "senão: devolve aprovado" e "valor = 10.99". Elas são trocadas por "senão: em análise + alarme" e "valor_em_centavos = 1099". Embaixo, uma lista de testes com ✓: um teste por status do fornecedor, mais um "status desconhecido".

**NARRAÇÃO:**
A IA é rápida para montar a tabela de tradução a partir da documentação do fornecedor, e para gerar um teste por estado. Peça as duas coisas juntas.
Depois leia a tradução procurando dois erros típicos. O caso padrão que devolve sucesso, ou que simplesmente deixa passar o status de fora. E dinheiro guardado como número de ponto flutuante, que arredonda centavos; dinheiro é inteiro, em centavos. Exija um teste para o status que ninguém conhece.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: desenhe como os contextos se relacionam. Onde um modelo de fora toca o seu core, coloque um tradutor na fronteira.
Na próxima aula: como organizar o núcleo para que banco, framework e fornecedor sejam detalhes trocáveis.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (13 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O seu sistema tem dois módulos do mesmo time, Pedidos e Cozinha, bem desenhados, e fala com um gateway de pagamento externo. Que relação você põe em cada ligação, e por quê? (→ §2, §6)
2. O gateway muda o nome de um status. Com uma camada anticorrupção bem feita, quantos lugares do seu código mudam? E se ele criar um status que a sua tabela não conhece? (→ §3, §5)
3. Um colega diz: "já temos um adaptador para o gateway, então já temos camada anticorrupção". Quando isso é verdade, e quando não é? (→ §4)

<details><summary>Respostas</summary>

1. Entre Pedidos e Cozinha, parceria (ou conformista): o mesmo time, modelos bons e estáveis, e uma camada de tradução seria custo sem ganho (§6). Entre Pagamento e o gateway, camada anticorrupção: o modelo é de fora, muda sem aviso e toca o core (§2, §6).
2. Um: a própria camada (§3). Um status desconhecido nunca vira sucesso: a camada o traduz para "em análise" e dispara um alarme, e um teste garante esse caminho (§5).
3. É verdade quando o adaptador também traduz conceitos: estados, erros, eventos e valores, e nada do fornecedor passa para dentro. Se ele só renomeia métodos e devolve os objetos e os erros do fornecedor, é um adaptador, e o modelo de fora continua vazando (§4).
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
| Serviço aberto com linguagem publicada (*open host service*, *published language*) | o lado de quem fornece: um modelo público, estável e versionado, separado do modelo interno |
| Estado desconhecido | status de fora que a tradução não conhece; vira "em análise" com alarme, nunca sucesso |
| A montante / a jusante (*upstream* / *downstream*) | a montante é o contexto cujo modelo influencia o outro; a jusante é quem depende dele e sofre quando ele muda |
| Núcleo compartilhado (*shared kernel*) | pedaço pequeno do modelo, o mesmo código, dividido por dois contextos; toda mudança é combinada pelos dois times |

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional, para depois do vídeo. Também é conteúdo da aula: o banco de perguntas pode apontar para estes itens (A1 a A4).

### A1 · A tabela de tradução com dois fornecedores de verdade

A camada anticorrupção (§3) é, no fundo, uma tabela. Eis um recorte com dois gateways reais, montado a partir da documentação pública de cada um (os nomes dos estados são os deles; confira sempre a versão atual da documentação antes de usar):

| Nosso estado | Stripe (objeto *PaymentIntent*, campo `status`) | Mercado Pago (pagamento, campo `status`) |
|---|---|---|
| aguardando pagamento | `requires_payment_method`, `requires_confirmation` | — |
| aguardando cliente | `requires_action` (ex.: confirmação no app do banco) | — |
| em análise | `processing` | `pending`, `in_process` |
| autorizado, falta capturar | `requires_capture` | `authorized` |
| aprovado | `succeeded` | `approved` |
| recusado | erro `card_declined` numa tentativa | `rejected` |
| cancelado | `canceled` | `cancelled` |
| estornado | (objeto de reembolso, à parte) | `refunded` |
| contestado pelo cliente no banco | (objeto de disputa, à parte) | `charged_back`, `in_mediation` |
| **qualquer outro** | **em análise + alarme** | **em análise + alarme** |

Três coisas para notar:

- **Os nomes mudam até na grafia:** "canceled" num, "cancelled" no outro. Só a camada precisa saber disso.
- **O valor vem em formatos diferentes.** O Stripe manda o valor como **inteiro na menor unidade da moeda**: `1099` quer dizer R$ 10,99. O Mercado Pago manda o valor **com casas decimais**, em reais: `10.99`. Dentro do seu sistema, dinheiro é sempre inteiro em centavos.
- **Converter decimal em centavos tem armadilha.** Num computador, `19.99 × 100` em ponto flutuante dá 1998,9999…, e cortar as casas dá **1998**, um centavo a menos. Converta a partir do texto com um tipo decimal exato (em Python, `Decimal("19.99")`) ou arredonde, nunca trunque.

### A2 · Quem está "acima" e quem está "abaixo", e as relações que faltaram

Os livros usam dois termos para cada ligação do mapa: o contexto **a montante** (*upstream*), cujo modelo influencia o outro, e o contexto **a jusante** (*downstream*), que depende dele. O gateway está a montante do seu Pagamento: ele muda, você sofre.

Com esses termos, as relações da aula se organizam melhor, como faz o livro do Khononov:

- **Cooperação**, quando os dois lados combinam juntos: a **parceria** (§2) e o **núcleo compartilhado** (*shared kernel*): dois contextos dividem um pedaço pequeno do modelo, o mesmo código, e toda mudança nele é combinada pelos dois times. Barato de começar, caro de mudar; use num pedaço pequeno e estável (por exemplo, o tipo "Dinheiro em centavos").
- **Cliente-fornecedor**, quando um lado fornece e o outro consome. Aqui o lado a jusante escolhe como se proteger: **conformista** (adota o modelo como vem) ou **camada anticorrupção** (traduz). O lado a montante pode oferecer o **serviço aberto com linguagem publicada**.
- **Caminhos separados**, quando integrar custa mais do que duplicar: cada um resolve sozinho.

Por isso, conformista e anticorrupção não são relações "a mais": são as duas posturas possíveis de quem está a jusante.

### A3 · Achar o vazamento no seu código, e medir o tamanho dele

O exercício pede a lista de arquivos que importam a biblioteca do fornecedor. Como fazer, no terminal, na pasta do projeto:

- **Importações:** `rg -l "import stripe|from stripe"` (o `rg` é o *ripgrep*; o `grep -rlE` faz o mesmo, mais devagar) lista os arquivos que importam a biblioteca. Numa camada bem feita, sai **um** arquivo, ou uma pasta só.
- **Estados do fornecedor fora da camada:** procure os nomes dele, como `rg -n "succeeded|requires_action"`. Se aparecem no checkout, o modelo de fora atravessou a fronteira, mesmo sem importar a biblioteca.
- **Identificadores do fornecedor como chave:** olhe as tabelas. Uma chave primária com cara de `pi_…` ou um campo chamado `stripe_id` usado em JOINs é o terceiro vazamento de §5.

A conta que convence o time: o número de arquivos que essa busca devolve é o número de lugares que mudam quando o fornecedor muda. A abertura da aula tinha doze; com a camada, sobra um.

### A4 · Os avisos do gateway (webhooks) também passam pela camada

O gateway manda avisos por HTTP quando algo acontece lá (§3). Eles entram pela mesma camada, e quatro cuidados valem para qualquer fornecedor:

1. **Confira a assinatura.** O fornecedor assina cada aviso (no Stripe, o cabeçalho `Stripe-Signature`). Aviso sem assinatura válida é descartado: qualquer um pode chamar o seu endereço.
2. **Ignore repetidos.** O mesmo aviso pode chegar duas vezes. Guarde o identificador do aviso e não processe de novo: é a idempotência da aula 7.5.
3. **Traduza antes de entregar.** O core recebe "Pagamento aprovado", não o JSON do fornecedor.
4. **Tipo de aviso desconhecido:** registre e alarme, nunca trate como sucesso. É o mesmo furo do estado desconhecido.
