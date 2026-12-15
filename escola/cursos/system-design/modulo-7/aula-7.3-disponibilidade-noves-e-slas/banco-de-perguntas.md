# Banco de perguntas — Aula 7.3 — Disponibilidade, "noves" e SLAs

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- Disponibilidade como fração do tempo ou dos pedidos → §2, A1
- "Noves" e a escada (cada nove divide o tempo por dez) → §2
- SLI, SLO e SLA, e por que o SLA fica abaixo do SLO → §3
- Orçamento de erro → §3
- SLO como cláusula: o que conta como ruim, o que não conta, onde se mede, janela → §4
- Velocidade de gasto (*burn rate*) e o alarme por ela → §4, A2
- Dependências em série e cópias em paralelo → §5, A4
- Política do orçamento de erro → §3, §7

### Números e contas
- Minutos permitidos = (1 − SLO) × minutos da janela; 99,5% = 432 s/dia → §2, A1
- Conta inversa: % = 1 − tempo fora ÷ tempo total → A1
- Velocidade de gasto = taxa de ruins observada ÷ (1 − SLO); dias até zerar = janela ÷ velocidade → §4, A2
- Série: a₁ × a₂ × …; paralelo: 1 − (1 − a)ⁿ, só se independentes → §5, A4
- 14,4× em 1 h ≈ 2% do orçamento de 30 dias → A2

### Como fazer
- Converter noves em minutos e refazer a tabela → §2, A1
- Calcular o SLI a partir dos logs (bons ÷ válidos) → A3
- Medir onde o usuário está: balanceador + sonda externa → §4, A3
- Escrever o SLO como cláusula e a política do orçamento → §4, §7 (exercício)

### Julgamento
- 100% é o alvo errado; escolher o número que o negócio precisa → §6
- O SLO só muda decisão se a política do orçamento foi combinada antes → §7
- Orçamento sobrando também é informação (dá para arriscar mais, ou o SLO está frouxo) → A2
- Disponibilidade por tempo × por pedidos: quando cada uma engana → A1
- Deploy que para gasta orçamento → §7

### Crenças erradas (com o caso que refuta)
- "99,5% é quase 100%" → refuta: 7 min 12 s por dia, ~3 h 39 min por mês → §1, §2
- "Fora do ar é só servidor desligado" → refuta: lentidão, timeout, erro de DNS contam para o usuário → §3, §7
- "Média de latência abaixo do limite = SLO cumprido" → refuta: a média esconde a cauda (aula 6.2) → §9
- "Medir nos logs do servidor basta" → refuta: o pedido que nem chegou → §4, §9
- "Três peças de 99,9% dão 99,9%" → refuta: 0,999³ ≈ 99,7% → §5
- "Duas cópias de 99% dão 99,99% sempre" → refuta: modo comum (aula 7.2) → §5
- "Alarme a cada erro é mais seguro" → refuta: acorda gente por erro isolado; o alarme olha a velocidade → §4

### Casos reais
- A cláusula de 99,5% num contrato (aula 5.2) → §1
- Google SRE (2016) e SRE Workbook (2018): orçamento de erro, política, alerta por velocidade de gasto → §3, §4, A2
- Página de status pública de provedores, com régua de 90 dias → §7

### Ligações
- Vem de: aula 5.2 (disponibilidade é contrato, a conta dos 99,5%) → aula 5.2 §5; aula 6.2 (percentis, a média mente) → aula 6.2 §2, §3; aula 7.2 (modo comum) → aula 7.2 §4
- Vai para: 7.4 (funcionar sem uma dependência), 7.6 (medir o SLI), 7.7 (deploy sem parada) — não cobrados aqui
- Confunde-se com: SLA × SLO (contrato externo × meta interna); disponibilidade × desempenho (a lentidão entra no SLI só se a cláusula disser) → §3, §4

## Objetivos

Ao final, o aluno consegue:
- **O1** calcular quanto tempo fora do ar uma porcentagem permite, e a porcentagem que um tempo fora do ar dá (§2, A1)
- **O2** diferenciar SLI, SLO e SLA e explicar por que o SLA fica abaixo do SLO (§3)
- **O3** decidir o que conta como pedido ruim e onde medir, escrevendo o SLO como cláusula (§4)
- **O4** calcular a velocidade de gasto e em quanto tempo o orçamento acaba, e explicar por que o alarme olha a velocidade (§4, A2)
- **O5** calcular a disponibilidade máxima de dependências em série e de cópias em paralelo (§5, A4)
- **O6** encontrar e calcular o SLI a partir dos logs e interpretar o resultado (A3)
- **O7** decidir o que fazer com o orçamento de erro (§3, §7, A2)
- **O8** criticar 100% como alvo, a média como SLI e a medida só no servidor (§6, §9)

## Banco de perguntas

**P1 · O1 · calcular · → §2, A1**
Um contrato pede 99,8%. Quanto tempo fora do ar isso permite por dia e por mês de 30 dias?
- *Gabarito:* 0,2% = 0,002. Dia: 0,002 × 86.400 s = **172,8 s ≈ 2 min 53 s**. Mês: 0,002 × 43.200 min = **86,4 min ≈ 1 h 26 min**.
- *Erro típico:* usar 0,2 em vez de 0,002 (esquecer que é porcentagem) e chegar a quase 5 horas por dia.

**P2 · O1 · calcular · → A1**
No mês passado (30 dias), o sistema ficou 2 horas fora do ar, somando todas as quedas. Qual foi a disponibilidade? Ela cumpre três noves?
- *Gabarito:* 30 dias = 43.200 min. 1 − 120 ÷ 43.200 ≈ **99,72%**. Não cumpre 99,9% (que permite ~43 min).
- *Erro típico:* dividir 2 h por 24 h ("8% fora") e misturar a janela de um dia com o mês.

**P3 · O2 · diferenciar · → §3**
No app de um banco digital, classifique: (a) "das transferências Pix iniciadas, a fração concluída em até 5 s"; (b) "99,95% em 30 dias corridos"; (c) "se a disponibilidade mensal ficar abaixo de 99,9%, crédito de 10% na mensalidade da empresa cliente".
- *Gabarito:* (a) SLI, o que se mede; (b) SLO, a meta interna sobre o SLI; (c) SLA, a promessa em contrato com consequência. Repare que o SLA (99,9%) fica abaixo do SLO (99,95%).
- *Erro típico:* chamar (b) de SLA porque tem um número. O que define o SLA é estar no contrato com consequência.

**P4 · O2 · explicar · → §3**
Explique por que o SLA deve ficar abaixo do SLO, e o que acontece se forem iguais.
- *Gabarito:* o SLO é o alarme interno: quando ele é ameaçado, o time reage antes de chegar ao ponto em que paga multa. Se forem iguais, o primeiro sinal de problema já é o prejuízo contratual; não sobra margem para corrigir.
- *Erro típico:* "o SLA deve ser maior para impressionar o cliente". Prometer acima da meta interna é prometer o que você não planeja entregar.

**P5 · O3 · decidir · → §4**
O SLO de "criar pedido" diz: ruim = erro do servidor, resposta acima de 1 s ou tempo esgotado; não conta = erro do cliente. Classifique cada evento como bom, ruim ou fora da conta: (a) 503 do servidor; (b) 422 por formulário com CEP inválido; (c) 201 em 1,4 s; (d) 201 em 300 ms; (e) 504 gerado pelo balanceador porque o servidor não respondeu; (f) usuário não conseguiu resolver o nome por DNS errado configurado por vocês.
- *Gabarito:* (a) ruim; (b) fora da conta (erro do cliente); (c) ruim (passou de 1 s); (d) bom; (e) ruim (tempo esgotado), e só aparece se você mede no balanceador; (f) ruim para o usuário, mas só aparece numa sonda externa: nenhum log do servidor ou do balanceador vê esse pedido.
- *Erro típico:* contar (c) como bom porque deu 201. A cláusula diz que lento também é ruim.

**P6 · O4 · calcular · → A2**
SLO de 99,5% em 28 dias. Na última hora, 3% dos pedidos foram ruins. Qual a velocidade de gasto? Se continuar assim, em quantos dias o orçamento acaba? Quanto do orçamento essa hora gastou?
- *Gabarito:* permitido = 0,5%. Velocidade = 3% ÷ 0,5% = **6×**. Dias até zerar = 28 ÷ 6 ≈ **4,7 dias**. A janela tem 672 h; uma hora a 6× gasta 6 ÷ 672 ≈ **0,9%** do orçamento. Pela tabela de A2, 6× merece alarme se durar umas 6 horas (≈ 5% do orçamento); por uma hora só, não acorda ninguém.
- *Erro típico:* dividir 3% por 99,5% (a meta, não o permitido), ou achar que "3% de erro" é pouco porque é um número pequeno.

**P7 · O5 · calcular · → §5**
O serviço depende, ao mesmo tempo, do banco (99,95%), da autenticação (99,9%) e do cache (99,99%). Qual a disponibilidade máxima, e quantos minutos fora por mês de 30 dias isso dá? E se o cache fosse duas cópias independentes de 99% cada, em vez de uma de 99,99%?
- *Gabarito:* 0,9995 × 0,999 × 0,9999 ≈ **99,84%**, ≈ 0,0016 × 43.200 ≈ **69 min/mês**. Duas cópias de 99%, independentes: 1 − 0,01 × 0,01 = **99,99%**, o mesmo número; mas só se elas não caírem juntas.
- *Erro típico:* tirar a média (99,95%) ou pegar a pior peça (99,9%). Em série, as indisponibilidades se somam.

**P8 · O6 · achar · → §4, A3**
Para calcular o SLI de "criar pedido", de onde você tira os dados? E como mede os pedidos que nem chegam ao seu servidor?
- *Gabarito:* dos logs do balanceador (cada pedido com status e tempo de resposta, inclusive os que ele mesmo devolveu por tempo esgotado), ou dos logs da aplicação, sabendo que eles perdem o que não chegou. Para o que não chega (DNS, rede, certificado), uma **sonda externa**: um programa rodando fora da sua infraestrutura que faz o pedido de tempos em tempos e registra se deu certo.
- *Erro típico:* "dos logs do servidor, que têm tudo". Eles não têm o pedido que morreu antes de chegar.

**P9 · O6 · interpretar · → §4, A3**
Os logs do balanceador de 30 dias mostram, para "criar pedido": 200.000 pedidos no total; 6.000 com erro do cliente (4xx); 150 erros do servidor (5xx); 90 respostas com sucesso mas acima de 1 s; 10 tempos esgotados (504 do próprio balanceador, fora dos 150). O SLO é 99,9%. Qual o SLI, e o orçamento foi cumprido?
- *Gabarito:* válidos = 200.000 − 6.000 = 194.000. Ruins = 150 + 90 + 10 = 250. SLI = 193.750 ÷ 194.000 ≈ **99,87%**. O orçamento permitia 0,1% × 194.000 = 194 ruins; foram 250 (≈ 129% do orçamento). **Não cumpriu.**
- *Erro típico:* esquecer os 90 lentos (só contar erros) e achar 99,92%, "cumprido".

**P10 · O7 · decidir · → §3, §7, A2**
Faltam 5 dias para fechar a janela de 30 dias, e o time gastou só 10% do orçamento de erro. O que esse número diz, e o que vocês podem fazer com ele?
- *Gabarito:* há folga: o time pode arriscar mais (entregar com mais frequência, fazer a migração adiada, rodar um experimento de falha). Se isso acontece todo mês, vale perguntar se o SLO está frouxo demais para o que o negócio precisa, ou se o time está sendo cauteloso demais. Orçamento existe para ser gasto com mudanças.
- *Erro típico:* "ótimo, vamos subir o SLO para 99,99%". Subir o número sem necessidade do negócio multiplica o custo (§6) e corta a velocidade de entrega.

**P11 · O8 · refutar · → §6**
O diretor quer "100% de disponibilidade" no contrato novo. Responda.
- *Gabarito:* 100% é o alvo errado: cada nove a mais multiplica o custo, e o usuário não percebe a diferença acima de certo ponto, porque o celular e a rede dele falham mais que isso. E 100% significa orçamento zero: nenhum deploy, nenhuma mudança arriscada pode falhar nunca. Escolha o número que o negócio precisa e escreva o SLO abaixo de 100%, com o SLA abaixo dele.
- *Erro típico:* negociar 99,999% como "quase 100%". São 26 segundos por mês: exige uma operação que o negócio raramente paga.

**P12 · O8 · refutar · → §9; aula 6.2 §2**
Um colega mostra: "a latência média de criar pedido é 180 ms, então cumprimos o SLO de 300 ms". O que falta nesse argumento?
- *Gabarito:* a média esconde a cauda: com média de 180 ms, uma parte dos pedidos pode levar segundos. O SLI certo é a **fração de pedidos bons** (quantos responderam com sucesso em até 300 ms), não a média.
- *Erro típico:* trocar a média pela mediana. Continua sendo um número só, e não diz quantos pedidos passaram do limite.

**P13 · O4 · explicar · → §4**
Explique por que o alarme do SLO olha a velocidade de gasto do orçamento, e não cada erro.
- *Gabarito:* erros isolados fazem parte do orçamento; acordar alguém para cada um gera alarmes que ninguém leva a sério. O que importa é se, no ritmo atual, o orçamento vai acabar antes da janela: um gasto 14 vezes mais rápido que o normal acaba com o mês em uns dois dias, e isso pede ação agora.
- *Erro típico:* "alarme por erro é mais seguro". Mais alarme não é mais segurança: é mais ruído, e o alarme importante se perde.

**P14 · O8 · interpretar · → §9, A3**
Você pediu à IA o SLI de "buscar produto" (cláusula: responder com sucesso em até 500 ms). Ela devolveu:
`SELECT avg(duracao_ms) FROM log_aplicacao WHERE rota = 'GET /produtos' AND momento >= now() - interval '30 days';` · resultado: `212` · "SLI: 212 ms, dentro do SLO de 500 ms".
O que está errado na consulta e na leitura dela? Como fica o certo?
- *Gabarito:* três coisas. (1) A média não é SLI: 212 ms de média cabem com 5% dos pedidos acima de 2 s; a cauda some. O SLI é a fração de pedidos válidos que deram certo **e** ficaram em até 500 ms. (2) Não filtra status: um erro rápido entra como "bom". (3) A fonte é o log da aplicação, que não vê o pedido que nem chegou (504 do balanceador, DNS, certificado). O certo: contar no log do balanceador `status < 400 AND duracao_ms <= 500`, dividir pelos válidos (sem os 4xx), e somar uma sonda externa.
- *Erro típico:* corrigir só a média para o p99 e manter o resto. O p99 ainda não diz a fração de pedidos bons, nem vê o que não chegou ao servidor.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5 · O4: P6, P13 · O5: P7 · O6: P8, P9 · O7: P10 · O8: P11, P12, P14.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P2 usa a conta inversa de A1; P6 a fórmula e a tabela de A2; P8–P9 a receita de A3 (bons ÷ válidos, sonda externa); P12 também a aula 6.2 §2 (a média mente).
- **Todo item do mapa tem seção:** sim; as ligações para aulas posteriores não são cobradas.
- **Contagem por tipo:** explicar 2 (P4, P13) · calcular 4 (P1, P2, P6, P7) · achar 1 (P8) · diferenciar 1 (P3) · decidir 2 (P5, P10) · refutar 2 (P11, P12) · interpretar 2 (P9, P14). **Total: 14.**

## Revisão
- 2026-12-15 (revisão 2): mapa em 7 camadas; objetivos O1–O8; "Para aprofundar" novo com A1 (por tempo × por pedidos, e a conta inversa), A2 (a conta da velocidade de gasto, com a tabela de alarmes do SRE Workbook), A3 (calcular o SLI a partir dos logs, com consulta de exemplo, e a sonda externa) e A4 (série e paralelo, com o que entra na conta). Narração sem mudança (862 palavras). Teste da aula mantido, com ponteiros. Lacunas que ficaram: SLO de latência por percentil (só a fração de bons é ensinada) e ferramentas de monitoramento (7.6).
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§8), com A1–A4 narrados em TELA/NARRAÇÃO (876 palavras, ≈ 5 min); sem teto de tempo; narração total 1738 palavras (~9,9 min). Ponteiros `→ An` mantidos.
- 2026-12-15 — checagem de fatos: 3 confirmados (as três linhas da tabela 14,4×/6×/1× do SRE Workbook), 0 corrigidos, 0 sem fonte
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P14 (interpretar a consulta de SLI que a IA escreveu, → §9, A3). Total 14.
