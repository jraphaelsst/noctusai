# Banco de perguntas — Aula 6.4 — Escalar vertical vs horizontal

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte "#### An" da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- escalar na vertical (mais recursos na mesma máquina) → §2
- teto da maior máquina; ponto único de falha → §2
- escalar na horizontal (cópias iguais + balanceador) → §3
- balanceador de carga (estreia) e peso → §3
- pré-requisito da horizontal: servidor sem estado → §3 (aprofundado na 6.5)
- "o banco é o estado": por que copiar e dividir o banco custa → §4
- réplica de leitura, partição, *sharding* → §4; glossário
- atraso de replicação; escrita sempre no principal → A4
- recurso finito × recurso que cresce; controle de admissão; sala de espera; limite por pessoa → §5
- escalar automático e o atraso de reação → §6
- processo × núcleo → §2; A1
- família e tamanho de máquina, vCPU → A2

**2. Números e contas**
- núcleos novos só servem com processos suficientes (16 núcleos, 1 processo = vazão igual) → §2; A1
- preço por vCPU quase linear dentro da família; mês ≈ 730 h → §2; A2
- cópias necessárias = pico ÷ capacidade por cópia, +1 para a queda → aula 5.4 §4; com pesos → §3
- ritmo de liberação da sala = simultâneos ÷ tempo da compra; espera ≈ posição ÷ ritmo; tempo até esgotar = lugares ÷ ritmo → A3
- grupo de conexões multiplicado pelos processos (4 × 20 = 80) → A1; aula 6.3 §4

**3. Como fazer**
- conferir núcleos e processos (`nproc`, `top` + tecla 1, `htop`, `ps`) → A1
- ajustar processos (`--workers` no Gunicorn/Uvicorn; `cluster`/PM2 no Node) e medir de novo → A1
- comparar preço de duas máquinas na página do provedor (mesma região, mesma família, × 730) → A2
- trocar o tamanho da máquina na nuvem: minutos, com reinicialização → §2
- dar peso maior à máquina grande no balanceador → §3
- subir máquinas antes de um pico conhecido → §6

**4. Julgamento**
- vertical primeiro (KISS); a horizontal entra no teto, na queda de uma máquina e no pico curto → §2, §3
- a horizontal complementa a vertical (nó grande + cópias menores com peso) → §3
- o banco sobe a própria escada, do mais barato ao mais caro → §4
- recurso finito: controle quem entra, não escale → §5
- escalar automático não segura pico súbito; pico conhecido pede subir antes → §6
- distribuir o código (microsserviços) é outra decisão → §7

**5. Crenças erradas**
- "máquina maior sempre aumenta a vazão" — 16 núcleos com 1 processo: vazão igual → §2; A1
- "máquina grande é cara demais" — preço por vCPU quase linear na família → §2; A2
- "para escalar, quebre em microsserviços" — o monólito escala nas duas direções → §7
- "mais servidores resolvem a venda de ingressos" — os lugares não crescem → §5
- "réplica aumenta a capacidade de escrita" — toda escrita vai ao principal e a cada réplica → §4; A4
- "escalar automático cobre a abertura das vendas" — reage com minutos de atraso → §6
- "a horizontal substitui a vertical" — complementa, com peso → §3

**6. Casos reais**
- Instagram nos primeiros anos (blog de engenharia, 2011–2012): app em muitas máquinas iguais; Postgres por último, réplicas antes de particionar → §4
- pré-venda da turnê *Eras*, Ticketmaster, nov/2022: fila + cadastro prévio e mesmo assim falhas; comunicado da empresa: ~3,5 bilhões de requisições, 4× o pico anterior (comunicado de 19/11/2022, conferido) → A3

**7. Ligações**
- vem de: 6.3 (o gargalo, o halo que desce, núcleo a 100% escondido na média); 5.4 (quantas instâncias o pico pede); 0.5 (KISS); 3.1 (onde mora o estado); 6.1 (Lei de Little, usada na A3)
- vai para: 6.5 (balanceador e serviço sem estado); módulo 11 (sharding); módulo 7 (filas e limites); módulo de evolução (microsserviços)
- confunde-se com: escalar × distribuir o código; réplica × partição; partição × *sharding*; escalar automático × capacidade já pronta

**Lacunas encontradas e o que foi feito:**
- o "como conferir" processos × núcleos não estava ensinado (o teste da aula já cobrava) → A1;
- o exercício pedia comparar preços na página do provedor sem ensinar como → A2;
- a conta da sala de espera (de onde vem o "2.000 por minuto") não existia → A3, com caso real;
- "réplica para leitura" aparecia sem dizer que a escrita não melhora nem o atraso visível → A4.

## Objetivos

Ao final, o aluno consegue…
- **O1** · explicar por que se escala primeiro na vertical e o que ela custa (teto e ponto único de falha);
- **O2** · encontrar, medindo, o caso "máquina maior sem ganho" (processos × núcleos) e corrigi-lo;
- **O3** · decidir quando a horizontal entra (teto, queda, pico curto) e combiná-la com a vertical por peso;
- **O4** · explicar por que o banco é o último e ordenar os degraus da escada do banco;
- **O5** · diferenciar recurso que cresce de recurso finito e desenhar o controle de admissão, com a conta da sala de espera;
- **O6** · calcular custo por vCPU, número de cópias e divisão por peso;
- **O7** · criticar propostas comuns de escala (microsserviços, réplica para escrita, escalar automático no pico súbito).

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, com suas palavras, por que quem trabalha com isso escala primeiro na vertical. Cite duas vantagens e os dois custos que de verdade pesam.
- *Gabarito:* vantagens: nada muda no código e não aparece peça nova para operar; na nuvem a troca leva minutos (é o KISS: a solução mais simples que aguenta a carga medida). Custos: o **teto** (a maior máquina existe e a carga um dia passa dela) e continuar sendo **uma máquina só** (ponto único de falha).
- *Erro típico:* citar "fica caro" como o custo principal. Dentro de uma família, o preço por vCPU cresce quase em linha; o argumento forte é teto + ponto único de falha.

**P2 · O6 · calcular · → §2; A2**
Numa mesma família de nuvem, a máquina de 2 vCPU custa US$ 0,12 por hora e a de 8 vCPU custa US$ 0,48 por hora (valores de exemplo). Calcule o custo mensal de cada uma e o custo mensal por vCPU. O que a conta diz sobre o argumento "máquina grande é cara"?
- *Gabarito:* 0,12 × 730 ≈ US$ 87,60/mês; 0,48 × 730 ≈ US$ 350,40/mês. Por vCPU: 87,60 ÷ 2 = 43,80 e 350,40 ÷ 8 = 43,80. Igual: a máquina maior custa mais no total porque entrega mais, não por unidade. O argumento contra a vertical é o teto e o ponto único de falha.
- *Erro típico:* comparar só o total ("quatro vezes mais caro!") sem dividir pelo que cada máquina entrega.

**P3 · O2 · achar · → §2; A1; aula 6.3 §2**
Você trocou o servidor de 8 para 32 núcleos e a vazão não mudou. Diga, em ordem, onde você olha e o que procura em cada lugar.
- *Gabarito:* (1) `nproc` confirma os 32 núcleos; (2) `top` com a tecla 1 (ou `htop`) mostra cada núcleo: o sinal é um núcleo perto de 100% e os outros parados; (3) `ps` conta os processos do app; (4) a configuração do servidor de aplicação (`--workers` no Gunicorn/Uvicorn, `cluster`/PM2 no Node). Ajuste os processos, confira o grupo de conexões multiplicado e rode o teste de carga de novo.
- *Erro típico:* olhar só a CPU média da máquina, ver "8%" e concluir que sobra capacidade. A média esconde o núcleo cheio (aula 6.3).

**P4 · O2 · interpretar · → A1; aula 6.3 §2**
Depois de passar para uma máquina de 8 núcleos, você vê no `top` (com a tecla 1): `%Cpu0: 97% · %Cpu1 a %Cpu7: entre 1% e 3%`. A CPU média do painel diz 14%. O arquivo do Gunicorn tem `workers = 1`. O que esses números dizem, e qual é o próximo passo?
- *Gabarito:* um processo só está usando um núcleo, que está saturado; os outros sete não têm trabalho. A média de 14% esconde isso. Próximo passo: subir os workers (a documentação do Gunicorn sugere começar com (2 × 8) + 1 = 17 e ajustar medindo), conferir se o banco aguenta as conexões somadas e medir de novo.
- *Erro típico:* "o servidor está folgado, o problema deve ser a rede". O núcleo a 97% é o gargalo.

**P5 · O3 · decidir · → §3**
Para cada caso, diga se a horizontal entra agora ou se a vertical ainda resolve, e por quê: (a) a carga cresce uns 5% ao ano e a máquina está a 40% no pico; (b) o contrato com o cliente exige que o sistema não pare quando uma máquina sai para manutenção; (c) uma campanha de 3 horas por ano multiplica a carga por 6.
- *Gabarito:* (a) vertical ainda resolve: não há teto à vista nem exigência de ficar de pé. (b) horizontal: com uma máquina só, a manutenção derruba tudo (gatilho "não pode parar quando uma máquina cai"). (c) horizontal para o pico curto (não vale pagar a máquina enorme o ano todo), com as cópias subidas **antes** da campanha, porque o escalar automático reage com atraso (§6).
- *Erro típico:* responder "horizontal nos três, porque é mais moderno". A aula manda medir e começar pela vertical.

**P6 · O6 · calcular · → §3; aula 5.4 §4**
Sua máquina grande aguenta 1.200 pedidos por segundo; cópias menores aguentam 400 cada (medidos em teste de carga). O pico previsto é 2.400 por segundo. (a) Quantas cópias menores você soma, e com que pesos? (b) Com essa configuração, o sistema aguenta a queda de uma cópia menor? E a queda da grande?
- *Gabarito:* (a) faltam 2.400 − 1.200 = 1.200 → 3 cópias menores; pesos 3 : 1 : 1 : 1 (a grande recebe 1.200 de 2.400). (b) Caindo uma pequena: 1.200 + 800 = 2.000 < 2.400 → não aguenta; some mais uma pequena (a regra do "+1" da aula 5.4). Caindo a grande: 4 × 400 = 1.600 < 2.400 → também não. A máquina grande é a maior perda possível; para cobrir a queda dela, as cópias somadas precisam dar conta do pico sozinhas (seis pequenas, aqui).
- *Erro típico:* somar as capacidades e parar em "3.200 > 2.400, sobra". Esquece que a folga tem de valer com uma máquina a menos.

**P7 · O4 · explicar · → §4**
Por que é fácil fazer cópias do servidor do app e difícil fazer cópias do banco? Use as palavras "estado" e "escrita".
- *Gabarito:* o servidor do app não guarda nada importante: qualquer cópia atende qualquer pedido, e se uma morre outra assume. O banco **é** o estado: copiar exige levar cada escrita a todas as cópias (e a réplica fica um pouco atrás); dividir exige que cada consulta saiba em que parte o dado está, e uma operação que atravessa partes perde a transação simples.
- *Erro típico:* "porque o banco é um programa mais pesado". O problema não é o peso do programa, é o dado que precisa ficar igual em todo lugar.

**P8 · O4 · decidir · → §4; aula 3.4 §5**
O banco está a 85% de processador no pico. A consulta mais frequente é "pedidos de um cliente", e o plano dela mostra leitura da tabela inteira. Um colega propõe fazer *sharding* por cliente. Qual degrau da escada você sobe primeiro, e por quê?
- *Gabarito:* "índices e consultas": criar o índice que falta (e conferir com o plano, como na aula 3.4) custa trabalho, não muda a arquitetura e pode derrubar a carga. A escada vai do mais barato ao mais caro: máquina maior, índices e consultas, cache, réplicas, partição na mesma máquina e só no fim *sharding*, que obriga toda consulta a saber onde está o dado.
- *Erro típico:* aceitar o *sharding* porque "resolve de vez". Ele traz o custo mais alto da escada para um problema que um índice resolve.

**P9 · O7 · refutar · → §4; A4**
Um colega diz: "coloquei duas réplicas no banco, então agora ele aguenta três vezes mais escritas". Responda.
- *Gabarito:* não aguenta. As escritas continuam indo para o banco principal, e cada uma ainda é aplicada em cada réplica: o trabalho de escrita até aumenta. A réplica alivia **leituras**. E traz o atraso de replicação: quem acabou de escrever pode ler o valor antigo na réplica.
- *Erro típico:* tratar réplica como "mais um banco inteiro". Ela é cópia de leitura.

**P10 · O5 · diferenciar · → §5**
Qual a diferença entre um recurso que pode crescer e um recurso finito? Dê um exemplo de cada e diga o que fazer em cada caso.
- *Gabarito:* recurso que cresce: processador dos servidores do app, cópias atrás do balanceador; aí se escala. Recurso finito: os lugares de um show, as unidades de um produto em promoção, as mesmas linhas no banco travadas uma de cada vez; aí escalar só leva mais gente ao mesmo gargalo, e a saída é controlar quem entra (sala de espera + limite por pessoa).
- *Erro típico:* tratar o estoque como capacidade de servidor ("põe mais máquina"). Mais máquina não cria lugar.

**P11 · O5 · calcular · → A3; aula 6.1 §3**
Uma venda tem 45.000 lugares, uma por pessoa. O teste de carga mostra que a compra aguenta 10.000 pessoas comprando ao mesmo tempo, e cada compra leva 4 minutos em média (valores de exemplo). (a) Qual o ritmo de liberação da sala de espera? (b) Quanto espera quem está na posição 75.000? (c) Em quanto tempo de liberação os lugares acabam, e o que a sala deve dizer a quem está na posição 75.000?
- *Gabarito:* (a) 10.000 ÷ 4 min = 2.500 por minuto. (b) 75.000 ÷ 2.500 = 30 minutos. (c) 45.000 ÷ 2.500 = 18 minutos; quem está na posição 75.000 entra depois que os lugares provavelmente acabaram (se cada um comprar). A sala deve avisar isso cedo, em vez de deixar a pessoa esperar meia hora por nada.
- *Erro típico:* usar o número de lugares como ritmo, ou liberar "o máximo possível". O ritmo sai do que a parte escassa aguenta (Little ao contrário).

**P12 · O5 · decidir · → §5**
Na abertura da venda, você vê nos registros que 2% das contas mandam um pedido a cada meio segundo, apertando atualizar. A sala de espera já existe. O que mais você põe, e por quê?
- *Gabarito:* um **limite de pedidos por pessoa** (por conta ou por origem), que recusa com aviso quem passa do limite. Sem ele, quem aperta atualizar sem parar consome a capacidade e passa na frente de quem espera a vez; o controle de admissão só é justo com o limite junto.
- *Erro típico:* "mais servidores para aguentar os cliques". É o mesmo erro do recurso finito: escala a multidão, não o recurso.

**P13 · O7 · refutar · → §7**
Um colega diz: "para aguentar o pico do ano que vem, precisamos quebrar o sistema em microsserviços". Responda.
- *Gabarito:* escalar não pede microsserviços. Um monólito escala nas duas direções: máquina maior primeiro e, depois, várias cópias do mesmo monólito atrás de um balanceador. Distribuir o código é outra decisão, com outros motivos (equipes, ritmo de entrega), tratada no módulo de evolução.
- *Erro típico:* concordar porque "empresa grande usa microsserviços". Confunde escalar a carga com dividir o código.

**P14 · O7 · refutar · → §6**
Um colega diz: "liguei o escalar automático, então a abertura das vendas às 10h está coberta". O que está errado, e o que fazer?
- *Gabarito:* o escalar automático reage com alguns minutos de atraso: mede a carga, decide, sobe a máquina, o app inicia. Num pico que chega de uma vez às 10h, as cópias novas aparecem depois do estrago. Para um pico conhecido, suba as máquinas **antes**; e, se o recurso disputado é finito, a sala de espera continua necessária.
- *Erro típico:* tratar o escalar automático como capacidade instantânea.

**P15 · O4 · diferenciar · → §4; glossário**
Qual a diferença entre partição e *sharding*, e por que a aula põe a partição antes?
- *Gabarito:* as duas dividem uma tabela em partes. A partição faz isso **na mesma máquina** (o banco ainda é um só, a transação continua simples); o *sharding* põe cada parte **numa máquina diferente**, e aí toda consulta precisa saber onde está o dado e operações que atravessam partes perdem a transação simples. A partição vem antes porque custa menos.
- *Erro típico:* tratar os dois como sinônimos. O custo muda quando as partes saem da máquina.

**P16 · O2 · interpretar · → §9, A1**
Você vai trocar o servidor do app de 8 para 32 vCPU. A IA respondeu: "troque o tipo da instância e reinicie; nada muda no app". Você pediu o número de processos, e ela devolveu `gunicorn app:app --workers 65`. Cada processo abre um grupo de 10 conexões, e o banco aceita 100. O que você confere em cada resposta?
- *Gabarito:* "nada muda no app" é o erro de máquina maior com o mesmo número de processos: os núcleos novos ficam parados e a vazão não sobe (confira com `top`, núcleo por núcleo). O `--workers 65` segue o ponto de partida do Gunicorn, (2 × 32) + 1, mas 65 processos × 10 conexões pedem 650 conexões, e o banco aceita 100. Ajuste o grupo por processo (ou o número de processos, ou ponha um intermediário de conexões) antes de subir.
- *Erro típico:* aceitar a fórmula do Gunicorn sem fazer a conta das conexões.

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1 · O2: P3, P4, P16 · O3: P5, P6 · O4: P7, P8, P15 · O5: P10, P11, P12 · O6: P2, P6 · O7: P9, P13, P14.
- Tipo → perguntas: explicar P1, P7 · calcular P2, P6, P11 · achar P3 · diferenciar P10, P15 · decidir P5, P8, P12 · refutar P9, P13, P14 · interpretar P4, P16. Total: 16.
- Ponteiros externos: aula 6.3 §2 (média da máquina × núcleo a 100%; conferida), aula 5.4 §4 (conta de instâncias + 1; conferida), aula 3.4 §5 (medir com EXPLAIN; conferida), aula 6.1 §3 (Lei de Little ao contrário; conferida). Todos anteriores à 6.4.
- Teste da aula: mantidas as 3 perguntas do roteiro, agora com ponteiro (→ §2 + A1; → §5; → §4); equivalem a P3, P12/P10 e P7.
- Item do mapa sem seção: nenhum. Releitura como aluno: P3 e P4 dependem de A1 (comandos ensinados ali); P11 depende de A3 (a conta está ensinada, com números diferentes).

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): narração sem mudança (951 palavras antes e depois). Criado o "Para aprofundar" com A1 (processos × núcleos: `nproc`, `top` + 1, `--workers`, PM2), A2 (comparar preço na nuvem, que o exercício já pedia), A3 (a conta da sala de espera, com o caso da pré-venda da Ticketmaster, nov/2022) e A4 (réplica não aumenta escrita; atraso de replicação). Glossário com processo, vCPU, ritmo de liberação e atraso de replicação. Teste da aula com ponteiros. Nenhum erro de precisão encontrado no conteúdo existente. Lacunas que ficaram: o número do comunicado da Ticketmaster (3,5 bilhões de requisições, 4× o pico anterior) é de memória do autor, sem a página aberta nesta revisão: conferir antes de gravar (destino: revisão do dono da 6.4); a data exata das réplicas e do particionamento do Instagram não é citada, de propósito.
- 2026-12-15 ("Aprofundando"): "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (sem teto de tempo, decisão do dono); os itens A1… viraram partes `#### An` com TELA e NARRAÇÃO, sem perder conteúdo; os ponteiros `→ An` continuam valendo. Narração da aula: 1.891 palavras (Aprofundando: 940).
- 2026-12-15 — checagem de fatos: 1 confirmado (Ticketmaster, 3,5 bilhões de requisições, 4× o pico; nota interna removida), 0 corrigidos, 0 sem fonte
- 2026-12-15 (Com a IA como demonstração): a seção §9 (Com a IA) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos antigos mantidos; os ponteiros para §9 continuam valendo; +1 pergunta de interpretar a saída da IA (P16, → §9).
