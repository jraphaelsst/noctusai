# Banco de perguntas — Aula 7.6 — Observabilidade: logs, métricas e tracing

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- Observabilidade: responder "onde?" pelo que o sistema emite, sem subir código novo → §1
- Métrica: número ao longo do tempo, barato, para alerta e painel → §2
- Quatro sinais de ouro: latência (percentis), tráfego, erros, saturação → §2; aula 6.2 §3
- Profundidade da fila e idade da mensagem mais velha como saturação → §2, A4
- Log estruturado: campos com nome; mensagem com causa e ação → §3, A6
- Tracing: identificador de rastreio, trechos, linha do tempo → §4, A1
- Trecho pai e filho, caminho crítico → A1
- Propagação: `traceparent` no HTTP, atributos na mensagem de fila → §4, A2
- Cardinalidade de métrica → §2, A3
- Invariante medido (banco × busca) → §6
- Amostragem de traces (na entrada × no fim) → §5, A5

### Números e contas
- Séries = produto dos valores das etiquetas → A3
- Tempo para escoar a fila = profundidade ÷ (saída − chegada); se chegada ≥ saída, nunca esvazia → A4
- Em paralelo, só o filho mais longo conta; em sequência, somam → A1
- Um erro raro quase nunca cai numa amostra de 1% na entrada → A5

### Como fazer
- Ler um trace: total na raiz, filho mais longo, sequência × paralelo, vãos sem trecho → A1
- Levar o id do rastreio no `traceparent` e nos atributos da mensagem; pôr o id em todo log → A2
- Filtrar e contar logs por campo (`jq`, ferramentas de log); níveis de log → A6
- Separar latência de sucesso e de erro no painel → §2

### Julgamento
- Alertar por sintoma ligado ao SLO, não por CPU > 80% → §2; aula 7.3 §4
- Todo alerta que acorda alguém vem com o que fazer → §6
- O que vai em etiqueta de métrica × no log/trace → §2, A3
- Head × tail sampling → A5
- O que nunca vai para o log: senha, token, dado pessoal → §3, §8

### Crenças erradas (com o caso que a refuta)
- "Latência baixou, o sistema melhorou" → erros rápidos puxam a latência para baixo (§2)
- "Juntar logs pelo horário basta" → relógios de máquinas diferentes não concordam (§4)
- "Com fila, rastrear fica fácil, é só olhar o tópico" → o id precisa ir dentro da mensagem, senão o trace quebra (§4, A2)
- "Mil mensagens na fila é pouco" → podem ser 10 s ou 1 h; a idade é o que importa (§2, A4)
- "Código de erro curto já basta" → Therac-25: "Malfunction 54" treinou operadores a apertar P (§3)
- "Mais alertas, mais segurança" → alerta demais é alerta ignorado (§2, §6)
- "Acelerar qualquer etapa lenta acelera o pedido" → só o caminho crítico conta (A1)

### Casos reais
- Therac-25 (acidentes de 1985–1987; Leveson e Turner, 1993): a mensagem "Malfunction 54" sem explicação → §3
- Google SRE (2016), cap. 6: os quatro sinais de ouro e alerta por sintoma → §2

### Ligações
- Vem de: aula 6.2 §3–§4 (percentis), aula 7.3 §3–§4 (SLO e alarme), aula 6.8 (fila e worker) → §2, §4
- Vai para: as próximas aulas do módulo (o rollout gradual decide pelas métricas; o caos precisa de observabilidade) — só citadas, sem pergunta
- Confunde-se com: monitoramento (perguntas já conhecidas) × observabilidade (perguntas novas); log × trace

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o papel de métricas, logs e traces e o que liga os três.
- **O2** diferenciar quando cada ferramenta responde a pergunta, e o que é etiqueta de métrica × campo de log.
- **O3** calcular séries de uma métrica e o tempo de escoamento de uma fila.
- **O4** interpretar um painel dos quatro sinais e um trace, achando a causa e o caminho crítico.
- **O5** encontrar o caminho do identificador (`traceparent`, mensagem, log) e filtrar logs por campo.
- **O6** decidir alertas (sintoma, SLO, ação), amostragem e invariantes.
- **O7** criticar instrumentação ruim (de colega ou de IA): dado pessoal, frase solta, mensagem sem causa.

## Banco de perguntas

**P1 · O1 · explicar · → §1, §9**
Explique, em três frases, que pergunta cada uma responde: métrica, log e trace. O que liga as três?
- *Gabarito:* métrica: está bem? (números no tempo); log: o que aconteceu? (eventos com campos); trace: onde demorou ou falhou? (linha do tempo do pedido). O identificador de rastreio, presente no trace e em todo log, liga as três.
- *Erro típico:* "log e trace são a mesma coisa". O trace mede o tempo de cada etapa de um pedido; o log registra eventos, e só com o id se acha o trace dele.

**P2 · O2 · diferenciar · → §2, §3, §4**
Para cada situação, diga qual ferramenta você abre primeiro: (a) "os erros subiram desde as 14 h?"; (b) "por que o pedido 9921 foi recusado?"; (c) "em que etapa os pedidos lentos de hoje gastam o tempo?".
- *Gabarito:* (a) métrica (taxa de erros ao longo do tempo); (b) log estruturado, filtrado pelo id do pedido (causa e ação); (c) trace dos pedidos lentos (linha do tempo por etapa).
- *Erro típico:* procurar (a) lendo logs linha por linha. Funciona, mas é lento; contar no tempo é trabalho de métrica.

**P3 · O4 · interpretar · → §2** *(teste da aula, 1)*
Depois de um deploy, o p99 do checkout cai de 800 ms para 40 ms. Na mesma hora, a taxa de erros sobe de 0,1% para 30%. O que aconteceu, e como o painel deveria medir a latência?
- *Gabarito:* os pedidos passaram a falhar rápido, e os erros rápidos puxaram a latência para baixo. Medir a latência dos bons separada da dos erros, e ver latência e erros juntos, com alerta ligado ao SLO.
- *Erro típico:* "o deploy deixou o checkout mais rápido". Lê um sinal sozinho.

**P4 · O3 · calcular · → A3** *(gêmea do teste da aula, 2)*
A métrica `latencia_checkout` tem as etiquetas rota (12 valores), método (4) e status (6). Quantas séries existem? E se alguém acrescentar a etiqueta "id do pedido", com 50 mil pedidos por dia?
- *Gabarito:* 12 × 4 × 6 = 288 séries. Com o id do pedido: 288 × 50.000 = 14,4 milhões de séries por dia, e crescendo (cada pedido novo é valor novo).
- *Erro típico:* somar em vez de multiplicar (12 + 4 + 6 = 22). Cada combinação é uma série.

**P5 · O3 · calcular · → A4**
Uma fila tem 6.000 mensagens. Os workers consomem 150 por segundo e chegam 110 por segundo. Em quanto tempo ela esvazia? E se a chegada subir para 160 por segundo?
- *Gabarito:* encolhe 150 − 110 = 40 por segundo: 6.000 ÷ 40 = 150 s (2,5 min). Com 160 chegando, a fila cresce 10 por segundo e nunca esvazia; a idade da mais velha sobe sem parar.
- *Erro típico:* dividir pela taxa de saída (6.000 ÷ 150 = 40 s), esquecendo que continuam chegando mensagens.

**P6 · O4 · interpretar · → A1**
Trace de um pedido de 1.100 ms: API 0–1.100; dentro dela, "estoque" 50–350 e "frete" 50–950, que começam juntos; depois "gravar pedido" 960–1.020. O time quer otimizar o estoque. Bom alvo? Onde está o caminho crítico?
- *Gabarito:* estoque e frete rodam em paralelo; o pedido espera o mais longo (frete, 900 ms). Acelerar o estoque não muda o total. Caminho crítico: frete → gravar pedido; os vãos (0–50 e 1.020–1.100) são código da própria API.
- *Erro típico:* somar os filhos (300 + 900 + 60) e achar que todos pesam igual.

**P7 · O5 · achar · → §4, A2** *(teste da aula, 3)*
O checkout publica na fila e um worker cobra o pagamento. O trace termina na publicação. O que faltou, onde o identificador deveria estar, e por que não juntar os logs pelo horário?
- *Gabarito:* faltou levar o id do rastreio nos atributos da mensagem e o worker continuar o trace com ele (no HTTP, o mesmo id iria no `traceparent`). Pelo horário não: são máquinas diferentes, com relógios que não concordam.
- *Erro típico:* "basta o worker gerar o próprio id de rastreio". Vira outro trace, sem ligação.

**P8 · O5 · achar · → A6**
Seu app grava uma linha JSON por evento, com os campos `nivel`, `id_rastreio`, `etapa` e `causa`. Como você vê todos os eventos de um pedido, e como conta os erros de hoje por causa?
- *Gabarito:* filtrar pelo campo do id: `jq 'select(.id_rastreio == "…")' app.log` (ou o filtro equivalente na ferramenta de log). Contar: selecionar `nivel == "erro"`, extrair `causa` e contar (`sort | uniq -c`), ou agrupar por `causa` na ferramenta.
- *Erro típico:* `grep "erro"`, que pega qualquer linha com a palavra, inclusive dentro de outros campos, e não conta por causa.

**P9 · O6 · decidir · → §2, §6; aula 7.3 §4**
O time tem 40 alertas, quase todos "CPU > 80%" e "memória > 75%", e ninguém mais olha. Você pode manter três. Quais tipos escolhe, e o que cada um precisa ter?
- *Gabarito:* alertas por sintoma ligados ao SLO: taxa de erros (gasto do orçamento), latência de sucesso acima do objetivo e idade da mensagem mais velha na fila (se houver fila). Cada um com o que fazer, nem que sejam três passos. CPU vira painel, não sino.
- *Erro típico:* manter os de CPU "porque avisam antes". CPU alta sem usuário afetado não é incidente; acordar alguém por ela treina a ignorar o sino.

**P10 · O6 · decidir · → A5**
O sistema guarda 1% dos traces, sorteados na entrada. Um erro de pagamento acontece em 1 de cada 20 mil pedidos, e você nunca acha o trace dele. Por quê, e o que muda?
- *Gabarito:* o sorteio é feito antes de saber o resultado: o erro só aparece se cair no 1%, então quase nunca. Trocar para amostragem no fim (*tail*): guardar todo trace com erro ou lento, mais um sorteio pequeno dos normais.
- *Erro típico:* "subir a amostra para 10%". Encarece dez vezes e ainda perde 90% dos erros raros.

**P11 · O6 · decidir · → §6**
O pedido é gravado no banco e um consumidor o copia para o motor de busca. Nenhum log mostra erro, mas clientes reclamam que pedidos recentes "somem" da busca. Que medição você cria?
- *Gabarito:* medir o invariante: uma métrica que compara a contagem de pedidos no banco com a contagem na busca (por período) e alerta quando a diferença passa de um limite por um tempo. Divergência silenciosa não gera log; só a comparação mostra.
- *Erro típico:* "aumentar o nível de log do consumidor". Se ele não sabe que perdeu a mensagem, não há o que logar.

**P12 · O7 · refutar · → §3**
Um colega diz: "mensagem de erro é para dev; basta um código curto, tipo E54, que a gente procura no código". Responda com um caso real.
- *Gabarito:* no Therac-25, a máquina mostrava "Malfunction 54", que não estava em nenhum manual; os erros eram frequentes e sem explicação, e os operadores aprenderam a apertar P para seguir. Mensagem sem causa e ação treina as pessoas a ignorar. O registro precisa de causa e do que fazer.
- *Erro típico:* "o problema do Therac foi só de hardware". O caso mostra a mensagem incompreensível como parte da falha.

**P13 · O2 · refutar · → §2, §4**
"Fila é ótimo para observabilidade: é só olhar o tópico e você vê tudo." O que está certo e o que está errado nessa frase?
- *Gabarito:* certo: a profundidade (e a idade da mais velha) é ótimo sinal de saturação e mostra onde está o gargalo. Errado: rastrear um pedido de ponta a ponta fica mais difícil com eventos, porque o id do rastreio precisa ir dentro de cada mensagem.
- *Erro típico:* aceitar a frase inteira ou rejeitar a frase inteira.

**P14 · O7 · interpretar · → §3, §8**
O log de uma rota grava: `INFO pedido criado {"cliente": {"nome": "…", "cpf": "…"}, "cartao_token": "tok_…", "itens": [...]}`. Aponte o que está errado e reescreva os campos.
- *Gabarito:* grava dado pessoal (nome, CPF) e um token, que não podem ir para o log; despeja o pedido inteiro em vez de campos escolhidos. Reescrita: `horario`, `nivel`, `id_pedido`, `id_rastreio`, `etapa: criar_pedido`, `quantidade_itens`, `valor_total` (sem dado do cliente nem token).
- *Erro típico:* trocar só o CPF por asteriscos e manter o token, que dá acesso.

**P15 · O1 · explicar · → §1, §4**
Por que se diz que observabilidade é responder perguntas novas "sem subir código novo"? Dê um exemplo de pergunta que um sistema bem instrumentado responde e um mal instrumentado não.
- *Gabarito:* se, para saber onde o tempo vai, você precisa acrescentar logs e fazer deploy, a resposta chega horas depois e o problema pode ter passado. Exemplo: "os pedidos lentos de hoje gastam o tempo em que etapa?" se responde abrindo traces já guardados; sem trace e sem id nos logs, só com código novo.
- *Erro típico:* "observabilidade é ter um painel". Painel responde perguntas que você já previu.

**P16 · O5 · interpretar · → §8, A2**
O trace de "criar pedido" termina na publicação da mensagem, e o worker aparece como um trace separado. Você pede ajuda à IA, que responde: "No worker, chame `start_trace()` no começo do consumo e grave o `id_rastreio` novo em cada log. Assim você consegue seguir o pedido." Isso resolve? O que você pede no lugar?
- *Gabarito:* não resolve: o worker continua com um trace novo, sem ligação com o da API; os logs ficam com um id diferente do pedido original, e o caminho de ponta a ponta continua partido. O certo (A2): quem publica põe o `traceparent` (id do rastreio + id do trecho pai) nos atributos da mensagem; o worker lê de lá e cria os próprios trechos como filhos daquele pai, e grava o mesmo id do rastreio nos logs.
- *Erro típico:* aceitar porque "agora o worker tem trace e log com id". Ter um id não é ter **o mesmo** id do começo ao fim.

### Conferência nos dois sentidos

- **Todo objetivo tem pergunta:** O1: P1, P15 · O2: P2, P13 · O3: P4, P5 · O4: P3, P6 · O5: P7, P8, P16 · O6: P9, P10, P11 · O7: P12, P14.
- **Toda pergunta aponta seção que existe e ensina aquilo:** ler o trace e o caminho crítico → A1; `traceparent` e atributo da mensagem → A2; conta de séries → A3; escoamento da fila → A4; head × tail sampling → A5; `jq` e níveis → A6; alerta por SLO → aula 7.3 §4 (anterior).
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 2 (P1, P15) · calcular 2 (P4, P5) · achar 2 (P7, P8) · diferenciar 1 (P2) · decidir 3 (P9, P10, P11) · refutar 2 (P12, P13) · interpretar 4 (P3, P6, P14, P16). **Total: 16.**

## Revisão

- 2026-12-15 (revisão 2): mapa em 7 camadas, objetivos O1–O7 e banco de 15 perguntas. Lacunas viraram leitura: A1 (ler um trace, trecho pai e filho, caminho crítico; o exercício pedia "meça e compare" sem ensinar a ler), A2 (`traceparent` e o id nos atributos da mensagem; a resposta 3 do teste cobrava isso), A3 (conta de cardinalidade), A4 (conta da fila: profundidade × idade × taxas), A5 (amostragem na entrada × no fim), A6 (filtrar log estruturado com `jq`; níveis). Glossário: trecho, caminho crítico, `traceparent`, amostragem. Narração sem mudança (800 palavras). Lacunas que ficaram: escolha de ferramenta (Prometheus, Grafana, fornecedores) não é ensinada nem cobrada; exemplos de consulta de métrica (PromQL) ficaram de fora de propósito.
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§7), com A1–A6 narrados em TELA/NARRAÇÃO (871 palavras, ≈ 5 min); sem teto de tempo; narração total 1671 palavras (~9,5 min). Ponteiros `→ An` mantidos.
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P16 (interpretar a saída da IA sobre o trace partido na fila, → §8, A2). Total 16.
