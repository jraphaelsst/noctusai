# Aula 14.2 — Elasticidade e auto-scaling

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Duração-alvo | ~10,1 min de narração (≈ 1.772 palavras a ~175 palavras/min, das quais 752 na seção "Aprofundando" e 238 na seção "Com a IA"), sem teto de tempo, mais as pausas de interação |
| Objetivo | Ao final, o aluno paga pelo pico só enquanto ele dura: configura mínimo, máximo e métrica-alvo de um grupo com auto-scaling, sabe que a escala automática tem atraso e combina pré-escala agendada, margem e fila para os picos que chegam de uma vez. |
| Pré-requisito | Aulas 6.4 (escalar na vertical e na horizontal) e 6.5 (serviço sem estado) · Aula 14.1 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V32` [26:31–28:01] (elasticidade com mínimo 2 e máximo 7, alarme no máximo, pagar pelo uso) · E1, vídeo `E1:V21` [12:30–15:00] (na Black Friday o auto-scaling não responde a tempo; escalar tudo por causa de um serviço) · S3 L05 1:12:00–1:14:00 (insight I2-45: base, pico e margem) · docs da AWS EC2 Auto Scaling (políticas por métrica-alvo, agendada e preditiva; aquecimento da instância) · docs equivalentes do Google Cloud (grupos gerenciados de instâncias) e do Azure (conjuntos de escala) · docs da AWS EC2 Auto Scaling (métricas de *target tracking*: CPU, *ALBRequestCountPerTarget*, fila por instância; *cooldown* e redução mais lenta) · checagem de fatos 2026-12-15: *deregistration delay* padrão de 300 s: https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-target-group-attributes.html · `terminationGracePeriodSeconds` padrão de 30 s, TERM e depois KILL: https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/ · `stopTimeout` padrão de 30 s no ECS: https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definition_parameters.html; todos lido 2026-12-15 |
| Aplicação de referência | e-commerce na Black Friday, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): métrica do gargalo (CPU × pedidos por servidor × fila por worker); encolher mais devagar; conta de horas de máquina (elástico ≈ um terço do fixo); bloco novo "Com a IA"; teste 1 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 15 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A5 (número de servidores e a conta proporcional da métrica-alvo, o máximo que o banco aguenta em conexões, pré-escala agendada em UTC e a ação de volta, encerramento gracioso com `SIGTERM` e espera do balanceador, ler o gráfico desejado × em serviço); §5 corrigida: "dez máquinas ligadas sem tráfego" → "cinco" (o exemplo é mínimo 2, máximo 7); ponteiros no teste; narração com a mesma contagem de palavras · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 6. Aprofundando (≈ 4 min 20 s)

**TELA:** o grupo de servidores da seção 2 volta, com o mínimo, o máximo e a métrica-alvo. Cinco etiquetas se acendem: "A1 quantos servidores", "A2 o banco aguenta?", "A3 pré-escala", "A4 encerramento gracioso", "A5 o gráfico da sanfona".

**NARRAÇÃO:**
Até aqui, o básico: o grupo cresce e encolhe sozinho, com mínimo, máximo e uma métrica-alvo. Agora, de onde vêm esses números, o que o máximo faz com o banco, e como ligar e desligar servidores sem perder pedidos.

#### A1 — De onde vem o número de servidores

**TELA:** um teste de carga (aula 5.4): a carga sobe em degraus contra um servidor só; o mostrador de CPU chega ao alvo e o p95 ainda está dentro do combinado em "120 pedidos/s" (valor de exemplo). Depois, a conta: `servidores = carga ÷ capacidade por servidor, arredondado para cima` → "dia normal: 400 ÷ 120 = 3,3 → 4" · "pico: 1.300 ÷ 120 = 10,8 → 11".

**NARRAÇÃO:**
A conta da seção cinco usa dois números medidos.
A carga, em pedidos por segundo, que você estimou no módulo cinco.
E a capacidade de **um** servidor. Ela vem de um teste de carga, como na aula cinco ponto quatro: você aumenta a carga aos poucos e anota quantos pedidos por segundo um servidor aguenta com a CPU no alvo e o p noventa e cinco dentro do combinado.
Daí: servidores, igual à carga dividida pela capacidade por servidor. Arredondado para cima.
Exemplo: cada servidor aguenta cento e vinte pedidos por segundo. Num dia normal de quatrocentos, dá três vírgula três: quatro servidores. No pico de mil e trezentos, dá dez vírgula oito: onze servidores.

**TELA:** a política por métrica-alvo fazendo a mesma conta: "4 servidores · CPU média 75% · alvo 50%" → `4 × 75 ÷ 50 = 6 servidores`. Uma régua de CPU de 0 a 100% mostra a faixa entre o alvo (50%) e o limite como "folga que segura a carga enquanto os novos ligam"; uma marca em 90% aparece riscada.

**NARRAÇÃO:**
A política por métrica-alvo faz uma conta parecida sozinha, de forma mais ou menos proporcional. Se quatro servidores estão com CPU média de setenta e cinco por cento e o alvo é cinquenta, ela busca quatro vezes setenta e cinco, dividido por cinquenta: seis servidores.
E é por isso que o alvo não é noventa por cento. O que sobra entre o alvo e o limite é a folga que segura a carga enquanto os servidores novos ligam.

#### A2 — O máximo que o banco aguenta

**TELA:** onze servidores, cada um com dois processos, cada processo com um grupo de 10 conexões, todas as linhas convergindo para o Banco de dados. A conta: `servidores × processos × conexões por grupo = 11 × 2 × 10 = 220`. No banco, o resultado de `SHOW max_connections;` → `100`. O banco ganha o halo de alerta e a mensagem `sorry, too many clients already`. Depois, três saídas em cartões: "máximo menor", "grupos menores", "intermediário que reparte conexões (PgBouncer)"; e um quarto, pequeno: "reserve conexões para administração e workers".

**NARRAÇÃO:**
Agora, o que o máximo do grupo faz com o banco.
Cada servidor abre um grupo de conexões com o banco. O tamanho fica na configuração da biblioteca, como na aula seis ponto um.
No máximo do grupo, o total é: servidores, vezes processos por servidor, vezes conexões por grupo. Até onze servidores, cada um com dois processos, e grupo de dez conexões: duzentas e vinte conexões.
Se o banco aceita cem, e você confere isso com o comando da aula seis ponto três, o máximo do auto-scaling derruba o banco exatamente no pico. Com o erro "clientes demais".
As saídas: um máximo menor. Grupos menores por servidor. Ou um intermediário que reparte poucas conexões reais entre muitos clientes; no Postgres, o PgBouncer, por exemplo.
E reserve algumas conexões para administração e para os workers.

#### A3 — A pré-escala agendada, na prática

**TELA:** o comando:
```
aws autoscaling put-scheduled-update-group-action \
  --auto-scaling-group-name loja-api --scheduled-action-name bf-2026 \
  --start-time 2026-11-27T22:30:00Z --min-size 11
```
O `22:30:00Z` é destacado e traduzido ao lado: "22:30 UTC = 19:30 em São Paulo · meia hora antes da abertura das 20h" (aula 13.3, A2). O `--min-size 11` é circulado. Depois, uma segunda ação agendada aparece, "devolver o mínimo ao normal"; sem ela, um contador de custo de "11 servidores" corre sem parar.

**NARRAÇÃO:**
Na AWS, a pré-escala é uma ação agendada no grupo.
Leia o comando assim: às vinte e duas e trinta **em UTC**, que são dezenove e trinta em São Paulo, meia hora antes da abertura das vinte horas, o mínimo do grupo passa a onze.
Repare no fuso: o horário vai em UTC, como você viu na aula treze ponto três.
E depois do pico, uma segunda ação devolve o mínimo ao normal. Esquecer essa segunda ação é pagar onze servidores até alguém notar.

**TELA:** dois calendários. Num, uma onda que se repete "todo dia às 12h", com a escala preditiva subindo antes dela ✓. No outro, um pico único, "promoção nova", sem histórico; a escala preditiva não reage, e o cartão "pré-escala agendada" aparece no lugar. No canto, "Google Cloud: agendamento no grupo gerenciado · Azure: agendamento no conjunto de escala".

**NARRAÇÃO:**
No Google Cloud e no Azure existem as mesmas ideias, com agendamentos nos grupos de máquinas.
Há também a escala **preditiva**, que aprende o padrão dos dias anteriores e sobe antes. Ela serve para picos que se repetem, todo dia ao meio-dia, por exemplo. Não serve para um evento único, como uma promoção nova: ela não tem de onde aprender.

#### A4 — O encerramento gracioso, peça por peça

**TELA:** um servidor marcado para sair, com três passos numerados acendendo em ordem: "1. o balanceador para de mandar pedidos novos (*deregistration delay*, padrão 300 s na AWS)" → "2. os pedidos em andamento terminam" → "3. o processo é encerrado". No passo 3, dois sinais: `SIGTERM` ("termine") e, depois do prazo (30 s, padrão comum no ECS e no Kubernetes), `SIGKILL` ("morra agora"). Ao lado, um worker de fila recebe o `SIGTERM`, recusa mensagem nova, termina a atual e sai.

**NARRAÇÃO:**
Quando o grupo decide remover um servidor, três coisas precisam acontecer, em ordem.
Um: o balanceador para de mandar pedidos novos para ele. Na AWS, esse passo tem um tempo de espera configurável, que por padrão é de trezentos segundos.
Dois: os pedidos em andamento terminam.
Três: só então o processo é encerrado. A plataforma manda ao processo um sinal que quer dizer "termine". Se ele não sair dentro do prazo, manda outro que quer dizer "morra agora". Em contêineres, esse prazo costuma ser de trinta segundos.
O seu código precisa tratar o primeiro sinal: parar de aceitar trabalho novo, terminar o que começou, e sair.
Um worker de fila faz o mesmo: não pega mensagem nova e termina a atual. Se não terminar, a mensagem volta para a fila, como na aula treze ponto dois.

#### A5 — Ler o gráfico da sanfona

**TELA:** um painel do grupo com três linhas: "métrica (CPU)", "servidores desejados" e "servidores em serviço". A métrica passa do alvo; "desejados" sobe logo; "em serviço" sobe só depois. A distância horizontal entre a métrica cruzar o alvo e "em serviço" subir é medida: "atraso real = 6 min" (valor de exemplo), com as partes "perceber + ligar + aquecer". Embaixo, um degrau de tráfego "× 3 em 30 s" ultrapassa a escala; o cartão "pré-escala obrigatória" aparece. Por fim, "desejados" encosta no máximo e fica lá: um sino de alarme toca.

**NARRAÇÃO:**
Por fim, como ler o painel do grupo. Três linhas contam a história: a métrica, o número de servidores **desejado** e o número **em serviço**.
A distância, no tempo, entre a métrica passar do alvo e "em serviço" subir, é o atraso real da sua escala: perceber, ligar, aquecer.
Meça isso num teste, antes do evento. Se o atraso é de seis minutos, e um degrau leva o tráfego ao triplo em trinta segundos, o auto-scaling sozinho não serve. A pré-escala é obrigatória.
E se "desejado" encosta no máximo e fica lá, o grupo está no teto. É a hora de o alarme chamar alguém.

### 7. Com a IA (≈ 1 min 20 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (o assistente de exemplo do curso; vale qualquer um), com o selo "a IA executa, você julga". O pedido: "Minha API passa a maior parte do tempo esperando o banco. Configure o auto-scaling: mínimo, máximo e métrica-alvo. A Black Friday abre às 20h." A resposta (exemplo plausível): "mínimo 2, máximo 7, CPU média em 50%. O auto-scaling absorve a Black Friday automaticamente." Cartão "confira": "mínimo, máximo e alvo ✓" · "CPU para uma API que espera o banco ✗ → pedidos por servidor (§2)" · "absorve o degrau sozinho ✗ → pré-escala, margem e fila (§3)".

**NARRAÇÃO:**
Agora, a aula inteira com um assistente de IA. No curso, o Claude Code serve de exemplo; vale qualquer um. A regra não muda: a IA executa, você julga.
Primeiro, o básico. Peça as três peças da sanfona para uma API que passa o tempo esperando o banco, com a Black Friday abrindo às oito da noite.
A resposta tem a forma certa: um mínimo, um máximo e uma métrica-alvo.
Confira duas escolhas. A métrica: CPU, por hábito. Uma API que espera o banco fica sobrecarregada com a CPU baixa; a métrica do gargalo, para ela, é pedidos por servidor, e não a CPU só por hábito.
E a promessa: "o auto-scaling absorve a Black Friday". Para um degrau, ele chega atrasado. Pré-escala, margem e fila.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Números medidos: um servidor aguenta 120 pedidos por s no alvo; dia normal 400; pico 1.300; 2 processos por servidor e grupo de 10 conexões; o banco aceita 100 conexões. Gere a configuração e a pré-escala para as 20h de São Paulo." A resposta traz "mínimo 4, máximo 11 ✓ (A1)". Três marcas se acendem: "11 × 2 × 10 = 220 conexões > 100 ✗ (A2)"; a ação agendada `19:30` sem fuso e sem a ação de volta: "✗ o horário vai em UTC (22:30) e falta devolver o mínimo (A3)"; nenhum tratamento do sinal de desligar: "encerramento gracioso? ✗ (A4)".

**NARRAÇÃO:**
Agora, aprofundando. Dê os números medidos e peça a configuração e a pré-escala.
A conta dos servidores, ela costuma acertar: quatro no dia normal, onze no pico. Confira com a A1.
Depois, confira o que costuma faltar.
Um máximo que o banco aguenta em conexões. Onze servidores, vezes dois processos, vezes dez conexões, dão duzentas e vinte, num banco que aceita cem.
O encerramento gracioso: o servidor que recebe o aviso de desligar para de aceitar pedidos novos e termina os que já começou.
E, na pré-escala, o fuso do horário e a segunda ação, a que devolve o mínimo depois do pico. Sem ela, você paga onze servidores até alguém notar.

### 8. Fechamento (≈ 15 s)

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
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para calcular quantas conexões o seu banco recebe com o máximo de servidores. Confira a conta você mesmo (a fórmula está em A2 da seção "Aprofundando") e compare com o limite de conexões do seu banco (`SHOW max_connections;`, aula 6.3).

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
