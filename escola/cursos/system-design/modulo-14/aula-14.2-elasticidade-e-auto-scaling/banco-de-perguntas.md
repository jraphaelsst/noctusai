# Banco de perguntas — Aula 14.2 — Elasticidade e auto-scaling

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- elasticidade; auto-scaling; grupo atrás do balanceador → §2
- mínimo, máximo, métrica-alvo → §2
- métrica do gargalo: CPU × pedidos por servidor × mensagens por worker → §2
- só funciona com servidor sem estado; o banco não entra na sanfona → §2 (vem da 6.5; módulo 11)
- rampa × degrau; atraso da escala (perceber, ligar, aquecer) → §3
- pré-escala agendada, margem, fila → §3, A3
- custos: move o gargalo, máximo protege o bolso, encolher com cuidado → §4
- encerramento gracioso → §4, A4
- escala preditiva → A3
- pico que obriga a escalar tudo = acoplamento → §5

**2. Números e contas**
- servidores = carga ÷ capacidade por servidor (para cima) → §5, A1
- conta proporcional da métrica-alvo (atual × métrica ÷ alvo) → A1
- horas de máquina: fixo × 730 + extras × horas de pico → §5
- conexões no máximo = servidores × processos × grupo → A2

**3. Como fazer**
- medir a capacidade de um servidor (teste de carga) → A1; aula 5.4 A1
- conferir o limite do banco (`SHOW max_connections;`) → A2; aula 6.3
- criar a ação agendada (e a de volta), com horário em UTC → A3
- tratar `SIGTERM`; espera do balanceador → A4
- ler o gráfico métrica × desejado × em serviço → A5

**4. Julgamento**
- auto-scaling para rampa; degrau conhecido pede pré-escala → §3
- alvo com folga (não 90%) → A1
- encolher mais devagar que cresce → §4
- preditiva para picos que se repetem, não para evento único → A3
- máximo que o banco aguenta; alarme no máximo → §4, A2

**5. Crenças erradas (e o que as refuta)**
- "CPU é sempre a métrica" → refuta: worker esperando o banco com CPU em 15% e fila crescendo (§2)
- "auto-scaling resolve a Black Friday" → refuta: atraso de minutos num degrau de segundos (§3)
- "escalar na horizontal só adia" → refuta: é a base; falta combinar com pré-escala, margem e fila (§5)
- "mais servidores sempre ajudam" → refuta: sete servidores abrem sete vezes mais conexões no mesmo banco (§4, A2)
- "sem máximo é mais seguro para o cliente" → refuta: robô ou bug vira conta (§4)
- "pré-escala é só subir; depois volta sozinho" → refuta: sem a ação de volta, paga-se o pico até alguém notar (A3)

**6. Casos reais**
- Black Friday: degrau às 20h → §3
- sanfona 2–7 e a conta de horas de máquina (menos de um terço) → §5
- cadeia síncrona que obrigou a escalar todos os serviços → §5

**7. Ligações**
- vem de: 5.4 (teste de carga), 5.7 (pré-escala para pico conhecido; atraso), 6.1 (grupo de conexões), 6.3 (`max_connections`), 6.4 e 6.5 (horizontal, sem estado), 6.8 (fila como amortecedor; profundidade como sinal), 13.2 (mensagem volta à fila), 13.3 (UTC), 14.1 (730 h)
- vai para: 14.3 (função: escala até zero), 14.5 (acoplamento entre serviços)
- confunde-se com: elasticidade × escalabilidade (6.4); auto-scaling do servidor × escalar o banco (módulo 11)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar mínimo, máximo e métrica-alvo e escolher a métrica do gargalo.
- **O2** calcular mínimo e máximo a partir de números medidos, e a economia em horas de máquina.
- **O3** decidir quando o auto-scaling basta e quando é preciso pré-escala, margem e fila.
- **O4** calcular e limitar o efeito do máximo no banco (conexões).
- **O5** encontrar e configurar as peças práticas: ação agendada (e a de volta), encerramento gracioso, gráfico do grupo.
- **O6** criticar argumentos e configurações (CPU por hábito, "escalar só adia", sem máximo).

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §2**
Explique para que serve cada um dos três números de um grupo com auto-scaling (mínimo, máximo, métrica-alvo).
- *Gabarito:* mínimo: o que fica ligado sempre, para aguentar o normal e o primeiro impacto. Máximo: o teto, que protege a conta e as dependências (banco). Métrica-alvo: o valor que o grupo tenta manter, adicionando ou removendo servidores.
- *Erro típico:* tratar o máximo como "quanto o pico vai chegar". É um limite de proteção, com alarme.

**P2 · O1 · decidir · → §2**
Três grupos: (a) API que redimensiona imagens; (b) API que consulta o banco e um serviço de frete externo; (c) workers que enviam notificações de uma fila. Que métrica-alvo para cada?
- *Gabarito:* (a) CPU: o trabalho é calcular. (b) pedidos por servidor: o servidor passa o tempo esperando, a CPU fica baixa. (c) mensagens na fila por worker.
- *Erro típico:* CPU para os três. Em (b) e (c) a CPU fica baixa enquanto a carga explode.

**P3 · O2 · calcular · → A1**
Um servidor aguenta 180 pedidos/s com o p95 dentro do combinado e a CPU no alvo. O dia normal tem 500 pedidos/s e o pico chega a 2.000. Qual o mínimo e o máximo?
- *Gabarito:* 500 ÷ 180 = 2,8 → 3; 2.000 ÷ 180 = 11,1 → 12. Mínimo 3, máximo 12 (se o banco aguentar, A2).
- *Erro típico:* arredondar para baixo (2 e 11). O servidor que falta é justamente o que deixa o p95 estourar.

**P4 · O2 · calcular · → §5**
Mínimo 3 o mês inteiro, mais 9 servidores durante 40 horas de pico no mês. Quantas horas de máquina, e quanto isso é do que custaria deixar 12 ligados o mês todo?
- *Gabarito:* 3 × 730 = 2.190 + 9 × 40 = 360 → 2.550 h. Fixo: 12 × 730 = 8.760 h. 2.550 ÷ 8.760 ≈ 29%.
- *Erro típico:* esquecer o mínimo e somar só o pico.

**P5 · O2 · calcular · → A1**
O grupo tem 6 servidores com CPU média de 80% e o alvo é 50%. Quantos servidores a política busca, aproximadamente?
- *Gabarito:* 6 × 80 ÷ 50 = 9,6 → cerca de 10.
- *Erro típico:* somar um de cada vez ("vai para 7"). A política por métrica-alvo busca a proporção.

**P6 · O3 · decidir · → §3**
Um app de ingressos abre a venda de um show às 10h; o tráfego vai de 200 para 6.000 pedidos/s em segundos. O auto-scaling leva 5 minutos para pôr servidores em serviço. O que você faz?
- *Gabarito:* pré-escala agendada antes das 10h (pico conhecido), margem no mínimo do dia para o primeiro impacto e fila (ou sala de espera) para o que pode esperar. O auto-scaling fica para o que vier depois.
- *Erro típico:* baixar o alvo de CPU "para reagir antes". O atraso de ligar e aquecer continua; num degrau de segundos, não adianta.

**P7 · O3 · diferenciar · → §3**
Diferencie rampa e degrau e diga para qual o auto-scaling sozinho serve.
- *Gabarito:* rampa: carga que sobe aos poucos (manhã, ao longo de uma hora); degrau: sobe de uma vez (abertura de promoção). O auto-scaling acompanha a rampa; no degrau chega atrasado.
- *Erro típico:* achar que é questão do tamanho do pico. É a velocidade da subida comparada ao atraso da escala.

**P8 · O4 · calcular · → A2; aula 6.3**
Máximo de 15 servidores, 3 processos por servidor, grupo de 8 conexões por processo. O banco tem `max_connections = 200`. Cabe? O que você muda?
- *Gabarito:* 15 × 3 × 8 = 360 > 200: no pico, o banco recusa conexões. Opções: grupos menores (por exemplo, 4 → 180, deixando folga para administração e workers), máximo menor, ou um intermediário como o PgBouncer.
- *Erro típico:* conferir só o número de servidores (15 < 200). O que conta são as conexões.

**P9 · O4 · interpretar · → §4, A2**
No pico, o grupo chegou ao máximo de 10 servidores, a CPU deles está em 30% e o app registra `sorry, too many clients already`. O que aconteceu?
- *Gabarito:* o gargalo saiu dos servidores e foi para o banco: as conexões abertas pelos 10 servidores passaram do limite. Mais servidores pioram. É preciso reduzir conexões (grupo menor, intermediário) ou aliviar o banco.
- *Erro típico:* subir o máximo do grupo. Mais servidores, mais conexões, mais recusas.

**P10 · O5 · achar · → A3**
Na AWS, como você agenda que o mínimo do grupo `loja-api` suba para 12 às 19h30 de São Paulo do dia 27/11, e o que não pode esquecer?
- *Gabarito:* uma ação agendada (`put-scheduled-update-group-action`) com `--min-size 12` e horário 22:30 em UTC; e uma segunda ação que devolve o mínimo ao normal depois do pico.
- *Erro típico:* escrever 19:30 como se fosse UTC. Às 19:30 UTC são 16:30 em São Paulo.

**P11 · O5 · decidir · → A4**
Ao encolher, alguns clientes recebem erro 502 no meio do checkout. Os contêineres são encerrados em 2 s. O que falta configurar?
- *Gabarito:* encerramento gracioso: o balanceador para de mandar pedidos ao servidor que vai sair e espera os em andamento (espera do balanceador); o app trata `SIGTERM`, para de aceitar e termina o que começou; o prazo até o `SIGKILL` precisa ser maior que o pedido mais longo.
- *Erro típico:* desligar a redução do grupo. Perde a economia; o problema é a forma de encerrar.

**P12 · O5 · interpretar · → A5**
No gráfico do grupo: às 14:00 a métrica passa do alvo; às 14:01 "desejado" sobe de 4 para 8; "em serviço" só chega a 8 às 14:07. O tráfego vai de 1× a 3× em 20 s nos eventos da empresa. O que você conclui?
- *Gabarito:* o atraso real da escala é de ~7 minutos (1 para perceber, 6 para ligar e aquecer). Num degrau de 20 s, o auto-scaling chega muito atrasado: para esses eventos, pré-escala obrigatória.
- *Erro típico:* olhar só "desejado" e concluir que a escala reagiu em 1 minuto. O que atende é "em serviço".

**P13 · O6 · refutar · → §5**
"Na Black Friday o auto-scaling nunca responde a tempo, então escalar na horizontal só adia o problema." Responda.
- *Gabarito:* o atraso é real, mas escalar na horizontal continua sendo a base da capacidade. O que falta é combinar: pré-escala para pico conhecido, margem no mínimo e fila para o que pode esperar.
- *Erro típico:* aceitar e trocar por servidores maiores. Escalar na vertical tem teto e não resolve o degrau melhor.

**P14 · O6 · decidir · → §5**
Só o serviço de busca recebe o pico, mas o time precisou escalar os cinco serviços da cadeia. O que isso revela e qual é a direção da correção?
- *Gabarito:* acoplamento: os serviços estão presos numa cadeia síncrona, e o pico de um vira pico de todos. A correção é desacoplar (respostas que não precisam esperar, eventos, fila), não comprar capacidade para todos (aula 13.5).
- *Erro típico:* "aumentar o máximo de todos". Trata o sintoma e multiplica a conta.

**P15 · O6 · interpretar · → §7, A2**
Configuração gerada pela IA: `min 2, max 50, alvo CPU 50%` para uma API que espera o banco, sem nada sobre encerramento. Aponte os três problemas.
- *Gabarito:* (1) métrica: CPU para uma API que espera o banco; usar pedidos por servidor. (2) máximo 50 sem conta de conexões: provavelmente derruba o banco. (3) sem encerramento gracioso: pedidos derrubados ao encolher.
- *Erro típico:* achar só o máximo alto "por causa da conta". As três faltas são as que a aula manda conferir.

**P16 · O6 · interpretar · → §7, A2, A3**
A configuração da IA: mínimo 4, máximo 11, CPU média em 50%; 2 processos por servidor e grupo de 10 conexões; o banco aceita 100. Pré-escala: uma ação agendada para `2026-11-27T19:30:00Z` que sobe o mínimo para 11, e nenhuma outra ação. A abertura é às 20h de São Paulo. O que está errado?
- *Gabarito:* no máximo, são 11 × 2 × 10 = 220 conexões num banco que aceita 100: o grupo derruba o banco no pico (A2). 19h30 em UTC são 16h30 em São Paulo: a pré-escala sobe três horas e meia antes do necessário; meia hora antes das 20h é 22h30 em UTC (A3). E falta a ação de volta: sem ela, os 11 servidores ficam ligados até alguém notar (A3). Se a API espera o banco, CPU também é a métrica errada (§2). Revisar a configuração da IA é o passo da §7.
- *Erro típico:* conferir só mínimo e máximo pela conta de servidores. O máximo também precisa caber no banco.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4, P5 · O3: P6, P7 · O4: P8, P9 · O5: P10, P11, P12 · O6: P13, P14, P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** contas em §5 e A1; conexões em A2 (limite do banco na 6.3, tamanho do grupo na 6.1); ação agendada e UTC em A3 (fuso na 13.3 A2); `SIGTERM` e espera do balanceador em A4; gráfico em A5; acoplamento na §5 (desacoplar com eventos é da 13.5, anterior).
- **Exercício:** o passo 4 aponta para A2 e para a 6.3.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 4 (P3, P4, P5, P8) · achar 1 (P10) · diferenciar 1 (P7) · decidir 4 (P2, P6, P11, P14) · refutar 1 (P13) · interpretar 4 (P9, P12, P15, P16). **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 15 perguntas. "Para aprofundar" novo: A1 (número de servidores e conta proporcional da métrica-alvo), A2 (o máximo que o banco aguenta em conexões), A3 (ação agendada em UTC, a ação de volta, escala preditiva), A4 (encerramento gracioso: espera do balanceador, `SIGTERM`/`SIGKILL`), A5 (ler o gráfico desejado × em serviço). Glossário: ação agendada e `SIGTERM`. Teste com ponteiros. **Erro de precisão corrigido** na §5: "você para de pagar por dez máquinas ligadas sem tráfego" virou "cinco" (o exemplo da aula é mínimo 2, máximo 7: são cinco as máquinas que ficariam paradas); narração continua com 845 palavras.
- **Lacunas que ficaram:** auto-scaling de contêineres no Kubernetes (HPA) não é ensinado nem cobrado; os valores padrão citados em A4 (300 s, 30 s) foram conferidos em 2026-12-15 nas documentações da AWS e do Kubernetes (fontes na ficha).
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1597 palavras, 752 delas na seção nova.
- **2026-12-15 — checagem de fatos:** 3 confirmados (300 s na AWS; 30 s no Kubernetes; 30 s no ECS), 0 corrigidos, 0 sem fonte.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §7 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P16 acrescentada (interpretar a saída da IA, → §7, A2, A3); total 16. Ponteiros `→ §7` existentes continuam válidos. Referência de seção corrigida à ordem nova: a A1 dizia "a conta da seção seis" (o Da prática é a §5). Narração: 1.772 palavras (238 no Com a IA, antes 63).
