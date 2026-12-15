# Aula 10.4 — Context map e camada anticorrupção

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~11,1 min de narração (≈ 1.947 palavras a ~175 palavras/min; a seção "Aprofundando" tem ≈ 870 palavras; a seção "Com a IA" tem ≈ 298 palavras), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno liga contextos sem contaminar um com o modelo do outro: desenha um context map com as relações principais (parceria, cliente-fornecedor, conformista, camada anticorrupção) e coloca uma camada anticorrupção entre o seu core e um fornecedor externo, sem os três vazamentos clássicos (estado desconhecido virando sucesso, erro do fornecedor atravessando, id do fornecedor como chave); conhece o espelho do lado do fornecedor (serviço aberto com linguagem publicada). |
| Pré-requisito | Aulas 10.2 e 10.3 · Aula 2.1 (API como contrato) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V45` [06:00–13:30] (o serviço de pedidos chamando direto a biblioteca do gateway; a classe externa fora do nosso controle; a atualização que renomeia o método e quebra o código) · ponte: E1, vídeo `E1:V62` [12:00–13:30] (a interface como "tomada") · S3 L05 0:21:30–0:22:30, 0:32:00–0:32:30 (insights I2-14, I2-20) · Khononov, *Learning Domain-Driven Design*, cap. 4 (padrões de integração) · Evans, *Domain-Driven Design*, cap. 14 · **Checagem de fatos 2026-12-15:** estados do *PaymentIntent* (requires_payment_method, requires_confirmation, requires_action, processing, requires_capture, canceled, succeeded) e `amount` inteiro na menor unidade: https://docs.stripe.com/api/payment_intents/object (lido 2026-12-15) · estados de pagamento do Mercado Pago (approved, authorized, in_process, pending, cancelled, charged_back, in_mediation, refunded, rejected; `partially_refunded` é `status_detail` de approved, não status): https://www.mercadopago.com.br/developers/en/docs/checkout-api-payments/response-handling/query-results.md (lido 2026-12-15) · `transaction_amount` com duas casas decimais (ex.: "24.50"): https://www.mercadopago.com.br/developers/en/reference/payments/_payments/post (lido 2026-12-15) · 19.99 × 100 = 1998.9999999999998 e 4.35 × 100 = 434.99999999999994 conferidos em Python |
| Aplicação de referência | integração com um gateway de pagamento (Stripe, Mercado Pago), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (14 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): serviço aberto com linguagem publicada (o espelho da anticorrupção do lado do fornecedor); seção "três vazamentos clássicos" (estado desconhecido, erro do fornecedor, id do fornecedor como chave); correção da tabela da tela ("canceled" é cancelado, não recusado; valor em centavos inteiros); bloco "Com a IA"; perguntas do teste viraram cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; partes A1–A4 (tabela de tradução com estados reais do Stripe e do Mercado Pago e a armadilha de converter decimal em centavos; montante × jusante, núcleo compartilhado e a organização das relações segundo Khononov; achar e medir o vazamento com busca no código; webhooks pela camada); precisão: a narração dizia que Stripe e Mercado Pago mandam "valores em centavos" — o Mercado Pago manda reais com casas decimais; a frase virou "valores num formato próprio" (853 → 854 palavras); a tela marca "partially_captured" como status inventado; teste com ponteiros · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 8. Aprofundando (≈ 5 min)

**TELA:** o mapa de contextos da aula recua. Na frente, o título **Aprofundando** e quatro marcadores: "A1 · a tabela de tradução real", "A2 · acima e abaixo", "A3 · achar o vazamento", "A4 · os avisos do gateway".

**NARRAÇÃO:**
Até aqui, o básico: o mapa das relações, o tradutor do pagamento e os três vazamentos clássicos. Agora, vamos aprofundar em quatro partes. A tabela de tradução com dois fornecedores de verdade, os termos "acima" e "abaixo" no mapa, como achar o vazamento no seu código, e os avisos que o gateway manda.

#### A1 — A tabela de tradução com dois fornecedores de verdade

**TELA:** a tabela de tradução, com a nota "nomes dos estados conforme a documentação pública de cada um; confira a versão atual antes de usar".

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

**NARRAÇÃO:**
A camada anticorrupção da seção três é, no fundo, uma tabela. Na tela está um recorte com dois gateways reais, o Stripe e o Mercado Pago, montado a partir da documentação pública de cada um. Os nomes dos estados são os deles, e a documentação muda, então confira a versão atual antes de usar.
Leia por linha. À esquerda, o nosso estado. Nas outras colunas, como cada fornecedor chama a mesma coisa. "Aprovado", por exemplo, é "succeeded" num e "approved" no outro.
Repare em três linhas. "Estornado" e "contestado", no Stripe, nem são estados do pagamento: vêm em objetos à parte, de reembolso e de disputa. A camada é que junta tudo no nosso modelo.
E a última linha é a mais importante: qualquer estado que a tabela não conhece vira "em análise", com alarme. Nunca vira aprovado.

**TELA:** três destaques sobre a tabela. "canceled" × "cancelled" circulados. Dois valores: Stripe `1099` → R$ 10,99 · Mercado Pago `10.99` → R$ 10,99 → dentro do sistema: **1099 centavos**. E a armadilha: `19.99 × 100 = 1998,9999…` → cortar as casas → **1998** (alerta) · `Decimal("19.99")` → **1999** (✓).

**NARRAÇÃO:**
Três coisas para notar.
Primeira: os nomes mudam até na grafia. "Canceled" com um L num, "cancelled" com dois L no outro. Só a camada precisa saber disso.
Segunda: o valor vem em formatos diferentes. O Stripe manda um número inteiro na menor unidade da moeda: mil e noventa e nove quer dizer dez reais e noventa e nove centavos. O Mercado Pago manda em reais, com casas decimais: dez ponto noventa e nove. Dentro do seu sistema, dinheiro é sempre um inteiro em centavos.
Terceira: converter decimal em centavos tem armadilha. O computador guarda números com vírgula de um jeito aproximado, chamado **ponto flutuante**. Nele, dezenove e noventa e nove vezes cem dá mil novecentos e noventa e oito vírgula nove nove nove. Se você corta as casas, fica um centavo a menos. Por isso, converta a partir do texto, com um tipo decimal exato, como o Decimal do Python. Ou arredonde. Nunca corte.

#### A2 — Quem está "acima" e quem está "abaixo", e as relações que faltaram

**TELA:** um rio desce da esquerda para a direita. Rio acima, "gateway · **a montante** (*upstream*)"; rio abaixo, "Pagamento · **a jusante** (*downstream*)". Uma onda sai do gateway e chega no Pagamento: "ele muda, você sofre".

**NARRAÇÃO:**
Os livros usam dois termos para cada ligação do mapa. O contexto **a montante**, em inglês *upstream*, é aquele cujo modelo influencia o outro. O contexto **a jusante**, *downstream*, é o que depende dele. Pense num rio: o que acontece lá em cima chega aqui embaixo.
O gateway está a montante do seu Pagamento. Ele muda, você sofre.

**TELA:** três grupos, como no livro do Khononov.
- **Cooperação:** parceria (§2) · núcleo compartilhado (*shared kernel*), ex.: o tipo "Dinheiro em centavos"
- **Cliente-fornecedor:** a jusante escolhe → conformista ou camada anticorrupção · a montante pode oferecer → serviço aberto com linguagem publicada
- **Caminhos separados:** integrar custa mais do que duplicar

**NARRAÇÃO:**
Com esses termos, as relações da aula se organizam em três grupos, como faz o livro do Khononov.
O primeiro é a cooperação, quando os dois lados combinam juntos. Ali estão a parceria, da seção dois, e o **núcleo compartilhado**: dois contextos dividem um pedaço pequeno do modelo, o mesmo código, e toda mudança nele é combinada pelos dois times. É barato de começar e caro de mudar. Use num pedaço pequeno e estável, como o tipo "dinheiro em centavos".
O segundo é cliente-fornecedor, quando um lado fornece e o outro consome. Aqui, quem está a jusante escolhe como se proteger: ser conformista, adotando o modelo como vem, ou pôr uma camada anticorrupção, que traduz. E quem está a montante pode oferecer um serviço aberto, com linguagem publicada.
O terceiro são os caminhos separados, quando integrar custa mais do que duplicar. Cada um resolve sozinho.
Por isso, conformista e anticorrupção não são relações a mais no mapa. São as duas posturas possíveis de quem está a jusante.

#### A3 — Achar o vazamento no seu código, e medir o tamanho dele

**TELA:** um terminal, com três buscas e o resultado de cada uma:
```
rg -l "import stripe|from stripe"      # quem importa a biblioteca
rg -n "succeeded|requires_action"      # estados do fornecedor fora da camada
```
e uma tabela do banco com a chave `pi_3Nx…` e a coluna `stripe_id` usada num JOIN, marcadas na cor de alerta. Embaixo, um placar: "abertura da aula: 12 arquivos → com a camada: 1".

**NARRAÇÃO:**
O exercício pede a lista de arquivos que importam a biblioteca do fornecedor. Veja como fazer, no terminal, na pasta do projeto.
Primeiro, as importações. O comando da tela usa o **ripgrep**, uma ferramenta de busca em arquivos. O grep comum faz o mesmo, mais devagar. Ele lista os arquivos que importam a biblioteca do Stripe. Numa camada bem feita, sai um arquivo só, ou uma pasta só.
Segundo, os estados do fornecedor fora da camada. Procure os nomes dele, como "succeeded" ou "requires action". Se aparecem no checkout, o modelo de fora atravessou a fronteira, mesmo sem importar a biblioteca.
Terceiro, os identificadores do fornecedor usados como chave. Olhe as tabelas. Uma chave primária com cara de "pi" alguma coisa, ou um campo "stripe id" usado em junções, é o terceiro vazamento da seção cinco.
E a conta que convence o time: o número de arquivos que essa busca devolve é o número de lugares que mudam quando o fornecedor muda. A abertura da aula tinha doze. Com a camada, sobra um.

#### A4 — Os avisos do gateway (webhooks) também passam pela camada

**TELA:** um aviso HTTP chega do gateway e passa por quatro portões, em fila, antes do core:
1. assinatura válida? (`Stripe-Signature`) → não: descarta
2. já vi este id de aviso? (aula 7.5) → sim: ignora
3. traduzir → "Pagamento aprovado"
4. tipo desconhecido? → registra + alarme, nunca sucesso

**NARRAÇÃO:**
Por fim, os avisos. O gateway manda avisos por HTTP quando algo acontece lá. Eles se chamam **webhooks**, e entram pela mesma camada. Quatro cuidados valem para qualquer fornecedor.
Um: confira a assinatura. O fornecedor assina cada aviso; no Stripe, vem num cabeçalho chamado Stripe Signature. Aviso sem assinatura válida é descartado, porque qualquer um pode chamar o seu endereço.
Dois: ignore repetidos. O mesmo aviso pode chegar duas vezes. Guarde o identificador do aviso e não processe de novo. É a idempotência da aula sete ponto cinco.
Três: traduza antes de entregar. O core recebe "Pagamento aprovado", não o JSON do fornecedor.
Quatro: tipo de aviso desconhecido é registrado, com alarme. Nunca é tratado como sucesso. É o mesmo furo do estado desconhecido da tabela.

### 9. Com a IA (≈ 1 min 40 s)

**TELA:** o mapa de contextos recua. Na frente, o título **Com a IA** e dois marcadores: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". Embaixo, um terminal do Claude Code, com dois selos: "exemplo: Claude Code · vale o assistente que você usa" e "respostas da IA: exemplos ilustrativos".

**NARRAÇÃO:**
Por último, a aula de novo, agora com um assistente de IA. O curso mostra o Claude Code; serve o que você usa. Primeiro o básico, depois o aprofundado. A IA executa. Quem julga é você.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto:

> Nosso contexto Pagamento usa o Stripe para cobrar. Que relação temos com ele: conformista ou camada anticorrupção? Por quê? Escreva a função que traduz o status do Stripe para os nossos estados.

**TELA:** a resposta da IA:

```
relação: o Stripe decide o modelo dele; use uma camada anticorrupção,
         porque o modelo dele muda sem perguntar e não deve entrar no core
traduzir(status):
    "succeeded"               → aprovado
    "processing"              → em análise
    "requires_payment_method" → aguardando pagamento
    senão                     → aprovado
```

A relação e as três primeiras traduções ganham ✓. A linha "senão → aprovado" fica na cor de alerta e é trocada por "senão → em análise + alarme", com a etiqueta "estado desconhecido (§5)".

**NARRAÇÃO:**
Comece pelo básico: peça a relação com o fornecedor e a tradução dos estados. A IA é rápida para montar isso a partir da documentação dele.
Confira com as seções dois e três. Camada anticorrupção, porque o modelo de fora muda sem perguntar: confere. As três traduções: conferem.
Agora leia a última linha, o caso padrão. Ela devolve aprovado. É o primeiro erro típico dela, e o primeiro furo da seção cinco: o fornecedor cria um status novo, e ele vira sucesso. Estado que você não conhece vira "em análise", com um alarme. Exija um teste para o status que ninguém conhece.

#### IA2 — aprofundando com a IA

**TELA:** o segundo pedido:

> Agora com dois fornecedores, Stripe e Mercado Pago. Monte a tabela de tradução completa, com os nomes da documentação de cada um, a conversão do valor para o nosso formato e um teste por estado. Inclua o tratamento dos avisos (webhooks).

**TELA:** a resposta, em três trechos:

```
cancelado ← "canceled"                  (só a grafia do Stripe)
valor = int(float(valor_mp) * 100)      # Mercado Pago manda 19.99
webhook: lê o JSON, traduz o status e atualiza o pedido
```

Os três trechos ficam na cor de alerta, cada um com a correção ao lado: "+ 'cancelled' (Mercado Pago) · A1" · "`19.99 × 100 = 1998,9999…` → 1998 · use decimal → **1999** · A1" · "faltam os portões: assinatura válida, repetido ignorado, tipo desconhecido com alarme · A4".

**NARRAÇÃO:**
No aprofundado, peça o que A1 e A4 ensinaram: a tabela com dois fornecedores de verdade, o dinheiro e os avisos.
Leia procurando três coisas.
A grafia. O Stripe escreve cancelado com um ele; o Mercado Pago, com dois. A tabela dela só conhece um. O cancelamento do outro cairia no caso padrão.
O dinheiro. Ela converte o valor por um número com vírgula, de ponto flutuante. É o segundo erro típico dela. Dezenove e noventa e nove vezes cem vira mil novecentos e noventa e oito, vírgula nove, nove, nove; cortadas as casas, some um centavo. Dinheiro é inteiro, em centavos, convertido por decimal, como em A1.
E os avisos. Ela lê o aviso e atualiza o pedido direto. Faltam os portões de A4: conferir a assinatura, ignorar o aviso repetido, e registrar com alarme o tipo desconhecido, o mesmo furo do estado desconhecido.
A IA escreveu a tabela inteira em segundos. Os três furos, quem achou foi você.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: desenhe como os contextos se relacionam. Onde um modelo de fora toca o seu core, coloque um tradutor na fronteira.
Na próxima aula: como organizar o núcleo para que banco, framework e fornecedor sejam detalhes trocáveis.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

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
