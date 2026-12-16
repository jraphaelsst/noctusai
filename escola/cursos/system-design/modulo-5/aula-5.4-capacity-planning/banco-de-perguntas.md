# Banco de perguntas — Aula 5.4 — Capacity planning

> Documentação interna. Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha 5.4 da `GRADE.md` ("calcular RPS, concorrência, utilização, saturação e quantas instâncias o pico pede") e com a ficha do módulo 5. Ponteiros: `§n` = seção do roteiro; `An` = parte rotulada da seção narrada "Aprofundando" do roteiro; `aula 1.2 §5` = aula anterior.

## Mapa do assunto

### 1. Conceitos
- capacity planning → §2, glossário
- vazão, concorrência, utilização, saturação, taxa de erro (os cinco números) → §2
- lei de Little (em andamento = vazão × tempo) → §2, A2
- curva utilização × tempo de resposta; teto de utilização → §3
- teste de carga; medir no teto, com p99 e erro → §4, A1
- instância de folga (+1) → §4
- amplificação; retentativa → §4, §6, A3
- sala de espera (controle de admissão) → §6, A2
- usuário virtual (VU); vazão útil → A1, A3

### 2. Números e contas
- 6.000 por minuto = 100 por segundo → §2
- concorrência = vazão × tempo (100 × 0,5 = 50; 3.000 × 0,2 = 600) → §2, §4
- utilização = usado ÷ total (1 GB de 2 GB = 50%) → §2
- vazão útil = vazão × (1 − erro) → §2, A3
- modelo simples de fila: 50% → 2×, 90% → 10× o tempo de serviço (intuição) → §3
- instâncias = arredonda para cima (pico ÷ capacidade no teto) + 1 → §4, A3
- amplificação: compras × chamadas por compra (3.000 × 5 = 15.000) → §4, A3
- retentativas: tentativas elevado a camadas acima do fundo (3³ = 27); tentativa × nova tentativa ("tenta de novo 3 vezes" = 4 tentativas → 4³ = 64) → §6, A3
- taxa de admissão = em andamento ÷ tempo (2.000 ÷ 4 min = 500/min) → §6, A2
- conexões no banco = instâncias × pool (somar as cópias) → A2, aula 1.2 §5

### 3. Como fazer
- escrever e rodar um teste de carga em degraus (k6), pedindo p95/p99 → A1
- olhar o processador durante o teste (`top`, `docker stats`) → A1
- ler vazão, p99 e taxa de erro na saída → A1
- achar a vazão no teto numa tabela de degraus → A1
- montar a tabela de capacidade por serviço → A3, §8

### 4. Julgamento
- não planejar para 100%: teto de 60–70% para o pico dentro do pico → §3
- a capacidade vale para a versão testada; código mudou, refaça o teste → §5, A1
- folga custa dinheiro fora do pico → §5
- aumentar só a porta de entrada empurra a pressão para trás → §6
- retentativa numa camada só → §6, A3
- quando o pico passa de qualquer conta razoável: controlar a entrada (sala de espera) → §6
- testar em ambiente parecido, não em produção sem combinar → A1

### 5. Crenças erradas (com o caso que refuta)
- "sobe 10 instâncias" sem conta → §1
- "divida pelo máximo que a máquina aguenta" → §3, A1 (no degrau de 100 VUs a vazão quase não sobe e o p99 dispara)
- "1.000/s com metade falhando é capacidade de 1.000" → §2
- "aumentar a porta de entrada resolve o pico" → §6 (100 mil viram meio milhão atrás)
- "retentativa sempre ajuda" → §6 (27 chamadas sobre quem já sofre)
- "o checkout precisa de 9, então todo serviço precisa de 9" → §4, A3
- "mais instâncias na frente é sempre seguro" → A2 (9 × 20 = 180 conexões contra limite de 100 no banco)

### 6. Casos reais
- checkout de Black Friday (valores de exemplo) → §4
- serviço de pedidos que chama 4 ou 5 serviços (100 mil → meio milhão) → §6
- sala de espera de venda de ingressos (prática do setor; taxa calculada por nós) → §6

### 7. Ligações
- vem de: aula 1.2 §5 (a conta do pool é a lei de Little), aula 5.2 (p99), aula 5.3 (o parâmetro que manda)
- vai para: 5.5 (o pico antes de medir), 5.7 (custo da folga), 6.3 (gargalo e saturação), 6.4 (vertical × horizontal, controle de admissão), 6.9 e 7.4 (tempestade de retentativas, backoff)
- confunde-se com: vazão × concorrência ("100 mil ao mesmo tempo" × "100 mil por segundo") → §2; utilização × saturação → §2

### Lacunas que ficaram
- Nenhum caso real datado de queda por amplificação ou retentativas: fica para a 6.9 e a 7.4, que tratam o tema.
- A saída do k6 é mostrada em formato simplificado; nomes das métricas (`http_reqs`, `http_req_duration`, `http_req_failed`) e a opção `--summary-trend-stats` conferidos na documentação atual do k6 (2026-12-15): `--summary-trend-stats` tem padrão `avg,min,med,max,p(90),p(95)` (sem p99); o resumo atual sai agrupado por seções (HTTP, EXECUTION, NETWORK), e o formato `legacy` saiu na v2.0.0; a TELA segue "simplificada".

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar os cinco números (vazão, concorrência, utilização, saturação, taxa de erro) e diferenciá-los;
- **O2** calcular a concorrência e a taxa de admissão pela lei de Little;
- **O3** calcular quantas instâncias o pico pede, com capacidade medida no teto e uma de folga;
- **O4** encontrar a vazão no teto lendo um teste de carga (vazão, p99, erro, processador);
- **O5** calcular a amplificação e o efeito das retentativas, serviço por serviço;
- **O6** decidir entre mais instâncias, limite de retentativa e controle de entrada, e criticar um plano sem conta.

## Banco de perguntas

**P1 · O1 · diferenciar · → §2**
Qual a diferença entre vazão e concorrência? Dê um exemplo em que a vazão é a mesma e a concorrência é diferente.
- *Gabarito:* vazão = quantas chegam por segundo; concorrência = quantas estão em andamento no mesmo instante. Com 200/s, se cada uma leva 0,1 s há 20 em andamento; se leva 2 s, há 400. Mesma vazão, concorrência 20 vezes maior.
- *Erro típico:* tratar "100 mil ao mesmo tempo" e "100 mil por segundo" como a mesma coisa. Só são iguais se cada requisição levar exatamente 1 s.

**P2 · O1 · diferenciar · → §2**
Utilização e saturação: qual a diferença? Por que um recurso pode estar com utilização "só" de 85% e já mostrar saturação?
- *Gabarito:* utilização = quanto do recurso está ocupado; saturação = trabalho esperando porque o recurso está cheio. A carga varia de instante a instante: com média de 85%, há momentos em 100%, e aí a fila se forma (§3).
- *Erro típico:* "saturação só começa em 100%". A média esconde os instantes cheios.

**P3 · O2 · calcular · → §2**
Uma API recebe 9.000 requisições por minuto; cada uma leva 0,4 s. Quantas em andamento ao mesmo tempo?
- *Gabarito:* 9.000 ÷ 60 = 150/s; 150 × 0,4 = **60 em andamento**.
- *Erro típico:* multiplicar 9.000 × 0,4 = 3.600, sem passar o minuto para segundo. As unidades de vazão e tempo precisam bater.

**P4 · O2 · calcular · → §6, A2**
Uma loja vai abrir a venda de um tênis raro com sala de espera. O checkout aguenta 1.200 compras em andamento, e uma compra leva, em média, 3 minutos. Quantas pessoas por minuto a sala deve admitir?
- *Gabarito:* vazão = em andamento ÷ tempo = 1.200 ÷ 3 = **400 por minuto**.
- *Erro típico:* multiplicar (1.200 × 3 = 3.600 por minuto). Na sala de espera, a conta de Little é usada ao contrário.

**P5 · O3 · calcular · → §4, A3**
Pico de 7.000 req/s. O teste de carga mostra que uma instância aguenta 600 req/s com processador a 65%, p99 dentro da meta e erro abaixo de 0,1%. Quantas instâncias, com uma de folga?
- *Gabarito:* 7.000 ÷ 600 = 11,7 → **12**; + 1 = **13**.
- *Erro típico:* arredondar para baixo (11) ou esquecer a folga (12). Com 11, a conta não fecha; com 12, a queda de uma instância derruba o pico.

**P6 · O3 · decidir · → §3, A1**
Duas medidas da mesma instância: (a) 900 req/s com processador a 97% e p99 de 2,5 s; (b) 620 req/s com processador a 66% e p99 de 280 ms (meta: 400 ms). Qual entra na conta de instâncias, e por quê?
- *Gabarito:* **(b)**. É a vazão no teto, com o p99 dentro da meta. Em (a) a máquina está perto do máximo, a fila já cresceu e o p99 estourou; qualquer variação derruba.
- *Erro típico:* usar (a) "porque gasta menos máquinas". Planejar no máximo é planejar para o tempo de resposta disparar.

**P7 · O4 · interpretar · → A1**
Resultado de um teste em degraus (meta: p99 até 500 ms, erro abaixo de 0,1%):

| VUs | vazão | p99 | erro | processador |
|---|---|---|---|---|
| 30 | 250/s | 210 ms | 0% | 40% |
| 60 | 470/s | 380 ms | 0,02% | 69% |
| 90 | 520/s | 1.400 ms | 0,8% | 95% |
| 120 | 515/s | 3.100 ms | 4% | 99% |

Qual vazão você usa como capacidade da instância? O que as duas últimas linhas mostram?
- *Gabarito:* **~470/s** (último degrau com p99, erro e processador dentro). As duas últimas linhas mostram a saturação: mais VUs não trazem mais vazão (520 → 515), só mais tempo de resposta e erro. É a curva do §3.
- *Erro típico:* usar 520/s, "o maior número da coluna". Nesse ponto o p99 já está quase 3 vezes acima da meta.

**P8 · O4 · achar · → A1**
Você rodou um teste com k6 e quer saber três coisas: a vazão, o p99 e a taxa de erro. Em que linhas da saída olha, e o que precisa ter pedido ao rodar para ver o p99? Onde olha o processador?
- *Gabarito:* vazão em `http_reqs` (o número por segundo); tempo em `http_req_duration` (p99 só aparece se rodar com `--summary-trend-stats` incluindo `p(99)`); erro em `http_req_failed`. O processador não está no k6: olhe noutra janela com `top` ou `docker stats` durante o teste.
- *Erro típico:* procurar o uso de processador na saída do k6. O k6 mede do lado de quem pede; o processador é medido na máquina testada.

**P9 · O5 · calcular · → §4, A3**
Pico de 2.000 pedidos/s. Cada pedido chama: estoque 2 vezes, pagamento 1 vez, notificação 3 vezes. Quantas chamadas por segundo recebe cada serviço, e quantas no total?
- *Gabarito:* estoque 4.000/s; pagamento 2.000/s; notificação 6.000/s; total **12.000 chamadas internas/s**.
- *Erro típico:* dar a todos os serviços a vazão de entrada (2.000/s). Cada serviço recebe pedidos × chamadas por pedido.

**P10 · O5 · calcular · → §6, A3**
Uma cadeia tem 4 camadas acima do serviço do fundo, e cada uma faz até 2 tentativas (a primeira e mais uma). No pior caso, quantas chamadas chegam ao serviço do fundo por um único pedido? E se só a primeira camada tentar de novo?
- *Gabarito:* 2 × 2 × 2 × 2 = **16**. Com retentativa só numa camada: **2**.
- *Erro típico:* somar (2 + 2 + 2 + 2 = 8). As tentativas se multiplicam, porque cada tentativa de cima dispara todas as de baixo. Outro erro: contar o serviço do fundo como camada (2⁵ = 32); ele só recebe, não tenta.

**P11 · O6 · decidir · → §6, A2**
O plano para o pico é subir o checkout de 9 para 18 instâncias. Cada instância tem pool de 10 conexões com o banco, que aceita no máximo 150 conexões. O que acontece, e o que você propõe?
- *Gabarito:* 18 × 10 = 180 conexões > 150: o banco recusa conexões no pico (a conta do pool da aula 1.2 §5, somando as cópias). Proponha: diminuir o pool por instância (refazendo a conta de Little do pool), um intermediário de conexões, ou não dobrar a porta sem dobrar o que está atrás.
- *Erro típico:* "mais instâncias, mais capacidade". Empurra a pressão para o banco.

**P12 · O6 · decidir · → §6**
A venda de ingressos de um show espera 2 milhões de pessoas no primeiro minuto. A conta diz que seriam necessárias 400 instâncias e um banco que não existe. O que você faz?
- *Gabarito:* controla a entrada: sala de espera que admite lotes na taxa que o checkout aguenta (lei de Little). O pico passou de qualquer conta razoável; o sistema serve o recurso escasso em fila, em vez de tentar atender todos de uma vez.
- *Erro típico:* tentar subir as 400 instâncias. O banco atrás e os assentos limitados continuam sendo o limite.

**P13 · O6 · refutar · → §6, A3**
Um colega diz: "se o pagamento falhar, cada camada tenta de novo três vezes; assim a compra quase nunca se perde". Responda.
- *Gabarito:* "tenta de novo três vezes" = 4 tentativas (a primeira e mais três). Com três camadas fazendo isso acima do pagamento, ele pode receber até 4 × 4 × 4 = **64** chamadas por compra, justamente quando já está sofrendo; a retentativa vira carga e piora a queda. A regra é tentar de novo numa camada só, e contar essas tentativas na capacidade.
- *Erro típico (no cálculo):* responder 27, tratando "tenta de novo 3 vezes" como "até 3 tentativas" (A3).
- *Erro típico:* aceitar porque "tentar de novo aumenta a chance de dar certo". Aumenta para um pedido, mas multiplica a carga de todos.

**P14 · O1 · refutar · → §2, A3**
Um relatório diz: "a instância aguentou 1.200 req/s no teste". Na mesma página, a taxa de erro é 40%. Qual capacidade você anota, e por quê?
- *Gabarito:* vazão útil = 1.200 × (1 − 0,40) = **720/s**, e mesmo assim não serve: com 40% de erro a instância já passou do teto. Refaça o teste e use o degrau com erro abaixo do combinado.
- *Erro típico:* anotar 1.200. Requisição que falha não é capacidade.

**P15 · O6 · interpretar · → §8, §4**
A IA respondeu: "Pico de 4.000 req/s; cada instância aguenta até 800 req/s; logo, 5 instâncias bastam." Aponte o que falta, nos dois erros que a aula mandou conferir.
- *Gabarito:* (1) dividiu pelo **máximo** ("aguenta até"), sem teto de utilização nem p99, e sem a instância de folga; (2) parou na porta de entrada, sem amplificação nem retentativas nos serviços de trás e no banco. Peça a tabela por serviço (A3), com a capacidade medida no teto.
- *Erro típico:* conferir só a divisão (4.000 ÷ 800 = 5 está certa). A conta está certa; os números que entraram nela não.

**P16 · O1 · explicar · → §3**
Explique por que o tempo de resposta não cresce "em linha reta" com a utilização, e o que isso tem a ver com o teto de 60–70%.
- *Gabarito:* perto do máximo, qualquer variação de chegada forma fila, e quem chega espera os que estão na frente. No modelo simples, a 50% de uso cada pedido leva o dobro do tempo de serviço; a 90%, dez vezes. O teto deixa folga para o pico dentro do pico, antes da curva subir.
- *Erro típico:* "dobrar a carga dobra o tempo". A curva é quase plana no começo e dispara no fim.

**P17 · O4 · interpretar · → §8**
A IA leu o teste de carga (meta: p99 até 400 ms, erro abaixo de 0,1%) e respondeu: "No degrau de 100 VUs a vazão foi 450/s, com p99 de 1.900 ms e 2% de erro; no de 50 VUs, 390/s, p99 de 300 ms, 0% de erro. Capacidade: 450/s. Para 3.000/s no pico: 3.000 ÷ 450 ≈ 7 instâncias." Corrija.
- *Gabarito:* a capacidade é a do último degrau em que tudo estava dentro: 390/s (no de 100 VUs, p99 e erro estouraram). 3.000 ÷ 390 ≈ 7,7 → 8, mais 1 de folga = 9 instâncias. A IA errou o degrau, arredondou para baixo e esqueceu a folga.
- *Erro típico:* só somar a instância de folga e manter os 450/s. O degrau errado já põe o sistema fora da meta no pico.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P2, P14, P16 · O2: P3, P4 · O3: P5, P6 · O4: P7, P8, P17 · O5: P9, P10 · O6: P11, P12, P13, P15.
- **Contagem por tipo:** explicar 1 (P16) · calcular 5 (P3, P4, P5, P9, P10) · achar 1 (P8) · diferenciar 2 (P1, P2) · decidir 3 (P6, P11, P12) · refutar 2 (P13, P14) · interpretar 3 (P7, P15, P17). **Total: 17.**
- **Ponteiros:** §2–§8, A1–A3 e `aula 1.2 §5` (anterior); nenhum para aula posterior.
- **Números das perguntas ≠ exemplos:** todos diferentes dos da aula (3.000/s, 400/s, 2.000 em andamento, 4 min, 3³).
- **Releitura como aluno:** P8 depende de A1 (nomes das linhas e a opção do p99); P11 depende do limite do banco, que vem no enunciado, e da conta do pool da aula 1.2 §5.
- **Teste da aula (roteiro):** mantidas as 3 perguntas (calcular · decidir · explicar), com ponteiros §2, §3/§4 e §4/§6.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa do assunto em 7 camadas; objetivos O1–O6; banco de 16 perguntas com os 7 tipos. "Para aprofundar": A1 (teste de carga com k6 em degraus; ler vazão, p99 e erro; processador com `top`/`docker stats`; achar a vazão no teto numa tabela), A2 (lei de Little no serviço, no pool do banco — ligada à aula 1.2 §5 — e na sala de espera), A3 (tabela por serviço; vazão útil; amplificação; retentativas *t*^*c*). O exercício (passo 3) pedia um teste de carga sem ensinar a rodar e ler: agora aponta para A1. Glossário: usuário virtual, vazão útil. Narração 805 → 811 palavras (só a frase das tentativas no §6). Contas existentes conferidas (Little, 3³ = 27, 2.000 ÷ 4 = 500/min, modelo M/M/1): nenhum erro de precisão. Pendente: conferir o formato da saída do k6 na versão em uso. Ajuste pedido pelo orquestrador (alinhamento com a 6.9): §6 e A3 dizem o que é camada (quem chama e tenta; o fundo não conta) e que "até 3 tentativas" inclui a primeira; P10 e P13 reescritas (P13 agora cobra 4³ = 64).
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- 2026-12-15 — checagem de fatos: 3 confirmados (k6: p99 fora do resumo padrão, nomes das três métricas, `stages`), 0 corrigidos, 0 sem fonte; nota sobre o formato novo do resumo (seções; `legacy` removido na v2.0.0)
- **2026-12-15 (ordem nova da aula):** o Com a IA (§8) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §8 continuam válidos. Pergunta nova P17 (interpretar a saída da IA no IA2, → §8). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
