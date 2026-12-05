# Aula 15.5 — Projeto: checkout de e-commerce na Black Friday

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~4,9 min de narração (≈ 857 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno combina capacity planning, fila e idempotência num checkout de pico: calcula as instâncias do pico e pré-escala, reserva o estoque com uma escrita condicional dentro da requisição, aceita o pedido e processa o pagamento por fila com consumidor idempotente, trata o estoque do produto da vitrine (linha quente) e organiza os passos como saga com um pivô. |
| Pré-requisito | Aula 15.1 · 5.4 (capacity planning) · 6.8 (trabalho assíncrono) · 7.4 e 7.5 (retry e idempotência) · 12.8 (saga) · 14.2 (auto-scaling) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V21` [11:31–15:30] (o pico multiplicado pelas chamadas síncronas; o atraso do auto-scaling) · `E1:V32` [33:30–35:31] (aceitar o pedido e confirmar o pagamento depois) · `E1:V01` [12:30–15:30] (compensável, pivô e reexecutável no checkout) · S3 insights I1-81 (pagamento confirmado de forma assíncrona), I2-42 ("dez instâncias e um balanceador" sem conta é chute), I2-59 (o botão "pagar" apertado várias vezes) · docs públicos do Stripe (requisições idempotentes) · mapa v2, decisão #11, regras §6.3 e §6.4, e flag da 13.5 (estoque consumido depois do pedido vende a mais) · revisão 2026-12-05: docs do Postgres (bloqueio de linha em `UPDATE` concorrente); caixa de ferramentas #26 (dinheiro nunca é float) |
| Aplicação de referência | Mercado Livre e Amazon na Black Friday (reais); na tela, loja genérica (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 20 s)

**TELA:** um relógio vira para "00:00 · Black Friday". Um gráfico de pedidos por segundo sai de uma linha baixa e sobe quase na vertical. Num canto, um bilhete: "ano passado: 10 instâncias + balanceador. Deu certo?".

**NARRAÇÃO:**
Meia-noite de Black Friday. Os pedidos saem de um ritmo normal e sobem quase na vertical em poucos minutos.
Alguém sugere: dez servidores e um balanceador, como no ano passado. Isso não é desenho. **É um chute.** Esta aula troca o chute por quatro decisões.

### 2. Decisão um: capacidade, com conta (≈ 1 min 10 s)

**TELA:** guardanapo (valores de exemplo): "pico: 2.000 pedidos/s" · "cada pedido chama estoque, pagamento, nota fiscal, aviso → ~10 mil chamadas/s se tudo for síncrono" · "1 instância: 250 pedidos/s a 70% de uso → 8 instâncias; com margem, 10". Depois, uma linha do tempo do auto-scaling: o pico chega às 00:00, as instâncias novas ficam prontas às 00:04 (faixa vermelha "4 min de erro"). Por fim, a mesma linha com "pré-escalar às 23:30" e a faixa vermelha some. Acima da linha de capacidade, as requisições que sobram recebem "503 + Retry-After" em vez de esperar.

**NARRAÇÃO:**
Primeiro, a conta. Digamos que o pico seja de dois mil pedidos por segundo. Se cada pedido chama, na hora, estoque, pagamento, nota fiscal e aviso, esses dois mil viram umas **dez mil chamadas por segundo** espalhadas pelo sistema. O pico se multiplica.
Se uma instância aguenta duzentos e cinquenta pedidos por segundo com folga, o pico pede oito. Com margem, dez. Agora o número tem justificativa.
E o auto-scaling? Ele ajuda, mas **tem atraso**. Até perceber a carga e subir máquinas novas, passam minutos, e são justamente os minutos mais valiosos do ano.
Para um pico com hora marcada, a regra é **pré-escalar**: subir a capacidade antes da meia-noite. O auto-scaling fica para o imprevisto.
E se, mesmo assim, chegar mais do que a conta? Recuse cedo o excedente, com uma resposta de "tente daqui a pouco", em vez de deixar todo mundo lento. Esse é o assunto da aula 15.8.

### 3. Decisão dois: aceitar agora, processar depois (≈ 1 min 30 s)

**TELA:** quadro "arquitetura atual" (P1). **Cliente** → **Balanceador** → **Servidor (API)**. Dentro da requisição, só duas coisas: uma escrita no **Banco de dados** "estoque = estoque − 1 SE estoque ≥ 1" (aceso em tinta) e o pedido gravado como "pendente". A resposta volta logo: "recebemos seu pedido". O pedido entra numa **Fila**; **workers** retiram no ritmo que o provedor de pagamento aceita (etiqueta "300/s"). A fila cresce no pico e esvazia depois, como uma caixa d'água. Depois, um zoom no produto da vitrine: mil setas por segundo chegam à mesma linha "estoque do item 7", e elas formam uma fila na porta da linha (halo de gargalo, P2; etiqueta "uma linha: ~mil alterações/s, valores típicos"). A linha se divide em dez linhas de 100 unidades, e as setas se espalham entre elas.

**NARRAÇÃO:**
Segunda decisão: tirar o trabalho lento da requisição.
Dentro da requisição ficam só duas coisas. Reservar o estoque e gravar o pedido como pendente. Daí, a resposta volta na hora: recebemos seu pedido.
O pagamento, a nota e os avisos vão para uma **fila**, e workers processam no ritmo que o provedor de pagamento aguenta. A fila funciona como uma caixa d'água: enche no pico e esvazia depois, sem derrubar ninguém.
Mas repare em **onde** o estoque é reservado: dentro da requisição, com uma escrita condicional. Diminua um, só se ainda houver pelo menos um. Se o estoque ficasse para o worker, a loja aceitaria mil pedidos de um produto que só tem cem.
**A correção mora no banco. A fila só alivia a carga.**
E o cenário que um sênior levanta: o produto da vitrine. Se metade dos pedidos é do mesmo item em promoção, mil escritas por segundo disputam **a mesma linha**, e cada uma espera a anterior soltar a trava. Se cada transação segura a linha por um milésimo de segundo, o teto fica perto de mil por segundo, e o resto espera. A saída é dividir o estoque desse item em, digamos, dez linhas de cem unidades; cada pedido tenta uma delas.

### 4. Decisão três: idempotência em todo o caminho (≈ 45 s)

**TELA:** um dedo aperta "Pagar" três vezes. Três requisições saem, todas com a mesma etiqueta "chave: tentativa-81". No **Banco de dados**, a primeira grava; as outras duas encontram a chave e voltam com a mesma resposta. Depois, a **Fila** entrega a mesma mensagem duas vezes ao worker; o worker confere "pedido 81 já pago?" e ignora a segunda. A chave segue até o provedor de pagamento.

**NARRAÇÃO:**
Terceira decisão. No pico, tudo fica lento, e as pessoas apertam "pagar" de novo. E de novo.
O app manda uma **chave de idempotência**, a mesma em todas as tentativas daquela compra. O servidor grava a chave com uma regra de unicidade: a primeira tentativa vale, as outras recebem a mesma resposta.
E a fila também repete: ela entrega pelo menos uma vez, às vezes duas. Então **o worker é idempotente**: antes de cobrar, confere se aquele pedido já foi pago. E manda a mesma chave ao provedor de pagamento, que também deduplica.

### 5. Decisão quatro: a saga e o ponto de não retorno (≈ 50 s)

**TELA:** linha com o ponto de não retorno (P11): "criar pedido" → "reservar estoque" → **"pagamento" (pivô, aceso)** → "nota fiscal" → "aviso" → "expedição". À esquerda do pivô, setas tracejadas de desfazer ("cancelar pedido", "devolver estoque"). À direita, laços de retry e uma caixinha "fila manual".

**NARRAÇÃO:**
Por fim, os passos depois da fila formam uma **saga**, e ela tem um ponto de não retorno.
Antes do pagamento, tudo se desfaz: se o pagamento for recusado, o pedido é cancelado e o estoque volta.
O **pagamento aprovado é o pivô**. Depois dele, ninguém cancela a venda porque a nota fiscal falhou ou porque o aviso não saiu. Esses passos são reexecutáveis: tenta de novo, com espera crescente, e, se insistir em falhar, vai para uma fila de tratamento manual.

### 6. O que você abre mão (≈ 30 s)

**TELA:** a tela do cliente dizendo "pedido recebido, confirmando pagamento…", com um relógio. Ao lado, um estoque reservado com um anel de contagem regressiva (P21) "devolve se o pagamento falhar".

**NARRAÇÃO:**
O cliente não vê "compra aprovada" na hora: vê "recebemos, estamos confirmando". É consistência eventual, e a tela precisa dizer isso com clareza.
E estoque reservado para pagamento que falhou precisa voltar à prateleira. A reserva tem prazo: se o pagamento não confirmar em, digamos, quinze minutos, um job devolve a unidade. A compensação é código que você escreve, testa e monitora.

### 7. Da prática (≈ 40 s)

**TELA:** a cadeia síncrona do começo: um pedido acendendo quatro serviços em sequência, cada um somando tempo. Depois, a mesma cadeia cortada pela fila, com a resposta voltando ao cliente depois do primeiro passo.

**NARRAÇÃO:**
Quem viveu e-commerce grande conta duas coisas.
A primeira: grandes marketplaces não seguram você na tela enquanto cobram o cartão. Eles aceitam o pedido e confirmam depois. Você já viu isso como cliente.
A segunda: o pivô. Depois do pagamento aprovado, não se desfaz a venda; se insiste.
Onde a gente é mais preciso: escalar na horizontal não "só adia o problema". O problema é o atraso do auto-scaling e a multiplicação das chamadas síncronas. Pré-escalar resolve o primeiro; a fila resolve o segundo.

### 8. Com a IA (≈ 35 s)

**TELA:** uma janela de chat genérica, sem marca, devolve o código do checkout. Três pontos ganham marca de falha (P14), um por vez: "SELECT estoque; se > 0, UPDATE" · "chave de idempotência nova a cada tentativa" · "preço em float". Ao lado, as correções: "UPDATE … WHERE estoque ≥ 1, e conferir as linhas alteradas" · "uma chave por compra, reusada nas tentativas" · "dinheiro em decimal ou em centavos".

**NARRAÇÃO:**
Peça à IA que você usa o código da reserva e do pagamento, e revise três pontos.
Ela costuma ler o estoque e só depois diminuir. Entre as duas operações, outro pedido passa: é a venda a mais. A escrita condicional faz as duas numa só.
Ela costuma gerar uma chave de idempotência **nova a cada tentativa**, o que anula a proteção. A chave nasce uma vez por compra e se repete nas tentativas.
E às vezes guarda preço em número de ponto flutuante. Dinheiro é decimal, ou inteiro em centavos.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: conte e pré-escale; reserve o estoque com escrita condicional; aceite agora e processe por fila; idempotência do botão ao provedor; e nada se desfaz depois do pivô.
Na próxima aula: a venda de ingressos, onde todos querem o mesmo assento.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O time propõe, para a Black Friday, só ligar o auto-scaling: "sobe máquina quando a CPU passar de 70%". O que você responde?
2. Por que a reserva do estoque fica dentro da requisição, e não no worker da fila?
3. A nota fiscal falhou depois do pagamento aprovado. O pedido deve ser cancelado? Por quê?

<details><summary>Respostas</summary>

1. Que ele tem atraso: até perceber a carga e subir máquinas, passam minutos, e o pico tem hora marcada. Faça a conta das instâncias do pico, pré-escale antes da meia-noite e deixe o auto-scaling para o imprevisto; o excedente recebe "tente daqui a pouco".
2. Porque a correção mora no banco: uma escrita condicional ("diminua um se houver pelo menos um") impede vender mais do que existe. No worker, a loja aceitaria pedidos sem estoque.
3. Não. O pagamento é o pivô: depois dele, os passos são reexecutáveis. Tenta de novo e, se insistir, vai para tratamento manual.
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Para a loja do seu projeto-espinha (ou uma loja que você conhece), estime o pico da Black Friday a partir de um dia normal, com fator de pico. Quantas instâncias? Quando pré-escalar?
2. Escreva a escrita condicional que reserva o estoque no banco que você conhece, e o que a API responde quando ela não altera nenhuma linha.
3. Desenhe a saga do seu checkout e marque o pivô. Para cada passo, escreva: compensável, pivô ou reexecutável.
4. Peça à IA que você usa para revisar o seu desenho procurando onde um pedido pode ser cobrado duas vezes. Explique cada achado com as suas palavras antes de corrigir.

## Frase-resumo

> **No pico: conte e pré-escale, reserve no banco, aceite agora e processe por fila, idempotência de ponta a ponta, e nada se desfaz depois do pivô.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Pré-escalar | subir a capacidade antes de um pico com hora marcada |
| Atraso do auto-scaling | o tempo entre a carga subir e as máquinas novas ficarem prontas |
| Escrita condicional | alterar só se a condição ainda valer ("diminua se houver estoque"), numa operação atômica |
| Aceitar agora, processar depois | responder logo e deixar o trabalho lento para workers via fila |
| Chave de idempotência | identificador da tentativa; repetir com a mesma chave não repete o efeito |
| Saga | sequência de passos em serviços diferentes, sem uma transação única |
| Pivô | o passo depois do qual não se desfaz mais; só se reexecuta |
| Consistência eventual | o estado fica certo depois de um tempo, não no mesmo instante |
| Linha quente | uma linha do banco que muitas requisições querem alterar ao mesmo tempo; cada uma espera a anterior |
