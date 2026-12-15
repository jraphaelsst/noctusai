# Aula 14.2 — Elasticidade e auto-scaling

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Duração-alvo | ~4,8 min de narração (≈ 845 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno paga pelo pico só enquanto ele dura: configura mínimo, máximo e métrica-alvo de um grupo com auto-scaling, sabe que a escala automática tem atraso e combina pré-escala agendada, margem e fila para os picos que chegam de uma vez. |
| Pré-requisito | Aulas 6.4 (escalar na vertical e na horizontal) e 6.5 (serviço sem estado) · Aula 14.1 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V32` [26:31–28:01] (elasticidade com mínimo 2 e máximo 7, alarme no máximo, pagar pelo uso) · E1, vídeo `E1:V21` [12:30–15:00] (na Black Friday o auto-scaling não responde a tempo; escalar tudo por causa de um serviço) · S3 L05 1:12:00–1:14:00 (insight I2-45: base, pico e margem) · docs da AWS EC2 Auto Scaling (políticas por métrica-alvo, agendada e preditiva; aquecimento da instância) · docs equivalentes do Google Cloud (grupos gerenciados de instâncias) e do Azure (conjuntos de escala) · docs da AWS EC2 Auto Scaling (métricas de *target tracking*: CPU, *ALBRequestCountPerTarget*, fila por instância; *cooldown* e redução mais lenta) |
| Aplicação de referência | e-commerce na Black Friday, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (15 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): métrica do gargalo (CPU × pedidos por servidor × fila por worker); encolher mais devagar; conta de horas de máquina (elástico ≈ um terço do fixo); bloco novo "Com a IA"; teste 1 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 15 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A5 (número de servidores e a conta proporcional da métrica-alvo, o máximo que o banco aguenta em conexões, pré-escala agendada em UTC e a ação de volta, encerramento gracioso com `SIGTERM` e espera do balanceador, ler o gráfico desejado × em serviço); §5 corrigida: "dez máquinas ligadas sem tráfego" → "cinco" (o exemplo é mínimo 2, máximo 7); ponteiros no teste; narração com a mesma contagem de palavras |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um gráfico de tráfego de um ano inteiro, quase plano, com um pico estreito e altíssimo no fim de novembro, rotulado "Black Friday". Uma faixa horizontal no topo do pico, com o rótulo "capacidade para o pico, paga o ano todo", fica na cor de alerta.

**NARRAÇÃO:**
Uma loja on-line recebe, na Black Friday, dez vezes o tráfego de um dia normal. Por algumas horas.
Se você dimensiona os servidores para o pico, paga por eles o ano inteiro, parados.
Se dimensiona para o dia normal, a loja cai justo no dia que mais vende.

### 2. O conceito: a sanfona (≈ 1 min 35 s)

**TELA:** um **Balanceador** na frente de uma fileira de tiles **Servidor (API)**. A fileira se abre e se fecha como uma sanfona entre duas marcas: "mínimo: 2" e "máximo: 7" (valores de exemplo). Acima, um medidor "CPU média" com uma linha-alvo em "50%". Quando o medidor passa da linha, um tile novo entra apagado e acende; quando cai, um tile sai. Depois, três cartões "que métrica usar?": "API que calcula → CPU" · "API que espera o banco → pedidos por servidor" · "worker de fila → mensagens na fila por worker".

**NARRAÇÃO:**
**Elasticidade** é a capacidade de acompanhar a carga: cresce quando a carga sobe e encolhe quando ela desce. Na nuvem, o mecanismo se chama **auto-scaling**, escala automática.
Você cria um grupo de servidores iguais atrás de um balanceador e define três coisas.
Um **mínimo**: quantos ficam ligados sempre, mesmo de madrugada.
Um **máximo**: o teto, para a conta não explodir.
E uma **métrica-alvo**: por exemplo, manter a CPU média perto de cinquenta por cento. Se passa, o grupo adiciona servidores. Se cai, remove.
A métrica certa é a do gargalo. CPU serve para a API que calcula. Uma API que passa o tempo esperando o banco fica sobrecarregada com a CPU baixa: para ela, use pedidos por servidor. E, para workers de fila, o número de mensagens esperando por worker.
Isso só funciona com servidores **sem estado**, como vimos no módulo seis. Qualquer cópia atende qualquer pedido, então criar e apagar cópias não perde nada.
E repare: o banco de dados não entra nessa sanfona do mesmo jeito. Ele é a peça com estado, e escala por outros caminhos, que o módulo onze mostra.

### 3. Exemplo real: a Black Friday e o atraso (≈ 1 min 20 s)

**TELA:** uma linha do tempo com etiquetas de horário. "20:00:00" o tráfego salta de uma vez. "20:01" a métrica percebe. "20:02" o pedido de servidor novo. "20:05" o servidor ainda está ligando e aquecendo (valores de exemplo). Entre 20:00 e 20:05, pedidos caem na cor de alerta com a marca ✗ "timeout". Depois, a mesma linha com a frota já grande às "19:30", rotulada "pré-escala agendada", e nenhum ✗.

**NARRAÇÃO:**
Agora o detalhe que separa a teoria da prática, e que você viu na aula cinco ponto sete: **o auto-scaling tem atraso**, de minutos.
Às oito da noite, a promoção abre e o tráfego sobe em segundos. Até a métrica perceber e o servidor novo ligar e aquecer, quem chegou primeiro toma erro.
O auto-scaling é ótimo para **rampas**: o tráfego que sobe ao longo da manhã. Para um **degrau**, que sobe de uma vez, ele chega atrasado.
A solução tem três partes.
Para pico **conhecido**, como a Black Friday, vale a regra da cinco ponto sete: agende o aumento **antes do pico**. É a **pré-escala agendada**: suba o mínimo meia hora antes.
Mantenha uma **margem**: o mínimo do dia do evento já aguenta o primeiro impacto.
E o trabalho que pode esperar vai para uma **fila**. O pedido é aceito na hora, e o processamento pesado acontece no ritmo que os servidores aguentam.

### 4. O que você abre mão (≈ 55 s)

**TELA:** o quadro do clone com o halo de gargalo saindo dos servidores (agora sete) e pulando para o **Banco de dados**. Depois, uma conta de nuvem crescendo sem parar com o rótulo "sem máximo" e um tile genérico de robô mandando pedidos.

**NARRAÇÃO:**
A sanfona tem custos.
Primeiro, ela move o gargalo. Sete servidores abrem sete vezes mais conexões no mesmo banco. Antes de liberar o máximo, confira se o banco e os serviços de terceiros aguentam.
Segundo, sem um máximo, um robô ou um bug que gera tráfego falso vira conta. O máximo protege o seu bolso, e um alarme ao chegar nele chama uma pessoa.
Terceiro, encolher também é perigoso: um servidor desligado no meio de um pedido derruba esse pedido. Os servidores precisam terminar o que estão fazendo antes de sair. E encolha mais devagar do que cresce, com uma janela de espera; senão, a cada oscilação da métrica, o grupo liga e desliga máquinas à toa.

### 5. Da prática (≈ 1 min 35 s)

**TELA:** à esquerda, a sanfona com "mínimo 2, máximo 7" e um sino de alarme no máximo. À direita, uma arquitetura com cinco serviços em cadeia; só o primeiro recebe o pico, mas todos os cinco ganham cópias, na cor de alerta. No fim, uma conta em duas barras: "7 servidores o mês todo: 7 × 730 h = 5.110 h" e "2 fixos + 5 por 30 h de pico: 1.460 + 150 = 1.610 h", com o rótulo "menos de um terço" (valores de exemplo; capacidade por servidor medida em teste de carga: 150 pedidos/s com CPU em 50%).

**NARRAÇÃO:**
A sanfona com números redondos (valores de exemplo): dois servidores no dia a dia, até sete no pico, e um alarme quando bate no sete, para alguém intervir. E não esqueça o motivo econômico: você para de pagar por cinco máquinas ligadas sem tráfego.
Faça essa conta com números medidos. Se o teste de carga mostra que um servidor atende cento e cinquenta pedidos por segundo com a CPU em cinquenta por cento, e o dia normal tem trezentos, o mínimo é dois. Um pico de mil pedidos por segundo pede sete. Sete servidores ligados o mês inteiro são umas cinco mil e cem horas de máquina. Dois fixos, mais cinco durante umas trinta horas de pico no mês, dão cerca de mil e seiscentas. Menos de um terço da conta, com a mesma capacidade no pico.
Em outro vídeo, ele vai além e diz que na Black Friday o auto-scaling nunca responde a tempo, e que escalar na horizontal só adia o problema. O atraso é real, e foi o que vimos. Mas a conclusão precisa de um ajuste: escalar na horizontal continua sendo a base. O que falta é combinar com pré-escala, margem e fila.
E o caso dele tem uma segunda lição: um único serviço recebia o pico, mas, como todos estavam presos numa cadeia de chamadas síncronas, foi preciso escalar todos. **Quando um pico obriga a escalar tudo, o problema é o acoplamento, não a capacidade.**

### 6. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA": "configuração do auto-scaling a partir dos meus números medidos". Ao lado, um cartão "confira", com três itens: "máximo que o banco aguenta em conexões?" · "métrica do gargalo, não CPU por hábito?" · "encerramento gracioso: para de aceitar e termina o que começou?".

**NARRAÇÃO:**
Com a IA, peça a configuração do auto-scaling a partir dos seus números medidos. E confira três coisas que costumam faltar.
Um máximo que o banco aguenta em conexões.
A métrica do gargalo, e não a CPU só por hábito.
E o encerramento gracioso: o servidor que recebe o aviso de desligar para de aceitar pedidos novos e termina os que já começou.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o auto-scaling cobre as rampas. Para o degrau, pré-escale, mantenha margem e ponha na fila o que pode esperar.
Na próxima aula: quando nem o servidor vale a pena manter ligado, e a peça certa é uma função.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O worker que consome a fila de pedidos está com a CPU em 15%, mas a fila cresce sem parar, e o auto-scaling configurado por CPU não age. Por quê, e o que você configura no lugar? (→ §2)
2. A promoção abre às 20h e o tráfego sobe dez vezes em segundos. Por que o auto-scaling sozinho não resolve, e o que você faz? (→ §3, A3)
3. Por que definir um máximo, mesmo sabendo que o pico pode passar dele? (→ §4, A2)

<details><summary>Respostas</summary>

1. Porque o gargalo do worker não é a CPU: ele passa o tempo esperando (banco, serviço externo), então a métrica nunca passa do alvo. A métrica certa é a do gargalo: mensagens na fila por worker. E o grupo continua precisando de mínimo, máximo (que o banco aguente) e encerramento gracioso (§2, §4).
2. Porque a escala tem atraso: perceber a métrica e ligar e aquecer servidores leva minutos. Para pico conhecido, pré-escala agendada; margem no mínimo; e o trabalho que pode esperar vai para uma fila (§3; a ação agendada em A3).
3. Para que um robô, um bug ou um ataque não vire uma conta sem limite, e para não afogar o banco e os serviços de terceiros. Um alarme no máximo chama uma pessoa para decidir (§4; a conta de conexões em A2).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use o seu projeto-espinha (ou a loja do aluno) e a estimativa de carga que você fez no Módulo 5.

1. Escreva o **mínimo**, o **máximo** e a **métrica-alvo** do grupo de servidores da sua API. Justifique cada número com a sua estimativa (carga normal, pico e fator de pico).
2. O seu projeto tem algum pico **conhecido** (horário de almoço, fim do mês, abertura de inscrições)? Escreva a regra de pré-escala agendada.
3. Liste o que pode ir para uma fila no momento do pico, e o que precisa responder na hora.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para calcular quantas conexões o seu banco recebe com o máximo de servidores. Confira a conta você mesmo (a fórmula está em A2 do "Para aprofundar") e compare com o limite de conexões do seu banco (`SHOW max_connections;`, aula 6.3).

## Frase-resumo

> **O auto-scaling cobre as rampas. Para o degrau, pré-escale, mantenha margem e ponha na fila o que pode esperar.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Elasticidade | a capacidade de acompanhar a carga, crescendo e encolhendo |
| Auto-scaling (escala automática) | mecanismo que adiciona e remove servidores de um grupo conforme uma métrica |
| Mínimo e máximo | quantos servidores ficam sempre ligados e o teto que o grupo pode atingir |
| Métrica-alvo | o valor que o grupo tenta manter (ex.: CPU média em 50%) |
| Pré-escala agendada | aumentar a capacidade antes de um pico conhecido, por horário |
| Aquecimento (*warm-up*) | o tempo que um servidor novo leva até atender bem |
| Rampa × degrau | carga que sobe aos poucos × carga que sobe de uma vez |
| Encerramento gracioso | o servidor termina os pedidos em andamento antes de ser desligado |
| Janela de espera para encolher | tempo que o grupo espera antes de remover servidores, para não ligar e desligar a cada oscilação |
| Hora de máquina | uma máquina ligada por uma hora; um mês tem cerca de 730 |
| Ação agendada | regra do grupo que muda o mínimo (ou o máximo) num horário marcado; é a pré-escala, e precisa de uma segunda ação para voltar (A3) |
| `SIGTERM` | sinal que pede ao processo para terminar; o código para de aceitar trabalho e termina o que começou antes de sair (A4) |

## Para aprofundar (leitura, fora do vídeo)

> Leitura para depois do vídeo. Cada item ensina algo que o teste, o exercício e o banco de perguntas podem cobrar.

**A1 · De onde vem o número de servidores.** A conta da §5 tem dois números medidos: a carga (pedidos por segundo, do Módulo 5) e a capacidade de **um** servidor na métrica-alvo, medida num teste de carga (aula 5.4): você aumenta a carga aos poucos e anota quantos pedidos por segundo um servidor aguenta com a CPU (ou a métrica do gargalo) no alvo e o p95 dentro do combinado. Daí: `servidores = carga ÷ capacidade por servidor`, arredondado para cima. Exemplo: capacidade de 120 pedidos/s; dia normal de 400 → 400 ÷ 120 = 3,3 → **4**; pico de 1.300 → 10,8 → **11**.
A política por métrica-alvo faz uma conta parecida sozinha, de forma aproximadamente proporcional: se 4 servidores estão com CPU média de 75% e o alvo é 50%, ela busca 4 × 75 ÷ 50 = 6 servidores. Por isso o alvo não é 90%: o que sobra entre o alvo e o limite é a folga que segura a carga enquanto os servidores novos ligam.

**A2 · O máximo que o banco aguenta.** Cada servidor abre um grupo de conexões com o banco (o tamanho fica na configuração da biblioteca, aula 6.1). O total no máximo do grupo é `servidores × processos por servidor × conexões por grupo`. Exemplo: até 11 servidores, cada um com 2 processos e grupo de 10 conexões: 11 × 2 × 10 = 220 conexões. Se o banco aceita 100 (`SHOW max_connections;`, aula 6.3), o máximo do auto-scaling derruba o banco no pico com o erro `sorry, too many clients already`. Saídas: um máximo menor, grupos menores por servidor, ou um intermediário que reparte poucas conexões reais entre muitos clientes (no PostgreSQL, o PgBouncer, por exemplo). Reserve algumas conexões para administração e para os workers.

**A3 · A pré-escala agendada, na prática.** Na AWS, a pré-escala é uma ação agendada no grupo:
```
aws autoscaling put-scheduled-update-group-action \
  --auto-scaling-group-name loja-api --scheduled-action-name bf-2026 \
  --start-time 2026-11-27T22:30:00Z --min-size 11
```
Leia: às 22:30 **em UTC** (19:30 em São Paulo, meia hora antes da abertura das 20h) o mínimo do grupo passa a 11. Repare no fuso: o horário vai em UTC (aula 13.3, A2). Depois do pico, uma segunda ação devolve o mínimo ao normal; esquecer essa segunda ação é pagar 11 servidores até alguém notar. No Google Cloud e no Azure existem as mesmas ideias (agendamentos no grupo gerenciado e no conjunto de escala). Há também a escala **preditiva**, que aprende o padrão dos dias anteriores e sobe antes; ela serve para picos que se repetem (todo dia às 12h), não para um evento único como uma promoção nova.

**A4 · O encerramento gracioso, peça por peça.** Quando o grupo decide remover um servidor, três coisas precisam acontecer em ordem: (1) o balanceador para de mandar pedidos novos para ele; (2) os pedidos em andamento terminam; (3) só então o processo é encerrado. No balanceador da AWS, o passo 1 tem um tempo de espera configurável, o *deregistration delay* (padrão de 300 s). No passo 3, a plataforma manda ao processo o sinal `SIGTERM` ("termine") e, se ele não sair dentro do prazo, o `SIGKILL` ("morra agora"); em contêineres, o prazo padrão costuma ser 30 s (no ECS e no Kubernetes). O seu código precisa tratar o `SIGTERM`: parar de aceitar trabalho novo, terminar o que começou e sair. Um worker de fila faz o mesmo: não pega mensagem nova e termina a atual (se não terminar, a mensagem volta para a fila, aula 13.2).

**A5 · Ler o gráfico da sanfona.** Num painel do grupo, três linhas contam a história: a métrica (CPU ou pedidos por servidor), o número de servidores **desejado** e o número **em serviço**. A distância, no tempo, entre a métrica passar do alvo e "em serviço" subir é o atraso real da sua escala (percepção + ligar + aquecer). Meça isso num teste antes do evento: se o atraso é de 6 minutos e um degrau leva o tráfego ao triplo em 30 segundos, o auto-scaling sozinho não serve, e a pré-escala é obrigatória. Se "desejado" encosta no máximo e fica lá, o grupo está no teto: é a hora do alarme chamar alguém.
