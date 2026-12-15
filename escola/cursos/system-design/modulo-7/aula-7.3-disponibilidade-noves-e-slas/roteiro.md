# Aula 7.3 — Disponibilidade, "noves" e SLAs

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~11,0 min de narração (≈ 1918 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno converte uma porcentagem de disponibilidade (99,9%) em minutos de indisponibilidade por dia e por mês, separa SLI, SLO e SLA e escreve um SLO medível como cláusula (o que conta como ruim, o que não conta, onde se mede), com alarme pela velocidade de gasto do orçamento e política combinada para quando ele acaba. |
| Pré-requisito | Aula 7.2 (redundância) · Aula 6.2 (percentis) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V31` [23:01–24:01] (a cláusula de 99,5% no contrato; o que conta como fora do ar) · Google, *Site Reliability Engineering* (2016), cap. 3 (orçamento de erro, 100% é o alvo errado) e cap. 4 (SLI, SLO, SLA) · DDIA cap. 1 · S3 insights I2-61 (noves como orçamento; quatro noves < 9 s por dia), I2-62 (banco não pode parar dias), I2-64 (deploy consome o orçamento) · Google, *The Site Reliability Workbook* (2018), cap. 2 (SLO como documento, política do orçamento de erro) e cap. 5 (alerta por velocidade de gasto; 14,4× em 1 h ≈ 2% do orçamento de 30 dias) · caixa de ferramentas (privada) item 36 (SLO como cláusula) · **Checagem de fatos 2026-12-15:** SRE Workbook, cap. 5, tabela 5-6: 2% em 1 h → 14,4 (page); 5% em 6 h → 6 (page); 10% em 3 dias → 1 (ticket): https://sre.google/workbook/alerting-on-slos/ (lido 2026-12-15) |
| Precisão (⚠) | 99,5% dá **432 s = 7 min 12 s por dia**, não "18 s por dia" (SOLUC [23:31]); o número mensal do vídeo (~3 h 39 min) está certo para o mês médio de 30,4 dias. Na narração, a conta aparece em uma frase. Tabela (mês médio de 30,4 dias): 99% → 14 min 24 s/dia, ~7 h 18 min/mês · 99,5% → 7 min 12 s, ~3 h 39 min · 99,9% → 1 min 26 s, ~43 min 50 s · 99,99% → 8,6 s, ~4 min 23 s · 99,999% → 0,86 s, ~26 s. Composição em série: 0,999³ ≈ 0,997. Em paralelo, 1 − (1 − a)², **só se as cópias forem independentes** (ponte com o modo comum da 7.2). |
| Aplicação de referência | página de status de um serviço de nuvem · contrato com SLA, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (14 perguntas, com gabarito) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; "Para aprofundar" A1–A4 (por tempo × por pedidos e conta inversa, conta da velocidade de gasto, SLI a partir dos logs e sonda externa, série e paralelo); ponteiros no teste; resposta 2 sem cobrar o canário (aula posterior); narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um contrato genérico em papel claro. Uma cláusula acende em tinta: "o sistema deve estar disponível em 99,5% do tempo". Embaixo, uma caixa: "fora do ar permitido por dia: ___", que se preenche com "7 min 12 s" e um selo "você fez na 5.2".

**NARRAÇÃO:**
Lembra da cláusula da aula cinco ponto dois? O contrato pedia noventa e nove vírgula cinco por cento de disponibilidade.
Parece quase cem. Quanto tempo fora do ar isso permite por dia? Você já fez essa conta na cinco ponto dois. Agora ela vira ferramenta de decisão.

### 2. Noves em minutos (≈ 1 min 10 s)

**TELA:** a tabela de noves monta uma linha por vez, com duas colunas, "por dia" e "por mês": 99% · 14 min 24 s · ~7 h 18 min; 99,5% · 7 min 12 s · ~3 h 39 min; 99,9% · 1 min 26 s · ~44 min; 99,99% · 8,6 s · ~4 min 23 s; 99,999% · 0,86 s · ~26 s. Ao lado da linha de 99,5%, a conta: "0,5% × 86.400 s = 432 s". Uma seta ao longo das linhas, com o rótulo "cada nove: dez vezes menos tempo".

**NARRAÇÃO:**
Relembrando: meio por cento dos oitenta e seis mil e quatrocentos segundos do dia são **sete minutos e doze segundos por dia**, ou cerca de três horas e trinta e nove minutos num mês. Desconfie de número que você não refez: a conta leva dez segundos.
Agora a escada. Noventa e nove vírgula nove, os famosos **três noves**, dá um minuto e vinte e seis segundos por dia, uns quarenta e quatro minutos por mês. Quatro noves: menos de nove segundos por dia. Cinco noves: menos de um segundo.
Cada nove a mais divide o tempo permitido por dez. E, na prática, multiplica o custo para chegar lá: mais redundância, mais automação, gente de plantão.

### 3. SLI, SLO e SLA (≈ 1 min 20 s)

**TELA:** três cartões empilhados, um por vez. Cartão SLI: um medidor "pedidos bem-sucedidos e em menos de 300 ms ÷ todos os pedidos (valores de exemplo)", medido do lado da peça **Cliente**. Cartão SLO: "≥ 99,9% em 30 dias corridos". Cartão SLA: "≥ 99,5% no mês, senão crédito na fatura". Ao lado do SLO, uma barra "orçamento de erro: 43 min/mês" que vai esvaziando com pequenos blocos rotulados "deploy", "queda do banco", "experimento".

**NARRAÇÃO:**
A porcentagem sozinha não diz nada. Fora do ar quer dizer o quê? Servidor desligado, claro. Mas e a página que demora quarenta segundos? E o erro de DNS? Para o usuário, também é fora do ar.
Por isso a disponibilidade se define em três camadas.
O **SLI** é o indicador: o que você mede. Por exemplo: dos pedidos que chegaram, quantos responderam com sucesso e em menos de trezentos milissegundos.
O **SLO** é o objetivo interno: quanto desse indicador você quer. Por exemplo: noventa e nove vírgula nove por cento, numa janela de trinta dias.
O **SLA** é o contrato: o que você promete ao cliente, e o que paga se não cumprir, geralmente um desconto na fatura. O SLA fica abaixo do SLO, para que você perceba o problema antes de pagar por ele.
E o que sobra entre cem por cento e o SLO tem nome: **orçamento de erro**. Com três noves, são uns quarenta e quatro minutos por mês. Deploys, quedas e experimentos gastam desse orçamento. Se ele acabar, as mudanças arriscadas param até ele voltar.

### 4. O SLO como cláusula, e o alarme pela velocidade (≈ 50 s)

**TELA:** um cartão "SLO de criar pedido" escrito como cláusula, uma linha acendendo por vez: "conta como ruim: erro 5xx · resposta acima de 1 s · tempo esgotado"; "não conta: erro do próprio cliente (4xx)"; "medido em: balanceador + sonda externa"; "janela: 30 dias corridos" (valores de exemplo). Depois, ao lado da barra do orçamento, um velocímetro "velocidade de gasto": no normal, o ponteiro em 1×; numa queda, salta para "14× (valor típico)" e um sino toca; uma etiqueta: "nesse ritmo, o mês acaba em ~2 dias".

**NARRAÇÃO:**
Um SLO útil se escreve como uma cláusula de contrato, sem espaço para discussão no dia da queda. Ele diz o que conta como pedido ruim: erro do servidor, resposta acima de um segundo, tempo esgotado. Diz o que não conta: um erro causado pelo próprio cliente, como um formulário inválido. E diz onde se mede. Se você mede só dentro do servidor, o pedido que nem chegou até ele, por DNS ou rede, nunca aparece na conta.
E o alarme não dispara a cada erro. Ele olha a **velocidade de gasto** do orçamento. Gastar no ritmo normal é uma vez por mês. Se, numa hora, você está gastando quatorze vezes mais rápido, o orçamento do mês acaba em uns dois dias: isso acorda alguém. Um erro isolado de madrugada, não.

### 5. A conta que ninguém faz: dependências (≈ 50 s)

**TELA:** o **Servidor (API)** do clone depende, em série, de três caixas: **Banco de dados**, **Cache** e "pagamento (externo)", cada uma com a etiqueta "99,9%". A conta aparece: "0,999 × 0,999 × 0,999 ≈ 99,7%". Depois, duas cópias em paralelo, com "1 − (0,001 × 0,001)" e um asterisco: "só se forem independentes".

**NARRAÇÃO:**
Agora a conta que quase ninguém faz. Se o seu serviço precisa de três dependências ao mesmo tempo, e cada uma tem três noves, as indisponibilidades se somam. Você fica com cerca de noventa e nove vírgula sete por cento, abaixo do que cada peça promete.
Com cópias em paralelo, a conta melhora muito, mas só se as cópias caírem de forma independente. Lembre do modo comum da aula passada.
Por isso, um serviço não promete mais do que as dependências em série deixam, a não ser que ele saiba funcionar sem alguma delas. Esse é o assunto da próxima aula.

### 6. O que você abre mão (≈ 25 s)

**TELA:** uma escada com cinco degraus de noves; cada degrau mais alto mostra uma pilha maior de moedas e um plantonista a mais. No topo, "100%" riscado.

**NARRAÇÃO:**
Cada nove custa caro, e cem por cento é o alvo errado. O usuário não percebe a diferença entre quatro e cinco noves, porque o próprio celular e a rede dele falham mais que isso. Escolha o número que o negócio precisa, não o maior que cabe na apresentação.

### 7. Da prática (≈ 55 s)

**TELA:** uma página de status genérica, com cinco serviços em linhas e uma régua de 90 dias de quadradinhos; quase todos verdes, dois amarelos e um vermelho. Um balão sobre o vermelho: "lento também conta". Depois, uma folha "política do orçamento", assinada por duas mãos ("engenharia" e "produto"), com uma linha acesa: "orçamento zerado → só correções até ele voltar".

**NARRAÇÃO:**
Quem já assinou um contrato desses aprende rápido duas coisas.
A primeira: o número da cláusula vira o centro do trabalho de arquitetura. Escalar, replicar, automatizar o deploy, tudo passa a ser justificado por ele.
A segunda: tudo o que deixa o usuário sem resposta conta contra você. Servidor fora, lentidão crítica, tempo esgotado, banco com erro, DNS errado. E deploy também: um sistema que para por meia hora a cada entrega gasta o orçamento do mês inteiro em uma tarde.
E uma opinião nossa: o SLO só muda decisões se o que acontece quando o orçamento acaba foi combinado antes, por escrito, entre engenharia e produto. Sem esse acordo, o número vira enfeite de painel.

### 8. Aprofundando (≈ 5 min)

**TELA:** o título "Aprofundando", com quatro etiquetas: "A1 por tempo ou por pedidos", "A2 a velocidade de gasto", "A3 o SLI a partir dos logs", "A4 série e paralelo".

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas que transformam esses números em decisão: como medir, como alarmar e como somar as dependências.

#### A1 — Por tempo ou por pedidos, e a conta de volta

**TELA:** duas réguas. "Por tempo: minutos bons ÷ minutos da janela". "Por pedidos: pedidos bons ÷ pedidos válidos (o SLI da §3)". Dois cenários: uma queda de 20 min às 3h, com o gráfico de tráfego quase zerado, e uma queda de 20 min às 20h, no pico; na régua de tempo pesam igual, na de pedidos a das 3h quase some. Depois, uma linha contínua com "2% dos pedidos falhando o dia inteiro": régua de tempo "de pé", régua de pedidos "ruim". Embaixo, as duas contas: "do número para o tempo: (1 − SLO) × janela → 0,001 × 43.200 min = 43,2 min" e "do tempo para o número: 1 − fora ÷ janela → 1 − 90 ÷ 43.200 ≈ 99,79%". Por fim, três calendários: "30 dias = 43.200 min · mês médio ≈ 43.800 · 31 dias = 44.640".

**NARRAÇÃO:**
Disponibilidade pode ser medida de dois jeitos. **Por tempo**: os minutos em que o sistema estava bom, divididos pelos minutos da janela. Ou **por pedidos**: os pedidos bons, divididos pelos pedidos válidos. Esse é o SLI que você viu agora há pouco.
Eles contam histórias diferentes. Uma queda de vinte minutos às três da manhã, com quase ninguém usando, pesa igual a uma de vinte minutos às oito da noite na conta por tempo. Na conta por pedidos, quase não pesa.
E um sistema que falha dois por cento dos pedidos o dia inteiro parece "de pé" na conta por tempo, e está ruim na conta por pedidos.
Por pedidos costuma refletir melhor o que o usuário sentiu. Por tempo é mais fácil de escrever em contrato.
Agora, as duas contas que você mais vai fazer.
Do número para o tempo: o tempo permitido é um menos o SLO, vezes o tempo da janela. Noventa e nove vírgula nove por cento em trinta dias dá zero vírgula um por cento de quarenta e três mil e duzentos minutos: quarenta e três minutos e pouco.
Do tempo para o número: a disponibilidade é um menos o tempo fora dividido pelo tempo da janela. Noventa minutos fora num mês de trinta dias dá uns noventa e nove vírgula setenta e nove por cento.
E o mês muda o resultado um pouco: trinta dias, trinta e um dias, ou o mês médio dão totais diferentes de minutos. Por isso a cláusula diz a janela: "trinta dias corridos" ou "mês do calendário".

#### A2 — A conta da velocidade de gasto

**TELA:** a fórmula em destaque: "velocidade = fração de pedidos ruins agora ÷ (1 − SLO)". O exemplo montado: "SLO 99,9% → permitido 0,1% · última hora: 1,44% ruins → 1,44 ÷ 0,1 = 14,4×". Duas contas derivadas: "dias até zerar = janela ÷ velocidade → 30 ÷ 14,4 ≈ 2,1 dias" e "uma hora nesse ritmo: 14,4 × 1 h ÷ 720 h = 2% do orçamento". Depois, a tabela:

| Ritmo | Por quanto tempo | Gasta do orçamento de 30 dias | O que faz |
|---|---|---|---|
| 14,4× | 1 hora | 2% | acorda alguém |
| 6× | 6 horas | 5% | acorda alguém |
| 1× | 3 dias | 10% | abre um chamado para o horário de trabalho |

Fonte no canto: "The Site Reliability Workbook (Google, 2018), cap. 5". Por fim, um orçamento quase cheio no fim do mês, com duas setas: "dá para arriscar mais" e "ou o SLO está frouxo".

**NARRAÇÃO:**
A **velocidade de gasto** compara o ritmo de agora com o ritmo que gastaria o orçamento exatamente no fim da janela. A conta: a fração de pedidos ruins agora, dividida por um menos o SLO.
Com SLO de noventa e nove vírgula nove, o permitido é zero vírgula um por cento. Se, na última hora, um vírgula quarenta e quatro por cento dos pedidos foram ruins, a velocidade é catorze vírgula quatro vezes.
Daí saem duas contas. Os dias até zerar o orçamento são a janela dividida pela velocidade: trinta dividido por catorze vírgula quatro, uns dois dias. E uma hora nesse ritmo gasta dois por cento do orçamento do mês.
O livro de prática de SRE do Google sugere três alarmes, cada um olhando uma janela. Catorze vírgula quatro vezes por uma hora gasta dois por cento: acorda alguém. Seis vezes por seis horas gasta cinco por cento: também acorda alguém. Uma vez por três dias gasta dez por cento: abre um chamado para o horário de trabalho.
A ideia: quanto mais rápido o gasto, mais cedo o alarme toca. Um ritmo lento espera o horário comercial.
E o contrário também é informação. Se o mês termina com o orçamento quase intacto, dá para arriscar mais. Ou o SLO está frouxo para o que o negócio precisa.

#### A3 — Como calcular o SLI a partir dos logs

**TELA:** três passos numerados: "1 escolha a fonte: o log do balanceador (vê até o 504 que ele mesmo devolveu)", "2 separe os válidos: tire os 4xx, erro do cliente", "3 conte os bons: deram certo E dentro do tempo da cláusula". Depois, a consulta:
```sql
SELECT
  count(*) FILTER (WHERE status < 400 AND duracao_ms <= 1000)::numeric
  / count(*) AS sli
FROM requisicoes
WHERE rota = 'POST /pedidos'
  AND momento >= now() - interval '30 days'
  AND status NOT BETWEEN 400 AND 499;   -- erro do cliente não conta
```
Cada trecho acende conforme a narração: o filtro dos bons, a rota, a janela, a exclusão dos 4xx. Por fim, um programa numa nuvem diferente, "sonda externa", batendo no sistema a cada minuto, e três pedidos que nunca chegam aos logs: "DNS errado", "certificado vencido", "rede".

**NARRAÇÃO:**
Como calcular o SLI de verdade, a partir dos logs? A receita tem três passos.
Um: **escolha a fonte**. O log do balanceador registra cada pedido com status e tempo de resposta, inclusive os que ele mesmo devolveu porque o servidor não respondeu. O log da aplicação perde esses.
Dois: **separe os válidos**. Tire os pedidos que a cláusula diz que não contam, como os erros do cliente, os da família quatrocentos. O que sobra é o denominador.
Três: **conte os bons**: os válidos que deram certo **e** responderam dentro do tempo da cláusula.
Na tela, essa receita vira uma consulta em SQL, sobre uma tabela com rota, status, duração e momento de cada pedido. Olhe as partes. Em cima, a contagem dos bons: status abaixo de quatrocentos e duração até mil milissegundos, dividida pelo total. Embaixo, os filtros: só a rota de criar pedido, só os últimos trinta dias, e fora os erros do cliente.
Mas os logs não veem o pedido que nem chegou: DNS errado, certificado vencido, rede. Para esse, use uma **sonda externa**: um programa que roda **fora** da sua infraestrutura, em outro provedor ou outra região, faz o pedido a cada minuto e registra se deu certo. Muitos serviços de monitoramento oferecem isso pronto.

#### A4 — Série e paralelo, com o que entra na conta

**TELA:** três blocos em fila, "99,9%" cada, ligados por uma linha: "em série: 0,999 × 0,999 × 0,999 ≈ 99,7%" e o atalho "0,1% + 0,1% + 0,1% = 0,3% fora". Depois, dois blocos lado a lado: "em paralelo: 1 − (1 − a)ⁿ → duas cópias de 99%: 1 − 0,01 × 0,01 = 99,99%"; a conta ganha um asterisco "supõe queda independente" e uma ligação "modo comum (aula 7.2)" faz o número murchar. Por fim, uma dependência com um desvio "sei funcionar sem ela" sai da fila da multiplicação.

**NARRAÇÃO:**
Por fim, a conta das dependências.
**Em série**, quando o serviço precisa de todas ao mesmo tempo, multiplique. Três dependências de noventa e nove vírgula nove dão uns noventa e nove vírgula sete. Um atalho que funciona para números altos: some as indisponibilidades. Zero vírgula um, mais zero vírgula um, mais zero vírgula um: zero vírgula três por cento fora.
**Em paralelo**, quando qualquer cópia serve, todas precisam cair juntas, e essa chance é o produto das indisponibilidades. Duas cópias de noventa e nove por cento: um por cento vezes um por cento é um décimo de milésimo. Fica noventa e nove vírgula noventa e nove.
Mas essa conta supõe que as cópias caem de forma **independente**. Com o modo comum da aula sete ponto dois, ela é otimista demais.
E só entra na conta em série a dependência sem a qual o serviço **não responde**. Se o serviço sabe funcionar sem ela, de outro jeito, ela sai da multiplicação. Como fazer isso é o assunto da próxima aula.

### 9. Com a IA (≈ 1 min 30 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve). O pedido: "Monte a tabela de noves (99%, 99,5%, 99,9%, 99,99%) com o tempo fora permitido por dia e por mês de 30 dias. E diga, no meu caso, qual é o SLI, qual é o SLO e qual é o SLA." A resposta é uma tabela; a linha "99,5% · por dia: 18 s · por mês: 3 h 36 min" fica em destaque. Ao lado, um cartão "confira": a conta refeita à mão, "0,005 × 1.440 min = 7,2 min = 7 min 12 s por dia" e "0,005 × 43.200 min = 216 min = 3 h 36 min"; o "18 s" ganha ✗ e o "3 h 36 min" ganha ✓. Embaixo, três etiquetas da resposta: "SLI: a medida ✓", "SLO: a meta interna ✓", "SLA: a meta interna com multa ✗ (é o contrato, com folga abaixo do SLO)". Carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo é o Claude Code, mas vale para qualquer assistente.
O básico: peça a tabela de noves, com o tempo fora por dia e por mês, e peça para ela separar SLI, SLO e SLA no seu caso.
Depois refaça uma linha da tabela. Aqui, noventa e nove e meio por cento por mês está certo: três horas e trinta e seis minutos. Mas por dia ela escreveu dezoito segundos. A conta é meio por cento de mil quatrocentos e quarenta minutos: sete minutos e doze segundos. Conta de porcentagem é onde a resposta errada parece mais confiante.
E confira as três siglas. O SLA não é "o SLO com multa": é o contrato, e fica abaixo do SLO, com folga.

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Escreva a consulta do SLI de `POST /pedidos` a partir dos logs, e o alarme de velocidade de gasto para SLO de 99,9%." A resposta mostra "`SELECT avg(duracao_ms) FROM log_aplicacao ...` → SLI ok se a média < 300 ms"; a palavra "avg" ganha ✗ na cor de alerta e é trocada por "fração de pedidos bons", como na consulta da A3. "log_aplicacao" ganha a etiqueta "e quem nem chegou?" e uma seta para "log do balanceador + sonda externa". Depois, o alarme: "alerte se a taxa de erro passar de 0,1% em 5 minutos"; ao lado, a tabela da A2 com as três janelas (14,4× em 1 h, 6× em 6 h, 1× em 3 dias), e o rótulo "0,1% em 5 min: toca à toa, e não diz quanto do orçamento foi".

**NARRAÇÃO:**
Agora, aprofundando. Peça à IA a consulta do SLI da parte três, e o alarme da parte dois.
Na consulta, confira dois erros comuns. O primeiro é medir a média da latência em vez da fração de pedidos bons: a média esconde a cauda, como você viu na aula de percentis. O segundo é contar só o que a aplicação registrou, e esquecer o pedido que nem chegou. A fonte certa é o log do balanceador, com uma sonda externa para o que nem entra.
No alarme, a IA costuma propor "taxa de erro acima do SLO em cinco minutos". Isso toca a cada soluço e não diz quanto do orçamento foi gasto. Peça as três janelas da velocidade de gasto, e confira um dos números: catorze vírgula quatro vezes, por uma hora, gasta dois por cento do mês.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: converta os noves em minutos, defina o que conta como fora do ar, e escreva um SLO com orçamento de erro.
Na próxima aula: como perder uma parte do sistema sem perder o todo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um fornecedor oferece 99,95% de disponibilidade mensal. O seu deploy de hoje para o sistema por 15 minutos, uma vez por semana. Esse ritmo de deploy cabe no orçamento? Mostre a conta (mês de 30 dias). *(→ §2, §3)*
2. O seu SLO é 99,9% em 30 dias. Na primeira semana, uma queda gastou 35 dos ~43 minutos do mês. O time quer subir uma migração grande amanhã. O que o orçamento de erro diz, e o que precisava estar combinado antes? *(→ §3, §7)*
3. Seu serviço depende, ao mesmo tempo, de duas peças com 99,9% cada. O time propõe prometer 99,9% no contrato e medir só nos logs do próprio servidor. Aponte os problemas. *(→ §3, §4, §5)*

<details><summary>Respostas</summary>

1. Não cabe. 0,05% de 30 dias = 0,0005 × 43.200 min ≈ 21,6 min por mês. Quatro deploys de 15 min somam 60 min: quase três vezes o orçamento, antes de qualquer queda de verdade. O caminho é o deploy sem parada (aula 7.7), não aceitar um número menor (§2, §3).
2. Sobram ~8 min no mês: a mudança arriscada espera, ou sai de um jeito que gaste quase nada (entregar aos poucos, com volta rápida, é assunto da aula 7.7). Quem decide é a política do orçamento, combinada antes, por escrito, entre engenharia e produto; sem ela, a discussão acontece no pior momento (§3, §7).
3. Primeiro: com as duas em série, o máximo é 0,999 × 0,999 ≈ 99,8%, abaixo do prometido; só promete mais quem funciona sem uma delas (degradação) ou tem cópias independentes. Segundo: medir só no servidor não vê o pedido que falhou antes de chegar (DNS, rede, balanceador); falta uma sonda externa ou a medida do balanceador. Terceiro: o SLA do contrato deveria ficar abaixo do SLO interno, não igual a ele (§5, §4, §3).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha um serviço do clone (ou de um app seu), por exemplo "criar pedido".
2. Escreva o **SLI** em uma linha: o que conta como pedido bom (status e tempo máximo) e onde se mede.
3. Escreva o **SLO** como cláusula: a porcentagem, a janela, o que conta como ruim, o que não conta e onde se mede. Converta o que sobra em **orçamento de erro** por mês, em minutos, e escreva em uma linha o que acontece quando ele acaba.
4. Liste as dependências em série desse serviço e faça a conta da disponibilidade máxima que elas deixam.
5. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para montar a tabela de noves por dia, por mês e por ano. Refaça você mesmo duas linhas com a calculadora e confira se bateu.

## Frase-resumo

> **Converta os noves em minutos, defina o que conta como fora do ar e escreva um SLO com orçamento de erro.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Disponibilidade | a fração do tempo (ou dos pedidos) em que o sistema responde como deveria |
| "Noves" | jeito de falar da disponibilidade: três noves = 99,9% |
| SLI (indicador de nível de serviço) | o que se mede, por exemplo a fração de pedidos bons |
| SLO (objetivo de nível de serviço) | quanto do indicador o time quer, numa janela de tempo |
| SLA (acordo de nível de serviço) | a promessa em contrato, com consequência se não for cumprida |
| Orçamento de erro | o que sobra entre 100% e o SLO; o quanto se pode falhar no período |
| Dependência em série | peça sem a qual o serviço não responde; as indisponibilidades se somam |
| Velocidade de gasto (*burn rate*) | quantas vezes mais rápido que o normal o orçamento de erro está sendo gasto; é a base do alarme do SLO |
| Política do orçamento de erro | o acordo escrito do que acontece quando o orçamento acaba (por exemplo, só correções até ele voltar) |
