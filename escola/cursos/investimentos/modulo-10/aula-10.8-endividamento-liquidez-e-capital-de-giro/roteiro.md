# Aula 10.8 — Endividamento, liquidez e capital de giro

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Contabilidade para investidor |
| Duração-alvo | ~9,0 min de narração (≈ 1573 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula a dívida líquida e a razão dívida líquida/EBITDA (com e sem arrendamentos, e sabe que o contrato de dívida tem a sua própria definição); explica o que é uma cláusula de dívida (covenant) e o que acontece quando ela é quebrada; calcula a liquidez corrente, seca e imediata e diz o que as distorce; calcula a necessidade de capital de giro (NCG), os prazos médios de recebimento, de estoque e de pagamento e o ciclo de caixa; calcula a cobertura de juros; e julga o risco de uma empresa pela combinação desses números. |
| Pré-requisito | Aula 10.7 (alavancagem na DuPont, → aula 10.7 A4); usa o caixa e a dívida do balanço (→ aula 10.2 A3), o EBITDA (→ aula 10.3 A3), as contas de capital de giro (→ aula 10.1 A3), os juros pagos na DFC (→ aula 10.4 A5) e a ressalva da Brava (→ aula 10.5 §3) |
| Fontes (internas, não narradas) | `09-analise-fundamentalista.md` AF3 ("endividamento, liquidez, prazos… NCG e ciclo de caixa") e §3 · **CVM Dados Abertos, DFP 2025**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (lido 2026-12-15): **WEG** (consolidado, R$ mil, 31/12/2025 e 2024): empréstimos e financiamentos 3.549.314 + 1.041.508 (2024: 2.850.956 + 744.281); caixa e equivalentes 6.296.498; aplicações 983.367 + 14.263; arrendamentos 221.934 + 625.219; EBITDA (EBIT 7.998.741 + D&A 1.001.296); ativo circulante 26.910.845; passivo circulante 17.386.401 (2024: 27.221.359 / 15.454.265); estoques 9.911.053; clientes 7.837.018; fornecedores 2.789.346; adiantamento de clientes 4.693.390; dividendos e JCP a pagar no circulante 1.759.319; receita 40.804.110; custo 27.122.477; passivo total 24.091.666; ativo total 42.645.030 · **Brava Energia** (CD_CVM 025291, consolidado, R$ mil): empréstimos e financiamentos 1.039.635 + 15.408.422 (2024: 941.440 + 18.002.620); caixa e equivalentes 889.391 + aplicações 4.714.621 (2024: 3.171.958 + 2.478.729); resultado antes do financeiro 2.216.183 (2024: 2.497.268); depreciação e amortização 2.435.759 (2024: 1.246.205); juros pagos 1.706.451 + 1.453; ativo circulante 2024 9.205.489; passivo circulante 2024 5.438.248 · **relatório da EY sobre a Brava** (11/03/2026, `..._parecer_2025.csv`): índice "Dívida Financeira Líquida/EBITDA Ajustado, previsto nos instrumentos de emissão… não foi atendido em 31 de dezembro de 2024"; pelos "parágrafos 73 e 74 do CPC 26 (IAS1)" as dívidas deveriam ser reclassificadas para o circulante; diferença de R$ 7.559.364 mil no consolidado · a exceção "salvo dispensa dos credores obtida antes da data do balanço" (IA2 e teste 1): **[não verificado: o texto dos itens 73–74 do CPC 26 não foi aberto nesta revisão; só a citação no relatório da EY]** · contas de dívida líquida, liquidez, NCG, prazos e cobertura: nossas · exemplo da Loja: **[exemplo]** |
| Caso real | Duas empresas nos extremos, pelos arquivos da CVM. A WEG em 31/12/2025: mais caixa que dívida (caixa líquido de R$ 2,70 bi), liquidez corrente de 1,55 e um ciclo de caixa de cerca de 166 dias. A Brava Energia: dívida líquida/EBITDA de 3,6 vezes em 2024 (2,3 em 2025, pela nossa conta), a quebra do índice previsto nos contratos em 2024 e a ressalva do auditor: com a dívida no curto prazo, a liquidez corrente de 2024 cairia de 1,69 para 0,71. Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). Usa a ressalva da Brava, apresentada na 10.5, pelo lado da liquidez. EV/EBITDA (que usa a dívida líquida) fica para a aula 12.4 (só menção). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas pessoas com a mesma dívida, "R$ 200.000". Uma ganha R$ 20.000 por mês e tem R$ 150.000 aplicados; a outra ganha R$ 5.000 e não tem nada guardado. Legenda: "quem está endividado?".

**NARRAÇÃO:**
Duas pessoas devem duzentos mil reais. Uma ganha vinte mil por mês e tem cento e cinquenta mil aplicados. A outra ganha cinco mil e não tem reserva. A dívida é a mesma; o risco, não. Com empresas é igual: o tamanho da dívida não diz nada sozinho. Esta aula mede a dívida contra o caixa, contra a geração de caixa e contra o prazo.

### 2. O conceito: três perguntas sobre o risco (≈ 1 min 50 s)

**TELA:** três perguntas, cada uma com o seu indicador. "1 · A dívida é grande para o que a empresa gera? → dívida líquida ÷ EBITDA". "2 · Ela paga o que vence nos próximos 12 meses? → liquidez corrente = ativo circulante ÷ passivo circulante". "3 · Quanto dinheiro fica preso no dia a dia? → capital de giro e ciclo de caixa". Embaixo: "dívida líquida = empréstimos e debêntures − caixa e aplicações".

**NARRAÇÃO:**
Três perguntas resumem o risco financeiro de uma empresa.
Primeira: a dívida é grande para o que ela gera? A **dívida líquida** é a dívida bancária menos o caixa e as aplicações: o que sobraria de dívida se a empresa usasse todo o dinheiro que tem para pagar. Divida pelo EBITDA do ano. O resultado diz, de forma grosseira, quantos anos de geração operacional pagariam a dívida.
Segunda: ela consegue pagar o que vence logo? A **liquidez corrente** divide o ativo circulante pelo passivo circulante: o que vira dinheiro em doze meses, contra o que precisa ser pago em doze meses. Acima de um, sobra; abaixo, falta.
Terceira: quanto dinheiro fica preso no dia a dia? Toda empresa precisa financiar clientes e estoques, e é financiada em parte por fornecedores. A diferença é a **necessidade de capital de giro**. E o **ciclo de caixa** diz quantos dias o dinheiro fica preso entre pagar o fornecedor e receber do cliente.

### 3. Exemplo real: WEG e Brava (≈ 1 min 30 s)

**TELA:** duas colunas, R$ bilhões. "WEG 2025: dívida 4,59 − caixa e aplicações 7,29 = −2,70 (caixa líquido) · EBITDA 9,00 · DL/EBITDA −0,30x · liquidez corrente 1,55". "Brava 2024: dívida 18,94 − caixa e aplicações 5,65 = 13,29 · EBITDA 3,74 · DL/EBITDA 3,55x · Brava 2025: 16,45 − 5,60 = 10,84 · EBITDA 4,65 · 2,33x". Um selo vermelho na Brava: "índice do contrato não atendido em 31/12/2024 (relatório do auditor)". Rodapé: "CVM, Dados Abertos, DFP 2025; contas nossas. Casos de estudo".

**NARRAÇÃO:**
Duas empresas reais, em bilhões.
A WEG, no fim de 2025, tinha quatro vírgula seis de dívida e sete vírgula três de caixa e aplicações. A dívida líquida é negativa: menos dois vírgula sete. Ela tem **caixa líquido**. Dívida líquida sobre EBITDA: menos três décimos.
A Brava Energia, petroleira, no fim de 2024: dezoito vírgula nove de dívida, cinco vírgula sete de caixa. Dívida líquida de treze vírgula três, contra um EBITDA de três vírgula sete. Três vezes e meia. Em 2025, a dívida caiu e o EBITDA subiu: dois vírgula três vezes.
E o mais importante: os contratos da dívida da Brava exigiam um limite para um índice parecido com esse, e, como você viu na aula de auditoria, no fim de 2024 o limite não foi cumprido. Quando isso acontece, os credores podem cobrar antes do prazo.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Dívida: ROE maior (aula 10.7), juros dedutíveis, crescer mais rápido". "Mas: juros fixos com receita que varia, prazos que vencem, cláusulas que podem antecipar tudo". No meio: "caixa líquido = mais segurança, menos retorno sobre o patrimônio".

**NARRAÇÃO:**
Dívida não é boa nem ruim em si. Ela aumenta o retorno do acionista, como você viu na DuPont, e permite crescer mais rápido. Em troca, traz juros que vencem mesmo quando as vendas caem, e cláusulas que podem antecipar tudo. E o oposto também tem custo: caixa demais parado rende menos que o negócio.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "olhe o cronograma de vencimento da dívida na nota de empréstimos".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: além do tamanho da dívida, olhe quando ela vence, na nota de empréstimos. Uma dívida grande que vence em dez anos é muito diferente de uma que vence no ano que vem.

### 6. Aprofundando (≈ 5 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · dívida líquida e DL/EBITDA, com cuidado", "A2 · covenants: quando a dívida vence antes", "A3 · liquidez: corrente, seca e imediata", "A4 · capital de giro e ciclo de caixa", "A5 · cobertura de juros, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: dívida líquida sobre EBITDA, liquidez corrente e capital de giro, e dois casos nos extremos. Agora, cinco partes: os cuidados com a dívida líquida, as cláusulas dos contratos, os três índices de liquidez, o capital de giro em dias, e a cobertura de juros, com as crenças erradas.

#### A1 — Dívida líquida e DL/EBITDA, com cuidado

**TELA:** a WEG com e sem arrendamentos, R$ bilhões. "Sem: 4,59 − 7,29 = −2,70 → −0,30x". "Com arrendamentos (0,85): 5,44 − 7,29 = −1,86 → −0,21x". Uma régua genérica de leitura "[análise]": "abaixo de 1x: folgada · 1x a 3x: depende do setor e da estabilidade · acima de 3x: pede atenção". Um aviso: "o contrato define a 'dívida líquida' e o 'EBITDA ajustado' dele: o seu cálculo não é o do covenant".

**NARRAÇÃO:**
Três cuidados com a dívida líquida.
Primeiro: arrendamentos entram ou não? Na WEG, somando os aluguéis longos, a dívida líquida continua negativa, menos um vírgula nove. Não muda a conclusão aqui, mas numa rede de lojas muda tudo. Escolha e diga a escolha.
Segundo: que EBITDA? O do ano, pela regra da CVM. Quando a empresa está crescendo ou acabou de comprar outra, o dos últimos doze meses, da aula de onde achar os dados, é mais justo.
Terceiro: o contrato da dívida tem as suas próprias definições. O índice que os credores acompanham costuma usar um EBITDA ajustado e uma dívida definidos no contrato. A sua conta é uma aproximação, não a do covenant.
E uma régua de leitura, raciocínio nosso: abaixo de uma vez, folgada; de uma a três, depende do setor e da estabilidade da receita; acima de três, pede atenção. Uma empresa de energia com contratos longos aguenta mais que uma varejista.

#### A2 — Covenants: quando a dívida vence antes

**TELA:** um contrato de debênture "[exemplo]" com uma cláusula destacada: "dívida líquida/EBITDA ajustado ≤ 3,0x, medido a cada trimestre; se descumprido, os credores podem declarar o vencimento antecipado". Depois, a Brava em 31/12/2024, R$ bilhões: "ativo circulante 9,21 · passivo circulante publicado 5,44 → liquidez 1,69" → "com os 7,56 que o auditor diz que deveriam estar no circulante: 5,44 + 7,56 = 13,00 → liquidez 0,71". Rodapé: "CPC 26, itens 73–74, citados no relatório da EY".

**NARRAÇÃO:**
Um **covenant** é uma condição que os credores colocam no contrato. A mais comum é um limite para a dívida líquida sobre o EBITDA, medido a cada trimestre. Se a empresa passa do limite, os credores podem declarar o **vencimento antecipado**: a dívida de longo prazo vira dívida para já.
Por isso a norma contábil diz que, se o limite foi quebrado na data do balanço, essa dívida deve ir para o passivo circulante. Foi o que a Brava não fez em 2024, e o que o auditor ressalvou.
Veja o efeito na liquidez. Com o balanço como publicado, o ativo circulante de nove vírgula dois contra um passivo circulante de cinco vírgula quatro: liquidez de um vírgula sete, confortável. Colocando no curto prazo os sete vírgula seis bilhões que o auditor apontou, o passivo circulante vai a treze, e a liquidez cai para zero vírgula sete. A mesma empresa, a mesma dívida, outra leitura. Por isso as notas de empréstimos e o relatório do auditor vêm antes dos índices.

#### A3 — Liquidez: corrente, seca e imediata

**TELA:** a WEG em 31/12/2025, R$ bilhões. "Corrente = 26,91 ÷ 17,39 = 1,55". "Seca = (26,91 − estoques 9,91) ÷ 17,39 = 0,98". "Imediata = caixa 6,30 ÷ 17,39 = 0,36". Um zoom no passivo circulante: "adiantamentos de clientes 4,69 (pagos com produto) · dividendos e JCP a pagar 1,76". Em 2024: "corrente 1,76".

**NARRAÇÃO:**
Há três índices de liquidez, do mais largo ao mais estreito.
A **corrente**, que você já conhece: todo o ativo circulante sobre todo o passivo circulante. Na WEG, um vírgula cinco cinco.
A **seca** tira os estoques, que podem demorar a virar dinheiro ou perder valor. Na WEG, quase um.
A **imediata** usa só o caixa. Na WEG, trinta e seis centésimos.
Agora, o julgamento. No passivo circulante da WEG há quatro vírgula sete de adiantamentos de clientes, que a empresa paga entregando produtos, não dinheiro, e um vírgula oito de dividendos já declarados. Um índice olha só os totais e não sabe disso. Por isso, a liquidez se lê junto com a composição do passivo, como na aula de balanço.
E repare na queda de um vírgula sete seis para um vírgula cinco cinco de um ano para o outro. Parte vem do caixa usado para pagar dividendos.

#### A4 — Capital de giro e ciclo de caixa

**TELA:** uma linha do tempo de dias. "Compra a matéria-prima → paga o fornecedor (PMP ≈ 38 dias) → o produto fica em estoque (PME ≈ 133 dias) → vende a prazo → recebe (PMR ≈ 70 dias)". "Ciclo de caixa = 70 + 133 − 38 = 166 dias". As fórmulas: "PMR = clientes ÷ receita × 365 · PME = estoques ÷ custo × 365 · PMP = fornecedores ÷ custo × 365". Depois: "NCG ≈ clientes 7,84 + estoques 9,91 − fornecedores 2,79 − adiantamentos 4,69 = 10,27 (≈ 25% da receita)". Um exemplo "[exemplo] Loja": "vende R$ 1,2 mi/ano; NCG de 25% → crescer R$ 400 mil em vendas prende ≈ R$ 100 mil".

**NARRAÇÃO:**
O dinheiro do dia a dia faz uma viagem: a empresa compra a matéria-prima, paga o fornecedor depois de um tempo, produz, guarda em estoque, vende a prazo e, por fim, recebe.
Três prazos medem essa viagem, em dias. O **prazo médio de recebimento**: clientes divididos pela receita, vezes trezentos e sessenta e cinco. Na WEG, setenta dias. O **prazo médio de estoque**: estoques sobre o custo, vezes trezentos e sessenta e cinco. Cento e trinta e três dias: motores e equipamentos grandes ficam muito tempo em produção. O **prazo médio de pagamento**: fornecedores sobre o custo. Trinta e oito dias.
O **ciclo de caixa** é recebimento mais estoque menos pagamento: cento e sessenta e seis dias em que o dinheiro da WEG fica preso, financiado por ela.
Em reais, a **necessidade de capital de giro**, numa forma simples: clientes mais estoques, menos fornecedores e adiantamentos de clientes. Na WEG, dez bilhões, cerca de um quarto da receita.
A consequência prática: crescer consome caixa. Se uma empresa precisa de vinte e cinco centavos de giro para cada real a mais de vendas, crescer quatrocentos mil reais prende cem mil. Por isso empresas que crescem rápido podem lucrar e ficar sem caixa, a história da primeira aula do módulo.

#### A5 — Cobertura de juros, e as crenças erradas

**TELA:** a conta "cobertura = EBITDA ÷ juros pagos": "Brava 2025: 4,65 ÷ 1,71 = 2,7x". "WEG 2025: juros pagos 0,18 · cobertura muito alta". Depois, quatro frases que ganham ✗: "dívida é sempre ruim", "liquidez corrente acima de 1 = empresa segura", "empresa com caixa líquido não tem risco", "dívida líquida negativa é dinheiro parado à toa".

**NARRAÇÃO:**
Um último índice: a **cobertura de juros**. Divida o EBITDA pelos juros pagos no ano, que você acha na demonstração do caixa. Diz quantas vezes a geração operacional cobre os juros. Na Brava em 2025, dois vírgula sete vezes. Na WEG, os juros pagos são tão pequenos que a cobertura é altíssima. Abaixo de duas vezes, qualquer tropeço na operação aperta.
E as crenças erradas.
"Dívida é sempre ruim." Dívida bem dimensionada, com prazo longo e custo menor que o retorno do negócio, aumenta o retorno do acionista.
"Liquidez corrente acima de um quer dizer empresa segura." A Brava mostrava um vírgula sete; com a dívida no lugar certo, zero vírgula sete.
"Empresa com caixa líquido não tem risco." O risco do negócio continua: margens, clientes, concorrência.
"Caixa líquido é dinheiro parado à toa." Pode ser prudência num setor cíclico, ou reserva para investir. O ROIC alto da WEG convive com caixa líquido.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: dívida líquida, DL/EBITDA e liquidez corrente. Depois, o aprofundamento: covenant, ciclo de caixa e leitura conjunta.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Empréstimos CP 300 e LP 1.200; debêntures LP 500; caixa 400; aplicações 200; EBITDA 800; ativo circulante 1.500; passivo circulante 1.000. Calcule dívida líquida, DL/EBITDA e liquidez corrente." A resposta. Marcas: "DL 1.400 ✓; 1,75x ✓; 1,5 ✓"; "esqueceu as debêntures ✗"; "não tirou as aplicações ✗". Lista "confira": "1 · dívida completa (CP + LP + debêntures)"; "2 · caixa completo"; "3 · que EBITDA".

**NARRAÇÃO:**
Dê à IA as linhas de dívida, caixa e circulante e peça os três indicadores.
Confira três pontos. Se a dívida incluiu curto prazo, longo prazo e debêntures. Se o caixa incluiu as aplicações. E se ela disse qual EBITDA usou: o do ano, ou dos últimos doze meses.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · O covenant é DL/EBITDA ≤ 3,0x. DL 3.300, EBITDA 1.000. O que acontece com a dívida de longo prazo no balanço?" Confira: "quebrado (3,3x); pela norma, vai para o circulante, salvo dispensa dos credores obtida antes da data do balanço [conferir na nota] ✓; 'nada muda' ✗". "2 · Ciclo de caixa: receita 2.000, custo 1.400, clientes 300, estoques 420, fornecedores 175." Confira: "PMR 54,8; PME 109,5; PMP 45,6; ciclo ≈ 119 dias ✓; PME sobre a receita ✗". "3 · Esta empresa é arriscada? [cole os índices]" Confira: "olha os três juntos e o vencimento da dívida ✓; conclui por um índice só ✗".

**NARRAÇÃO:**
Três pedidos.
Primeiro, um covenant quebrado. A resposta certa diz que a dívida tende a ir para o curto prazo, e que a nota explica se os credores dispensaram a cobrança. A errada diz que nada muda.
Segundo, o ciclo de caixa. O erro típico é calcular o prazo de estoque e o de fornecedores sobre a receita, em vez do custo. Refaça uma conta.
Terceiro, peça um julgamento. Desconfie de uma resposta que conclui por um índice só. Uma boa resposta olha dívida, liquidez, giro e cobertura juntos, e pergunta pelo vencimento.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: dívida líquida sobre EBITDA mede o tamanho da dívida; a liquidez, se a empresa paga o que vence; o ciclo de caixa, quanto dinheiro fica preso no dia a dia. E um covenant quebrado muda tudo: leia as notas e o auditor antes dos índices.
Na última aula do módulo, a pergunta por trás de todos os números: esse lucro é de verdade?

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Dívida bruta R$ 6 bi; caixa e aplicações R$ 1,5 bi; EBITDA R$ 1,5 bi; covenant de 2,5x. Qual o DL/EBITDA, e o que acontece com o balanço se esse for o número do contrato? *(→ §2, A2)*
2. Ativo circulante R$ 900 mi, sendo R$ 400 mi de estoques e R$ 150 mi de caixa; passivo circulante R$ 750 mi. Calcule as três liquidezes. *(→ A3)*
3. Receita R$ 3.650 mi; custo R$ 2.555 mi; clientes R$ 500 mi; estoques R$ 350 mi; fornecedores R$ 280 mi. Calcule PMR, PME, PMP e o ciclo de caixa. *(→ A4)*

<details><summary>Respostas</summary>

1. DL = 4,5; DL/EBITDA = **3,0x**, acima do limite de 2,5x: covenant quebrado; a dívida de longo prazo tende a ir para o circulante (salvo dispensa dos credores, ver a nota), e a liquidez piora. (§2, A2)
2. Corrente = 900 ÷ 750 = **1,2**; seca = 500 ÷ 750 = **0,67**; imediata = 150 ÷ 750 = **0,2**. (A3)
3. PMR = 500 ÷ 3.650 × 365 = **50 dias**; PME = 350 ÷ 2.555 × 365 = **50 dias**; PMP = 280 ÷ 2.555 × 365 = **40 dias**; ciclo = **60 dias**. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo)

1. Com a empresa do exercício da aula 10.6, calcule a dívida líquida com e sem arrendamentos e o DL/EBITDA (A1).
2. Abra a nota de empréstimos e anote: o cronograma de vencimento e os covenants, se houver, com o limite (§5, A2).
3. Calcule as três liquidezes e o ciclo de caixa, e escreva duas frases sobre o risco financeiro da empresa, usando os quatro números juntos (A3, A4, A5).

## Frase-resumo

> **Dívida líquida sobre EBITDA mede o tamanho da dívida; a liquidez, se a empresa paga o que vence; o ciclo de caixa, quanto dinheiro fica preso no dia a dia. E um covenant quebrado muda tudo: leia as notas e o auditor antes dos índices.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Dívida bruta | empréstimos, financiamentos e debêntures, de curto e longo prazo |
| Dívida líquida | dívida bruta menos caixa e aplicações |
| Caixa líquido | quando o caixa e as aplicações superam a dívida (dívida líquida negativa) |
| DL/EBITDA | dívida líquida ÷ EBITDA: quantos anos de geração operacional pagariam a dívida |
| Covenant | condição do contrato de dívida, como um limite de DL/EBITDA |
| Vencimento antecipado | quando os credores podem cobrar a dívida antes do prazo, por descumprimento |
| Liquidez corrente | ativo circulante ÷ passivo circulante |
| Liquidez seca | (ativo circulante − estoques) ÷ passivo circulante |
| Liquidez imediata | caixa ÷ passivo circulante |
| Necessidade de capital de giro (NCG) | dinheiro preso no dia a dia: clientes + estoques − fornecedores − adiantamentos (forma simples) |
| Prazo médio de recebimento (PMR) | clientes ÷ receita × 365 |
| Prazo médio de estoque (PME) | estoques ÷ custo × 365 |
| Prazo médio de pagamento (PMP) | fornecedores ÷ custo × 365 |
| Ciclo de caixa | PMR + PME − PMP: dias em que o dinheiro fica preso |
| Cobertura de juros | EBITDA ÷ juros pagos |
