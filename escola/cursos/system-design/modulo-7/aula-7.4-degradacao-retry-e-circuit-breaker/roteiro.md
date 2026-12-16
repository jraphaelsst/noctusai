# Aula 7.4 — Degradação graciosa, retry com backoff e circuit breaker

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~11,6 min de narração (≈ 2026 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno faz o sistema perder uma parte sem perder tudo (timeout, degradação graciosa com plano B) e sem que as novas tentativas piorem a queda (retry limitado, com backoff exponencial e jitter, numa camada só, e circuit breaker), com um limite de chamadas simultâneas por dependência (anteparo) e prazos que cabem no de quem chama. |
| Pré-requisito | Aula 7.3 (dependências em série) · Aula 6.8 (fila e worker) · Aula 6.9 (Retry Storm) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V21` [08:30–10:31] (a cascata de timeouts no fluxo pedido → estoque → notificação → nota fiscal; o circuit breaker; a "engenharia de contenção de desastres") · Google, *Site Reliability Engineering* (2016), cap. 21 "Handling Overload" (limite de três tentativas por pedido e orçamento de retry por cliente abaixo de 10%) e cap. 22 "Addressing Cascading Failures" (prazos propagados) · AWS Builders' Library, "Timeouts, retries, and backoff with jitter" (Marc Brooker) · Michael Nygard, *Release It!* (2.ª ed., 2018): circuit breaker e bulkhead · Azure Architecture Center: padrões Retry e Circuit Breaker · RFC 9110 §10.2.3 (Retry-After) · Portal da NF-e, SEFAZ (a NF-e de mercadoria é autorizada pela SEFAZ do estado; a NFS-e da prefeitura é só para serviços) · S3 insight I2-66 (degradação num marketplace) · lacuna G18 · Nygard, *Release It!* (bulkhead) · Google SRE cap. 22 (prazos propagados) · gRPC, documentação de deadlines · caixa de ferramentas (privada) item 41 · **Checagem de fatos 2026-12-15:** "per-request retry budget of up to three attempts" e "per-client retry budget… below 10%": https://sre.google/sre-book/handling-overload/ (lido 2026-12-15) |
| Precisão (⚠) | (1) Retry só em defeito transitório e só em operação idempotente (ponte para a 7.5). (2) Retry em várias camadas multiplica: 3 tentativas em 3 camadas = 27 chamadas na última. (3) Backoff sem jitter sincroniza os clientes e cria picos. (4) "Solução dele × alternativa": ele defende tirar o núcleo da comunicação do HTTP e passar para eventos (grande escala); a aula ensina a regra: chamada síncrona com timeout e disjuntor para o que precisa de resposta agora, fila para o que pode esperar, e quem consome a fila é idempotente. |
| Aplicação de referência | Netflix (a fileira personalizada some, o vídeo continua) · marketplace com nota fiscal eletrônica (a SEFAZ cai, o pedido não), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (14 perguntas, com gabarito) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; "Para aprofundar" A1–A6 (timeout e pior caso, quais erros repetir, tamanho do anteparo, ajuste do disjuntor, fórmula do backoff com jitter, achar e medir o retry embutido); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 8. Aprofundando (≈ 5 min 20 s)

**TELA:** o título "Aprofundando", com seis etiquetas: "A1 o timeout e o pior caso", "A2 quais erros repetir", "A3 o tamanho do anteparo", "A4 os números do disjuntor", "A5 backoff com jitter", "A6 o retry escondido".

**NARRAÇÃO:**
Até aqui, o básico. Agora, os números: quanto esperar, o que repetir, como dimensionar cada proteção e como achar o retry que você nem sabia que tinha.

#### A1 — Escolher o timeout e somar o pior caso

**TELA:** um histograma de latência da dependência, com a marca "p99 = 300 ms (aula 6.2)" e, um pouco à direita, "timeout = 500 ms". À esquerda do p99, uma zona "corta pedidos que dariam certo"; muito à direita, "só prende recursos". Depois, a fórmula: "pior caso = tentativas × timeout + soma das esperas". A conta: "3 × 500 ms + (100 + 200) ms = 1,8 s", comparada com uma régua "prazo de quem chama, menos o trabalho do próprio serviço". Por fim, um pedido com uma etiqueta "restam 900 ms" passando por três serviços; a etiqueta diminui a cada salto, e uma nova tentativa é cancelada com "sem tempo".

**NARRAÇÃO:**
Comece o timeout pela latência real da dependência: o **p noventa e nove**, da aula seis ponto dois, medido em produção. O timeout fica um pouco acima, com folga. Se o p noventa e nove é trezentos milissegundos, algo como quinhentos.
Abaixo do p noventa e nove, você corta pedidos que dariam certo. Muito acima, só prende recursos.
Depois, some o **pior caso** de tudo o que o seu serviço pode fazer por um pedido: o número de tentativas vezes o timeout, mais as esperas entre elas.
Com timeout de quinhentos milissegundos, três tentativas e esperas de cem e duzentos: três vezes quinhentos, mais trezentos. Um vírgula oito segundo.
Compare com o prazo de quem chama: o aplicativo desiste em quanto tempo? Desconte o trabalho que o seu próprio serviço faz. Se não cabe, reduza as tentativas ou o timeout.
O **prazo propagado** automatiza isso. O pedido chega dizendo "restam novecentos milissegundos". Cada chamada interna usa no máximo o que resta. E uma nova tentativa só acontece se ainda houver tempo para ela.

#### A2 — Quais erros repetir

**TELA:** duas colunas. "Costuma valer repetir": "tempo esgotado", "conexão recusada ou caída", "502 · 503 · 504", "429, depois de esperar o `Retry-After`". "Não repita": "400 · 422 (pedido errado)", "401 · 403 (sem permissão)", "404 (não existe)", "409 (conflito com o estado)". No meio, uma caixa na cor de alerta: "tempo esgotado numa escrita", com uma resposta que se perde no caminho de volta e um ponto de interrogação "fez ou não fez?". Embaixo: "GET: repita" · "POST de cobrança: só se o outro lado reconhecer a repetição → próxima aula".

**NARRAÇÃO:**
A regra: repita só o que é **passageiro** e só o que é **seguro de repetir**.
Costuma valer repetir: tempo esgotado; conexão recusada ou caída; os erros quinhentos e dois, quinhentos e três e quinhentos e quatro, em que o servidor do outro lado está com problema, talvez momentâneo. E o quatrocentos e vinte e nove, "muitos pedidos", depois de esperar o que o cabeçalho Retry-After mandar.
Não repita: quatrocentos e quatrocentos e vinte e dois, o pedido está errado. Quatrocentos e um e quatrocentos e três, falta permissão. Quatrocentos e quatro, não existe. Quatrocentos e nove, conflito com o estado atual. Esses vão falhar igual, quantas vezes você tentar.
E o caso traiçoeiro: tempo esgotado numa **escrita**. Você não sabe se o outro lado fez ou não. A resposta pode ter se perdido no caminho de volta. Uma consulta pode ser repetida sem problema. Uma cobrança só pode ser repetida se o outro lado reconhecer a repetição. Como fazer isso é a próxima aula.

#### A3 — Dimensionar o anteparo

**TELA:** a fórmula "simultâneas = chamadas por segundo × duração em segundos (a conta do pool, aula 1.2)". O normal: "50/s × 0,2 s = 10" e um limite "15 a 20". Depois, a dependência trava: "50/s × 2 s = 100". As chamadas além do limite batem na parede do anteparo e desviam na hora para uma caixa "plano B"; ao lado, uma fila sem fim riscada. Carimbo final: "limite que 'cabe o pior caso' não protege nada".

**NARRAÇÃO:**
O anteparo limita quantas chamadas a uma dependência ficam abertas ao mesmo tempo. Quantas são, no normal? Chamadas por segundo, vezes a duração de cada uma em segundos. É a mesma conta do tamanho do pool da aula um ponto dois.
Com cinquenta chamadas por segundo, de duzentos milissegundos cada: cinquenta vezes zero vírgula dois, dez simultâneas.
Ponha o limite com folga para os picos, por exemplo quinze ou vinte.
Agora, a dependência trava, e cada chamada passa a durar o timeout inteiro, dois segundos. A conta explode: cinquenta vezes dois, cem. É aí que o anteparo faz o trabalho dele. As chamadas além do limite **falham na hora** e vão para o plano B, em vez de esperar numa fila sem fim.
Por isso, um limite que "cabe o pior caso" não protege nada.

#### A4 — Ajustar o disjuntor

**TELA:** um disjuntor com três mostradores: "abrir: 50% de falha nas últimas 20 chamadas, com volume mínimo de 20", "aberto por: 30 s", "teste no meio aberto: 1 ou poucas chamadas". Um cenário de madrugada: "1 falha em 2 chamadas" com e sem volume mínimo; sem ele, o disjuntor abre à toa. Depois, uma triagem: "tempo esgotado → conta", "5xx → conta", "4xx do próprio cliente → não conta". Por fim, dois contadores de ajuste: "abriu sem necessidade" e "demorou a abrir".

**NARRAÇÃO:**
O disjuntor tem três números.
Primeiro, **quando abrir**: uma taxa de falha numa janela recente, por exemplo metade das últimas vinte chamadas. Com **volume mínimo**: só avalia se houve pelo menos vinte chamadas. Sem volume mínimo, uma falha em duas chamadas de madrugada abre o disjuntor.
Segundo, **quanto tempo fica aberto** antes de testar: por exemplo, trinta segundos.
Terceiro, **quantas chamadas de teste** no meio aberto: em geral, uma ou poucas.
E defina o que conta como falha. Tempo esgotado e erros da família quinhentos contam. Um quatrocentos causado pelo próprio cliente não diz nada sobre a saúde da dependência, e não deveria contar.
Os números certos vêm dos dados reais da dependência. Comece com valores razoáveis e ajuste olhando quantas vezes ele abriu sem necessidade, ou demorou a abrir.

#### A5 — A fórmula do backoff com jitter, e o orçamento de retries

**TELA:** a fórmula: "espera = sorteio entre 0 e min(teto, base × 2ⁿ)", com "n = 0 na primeira nova tentativa". Fonte no canto: "Marc Brooker, AWS Builders' Library, 'jitter completo'". Uma escada de faixas com base 100 ms e teto 2 s: "1ª: 0–100 ms", "2ª: 0–200 ms", "3ª: 0–400 ms", … até a faixa encostar no teto. Pontos sorteados caem espalhados em cada faixa, desencontrando muitos clientes. Depois, um cofrinho "orçamento de retries: no máximo 10% dos pedidos (livro de SRE do Google)"; com a dependência mal, o cofrinho esvazia rápido e as novas tentativas param.

**NARRAÇÃO:**
A espera entre tentativas tem uma fórmula muito citada, do Marc Brooker, da AWS, chamada "jitter completo". A espera é um sorteio entre zero e o menor de dois valores: o teto, ou a base vezes dois elevado ao número da tentativa, começando em zero.
Com base de cem milissegundos e teto de dois segundos: a primeira espera cai entre zero e cem milissegundos. A segunda, entre zero e duzentos. A terceira, entre zero e quatrocentos. E assim por diante, até o teto.
O teto impede esperas absurdas. O sorteio desencontra os clientes, para eles não voltarem todos juntos.
Em escala, some um **orçamento de retries**. O livro de SRE do Google descreve limitar as novas tentativas de cada cliente a uma fração dos pedidos, por exemplo no máximo dez por cento. Quando a dependência está mal, quase tudo falha, o orçamento acaba rápido, e o cliente para de jogar lenha na fogueira.

#### A6 — Achar e medir o retry embutido

**TELA:** um pedido que atravessa três camadas, "seu laço", "biblioteca / SDK", "proxy / balanceador", cada uma com um pequeno ícone de repetir. Três passos numerados: "1 leia a documentação do cliente, parte de retries", "2 procure na configuração: `retry`, `retries`, `max_attempts`, `maxRetries`", "3 meça: aponte para um servidor de teste que sempre responde 503 e conte as chamadas no log dele". Um contador no servidor de teste sobe até 9; ao lado, "seu laço: 3 → a biblioteca também repete 3". Carimbo: "a medida é o que vale".

**NARRAÇÃO:**
Por fim: muitos clientes já repetem sozinhos. Os SDKs dos grandes provedores de nuvem costumam vir com retry ligado por padrão. Proxies e balanceadores podem tentar outro servidor quando o primeiro não responde.
Para descobrir no seu caso, três passos.
Um: leia a documentação do cliente, seja a biblioteca HTTP, o SDK ou o driver do banco, na parte de retries.
Dois: procure na configuração do projeto pelas palavras da tela, como retry e max attempts.
Três, o principal: **meça**. Aponte o cliente para um servidor de teste que sempre responde quinhentos e três, e a IA escreve um em minutos. Conte, no log desse servidor, quantas chamadas chegaram para **um** pedido seu. Se o seu laço faz três e chegaram nove, a biblioteca também repete três.
A medida é o que vale. A documentação muda de versão, e a configuração pode estar em mais de um lugar.

### 9. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve), com uma função `montar_pagina_produto` aberta: ela chama "estoque", "recomendações" e "frete", sem timeout. O pedido: "Para cada chamada desta função, proponha o timeout, se vale retry, se vale disjuntor e qual é o plano B se a dependência cair." A resposta, em três linhas: "estoque: timeout 30 s, retry 5×, plano B: mostrar erro"; "recomendações: timeout 500 ms, disjuntor, plano B: lista dos mais vendidos em cache"; "frete: timeout 1 s, retry com backoff, plano B: 'calcule no carrinho'". Ao lado, um cartão "confira": "recomendações e frete: timeout curto, plano B que mantém a página ✓"; "estoque: 30 s prende a página inteira; 5× multiplica a carga; 'mostrar erro' derruba a página por um detalhe ✗". Carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo é o Claude Code, mas vale para qualquer assistente.
O básico: abra a função que chama outros serviços e peça, para cada chamada, o timeout, se vale tentar de novo, se vale disjuntor, e o plano B.
Leia com as quatro proteções da aula. Recomendações e frete estão bons: espera curta, e um plano B que mantém a página de pé. No estoque, não. Trinta segundos de espera prendem a página inteira, cinco tentativas multiplicam a carga sobre quem já está mal, e "mostrar erro" derruba a página por um detalhe. Peça de novo, com espera curta e um plano B, como "consulte a disponibilidade".

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Adicione retry com backoff e jitter na chamada de pagamento, e me diga o pior caso de tempo." A resposta envolve a chamada num laço; três etiquetas acendem na cor de alerta sobre o código: "repete qualquer erro, até 400" (seta para a coluna "não repita" da A2), "repete um POST de cobrança sem chave de idempotência", "a biblioteca já repetia 3×" (seta para o servidor de teste da A6, com o contador em 9). Ao lado, a conta "3 × 3 = 9". Embaixo, a frase da resposta "pior caso: 1,5 s (3 × 500 ms)" ganha ✗, e a conta da A1 aparece ao lado: "3 × 500 ms + esperas (100 + 200 ms) = 1,8 s, e com a biblioteca repetindo, 9 tentativas".

**NARRAÇÃO:**
Agora, aprofundando. Peça à IA o retry com backoff e jitter, e o pior caso de tempo.
Ela escreve o laço em segundos. O seu trabalho é conferir três coisas. Se ela repete qualquer erro, inclusive um pedido inválido, que vai falhar igual para sempre: use a lista da parte dois. Se ela repete uma operação que não pode ser repetida, como uma cobrança sem chave de idempotência. E se a biblioteca que faz a chamada já não tinha retry embutido. Muitas têm, e aí o seu laço multiplica as tentativas sem você ver. Não confie na resposta dela sobre isso: meça com o servidor de teste da parte seis.
E refaça o pior caso. A IA costuma esquecer as esperas entre as tentativas, e as tentativas da biblioteca.

### 10. Fechamento (≈ 15 s)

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
