# Aula 7.4 — Degradação graciosa, retry com backoff e circuit breaker

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~4,0 min de narração (≈ 696 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno faz o sistema perder uma parte sem perder tudo (timeout, degradação graciosa com plano B) e sem que as novas tentativas piorem a queda (retry limitado, com backoff exponencial e jitter, numa camada só, e circuit breaker). |
| Pré-requisito | Aula 7.3 (dependências em série) · Aula 6.8 (fila e worker) · Aula 6.9 (Retry Storm) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `8xFBQc1A4B8` [08:30–10:31] (a cascata de timeouts no fluxo pedido → estoque → notificação → nota fiscal; o circuit breaker; a "engenharia de contenção de desastres") · Google, *Site Reliability Engineering* (2016), cap. 22 "Addressing Cascading Failures" (limite de tentativas por pedido e orçamento de retry por cliente, prazos propagados) · AWS Builders' Library, "Timeouts, retries, and backoff with jitter" (Marc Brooker) · Michael Nygard, *Release It!* (2.ª ed., 2018): circuit breaker e bulkhead · Azure Architecture Center: padrões Retry e Circuit Breaker · RFC 9110 §10.2.3 (Retry-After) · Portal da NF-e, SEFAZ (a NF-e de mercadoria é autorizada pela SEFAZ do estado; a NFS-e da prefeitura é só para serviços) · S3 insight I2-66 (degradação num marketplace) · lacuna G18 |
| Precisão (⚠) | (1) Retry só em defeito transitório e só em operação idempotente (ponte para a 7.5). (2) Retry em várias camadas multiplica: 3 tentativas em 3 camadas = 27 chamadas na última. (3) Backoff sem jitter sincroniza os clientes e cria picos. (4) "Solução dele × alternativa": ele defende tirar o núcleo da comunicação do HTTP e passar para eventos (grande escala); a aula ensina a regra: chamada síncrona com timeout e disjuntor para o que precisa de resposta agora, fila para o que pode esperar, e quem consome a fila é idempotente. |
| Aplicação de referência | Netflix (a fileira personalizada some, o vídeo continua) · marketplace com nota fiscal eletrônica (a SEFAZ cai, o pedido não), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: a cascata (≈ 35 s)

**TELA:** uma cadeia da esquerda para a direita: **Cliente** → **Servidor (API)** "pedido" → "estoque" → "notificação" → "nota fiscal" → uma caixa cinza "SEFAZ (autoriza a nota)". A caixa da SEFAZ apaga. Um ✗ na cor de alerta com o rótulo "timeout" cai na última seta, depois pula para trás, seta por seta, até o Cliente: cada caixa apaga quando o ✗ passa por ela.

**NARRAÇÃO:**
Um marketplace recebe um pedido. O serviço de pedido chama o estoque, depois a notificação, depois a emissão da nota fiscal eletrônica, que depende da autorização da SEFAZ.
Um dia, o sistema da SEFAZ cai. A nota fiscal fica esperando resposta. O pedido fica esperando a nota. Quem chama o pedido fica esperando o pedido.
Um a um, todos esgotam o tempo. Uma peça que nem é sua derrubou a loja inteira. Isso é uma **falha em cascata**.

### 2. Primeiro: tempo máximo de espera (≈ 40 s)

**TELA:** dentro do **Servidor (API)** "pedido", uma fileira de bonequinhos de tarefa vai se acumulando na frente da seta para "nota fiscal", até a caixa ganhar um halo de alerta "sem threads livres". Depois, um relógio pequeno "timeout: 2 s (valor de exemplo)" entra na seta; os bonequinhos voltam com um ✗ e a fila de espera some.

**NARRAÇÃO:**
A primeira defesa é a mais esquecida: **toda chamada pela rede tem um tempo máximo**, o **timeout**.
Sem ele, cada pedido preso segura memória e uma linha de execução do servidor. Em poucos minutos, o servidor não tem mais onde atender ninguém, nem os pedidos que nem precisavam da nota.
O timeout se escolhe olhando a latência real da dependência, o p noventa e nove, mais uma folga. Esperar mais que isso é só prender recursos.

### 3. Tentar de novo, sem piorar a queda (≈ 1 min 20 s)

**TELA:** uma linha do tempo com tentativas: primeira tentativa ✗; espera 100 ms; segunda ✗; espera 200 ms; terceira ✗; espera 400 ms (valores de exemplo), com o rótulo "backoff exponencial". Depois, mil pontinhos de clientes tentando juntos, em colunas iguais e altas; com "jitter", as colunas se espalham em ondas baixas. Por fim, três camadas empilhadas, cada uma com "3 tentativas", e uma conta: "3 × 3 × 3 = 27 chamadas na última".

**NARRAÇÃO:**
Muitos defeitos são passageiros: um pacote perdido, uma máquina reiniciando. Para esses, tentar de novo resolve. O nome disso é **retry**.
Mas o retry tem um lado perigoso. Ele multiplica a carga justamente quando a dependência está fraca. Já vimos esse anti-padrão: a tempestade de retries.
Então o retry segue quatro regras.
Um: **poucas tentativas**, por exemplo três, e depois desiste.
Dois: **espera crescente** entre elas, cada espera o dobro da anterior. Isso é o **backoff exponencial**.
Três: um pouco de **sorteio** em cada espera, o **jitter**. Sem ele, mil clientes que falharam juntos tentam de novo juntos, no mesmo milissegundo, e derrubam a dependência outra vez.
Quatro: **tente numa camada só**. Se três camadas fazem três tentativas cada, a última recebe vinte e sete chamadas para cada pedido original.
E se a dependência disser quanto esperar, com o cabeçalho **Retry-After**, obedeça. Em escala, limite também o total de retries de cada cliente: um orçamento de retries.
E uma quinta regra, que merece a próxima aula inteira: só repita o que pode ser repetido sem efeito duplicado.

### 4. O disjuntor (≈ 1 min)

**TELA:** um disjuntor de quadro de luz desenhado em traço simples, sobre a seta entre "pedido" e "nota fiscal". Três estados lado a lado: "fechado" (o ponto de dado passa), "aberto" (o ponto volta na hora com "falha rápida", sem chegar à nota fiscal), "meio aberto" (um único ponto de teste passa; ✓ e o disjuntor fecha). Um contador em cima: "falhas: 5 de 10 (valores de exemplo)".

**NARRAÇÃO:**
Agora imagine que a dependência não está piscando, está fora do ar por meia hora. Não adianta esperar o timeout em cada pedido.
O **circuit breaker**, ou disjuntor, funciona como o da sua casa. Enquanto as chamadas dão certo, ele fica **fechado** e deixa passar. Quando as falhas passam de um limite, ele **abre**: as próximas chamadas falham na hora, sem nem tentar.
Depois de uma pausa, ele fica **meio aberto** e deixa passar uma chamada de teste. Deu certo, fecha de novo. Deu errado, volta a abrir.
Ele protege os dois lados. Quem chama não fica preso esperando. E quem está caído ganha fôlego para voltar.

### 5. Degradação graciosa: o plano B (≈ 1 min)

**TELA:** à esquerda, a tela genérica de um app de vídeo: o player em cima, e embaixo uma fileira "recomendados para você". A fileira personalizada apaga e é trocada por "populares agora", com contorno tracejado; o player continua rodando. À direita, o pedido do marketplace: a seta para "nota fiscal" é trocada por uma peça **Fila**; o Cliente recebe ✓ "pedido confirmado · nota fiscal em processamento"; um **worker** pega a mensagem quando a SEFAZ volta.

**NARRAÇÃO:**
O disjuntor abriu. E agora, o que o usuário vê? Essa é uma decisão de produto, e o nome dela é **degradação graciosa**: perder uma parte sem perder o todo.
No serviço de vídeo, se a recomendação personalizada cai, a tela mostra uma lista genérica de populares. O vídeo continua tocando. O usuário mal percebe.
No marketplace, a nota fiscal nem precisava estar no caminho do pedido. O pedido é confirmado, a emissão vai para uma fila, e um worker emite quando a SEFAZ voltar.
A pergunta para cada dependência é: **se ela cair, o que eu mostro no lugar?**

### 6. O que você abre mão (≈ 20 s)

**TELA:** uma balança. Num prato, "a loja continua vendendo"; no outro, "dado genérico ou atrasado · mais caminhos para testar · limites para ajustar".

**NARRAÇÃO:**
O preço: o plano B mostra dado genérico ou atrasado, cada caminho alternativo é código a mais para testar, e os limites do disjuntor e do retry precisam ser ajustados com dados reais.

### 7. Da prática (≈ 40 s)

**TELA:** à esquerda, uma teia de setas síncronas entre seis serviços, cada seta com um disjuntor desenhado; o rótulo "contenção de desastres". À direita, as mesmas peças em volta de uma **Fila**. Embaixo, uma régua com a regra: "precisa da resposta agora → chamada com timeout e disjuntor · pode esperar → fila (e quem consome é idempotente)".

**NARRAÇÃO:**
Quem já viveu sistemas grandes costuma dizer que, quando tudo é chamada síncrona entre serviços, o time passa a fazer engenharia de contenção de desastres, em vez de modelar o negócio. A resposta desses times é passar quase toda a comunicação para eventos.
Na escala da maioria dos sistemas, a regra que a gente adota é mais simples. O que precisa de resposta agora vai por chamada, com timeout e disjuntor. O que pode esperar vai para uma fila. E quem consome a fila precisa aguentar receber a mesma mensagem duas vezes.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: tempo máximo em toda chamada, poucas tentativas com espera crescente e sorteio, disjuntor para não insistir, e um plano B para cada dependência.
Na próxima aula: como repetir sem cobrar duas vezes.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que uma chamada sem timeout pode derrubar um servidor que nem depende muito daquela chamada?
2. Para que serve o jitter no backoff?
3. O disjuntor está aberto. O que acontece com uma nova chamada, e o que faz ele voltar a fechar?

<details><summary>Respostas</summary>

1. Porque cada pedido preso segura memória e uma linha de execução. Quando elas acabam, o servidor não atende mais ninguém, nem os pedidos que não precisavam daquela dependência.
2. Para espalhar as novas tentativas no tempo. Sem ele, os clientes que falharam juntos tentam de novo juntos e criam um pico que derruba a dependência outra vez.
3. Ela falha na hora, sem tentar. Depois de uma pausa, o disjuntor fica meio aberto e deixa passar uma chamada de teste; se ela der certo, ele fecha.
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Liste as dependências externas de uma tela do clone (ou de um app seu): banco, cache, pagamento, e-mail, qualquer API de terceiros.
2. Para cada uma, preencha uma linha: **timeout** (em ms, a partir da latência que você mediu ou estimou) · **retry?** (sim ou não, e por quê) · **plano B** se ela cair (lista genérica, mensagem "em processamento", fila, ou "não há plano B: a tela para").
3. Marque as que **não** deveriam estar no caminho da resposta e poderiam ir para uma fila.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para escrever uma função de retry com backoff exponencial e jitter na sua linguagem. Revise você mesmo: tem limite de tentativas? A espera dobra? Tem sorteio? Ela só repete erros passageiros (tempo esgotado, 503), e não um 400?

## Frase-resumo

> **Tempo máximo em toda chamada, poucas tentativas com espera crescente e sorteio, disjuntor para não insistir e um plano B para cada dependência.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Falha em cascata | a queda de uma peça que, pela espera, derruba quem depende dela, e assim por diante |
| Timeout | o tempo máximo que uma chamada espera antes de desistir |
| Retry | tentar de novo uma chamada que falhou |
| Backoff exponencial | esperar cada vez mais entre as tentativas, dobrando a espera |
| Jitter | um sorteio na espera, para os clientes não tentarem todos juntos |
| Circuit breaker (disjuntor) | peça que para de chamar uma dependência que está falhando e testa de tempos em tempos se ela voltou |
| Degradação graciosa | perder uma parte do sistema sem perder o todo, com um plano B |
| Plano B (*fallback*) | o que o sistema mostra ou faz quando uma dependência falha |
