# Aula 2.1 — O que é uma API e por que ela é um contrato

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · APIs: o contrato do sistema |
| Duração-alvo | ~5,5 min de narração (≈ 967 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno vê a API como a fronteira que o resto do sistema promete respeitar: sabe o que um contrato de API define (pedidos, dados de entrada, respostas, erros) e por que o lado de dentro pode mudar e a fronteira não. |
| Pré-requisito | Módulo 1 (em especial 1.4 Cliente e servidor e 1.6 HTTP: ler uma requisição e uma resposta) |
| Fontes (internas, não narradas) | S3 L03 (coluna 13, "APIs & integrations"; lacuna G1) · documentação pública da API do Stripe (valores na menor unidade da moeda, erros tipados) · "lei de Hyrum" (observação de engenharia, H. Wright, hyrumslaw.com) · S3 insight I1-30 (conceito antes da mecânica) · E1, vídeo `E1:V21` [15:30–17:31] (serviço de pedidos que conhece os contratos de estoque, nota fiscal e entrega; mudar um endpoint quebra todos os chamadores) · E1, vídeo `E1:V01` [25:30–26:31] (orquestrador acoplado aos contratos que chama) · documentação pública da API do Mercado Pago (valores com casas decimais: a unidade varia entre serviços) · RFC 9457 (Problem Details: erro com tipo fixo e texto para pessoas) · especificação OpenAPI 3.1 (openapis.org) |
| Aplicação de referência | Stripe / Mercado Pago (APIs públicas de pagamento, estáveis por anos), reais, no exemplo e no fecho · serviço de pedidos de um marketplace (simulado) no "Da prática" (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado em parte pelo caso do serviço que conhece três contratos; a lei de Hyrum vira o fecho, ligada aos serviços de pagamento · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): a unidade do valor como parte do contrato (há serviços com casas decimais); erro com código fixo × texto; o contrato escrito em OpenAPI (documentação, clientes e testes de quebra); bloco novo "Com a IA" (contrato antes do código; tabela do banco como resposta; dinheiro sem unidade; erro sem código); teste reescrito com cenários; exercício ganha o passo do OpenAPI |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** uma loja online genérica com um botão "Pagar". No clique, uma seta sai da loja até uma caixa fechada, "serviço de pagamento", e volta com o selo "aprovado". A caixa fica opaca: não se vê nada dentro.

**NARRAÇÃO:**
Quando você paga uma compra numa loja online, quase sempre a loja não processa o cartão sozinha. Ela chama um serviço de pagamento, como o Stripe ou o Mercado Pago.
A loja não vê o banco de dados desse serviço. Não conhece o código dele. E mesmo assim, os dois conversam milhões de vezes por dia sem se confundir.
Como isso é possível?

### 2. O conceito: a API é uma porta (≈ 1 min 10 s)

**TELA:** à esquerda, a peça **Cliente**. No meio, a peça **API**, desenhada como uma porta numa parede. Atrás da parede, apagadas, as peças Banco de dados e Fila. Uma seta "pedido" atravessa a porta e uma seta "resposta" volta. Quatro rótulos aparecem na porta, um por vez: "pedidos que existem", "dados de entrada", "resposta de sucesso", "respostas de erro".

**NARRAÇÃO:**
A resposta é uma **API**. A sigla vem do inglês e quer dizer interface de programação de aplicações. Em palavras simples: é a porta pela qual um programa usa outro programa.
Quem chama é o **cliente**: um app de celular, um site ou outro sistema. Quem atende é o **servidor**. A API fica entre os dois e define exatamente como a conversa acontece.
Ela diz quais pedidos existem. Que dados cada pedido precisa levar, e em que formato. O que volta quando dá certo. E o que volta quando dá errado.
Repare no que a API não diz: como o servidor faz o trabalho. Ele pode usar um banco de dados ou dez, uma linguagem ou outra. Isso fica atrás da porta.
É daí que vem a força da API: **o cliente depende do que a API promete, não de como o servidor cumpre.**

### 3. Por que é um contrato (≈ 1 min)

**TELA:** um documento "Contrato" se desdobra ao lado da porta, com duas assinaturas: "Cliente" e "API". Do lado de dentro da parede, as peças apagadas trocam de lugar livremente (o banco some e volta com outro formato) enquanto a porta continua igual. Depois, um rótulo na porta muda de "nome" para "nome_completo" e todas as setas de cliente ficam vermelhas.

**NARRAÇÃO:**
Por isso a gente chama a API de **contrato**.
Um contrato tem duas partes, e cada uma promete algo. O cliente promete mandar os pedidos no formato combinado. O servidor promete responder do jeito combinado, hoje e amanhã.
Enquanto o contrato é respeitado, cada lado muda o que quiser do seu lado. O time do pagamento pode trocar o banco de dados inteiro num fim de semana, e nenhuma loja percebe.
Mas se o servidor quebra a promessa, por exemplo, troca o nome de um campo, todo cliente que dependia daquele nome quebra junto. E muitas vezes são clientes que você nem conhece.
**A API é a fronteira que o resto do sistema promete respeitar.** Por dentro, liberdade para mudar. Na fronteira, compromisso de não mudar.

### 4. Exemplo real: a API de um serviço de pagamento (≈ 1 min 15 s)

**TELA:** um cartão "pedido: criar cobrança" com duas linhas, "valor: 4990" e "moeda: BRL". Uma nota pequena embaixo: "valores de exemplo". A seta volta com um cartão "resposta: id pag_123 · status: aprovado". Em seguida, duas respostas de erro aparecem lado a lado, cada uma com uma cor: "cartão recusado" e "campo obrigatório faltando". Cada resposta de erro se abre em duas linhas: `codigo: cartao_recusado` (aceso, com o rótulo "o seu código lê isto") e `mensagem: "Seu cartão foi recusado."` (apagado, com o rótulo "para gente ler; pode mudar").

**NARRAÇÃO:**
Veja um serviço como o Stripe. A documentação pública dele é o contrato por escrito.
Para cobrar, a loja manda um pedido com o valor e a moeda. Um detalhe que está no contrato: o valor vai na menor unidade da moeda, em centavos. Quarenta e nove reais e noventa centavos viram quatro mil novecentos e noventa. Quem esquece disso cobra o valor errado. E nem todo serviço de pagamento segue essa regra: há os que pedem o valor com casas decimais. A unidade faz parte do contrato, e só lendo o contrato você sabe qual é.
Em troca, o serviço promete devolver um identificador da cobrança e um status. E promete erros previsíveis: cartão recusado é um tipo de erro, campo faltando é outro. Com isso, a loja sabe o que fazer em cada caso: pedir outro cartão ou corrigir o próprio código.
Repare como o erro é prometido: com um **código fixo**, como "cartão recusado", e um texto para gente ler. O seu código decide pelo código fixo, nunca pelo texto, porque o texto pode mudar de redação ou de idioma.
Empresas assim mantêm o contrato estável por anos, porque milhares de lojas dependem dele. Para elas, quebrar a API é quebrar o negócio dos clientes.

### 5. O que você abre mão (≈ 40 s)

**TELA:** a balança do curso. Num prato, "liberdade por dentro". No outro, "compromisso na fronteira". Um cadeado se fecha sobre o documento do contrato. Depois, o documento vira um arquivo "contrato (OpenAPI)" de onde saem três setas: "documentação", "cliente pronto" e "teste: a mudança quebra o contrato?".

**NARRAÇÃO:**
O preço do contrato é perder liberdade justamente na fronteira. Depois que alguém começa a usar a sua API, cada campo publicado vira uma promessa difícil de desfazer.
Por isso, desenhar uma API pede cuidado antes de publicar: o nome dos campos, o formato dos valores, os erros possíveis. Errar dentro do servidor custa uma correção. Errar no contrato custa a confiança de quem depende de você.
Ajuda escrever o contrato num formato que máquinas leem, como o **OpenAPI**: um arquivo que descreve cada pedido, cada campo e cada erro. Dele saem a documentação, clientes prontos e testes que avisam quando uma mudança quebra o combinado.

### 6. Da prática (≈ 1 min)

**TELA:** a peça **Servidor (API)** "pedidos" no centro, ligada por três setas a três outras peças Servidor (API): "estoque", "nota fiscal", "entrega". Um rótulo pequeno: "pedidos conhece 3 contratos". Depois, o endereço da "nota fiscal" muda de rótulo (`/notas` → `/documentos-fiscais`, valores de exemplo). Três chamadores dela, "pedidos", "devoluções" e "relatórios", ganham ao mesmo tempo o halo de alerta. Por fim, as setas que sobram se afinam: cada uma vira uma etiqueta "dependência".

**NARRAÇÃO:**
Um caso que aparece muito quando o sistema é dividido em vários serviços. Imagine o serviço de pedidos de um marketplace. Para fechar uma compra, ele chama o estoque, a nota fiscal e a entrega. Ou seja: ele conhece três contratos de cor.
Um dia, o time da nota fiscal muda um endereço. O pedido quebra. E não só ele: todo serviço que chamava a nota fiscal quebra junto. Você mexe num lugar e precisa consertar vários.
O mesmo vale para um coordenador central de fluxo, que você vai ver no nível três, na aula de saga: cada contrato que ele chama e que muda obriga a mudar o coordenador também.
A lição não é "nunca chame outro serviço". É esta: **cada contrato que você conhece é uma dependência**. Conheça só os que precisa, e trate os seus como promessa.
E uma observação conhecida entre quem mantém APIs: com usuários suficientes, alguém vai depender de tudo o que a sua API faz, até do que você nunca prometeu, como a ordem da lista. É por isso que os serviços de pagamento do começo da aula mudam tão devagar.

### 7. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA" com a ordem certa: "1. o contrato (OpenAPI) · 2. você revisa · 3. o código". Ao lado, um cartão "confira" com três itens que se acendem um de cada vez: "a tabela do banco virou a resposta da API ✗", "dinheiro como número com vírgula, sem unidade ✗" e "erro só com texto, sem código fixo ✗".

**NARRAÇÃO:**
Com a IA, inverta a ordem de costume: peça primeiro o contrato, revise você, e só depois peça o código. É bem mais barato corrigir um contrato que ninguém usa ainda.
E confira três coisas que a IA costuma fazer. Devolver a tabela do banco como resposta, com nomes de coluna e campos internos: aí o que era atrás da porta virou contrato. Usar dinheiro como número com vírgula, sem dizer a unidade. E erros só com texto, sem um código fixo para o cliente decidir.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: uma API é a porta entre dois programas e o contrato que diz como eles conversam. Por dentro, o servidor muda à vontade. Na fronteira, ele cumpre o que prometeu.
Na próxima aula: o estilo de API mais usado na web, o REST, na prática.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O app de uma loja mostra "Seu cartão foi recusado" comparando o texto exato do erro que o serviço de pagamento devolveu. Um dia o serviço traduz as mensagens para o inglês. O que acontece, e como o app deveria ter feito?
2. Para ganhar tempo, a API do seu sistema devolve a linha da tabela `pedidos` como está, com todas as colunas. Seis meses depois, você precisa dividir essa tabela em duas. Qual é o problema?
3. Um serviço muda a ordem em que devolve uma lista, sem mudar nenhum campo, e um cliente quebra. A ordem estava no contrato? O que essa história ensina a quem mantém e a quem usa uma API?

<details><summary>Respostas</summary>

1. O app deixa de reconhecer o erro e mostra a mensagem errada (ou nenhuma). Ele deveria decidir pelo código fixo do erro (como `cartao_recusado`), que é parte do contrato; o texto é para gente ler e pode mudar.
2. A tabela virou contrato: cada coluna é um campo que algum cliente pode estar lendo. Dividir a tabela agora quebra os clientes, ou obriga a montar a resposta antiga por cima das tabelas novas. A resposta deveria ter sido desenhada como contrato, com só os campos que o cliente precisa.
3. Não estava, mas alguém passou a depender dela. Quem mantém: com usuários suficientes, todo comportamento visível vira dependência; diga explicitamente o que é garantido (e, se a ordem importa, garanta-a). Quem usa: dependa só do que está escrito.
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Escolha uma ação de um app que você usa (por exemplo: "fazer um pedido" num app de delivery, ou "curtir uma foto").

1. Escreva o contrato dessa ação: o nome do pedido, os dados que o cliente manda, o que volta quando dá certo.
2. Escreva **dois** erros diferentes que podem voltar, e o que o app deveria fazer em cada um.
3. Marque o campo que seria mais difícil de mudar depois de publicado, e diga por quê.

4. Escreva esse contrato também em OpenAPI, com a IA que você usa: peça o arquivo, depois confira, campo por campo, se ele diz o mesmo que o seu texto. Onde a IA inventou um campo, decida você se fica.

Bônus com IA: mostre o seu contrato para uma IA (o Claude Code ou a que você usa) e pergunte "que comportamento desta API um cliente poderia acabar usando sem estar escrito?". Decida você mesmo se a resposta faz sentido.

## Frase-resumo

> **A API é a fronteira que o resto do sistema promete respeitar: por dentro tudo pode mudar, na fronteira vale o que foi prometido.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| API | interface de programação de aplicações: a porta pela qual um programa usa outro |
| Cliente | quem chama a API (app, site ou outro sistema) |
| Servidor | quem atende os pedidos que chegam pela API |
| Contrato (de API) | o combinado entre cliente e servidor: pedidos, dados de entrada, respostas e erros |
| Fronteira | o ponto onde termina o que o cliente vê e começa o que o servidor esconde |
| Código de erro | identificador fixo do erro (como `cartao_recusado`), lido pelo programa; o texto ao lado é para pessoas |
| OpenAPI | formato padrão para escrever o contrato de uma API REST num arquivo que máquinas leem |
| Menor unidade da moeda | o valor em centavos, como muitas APIs de pagamento exigem (R$ 49,90 → 4990) |
