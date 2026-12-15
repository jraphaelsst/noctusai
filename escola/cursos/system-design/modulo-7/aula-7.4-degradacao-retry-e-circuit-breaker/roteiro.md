# Aula 7.4 — Degradação graciosa, retry com backoff e circuit breaker

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~5,3 min de narração (≈ 927 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno faz o sistema perder uma parte sem perder tudo (timeout, degradação graciosa com plano B) e sem que as novas tentativas piorem a queda (retry limitado, com backoff exponencial e jitter, numa camada só, e circuit breaker), com um limite de chamadas simultâneas por dependência (anteparo) e prazos que cabem no de quem chama. |
| Pré-requisito | Aula 7.3 (dependências em série) · Aula 6.8 (fila e worker) · Aula 6.9 (Retry Storm) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V21` [08:30–10:31] (a cascata de timeouts no fluxo pedido → estoque → notificação → nota fiscal; o circuit breaker; a "engenharia de contenção de desastres") · Google, *Site Reliability Engineering* (2016), cap. 22 "Addressing Cascading Failures" (limite de tentativas por pedido e orçamento de retry por cliente, prazos propagados) · AWS Builders' Library, "Timeouts, retries, and backoff with jitter" (Marc Brooker) · Michael Nygard, *Release It!* (2.ª ed., 2018): circuit breaker e bulkhead · Azure Architecture Center: padrões Retry e Circuit Breaker · RFC 9110 §10.2.3 (Retry-After) · Portal da NF-e, SEFAZ (a NF-e de mercadoria é autorizada pela SEFAZ do estado; a NFS-e da prefeitura é só para serviços) · S3 insight I2-66 (degradação num marketplace) · lacuna G18 · Nygard, *Release It!* (bulkhead) · Google SRE cap. 22 (prazos propagados) · gRPC, documentação de deadlines · caixa de ferramentas (privada) item 41 |
| Precisão (⚠) | (1) Retry só em defeito transitório e só em operação idempotente (ponte para a 7.5). (2) Retry em várias camadas multiplica: 3 tentativas em 3 camadas = 27 chamadas na última. (3) Backoff sem jitter sincroniza os clientes e cria picos. (4) "Solução dele × alternativa": ele defende tirar o núcleo da comunicação do HTTP e passar para eventos (grande escala); a aula ensina a regra: chamada síncrona com timeout e disjuntor para o que precisa de resposta agora, fila para o que pode esperar, e quem consome a fila é idempotente. |
| Aplicação de referência | Netflix (a fileira personalizada some, o vídeo continua) · marketplace com nota fiscal eletrônica (a SEFAZ cai, o pedido não), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (13 perguntas, com gabarito) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; "Para aprofundar" A1–A6 (timeout e pior caso, quais erros repetir, tamanho do anteparo, ajuste do disjuntor, fórmula do backoff com jitter, achar e medir o retry embutido); ponteiros no teste; narração sem mudança |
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

### 2. Primeiro: tempo máximo de espera (≈ 1 min 5 s)

**TELA:** dentro do **Servidor (API)** "pedido", uma fileira de bonequinhos de tarefa vai se acumulando na frente da seta para "nota fiscal", até a caixa ganhar um halo de alerta "sem threads livres". Depois, um relógio pequeno "timeout: 2 s (valor de exemplo)" entra na seta; os bonequinhos voltam com um ✗ e a fila de espera some. Em seguida, os bonequinhos se dividem em compartimentos separados por paredes, um por dependência ("nota fiscal: máx. 10", "estoque: máx. 20", valores de exemplo); o compartimento da nota fiscal enche e os outros continuam livres. Por fim, uma régua de tempo: "o cliente desiste em 3 s" em cima; embaixo, "2 s + espera + 2 s + espera + 2 s" passando do limite, com o trecho excedente na cor de alerta e o rótulo "trabalho para ninguém".

**NARRAÇÃO:**
A primeira defesa é a mais esquecida: **toda chamada pela rede tem um tempo máximo**, o **timeout**.
Sem ele, cada pedido preso segura memória e uma linha de execução do servidor. Em poucos minutos, o servidor não tem mais onde atender ninguém, nem os pedidos que nem precisavam da nota.
O timeout se escolhe olhando a latência real da dependência, o p noventa e nove, mais uma folga. Esperar mais que isso é só prender recursos.
Uma segunda defesa vem junto: separar a reserva. Cada dependência ganha um limite de chamadas simultâneas, como os compartimentos de um navio, que alagam um de cada vez. O nome do padrão é **anteparo**, em inglês *bulkhead*. Se a nota fiscal trava, ela enche o compartimento dela, e o estoque continua atendendo.
E os tempos precisam caber uns dentro dos outros. Se o aplicativo desiste em três segundos, e lá dentro o servidor espera dois segundos, três vezes, o servidor continua trabalhando para uma resposta que ninguém mais vai ler. O nome disso é **prazo propagado**: quem chama passa adiante quanto tempo ainda resta.

### 3. Tentar de novo, sem piorar a queda (≈ 1 min 20 s)

**TELA:** uma linha do tempo com tentativas: primeira tentativa ✗; espera 100 ms; segunda ✗; espera 200 ms; terceira ✗; espera 400 ms (valores de exemplo), com o rótulo "backoff exponencial". Depois, mil pontinhos de clientes tentando juntos, em colunas iguais e altas; com "jitter", as colunas se espalham em ondas baixas. Por fim, três camadas empilhadas, cada uma com "3 tentativas", e uma conta: "3 × 3 × 3 = 27 chamadas na última".

**NARRAÇÃO:**
Muitos defeitos são passageiros: um pacote perdido, uma máquina reiniciando. Para esses, tentar de novo resolve. O nome disso é **retry**.
Mas o retry tem um lado perigoso. Ele multiplica a carga justamente quando a dependência está fraca. Já vimos esse anti-padrão na aula seis ponto nove: a tempestade de retries.
Então o retry segue quatro regras.
Um: **poucas tentativas**, por exemplo três, e depois desiste.
Dois: **espera crescente** entre elas, cada espera o dobro da anterior. Isso é o **backoff exponencial**.
Três: um pouco de **sorteio** em cada espera, o **jitter**. Sem ele, mil clientes que falharam juntos tentam de novo juntos, no mesmo milissegundo, e derrubam a dependência outra vez.
Quatro: **tente numa camada só**, pela conta da aula seis ponto nove: três camadas com três tentativas cada viram vinte e sete chamadas no fim.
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

### 7. Da prática (≈ 55 s)

**TELA:** à esquerda, uma teia de setas síncronas entre seis serviços, cada seta com um disjuntor desenhado; o rótulo "contenção de desastres". À direita, as mesmas peças em volta de uma **Fila**. Embaixo, uma régua com a regra: "precisa da resposta agora → chamada com timeout e disjuntor · pode esperar → fila (e quem consome é idempotente)".

**NARRAÇÃO:**
Quem já viveu sistemas grandes costuma dizer que, quando tudo é chamada síncrona entre serviços, o time passa a fazer engenharia de contenção de desastres, em vez de modelar o negócio. A resposta desses times é passar quase toda a comunicação para eventos.
Na escala da maioria dos sistemas, a regra que a gente adota é mais simples. O que precisa de resposta agora vai por chamada, com timeout e disjuntor. O que pode esperar vai para uma fila. E quem consome a fila precisa aguentar receber a mesma mensagem duas vezes.
E um conselho nosso: plano B que nunca roda apodrece. Ele fica meses parado, ninguém percebe que quebrou, e no dia da queda ele também falha. Exercite o plano B de propósito, em teste e em produção controlada; a aula de chaos engineering mostra como.

### 8. Com a IA (≈ 30 s)

**TELA:** uma conversa genérica com uma IA. O pedido: "adicione retry com backoff e jitter nesta chamada". A resposta envolve a chamada num laço; três etiquetas acendem na cor de alerta sobre o código: "repete qualquer erro, até 400", "repete um POST de pagamento", "a biblioteca já repetia 3×". Ao lado, a conta "3 × 3 = 9".

**NARRAÇÃO:**
A IA escreve retry com backoff e jitter em segundos. O seu trabalho é conferir três coisas. Se ela repete qualquer erro, inclusive um pedido inválido, que vai falhar igual para sempre. Se ela repete uma operação que não pode ser repetida, como uma cobrança sem chave de idempotência. E se a biblioteca que faz a chamada já não tinha retry embutido: muitas têm, e aí o seu laço multiplica as tentativas sem você ver.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: tempo máximo em toda chamada, poucas tentativas com espera crescente e sorteio, disjuntor para não insistir, e um plano B para cada dependência.
Na próxima aula: como repetir sem cobrar duas vezes.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O aplicativo desiste depois de 3 s. O serviço de pedido chama o estoque com timeout de 2 s e até 3 tentativas, e o estoque chama o banco também com 3 tentativas. O estoque fica lento. Aponte os dois problemas desse desenho e o que você mudaria. *(→ §2, §3, A1)*
2. Um serviço de notificações cai às 14h e volta às 14h05. Dez mil aplicativos estavam com retry de espera fixa de 30 s, e ele cai de novo às 14h05min30s. O que aconteceu, e qual ajuste resolve? *(→ §3, A5)*
3. No checkout da loja, três chamadas: conferir o preço atual, autorizar o pagamento e mandar o e-mail de confirmação. Qual fica no caminho da resposta (com timeout e disjuntor) e qual vai para uma fila? Qual é o plano B de cada uma? *(→ §5, §7)*

<details><summary>Respostas</summary>

1. Primeiro: retry em duas camadas multiplica (3 × 3 = 9 chamadas ao banco por pedido), justamente quando o estoque está fraco. Segundo: os tempos não cabem uns nos outros: 3 tentativas de 2 s passam dos 3 s do aplicativo, e o servidor trabalha para quem já desistiu. Mudança: retry numa camada só, timeouts que cabem no prazo de quem chama (prazo propagado) e um disjuntor no estoque (§2, §3, §4).
2. Os dez mil tentaram de novo juntos, no mesmo segundo, e o pico derrubou o serviço outra vez. Ajuste: backoff exponencial com jitter (espera crescente e sorteada), limite de tentativas e, se o servidor mandar, respeitar o Retry-After (§3).
3. Preço e pagamento ficam no caminho, porque a resposta depende deles: timeout, disjuntor e um plano B (pagamento: "não foi possível autorizar agora, tente de novo", sem cobrar; preço: recusar o pedido em vez de usar um preço velho). O e-mail vai para uma fila: o pedido é confirmado na tela e o worker envia depois, de forma idempotente (§5, §7).
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Liste as dependências externas de uma tela do clone (ou de um app seu): banco, cache, pagamento, e-mail, qualquer API de terceiros.
2. Para cada uma, preencha uma linha: **timeout** (em ms, a partir da latência que você mediu ou estimou) · **retry?** (sim ou não, e por quê) · **plano B** se ela cair (lista genérica, mensagem "em processamento", fila, ou "não há plano B: a tela para").
3. Marque as que **não** deveriam estar no caminho da resposta e poderiam ir para uma fila.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para escrever uma função de retry com backoff exponencial e jitter na sua linguagem. Revise você mesmo: tem limite de tentativas? A espera dobra? Tem sorteio? Ela só repete erros passageiros (tempo esgotado, 503), e não um 400? A biblioteca que faz a chamada já tinha retry embutido?
5. Confira os prazos: some o pior caso das tentativas (timeouts + esperas) e compare com o tempo que o cliente espera. Se passar, ajuste.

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
| Anteparo (*bulkhead*) | limite de chamadas simultâneas por dependência, para que uma dependência travada não ocupe todos os recursos |
| Prazo propagado (*deadline propagation*) | quem chama passa adiante quanto tempo ainda resta, e as chamadas de dentro não esperam mais que isso |

## Para aprofundar (leitura, fora do vídeo)

**A1 · Escolher o timeout e somar o pior caso.** Comece pela latência real da dependência: o **p99** (aula 6.2), medido em produção. O timeout fica um pouco acima, com folga: se o p99 é 300 ms, algo como 500 ms. Abaixo do p99, você corta pedidos que dariam certo; muito acima, só prende recursos. Depois, some o **pior caso** de tudo o que o seu serviço pode fazer por um pedido:

**pior caso = tentativas × timeout + soma das esperas entre elas**

Com timeout de 500 ms, 3 tentativas e esperas de 100 ms e 200 ms: 3 × 500 + 300 = **1,8 s**. Compare com o prazo de quem chama (o aplicativo desiste em quanto?), descontando o trabalho que o seu próprio serviço faz. Se não cabe, reduza as tentativas ou o timeout. O **prazo propagado** automatiza isso: o pedido chega com "restam 900 ms", cada chamada interna usa no máximo o que resta, e uma nova tentativa só acontece se ainda houver tempo para ela.

**A2 · Quais erros repetir.** Repita só o que é **passageiro** e só o que é **seguro de repetir**.
- **Costuma valer repetir:** tempo esgotado; conexão recusada ou caída; 502, 503 e 504 (o servidor do outro lado está com problema, talvez momentâneo); 429 (muitos pedidos), depois de esperar o que o `Retry-After` mandar.
- **Não repita:** 400 e 422 (o pedido está errado), 401 e 403 (falta permissão), 404 (não existe), 409 (conflito com o estado atual). Vão falhar igual, quantas vezes você tentar.
- **O caso traiçoeiro:** tempo esgotado numa **escrita**. Você não sabe se o outro lado fez ou não; a resposta pode ter se perdido no caminho de volta. Uma consulta (GET) pode ser repetida sem problema. Uma cobrança (POST) só pode ser repetida se o outro lado reconhecer a repetição; como fazer isso é a próxima aula.

**A3 · Dimensionar o anteparo.** Quantas chamadas a uma dependência ficam abertas ao mesmo tempo? **chamadas por segundo × duração de cada uma, em segundos** (a mesma conta do tamanho do pool da aula 1.2). Com 50 chamadas por segundo de 200 ms: 50 × 0,2 = **10** simultâneas no normal. Ponha o limite com folga para os picos, por exemplo 15 ou 20. Quando a dependência trava e cada chamada passa a durar o timeout inteiro, a conta explode (50 × 2 s = 100), e o anteparo faz o trabalho dele: as chamadas além do limite **falham na hora** e vão para o plano B, em vez de esperar numa fila sem fim. Um limite que "cabe o pior caso" não protege nada.

**A4 · Ajustar o disjuntor.** Um disjuntor tem três números:
- **quando abrir:** uma taxa de falha numa janela recente (por exemplo, 50% das últimas 20 chamadas), **com volume mínimo** (só avalia se houve pelo menos 20 chamadas). Sem volume mínimo, 1 falha em 2 chamadas de madrugada abre o disjuntor;
- **quanto tempo fica aberto:** por exemplo, 30 s, antes de testar;
- **quantas chamadas de teste no meio aberto:** em geral, uma ou poucas.

E defina o que conta como falha: tempo esgotado e 5xx contam; um 4xx causado pelo próprio cliente não diz nada sobre a saúde da dependência e não deveria contar. Os números certos vêm dos dados reais da dependência: comece com valores razoáveis e ajuste olhando quantas vezes ele abriu sem necessidade, ou demorou a abrir.

**A5 · A fórmula do backoff com jitter, e o orçamento de retries.** O jeito mais citado (Marc Brooker, AWS Builders' Library, "jitter completo"):

**espera = sorteio entre 0 e min(teto, base × 2ⁿ)**, com n = 0 na primeira nova tentativa.

Base de 100 ms e teto de 2 s: a primeira espera cai entre 0 e 100 ms, a segunda entre 0 e 200 ms, a terceira entre 0 e 400 ms, e assim por diante, até o teto. O teto impede esperas absurdas; o sorteio desencontra os clientes. Em escala, some um **orçamento de retries**: o livro de SRE do Google descreve limitar as novas tentativas de cada cliente a uma fração dos pedidos (por exemplo, no máximo 10%). Quando a dependência está mal, quase tudo falha, o orçamento acaba rápido, e o cliente para de jogar lenha na fogueira.

**A6 · Achar e medir o retry embutido.** Muitos clientes já repetem sozinhos. Os SDKs dos grandes provedores de nuvem costumam vir com retry ligado por padrão; proxies e balanceadores podem tentar outro servidor quando o primeiro não responde. Para descobrir no seu caso:
1. Leia a documentação do cliente (biblioteca HTTP, SDK, driver do banco) na parte de *retries*.
2. Procure na configuração do projeto por `retry`, `retries`, `max_attempts`, `maxRetries`.
3. **Meça:** aponte o cliente para um servidor de teste que sempre responde 503 (a IA escreve um em minutos) e conte, no log desse servidor, quantas chamadas chegaram para **um** pedido seu. Se o seu laço faz 3 e chegaram 9, a biblioteca também repete 3.

A medida é o que vale: documentação muda de versão, e a configuração pode estar em mais de um lugar.
