# Banco de perguntas — Aula 13.2 — Fila para aliviar carga vs log de eventos

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- fila: entrega a um consumidor e apaga na confirmação → §2
- log: só acréscimos, offset, ponteiro por leitor → §3
- replay → §3, A4
- partição, grupo de consumidores, chave de partição → §3
- retenção → §3, A3
- pelo menos uma vez e consumidor idempotente → §2, §5 (vem da 6.8 §4 e 7.5)
- tópico na frente de várias filas (topologia) → §5
- publicar e esquecer (Pub/Sub simples) → §5
- fila FIFO por grupo de mensagens → §4
- mensagem envenenada e fila de mensagens mortas → A5
- LAG do grupo → A2

**2. Números e contas**
- tempo para esvaziar = mensagens ÷ (saída − chegada) → A1 (a versão sem chegada está na 6.8 §3)
- disco da retenção = eventos/s × tamanho × segundos × cópias → A3
- partições ≥ vazão desejada ÷ vazão de um consumidor → A6
- consumidores ociosos = consumidores − partições (grupo clássico) → §3

**3. Como fazer**
- ver o LAG por partição (`kafka-consumer-groups.sh --describe`) → A2
- ver mensagens prontas × não confirmadas (`rabbitmqctl list_queues`) → A2
- reprocessar: grupo novo com `earliest` ou `--reset-offsets --to-earliest` → A4
- tornar o consumidor idempotente (guardar o id do evento) → §2, §5
- escolher a chave de partição pela entidade cuja ordem importa → §3

**4. Julgamento**
- fila quando é para esquecer depois de processar; log quando é preciso lembrar e reler → §4
- começar pela fila; log quando precisar de histórico e replay (opinião) → §5
- publicar e esquecer só quando cada mensagem é o estado completo → §5
- replay seguro só para quem recalcula; efeitos externos repetem → A4
- número de partições com folga desde o início → A6

**5. Crenças erradas (e o que as refuta)**
- "o grupo de consumidores evita duplicata" → refuta: caiu antes do commit, o mesmo gol é entregue de novo (§5)
- "esse serviço de fila não serve para eventos" → refuta: é topologia; tópico na frente de várias filas (§5)
- "o log guarda para sempre" → refuta: retenção por tempo ou tamanho (§3)
- "Pub/Sub é uma fila" → refuta: assinante desligado perde a mensagem (§5)
- "vários workers mantêm a ordem" → refuta: só fila FIFO por grupo ou partição por chave (§3, §4)
- "mais consumidores sempre aceleram" → refuta: no grupo clássico, além do número de partições ficam parados (§3)
- "replay é sempre inofensivo" → refuta: consumidor que manda e-mail manda de novo (A4)

**6. Casos reais**
- e-mails de confirmação de uma loja (fila) → §2
- placar ao vivo: lances em log, gol em dobro evitado pelo consumidor → §3, §5
- The New York Times (2017): conteúdo desde 1851 num log sem expiração → A7

**7. Ligações**
- vem de: 6.8 (fila, amortecedor, Lei de Little, idempotência), 7.5 (idempotência), 11.5 (hash e resto; mudar partições), 13.1 (cópias alimentadas por mudanças)
- vai para: 13.3 (lote), 13.4 (fluxo sobre o log; atraso do consumidor), 13.5 (broker e log como degraus; fila de mensagens mortas), 13.6 (feed de mudanças com cursor)
- confunde-se com: Pub/Sub simples; partição do log × partição do banco (mesma conta, aula 11.5)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar a diferença de propósito entre fila (aliviar carga, esquecer) e log (guardar, reler).
- **O2** decidir entre fila, log e publicar e esquecer para um caso dado.
- **O3** escolher a chave de partição e calcular partições e consumidores úteis.
- **O4** calcular o tempo para esvaziar uma fila e o disco de uma retenção.
- **O5** medir o atraso de um consumidor (LAG, mensagens não confirmadas) e interpretar a saída.
- **O6** criticar o argumento de que o grupo de consumidores deduplica, e garantir idempotência (inclusive no replay).

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §2, §3**
Explique por que, depois de lida e confirmada, uma mensagem some da fila mas um evento continua no log. O que cada desenho ganha com isso?
- *Gabarito:* a fila existe para repartir trabalho: confirmada, a mensagem já cumpriu o papel e sai. O log existe para guardar a linha do tempo: cada leitor tem o próprio ponteiro, e o evento serve a vários leitores e a quem chegar depois (replay).
- *Erro típico:* "o log é uma fila que esqueceu de apagar". São propósitos diferentes, não um defeito.

**P2 · O2 · decidir · → §4, §5**
Um sistema de clínica precisa: (a) gerar o PDF da receita depois da consulta; (b) guardar todas as mudanças de status de cada exame para auditoria e para um painel que será criado no ano que vem. Fila ou log para cada um?
- *Gabarito:* (a) fila: é trabalho a fazer uma vez e esquecer. (b) log, com retenção suficiente: há vários leitores, inclusive um futuro que vai precisar de replay.
- *Erro típico:* fila para (b) "porque é mais simples". A fila apaga o que o painel futuro precisaria reler.

**P3 · O2 · decidir · → §5**
Um app mostra a cotação de uma moeda atualizada a cada segundo; cada mensagem traz o valor completo. Outro app envia avisos de "seu pedido saiu para entrega". Publicar e esquecer serve para qual?
- *Gabarito:* para a cotação: cada mensagem é o estado completo, e quem perdeu uma recebe a próxima em um segundo. Para o aviso de entrega, não: quem estava desligado perde o aviso para sempre.
- *Erro típico:* "serve para os dois, é mais leve". Ignora que o Pub/Sub simples não guarda nada para quem está desconectado.

**P4 · O3 · decidir · → §3**
Eventos de conta bancária ("depósito", "saque") vão para um log com 8 partições e chave = id da agência. Essa chave mantém a ordem dos eventos de cada conta? Qual é o problema dela, e que chave você escolhe?
- *Gabarito:* com a chave da agência, todos os eventos de uma conta caem na mesma partição, então a ordem por conta até se mantém; mas uma agência grande concentra tudo numa partição só. A chave certa é o id da conta: a entidade cuja ordem importa, e bem espalhada.
- *Erro típico:* "sem chave, para espalhar melhor". Espalha, e perde a ordem dos eventos da mesma conta (§3).

**P5 · O3 · calcular · → §3, A6**
Cada consumidor processa 250 eventos por segundo. O pico esperado é 3.000 eventos por segundo. Quantas partições, no mínimo? Se o time puser 20 consumidores no grupo clássico com esse mínimo, quantos ficam parados?
- *Gabarito:* 3.000 ÷ 250 = 12 partições, no mínimo (com folga, 16 ou mais). Com 12 partições e 20 consumidores, 8 ficam parados.
- *Erro típico:* "20 consumidores = 20 × 250 = 5.000 por segundo". No grupo clássico, o paralelismo é limitado pelo número de partições.

**P6 · O4 · calcular · → A1**
Uma fila tem 54 mil mensagens. Os workers tiram 150 por segundo e continuam chegando 60 por segundo. Em quanto tempo ela esvazia? E se a chegada subir para 160 por segundo?
- *Gabarito:* 54.000 ÷ (150 − 60) = 600 s = 10 min. Com chegada de 160 > 150, a fila nunca esvazia: cresce 10 por segundo; é preciso mais workers.
- *Erro típico:* 54.000 ÷ 150 = 6 min. Ignora o que continua chegando.

**P7 · O4 · calcular · → A3**
Um tópico recebe 200 eventos por segundo, de 2 KB cada, guardados em 3 cópias. Quanto disco ocupa uma retenção de 14 dias (≈ 1,21 milhão de segundos)?
- *Gabarito:* 200 × 2 KB = 400 KB/s; × 1.209.600 s ≈ 484 GB; × 3 ≈ 1,45 TB.
- *Erro típico:* esquecer as cópias e responder ~484 GB. A replicação multiplica o disco.

**P8 · O5 · achar · → A2**
Você quer saber se o grupo `faturamento` está ficando para trás no Kafka, e em qual partição. Que comando roda e qual coluna lê?
- *Gabarito:* `kafka-consumer-groups.sh --bootstrap-server <endereço> --describe --group faturamento`; a coluna `LAG` de cada partição (`LOG-END-OFFSET − CURRENT-OFFSET`).
- *Erro típico:* olhar a CPU dos consumidores. CPU baixa não diz que estão em dia (6.8 §3).

**P9 · O5 · interpretar · → A2**
Saída do `--describe`: partição 0, LAG 12; partição 1, LAG 9; partição 2, LAG 48.300 e crescendo; partição 3, LAG 15. O que provavelmente aconteceu e o que você investiga?
- *Gabarito:* só a partição 2 está atrasada: ou o consumidor dela travou (por exemplo, numa mensagem envenenada que não deixa o ponteiro andar, A5), ou uma chave muito movimentada cai nela. Investigar o consumidor daquela partição e o evento no offset em que ela parou.
- *Erro típico:* "pôr mais consumidores no grupo". Cada partição tem um só consumidor; mais membros não destravam a partição 2.

**P10 · O5 · interpretar · → A2**
`rabbitmqctl list_queues` mostra para a fila `notas`: `messages_ready 3`, `messages_unacknowledged 950`, com 10 workers. O que isso sugere?
- *Gabarito:* quase nada espera; quase tudo foi entregue e não foi confirmado. Os workers estão lentos ou travados no meio do trabalho (por exemplo, esperando um serviço externo), segurando muitas mensagens cada.
- *Erro típico:* "a fila está vazia, tudo certo". Ler só `messages_ready` esconde o trabalho preso.

**P11 · O6 · refutar · → §5**
Um colega diz: "não precisamos de checagem de duplicata, o grupo de consumidores do Kafka garante que cada evento é processado uma vez". Responda.
- *Gabarito:* o grupo distribui o trabalho, não deduplica. Se o consumidor aplica o evento e cai antes de confirmar o offset, o próximo recebe o mesmo evento. Quem evita o efeito em dobro é o consumidor, guardando o id do evento aplicado.
- *Erro típico:* aceitar porque "cada partição tem um só consumidor". Um só de cada vez, mas o substituto relê o que não foi confirmado.

**P12 · O6 · decidir · → A4**
Você corrigiu um bug e quer reprocessar 3 meses de eventos de pedido. Do mesmo grupo consomem: o atualizador da tabela de vendas e o envio de e-mail "pedido confirmado". O que você faz?
- *Gabarito:* não volta o ponteiro do grupo que manda e-mail. Cria um grupo novo só para o recálculo (ou separa o consumidor de e-mail), começando do início; o e-mail fica de fora, ou é idempotente pelo id do evento.
- *Erro típico:* `--reset-offsets --to-earliest` no grupo inteiro. Três meses de e-mails saem de novo.

**P13 · O1 · refutar · → §3**
"Usamos Kafka, então podemos reprocessar qualquer coisa desde o começo do sistema." Responda.
- *Gabarito:* o replay só alcança o que a retenção guarda; com retenção padrão de dias, o "começo" sumiu. Reter tudo é decisão explícita, com custo de disco (A3).
- *Erro típico:* tratar log como sinônimo de "para sempre".

**P14 · O2 · diferenciar · → §4, §5**
Qual a diferença entre ter uma fila só com 5 workers e ter um tópico com 5 filas penduradas, uma por serviço?
- *Gabarito:* na fila única, cada mensagem vai para um dos 5 workers: divide trabalho. No tópico com 5 filas, cada mensagem é copiada para as 5 filas e cada serviço recebe a sua: avisa vários interessados.
- *Erro típico:* "é a mesma coisa, 5 consumidores nos dois". Um reparte, o outro copia.

**P15 · O6 · interpretar · → §7, §2**
O consumidor gerado pela IA faz: (1) recebe a mensagem; (2) confirma; (3) grava no banco. O que acontece se ele cair entre (2) e (3), e como corrigir?
- *Gabarito:* a mensagem já foi confirmada e sai da fila; a gravação nunca acontece: perda. A ordem certa é processar e só então confirmar, com checagem de id para a reentrega.
- *Erro típico:* "não tem problema, a fila entrega de novo". Depois da confirmação, não entrega.

**P16 · O6 · interpretar · → §7, A5**
No consumidor que a IA escreveu: `enable.auto.commit=true`; a repetição é detectada comparando a hora e o conteúdo da mensagem; e todo erro de processamento cai num `retry` sem limite. Aponte os três problemas e a correção de cada um.
- *Gabarito:* (1) a confirmação automática pode marcar a mensagem antes de o trabalho terminar: se o consumidor cai, ela se perde; confirme depois do trabalho (§7). (2) hora e conteúdo não identificam o evento: dois eventos iguais podem ser legítimos e uma reentrega pode vir com hora diferente; guarde o id do evento (§7, §5). (3) retry sem limite transforma uma mensagem malformada em mensagem envenenada, que trava a partição; conte as tentativas e desvie para a fila de mensagens mortas (A5).
- *Erro típico:* achar que a confirmação automática "garante que nada se perde". Ela garante o contrário quando confirma cedo.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P13 · O2: P2, P3, P14 · O3: P4, P5 · O4: P6, P7 · O5: P8, P9, P10 · O6: P11, P12, P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** comandos e colunas em A2; reset de ponteiro e grupo novo em A4; contas em A1, A3, A6; mensagem envenenada (citada no gabarito de P9) em A5.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 3 (P5, P6, P7) · achar 1 (P8) · diferenciar 1 (P14) · decidir 4 (P2, P3, P4, P12) · refutar 2 (P11, P13) · interpretar 4 (P9, P10, P15, P16). **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 15 perguntas. "Para aprofundar" novo: A1 (esvaziar a fila com chegada), A2 (LAG no Kafka e mensagens não confirmadas no RabbitMQ), A3 (custo da retenção), A4 (replay e efeitos externos), A5 (mensagem envenenada), A6 (mudar partições; quantas partições), A7 (caso The New York Times, 2017). Glossário: LAG e mensagem envenenada. Teste com ponteiros. Narração inalterada (857 palavras). Nenhum erro de precisão encontrado.
- **Lacunas que ficaram:** caso NYT conferido em 2026-12-15 (fonte na ficha); a semântica "exatamente uma vez" do Kafka (transações) não é ensinada e não é cobrada.
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1742 palavras, 885 delas na seção nova.
- **2026-12-15 — checagem de fatos:** 3 confirmados (2017, conteúdo desde 1851 retido sem prazo, consumidor novo lendo desde o início; e a configuração de uma partição, só na nota interna), 0 corrigidos, 0 sem fonte.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §7 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P16 acrescentada (interpretar a saída da IA, → §7, A5); total 16. Ponteiros `→ §7` existentes continuam válidos. Narração: 1.933 palavras (260 no Com a IA, antes 69).
