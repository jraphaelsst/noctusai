# Banco de perguntas — Aula 7.4 — Degradação graciosa, retry com backoff e circuit breaker

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- Falha em cascata → §1
- Timeout em toda chamada pela rede → §2
- Anteparo (*bulkhead*) → §2, A3
- Prazo propagado → §2, A1
- Retry, backoff exponencial, jitter, Retry-After, orçamento de retries → §3, A5
- Erro passageiro × erro permanente → §3, A2
- Circuit breaker: fechado, aberto, meio aberto → §4, A4
- Degradação graciosa e plano B (*fallback*) → §5
- Chamada síncrona × fila → §5, §7

### Números e contas
- Timeout ≈ p99 da dependência + folga → §2, A1
- Pior caso das tentativas = tentativas × timeout + soma das esperas; tem de caber no prazo de quem chama → §2, A1
- Multiplicação em camadas: 3 × 3 × 3 = 27 → §3
- Espera com backoff e jitter: sorteio entre 0 e min(teto, base × 2ⁿ) → §3, A5
- Tamanho do anteparo ≈ chamadas por segundo × duração da chamada → A3
- Limites do disjuntor: taxa de falha, volume mínimo, tempo aberto → §4, A4

### Como fazer
- Tabela por dependência: timeout, retry sim/não, plano B → §5 (exercício)
- Somar o pior caso e comparar com o prazo do cliente → A1
- Separar os erros que se repetem dos que não → A2
- Descobrir se a biblioteca ou o proxy já repetem, e medir quantas chamadas saem → §9, A6

### Julgamento
- Retry numa camada só → §3
- Só repetir o que pode ser repetido sem efeito duplicado → §3, A2
- Precisa de resposta agora → chamada com timeout e disjuntor; pode esperar → fila → §7
- O plano B é decisão de produto: o que mostro no lugar? → §5
- Plano B que nunca roda apodrece → §7
- Quando o plano B não pode ser "dado velho" (preço) → teste da aula

### Crenças erradas (com o caso que refuta)
- "Timeout longo é mais seguro" → refuta: cada pedido preso segura uma linha de execução; a cascata → §1, §2
- "Retry sempre ajuda" → refuta: a tempestade de retries (aula 6.9) e os 27 chamados → §3
- "Espera fixa entre tentativas basta" → refuta: os clientes sincronizados voltando juntos → §3
- "Repetir qualquer erro" → refuta: um 400 falha igual para sempre → §9, A2
- "Uma falha já deve abrir o disjuntor" → refuta: volume mínimo, 1 de 2 às 3h → A4
- "A nota fiscal precisa estar no caminho do pedido" → refuta: fila + worker → §5
- "A biblioteca não repete; só o meu laço" → refuta: SDKs e proxies com retry embutido → §9, A6

### Casos reais
- Cascata no fluxo pedido → estoque → notificação → nota fiscal com a SEFAZ fora (cenário do especialista E1) → §1, §5
- Serviço de vídeo que troca a recomendação personalizada por populares → §5
- Google SRE (2016), cap. 21–22: limite de tentativas e orçamento de retries; AWS Builders' Library: backoff com jitter → §3, A5

### Ligações
- Vem de: aula 7.3 (dependências em série) → aula 7.3 §5; aula 6.9 (tempestade de retries, a conta 3 → 9 → 27) → aula 6.9 §4; aula 6.8 (fila e worker; quem consome é idempotente) → aula 6.8 §2, §4; aula 6.2 (p99) → aula 6.2 §3; aula 1.2 (a conta do pool) → aula 1.2
- Vai para: 7.5 (idempotência: repetir sem efeito duplicado), 7.8 (exercitar o plano B) — não cobrados aqui
- Confunde-se com: timeout × disjuntor × anteparo (três peças que se completam) → §2, §4

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar como uma dependência lenta derruba quem nem precisa dela, e diferenciar timeout, anteparo e disjuntor (§1, §2, §4)
- **O2** calcular o pior caso das tentativas contra o prazo de quem chama, e o tamanho de um anteparo (A1, A3)
- **O3** diferenciar os erros que valem retry dos que não valem (A2)
- **O4** explicar e calcular o retry certo: poucas tentativas, backoff, jitter, uma camada (§3, A5)
- **O5** interpretar e ajustar os estados de um disjuntor (§4, A4)
- **O6** decidir o plano B de cada dependência, e o que vai para uma fila (§5, §7)
- **O7** criticar "timeout longo é seguro" e "retry sempre ajuda" (§2, §3)
- **O8** encontrar e medir o retry embutido de uma biblioteca ou proxy (§9, A6)

## Banco de perguntas

**P1 · O1 · explicar · → §1, §2**
O serviço de frete de uma loja fica lento (não cai, só demora 40 s). Em minutos, até a página "minha conta", que nem usa frete, para de abrir. Explique o caminho dessa queda.
- *Gabarito:* sem timeout curto, cada pedido que chama o frete fica preso segurando memória e uma linha de execução do servidor. Os pedidos se acumulam até o servidor não ter mais onde atender ninguém, inclusive os que não precisam do frete. Os chamadores desse servidor também esperam, e a lentidão sobe a cadeia: falha em cascata.
- *Erro típico:* "o frete derrubou a página porque a página depende dele". Ela não depende; caiu porque dividia os recursos com quem dependia.

**P2 · O2 · calcular · → §2, A1**
O p99 do estoque é 250 ms, e o timeout foi posto em 400 ms. O serviço de pedido tenta até 3 vezes, com esperas de 100 ms e 200 ms entre as tentativas. O aplicativo desiste em 1 s. O desenho cabe? Se não, proponha um ajuste.
- *Gabarito:* pior caso = 3 × 400 + (100 + 200) = **1,5 s**, acima de 1 s: as últimas tentativas trabalham para quem já desistiu. Ajustes: 2 tentativas (2 × 400 + 100 = 900 ms, apertado) ou passar o prazo restante adiante e não tentar de novo quando o que sobra não comporta outra tentativa.
- *Erro típico:* somar só os timeouts (1,2 s) ou só olhar uma tentativa (400 ms < 1 s, "cabe").

**P3 · O2 · calcular · → A3**
O serviço de pedido chama o frete 80 vezes por segundo, e cada chamada dura em média 150 ms. Quantas chamadas simultâneas isso dá no normal? Que limite você põe no anteparo do frete? Se o frete travar e todas as chamadas esperarem o timeout de 2 s, quantas simultâneas seriam necessárias, e o que o anteparo faz?
- *Gabarito:* normal: 80 × 0,15 = **12** simultâneas; um limite com folga, por exemplo **20**. Travado: 80 × 2 = **160** simultâneas. O anteparo deixa só 20 presas; as outras falham na hora (e vão para o plano B), e o resto do servidor continua livre.
- *Erro típico:* pôr o limite em 160 "para caber o pior caso". Aí o anteparo não protege nada: o frete travado ocupa tudo de novo.

**P4 · O3 · diferenciar · → A2**
Para cada resposta, diga se vale tentar de novo e por quê: (a) 503; (b) 400 por campo faltando; (c) 429 com `Retry-After: 30`; (d) tempo esgotado num GET de consulta de saldo; (e) tempo esgotado num POST de pagamento sem chave de idempotência; (f) 404.
- *Gabarito:* (a) sim, é passageiro. (b) não, o pedido está errado e falhará igual. (c) sim, mas só depois de 30 s. (d) sim, consultar de novo não muda nada. (e) **não**: o pagamento pode ter sido feito e a resposta ter se perdido; repetir pode cobrar duas vezes (a próxima aula resolve). (f) não, o recurso não existe.
- *Erro típico:* repetir (e) porque "tempo esgotado é passageiro". O erro é passageiro, mas a operação não é segura de repetir.

**P5 · O4 · calcular · → A5**
Um cliente usa backoff exponencial com jitter completo: base de 200 ms, teto de 1 s, até 4 novas tentativas. Em que faixa cai cada espera?
- *Gabarito:* min(1 s, 200 ms × 2ⁿ) com n = 0, 1, 2, 3: **0–200 ms, 0–400 ms, 0–800 ms, 0–1.000 ms** (a quarta bateu no teto de 1 s, que seria 1.600 ms). Cada espera é sorteada dentro da faixa.
- *Erro típico:* responder 200, 400, 800, 1.600 ms (sem jitter e sem teto). Sem o sorteio, mil clientes esperam exatamente o mesmo tempo e voltam juntos.

**P6 · O4 · explicar · → §3**
Explique por que o backoff exponencial sozinho não basta e o jitter é necessário.
- *Gabarito:* clientes que falharam no mesmo instante, com a mesma regra de espera, voltam no mesmo instante: o backoff só adia o pico, não o espalha. O sorteio espalha as novas tentativas no tempo e transforma a onda alta numa carga mais baixa e contínua.
- *Erro típico:* "o backoff já reduz a carga". Reduz o número de tentativas por segundo de cada cliente, mas não desencontra os clientes entre si.

**P7 · O5 · interpretar · → §4, A4**
Leia o log do disjuntor do serviço de frete:
`14:00:05 fechado · falhas 11 de 20 (55%) · abre` · `14:00:05–14:00:35 aberto · 2.400 chamadas recusadas na hora` · `14:00:35 meio aberto · 1 chamada de teste · falhou · abre` · `14:01:05 meio aberto · 1 chamada de teste · ok · fecha`.
O que aconteceu, e o que os usuários viram entre 14:00:05 e 14:01:05?
- *Gabarito:* a taxa de falha passou do limite (50%) e o disjuntor abriu. Por 30 s, as chamadas falharam na hora, sem esperar o timeout, e o frete ganhou fôlego. O primeiro teste falhou (o frete ainda estava fora), e o disjuntor voltou a abrir por mais 30 s; o segundo deu certo, e ele fechou. Os usuários viram o **plano B** do frete durante um minuto (por exemplo, frete estimado ou "calcularemos no próximo passo"), não uma tela travada.
- *Erro típico:* ler as 2.400 recusas como 2.400 falhas do frete. O frete nem foi chamado; foram recusas rápidas do disjuntor.

**P8 · O5 · decidir · → A4**
Um colega configurou o disjuntor para abrir "se 50% das chamadas falharem", sem volume mínimo. Às 3h, chegam duas chamadas, uma falha, e o disjuntor abre por 60 s. O que você muda e por quê?
- *Gabarito:* exigir um volume mínimo na janela antes de avaliar a taxa (por exemplo, pelo menos 20 chamadas): 1 de 2 é ruído, não sinal. E conferir o que conta como falha: tempo esgotado e 5xx contam; um 4xx do cliente não deveria contar.
- *Erro típico:* subir o limite para 90%. Continua abrindo com 1 de 1 de madrugada, e passa a demorar demais para abrir de dia.

**P9 · O6 · decidir · → §5, §7**
Num app de delivery, a tela de finalizar pedido usa: (a) cálculo do frete; (b) validação do cupom; (c) pedido de avaliação do restaurante anterior; (d) envio do pedido ao restaurante. Para cada um, diga se fica no caminho da resposta ou vai para uma fila, e o plano B se cair.
- *Gabarito:* (a) no caminho (o total depende dele), com timeout e disjuntor; plano B: frete fixo por faixa de distância, se o negócio aceitar, ou avisar que não dá para calcular agora. (b) no caminho; plano B: seguir sem o desconto e avisar ("cupom não pôde ser validado agora"), nunca aplicar um desconto sem validar. (c) fora do caminho; plano B: simplesmente não mostrar. (d) pode ir para uma fila: o pedido é confirmado e um worker entrega ao restaurante, com quem consome aguentando a mesma mensagem duas vezes.
- *Erro típico:* pôr tudo no caminho com retry. A avaliação não tem nada a ver com finalizar o pedido e, se cair, derruba a finalização.

**P10 · O7 · refutar · → §2**
Um colega diz: "vou pôr timeout de 60 s em tudo; assim dou tempo de a dependência responder e não perco pedido". Responda.
- *Gabarito:* com 60 s, cada pedido preso segura recursos por um minuto; numa dependência lenta, o servidor esgota as linhas de execução e cai inteiro, levando junto o que nem usava a dependência. E o cliente já desistiu bem antes. O timeout se escolhe pela latência real (p99 + folga) e cabendo no prazo de quem chama.
- *Erro típico:* tratar timeout longo como "mais paciência, mais sucesso". Ele só transforma uma dependência lenta numa cascata.

**P11 · O7 · refutar · → §3; aula 6.9 §4**
"Retry só pode ajudar: se der errado, tenta de novo." Mostre quando ele piora a queda.
- *Gabarito:* retry multiplica a carga justamente quando a dependência está fraca: um serviço que estava lento recebe o dobro, o triplo, e cai de vez (tempestade de retries). Em cadeia, três camadas com três tentativas viram 27 chamadas no fim. E repetir um erro permanente (400) ou uma operação não repetível (cobrança) não ajuda nada ou causa dano.
- *Erro típico:* aceitar a frase para "poucas tentativas". Três tentativas em cada uma de três camadas já são 27.

**P12 · O8 · achar · → §9, A6**
Como você descobre se a biblioteca HTTP (ou o SDK) que o seu serviço usa já faz retry por conta própria, e como mede quantas chamadas realmente saem por pedido?
- *Gabarito:* ler a documentação do cliente na parte de "retries" e procurar na configuração do projeto por `retry`, `retries`, `max_attempts`; olhar também o proxy ou balanceador no caminho. Para medir: apontar o cliente para um servidor de teste que sempre responde 503 e contar, no log desse servidor, quantas chamadas chegaram para um pedido seu.
- *Erro típico:* confiar no próprio código ("meu laço faz 3"). Se a biblioteca também faz 3, saem 9, e só a medida mostra.

**P13 · O1 · diferenciar · → §2, §4**
Timeout, anteparo e disjuntor protegem contra dependências ruins. Qual a diferença entre os três? Dê, para cada um, a situação em que ele age.
- *Gabarito:* timeout limita **quanto tempo** uma chamada espera (age em cada chamada lenta). Anteparo limita **quantas** chamadas simultâneas uma dependência pode ocupar (age quando ela trava e as chamadas se acumulam). Disjuntor para **de chamar** uma dependência que está falhando muito e testa de tempos em tempos (age numa queda longa, evitando até a espera do timeout). Os três se completam.
- *Erro típico:* "o disjuntor substitui o timeout". O disjuntor precisa das falhas (inclusive tempos esgotados) para saber quando abrir.

**P14 · O8 · interpretar · → §9, A2, A6**
Você pediu à IA um retry para a chamada que cria a cobrança no gateway. Ela respondeu: "Envolvi a chamada num laço de 3 tentativas com backoff e jitter, repetindo em qualquer exceção. A biblioteca HTTP que você usa não tem retry embutido, então o total é 3." Aponte o que conferir antes de aceitar.
- *Gabarito:* três pontos. (1) "Qualquer exceção" repete também 400, 401, 404 e 409, que vão falhar igual: restringir aos passageiros (tempo esgotado, conexão, 502/503/504, 429 com `Retry-After`), pela lista da A2. (2) É um POST de cobrança: um tempo esgotado pode ter cobrado, e repetir sem chave de idempotência pode cobrar duas vezes. (3) A afirmação "não tem retry embutido" não se aceita de palavra: mede-se apontando o cliente para um servidor de teste que sempre responde 503 e contando as chamadas que chegam por pedido (A6).
- *Erro típico:* conferir só o backoff e o jitter, que a IA costuma acertar, e aceitar a frase sobre a biblioteca. A medida é o que vale.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P13 · O2: P2, P3 · O3: P4 · O4: P5, P6 · O5: P7, P8 · O6: P9 · O7: P10, P11 · O8: P12, P14.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P2 usa a soma de A1; P3 a conta de A3; P4 a lista de A2 (a cobrança em (e) também está na §9); P5 a fórmula de A5; P8 o volume mínimo de A4; P12 a procura e a medida de A6.
- **Todo item do mapa tem seção:** sim; as ligações para aulas posteriores não são cobradas.
- **Contagem por tipo:** explicar 2 (P1, P6) · calcular 3 (P2, P3, P5) · achar 1 (P12) · diferenciar 2 (P4, P13) · decidir 2 (P8, P9) · refutar 2 (P10, P11) · interpretar 2 (P7, P14). **Total: 14.**

## Revisão
- 2026-12-15 (revisão 2): mapa em 7 camadas; objetivos O1–O8; "Para aprofundar" novo com A1 (escolher o timeout e somar o pior caso), A2 (quais erros repetir), A3 (dimensionar o anteparo), A4 (ajustar o disjuntor), A5 (a fórmula do backoff com jitter e o orçamento de retries) e A6 (achar e medir o retry embutido: o passo 4 do exercício pedia isso sem ensinar o como). Narração sem mudança (927 palavras). Teste da aula mantido, com ponteiros. Lacunas que ficaram: o retry seguro de escrita depende da 7.5 (a aula só diz "não repita"); ferramentas específicas de disjuntor por linguagem não são citadas.
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§8), com A1–A6 narrados em TELA/NARRAÇÃO (931 palavras, ≈ 5 min 20 s); sem teto de tempo; narração total 1858 palavras (~10,6 min). Ponteiros `→ An` mantidos.
- 2026-12-15 — checagem de fatos: 1 confirmado (orçamento de retries de 10% e três tentativas por pedido), 1 corrigido na ficha (capítulo: 21, não 22), 0 sem fonte
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P14 (interpretar o retry que a IA escreveu, → §9, A2, A6). Total 14.
