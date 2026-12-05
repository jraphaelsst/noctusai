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
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): métrica do gargalo (CPU × pedidos por servidor × fila por worker); encolher mais devagar; conta de horas de máquina (elástico ≈ um terço do fixo); bloco novo "Com a IA"; teste 1 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) |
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
A sanfona com números redondos (valores de exemplo): dois servidores no dia a dia, até sete no pico, e um alarme quando bate no sete, para alguém intervir. E não esqueça o motivo econômico: você para de pagar por dez máquinas ligadas sem tráfego.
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

1. O worker que consome a fila de pedidos está com a CPU em 15%, mas a fila cresce sem parar, e o auto-scaling configurado por CPU não age. Por quê, e o que você configura no lugar?
2. A promoção abre às 20h e o tráfego sobe dez vezes em segundos. Por que o auto-scaling sozinho não resolve, e o que você faz?
3. Por que definir um máximo, mesmo sabendo que o pico pode passar dele?

<details><summary>Respostas</summary>

1. Porque o gargalo do worker não é a CPU: ele passa o tempo esperando (banco, serviço externo), então a métrica nunca passa do alvo. A métrica certa é a do gargalo: mensagens na fila por worker. E o grupo continua precisando de mínimo, máximo (que o banco aguente) e encerramento gracioso.
2. Porque a escala tem atraso: perceber a métrica e ligar e aquecer servidores leva minutos. Para pico conhecido, pré-escala agendada; margem no mínimo; e o trabalho que pode esperar vai para uma fila.
3. Para que um robô, um bug ou um ataque não vire uma conta sem limite, e para não afogar o banco e os serviços de terceiros. Um alarme no máximo chama uma pessoa para decidir.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use o seu projeto-espinha (ou a loja do aluno) e a estimativa de carga que você fez no Módulo 5.

1. Escreva o **mínimo**, o **máximo** e a **métrica-alvo** do grupo de servidores da sua API. Justifique cada número com a sua estimativa (carga normal, pico e fator de pico).
2. O seu projeto tem algum pico **conhecido** (horário de almoço, fim do mês, abertura de inscrições)? Escreva a regra de pré-escala agendada.
3. Liste o que pode ir para uma fila no momento do pico, e o que precisa responder na hora.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para calcular quantas conexões o seu banco recebe com o máximo de servidores. Confira a conta você mesmo e compare com o limite de conexões do seu banco.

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
