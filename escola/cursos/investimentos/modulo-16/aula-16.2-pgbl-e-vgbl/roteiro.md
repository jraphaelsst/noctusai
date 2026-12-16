# Aula 16.2 — PGBL × VGBL

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 16 · Previdência (PGBL/VGBL) |
| Duração-alvo | ~9,9 min de narração (≈ 1.731 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diz quem pode deduzir o PGBL no imposto de renda (declaração completa, contribuição ao INSS ou a regime próprio, até 12% dos rendimentos tributáveis) e sobre o que incide o imposto no resgate de cada plano (PGBL: sobre o valor total resgatado; VGBL: só sobre o rendimento); calcula a economia de imposto de um aporte no PGBL pela alíquota marginal; explica que a dedução adia o imposto (não o perdoa) e o que fazer com a restituição; sabe que, desde 2026, aportes em VGBL acima de R$ 600 mil no ano pagam 5% de IOF sobre o excedente; escolhe entre PGBL e VGBL pelo tipo de declaração e pela renda; e refuta "PGBL é sempre melhor porque deduz" e "VGBL não paga imposto". |
| Pré-requisito | Aulas 16.1 (previdência aberta, plano e fundo, → aula 16.1 §2, A3, A4) e 3.2 (imposto sobre o ganho, tabela regressiva da renda fixa, → aula 3.2 §2, A1); usa alíquota e base de cálculo do imposto como apresentadas aqui |
| Fontes (internas, não narradas) | GRADE: "a escrever" · ANBIMA, *Programa Detalhado C-Pro I* v1.2 (revisado 04/06/2025, vigência 01/01/2026), https://www.anbima.com.br/data/files/9B/82/78/94/12793910A5947839EA2BA2A8/Programa-Detalhado-C-Pro-I.pdf (lido 2026-12-15): itens 3.3 (VGBL: 3.3.1, 3.3.4, 3.3.4.1), 3.4 (PGBL: 3.4.2–3.4.4, 3.4.6) · **Lei 9.532/1997, art. 11** (redação da Lei 10.887/2004), https://www.planalto.gov.br/ccivil_03/leis/l9532.htm (lido 2026-12-15): deduções das contribuições a previdência privada "cujo ônus seja da própria pessoa física, ficam condicionadas ao recolhimento, também, de contribuições para o regime geral de previdência social ou, quando for o caso, para regime próprio… e limitadas a 12% (doze por cento) do total dos rendimentos computados na determinação da base de cálculo do imposto devido na declaração"; § 5º ("Excetuam-se da condição de que trata o caput deste artigo os beneficiários de aposentadoria ou pensão concedidas por regime próprio… ou pelo regime geral") · **Susep, Previdência complementar aberta: perguntas e respostas** (modificado em 13/12/2024), https://www.gov.br/susep/pt-br/copy_of_planos-e-produtos/previdencia-complementar-aberta/perguntas-e-respostas/previdencia-complementar-aberta-perguntas-e-respostas (lido 2026-12-15): "enquanto no VGBL o imposto de renda incide apenas sobre os rendimentos, no PGBL o imposto incide sobre o valor total a ser resgatado ou recebido sob a forma de renda" (a página fala em "12% de sua renda bruta anual"; a aula usa o texto da lei, "rendimentos computados na… base de cálculo") · **Decreto Legislativo 176/2025**, https://www.planalto.gov.br/ccivil_03/DLG/DLG176-2025-CN.htm (lido 2026-12-15): sustou os Decretos 12.466, 12.467 e 12.499 (26/06/2025) · **Lei 9.250/1995**, https://www.planalto.gov.br/ccivil_03/leis/l9250.htm (lido 2026-12-15): art. 8º, II, "e" (dedução das "contribuições para as entidades de previdência privada domiciliadas no País, cujo ônus tenha sido do contribuinte"); art. 10 (desconto simplificado "que substituirá todas as deduções admitidas na legislação"; limite de R$ 17.640,00 a partir do ano-calendário de 2026) · **Lei 11.053/2004**, https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11053.htm (lido 2026-12-15): art. 1º, § 1º, II (seguro de vida com cobertura por sobrevivência: tributação "em relação aos rendimentos"); art. 3º (no regime sem opção, 15% na fonte "sobre: I - os valores de resgate, no caso de planos de previdência…; II - os rendimentos, no caso de seguro de vida com cláusula de cobertura por sobrevivência") · **Decreto 6.306/2007 (IOF)**, art. 22, § 1º, I, "e", e inciso V, redação do Decreto 12.499/2025, https://www.planalto.gov.br/ccivil_03/_ato2007-2010/2007/decreto/d6306.htm (lido 2026-12-15): a partir de 1º/01/2026, alíquota zero se "a somatória dos valores aportados em todos os planos de titularidade do segurado no ano, ainda que de seguradoras distintas, seja inferior ou igual a R$ 600.000,00"; acima disso, "5% (cinco por cento) sobre o valor que exceder a R$ 600.000,00 (seiscentos mil reais) ao ano"; até 31/12/2025, R$ 300 mil numa mesma seguradora; a página marca "Vide Decreto Legislativo nº 176, de 2025" e "Vide ADC nº 96" · **Receita Federal, Tributação de 2026** (tabelas do IRPF; atualizado 27/04/2026), https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/tabelas/2026 (lido 2026-12-15): tabela anual a partir do exercício 2027 (até R$ 29.145,60 isento; 7,5%; 15%; 22,5%; acima de R$ 55.976,16, 27,5% com dedução de R$ 10.904,66); tabela de redução anual (Lei 15.270/2025): até R$ 60.000,00 de rendimentos tributáveis, imposto zero; redução decrescente até zerar a partir de R$ 88.200,00 · PGBL = "plano" (previdência) e VGBL = "seguro de vida com cobertura por sobrevivência": nomenclatura das leis acima e da aula 16.1 · contas da Ana e do aporte de R$ 12.000: **[exemplo]**, contas nossas com a tabela anual de 2026 · "o aporte no PGBL acima de 12% não deduz e mesmo assim é tributado no resgate": **[análise]** a partir da Lei 11.053, art. 3º, I (imposto sobre "os valores de resgate" no plano de previdência) e da Lei 9.532, art. 11 · "o IOF de 2026 vale para o VGBL e não para o PGBL": **[análise]** a partir do texto do decreto, que fala só de "seguro de vida com cobertura por sobrevivência" · desfecho do Decreto Legislativo 176/2025 e da ADC 96 no STF: **[não verificado: a página do Planalto mostra o texto como vigente com as remissões; o julgamento não foi lido]** · se a redução da Lei 15.270 se calcula sobre os rendimentos antes ou depois das deduções: **[não verificado]**, por isso a aula só usa casos fora da faixa de redução (rendimentos acima de R$ 88.200 ou até R$ 60.000) |
| Caso real | O IOF de 2026 sobre o VGBL: o Decreto 12.499, de 11 de junho de 2025, passou a cobrar 5% de IOF sobre o que uma pessoa aportar em VGBL acima de R$ 600 mil no ano, somando todas as seguradoras, a partir de 1º de janeiro de 2026 (em 2025, o limite era R$ 300 mil numa mesma seguradora). E a tabela anual do imposto de renda de 2026, publicada pela Receita, com a redução da Lei 15.270/2025, que zera o imposto de quem tem até R$ 60 mil de rendimentos tributáveis no ano. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (a GRADE marca "a escrever"). O regime de tributação (progressivo × regressivo) é só apresentado aqui; a escolha é a aula 16.3. A comparação completa com a régua é a aula 16.7. Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 19 s)

**TELA:** duas caixas iguais, com o mesmo fundo dentro, e etiquetas diferentes: "PGBL" e "VGBL". Pergunta: "se o dinheiro é investido do mesmo jeito, por que existem dois?".

**NARRAÇÃO:**
Na aula passada você viu que a previdência aberta tem dois produtos principais, o PGBL e o VGBL. Por dentro, os dois podem investir no mesmo tipo de fundo. A diferença está toda no imposto de renda: quando ele te ajuda, e sobre o que ele é cobrado no fim. Escolher errado pode custar caro.

### 2. O conceito: deduzir agora ou pagar menos depois (≈ 1 min 15 s)

**TELA:** duas colunas. "PGBL (Plano Gerador de Benefício Livre): o aporte pode ser deduzido da base do IR, até 12% dos rendimentos tributáveis do ano · só na declaração completa · só para quem contribui para o INSS ou regime próprio · no resgate, IR sobre o VALOR TOTAL". "VGBL (Vida Gerador de Benefício Livre): o aporte não deduz nada · no resgate, IR só sobre o RENDIMENTO". Rodapé: "Lei 9.532/1997, art. 11 · Lei 11.053/2004, arts. 1º e 3º".

**NARRAÇÃO:**
O imposto de renda da pessoa física é calculado sobre uma **base**: os seus rendimentos tributáveis do ano, como salário, menos algumas **deduções** que a lei permite. Quanto menor a base, menor o imposto.
O **PGBL**, plano gerador de benefício livre, é uma dessas deduções. O que você aplica nele no ano pode ser tirado da base do imposto, até o limite de **doze por cento** dos seus rendimentos tributáveis. Mas só se você fizer a **declaração completa**, a que lista as deduções uma por uma, e só se também contribuir para o INSS ou para o regime próprio de servidor público. Quem já é aposentado ou pensionista por um desses regimes está dispensado dessa condição.
A troca vem no fim. Quando você resgatar ou receber o benefício do PGBL, o imposto incide sobre o **valor total**: o que você aplicou mais o que rendeu. Faz sentido: o aporte não pagou imposto na entrada, então paga na saída.
O **VGBL**, vida gerador de benefício livre, é o contrário. O aporte não deduz nada, porque é feito com dinheiro que já pagou imposto. Em troca, no resgate, o imposto incide **só sobre o rendimento**.
Em uma linha: o PGBL dá um desconto no imposto agora e cobra sobre tudo depois; o VGBL não dá desconto agora e cobra só sobre o ganho depois.

### 3. Exemplo real: o IOF de 2026 sobre o VGBL (≈ 50 s)

**TELA:** uma linha do tempo. "até 10/06/2025: aporte em VGBL sem IOF". "11/06/2025 a 31/12/2025: 5% sobre o que passar de R$ 300 mil numa mesma seguradora". "desde 01/01/2026: 5% sobre o que passar de R$ 600 mil no ano, somando todas as seguradoras". Uma conta "[exemplo]": "aportes de R$ 800 mil em 2026 → 5% × R$ 200 mil = R$ 10 mil de IOF". Rodapé: "Decreto 6.306/2007, art. 22, redação do Decreto 12.499/2025 · Planalto".

**NARRAÇÃO:**
Um caso real mostra que o governo também vê os dois produtos como coisas diferentes. Em junho de 2025, um decreto passou a cobrar **IOF**, o imposto sobre operações financeiras, sobre aportes grandes em VGBL. A regra de 2026 é esta: se a soma do que uma pessoa aplica em VGBL no ano, em todas as seguradoras, passar de seiscentos mil reais, ela paga cinco por cento sobre o que passar.
Quem aplica oitocentos mil num ano paga cinco por cento sobre duzentos mil: dez mil reais de imposto, logo na entrada.
Para quase todo mundo, isso não muda nada: o limite é alto. Mas mostra duas coisas. O VGBL vinha sendo usado por quem tem muito dinheiro, e o decreto mira esse uso. E o texto fala só do seguro de vida com cobertura por sobrevivência, que é o VGBL; o PGBL não aparece nele.

### 4. O que você abre mão (≈ 21 s)

**TELA:** uma balança. "PGBL: desconto agora" × "IR sobre tudo no fim, e o dinheiro preso ao plano". "VGBL: IR só sobre o ganho" × "nenhum desconto agora". Embaixo: "nos dois: taxas, carência e regras do plano (aula 16.4)".

**NARRAÇÃO:**
No PGBL, você troca um desconto hoje por um imposto maior no fim, calculado sobre tudo. Se resgatar cedo, o desconto pode virar prejuízo. No VGBL, você abre mão do desconto e só ganha na saída. E, nos dois, abre mão da liberdade de um investimento comum: há taxas, carências e regras do plano, que a aula dezesseis ponto quatro detalha.

### 5. Da prática (≈ 18 s)

**TELA:** um cartão "[análise]": "antes de escolher: qual declaração você faz? quanto é 12% da sua renda tributável? o que você fará com a restituição?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de abrir um plano, responda três perguntas. Que declaração você faz, completa ou simplificada? Quanto são doze por cento da sua renda tributável? E o que vai fazer com o imposto que deixar de pagar? Sem essas três respostas, a escolha entre PGBL e VGBL é chute.

### 6. Aprofundando (≈ 5 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta da dedução", "A2 · o imposto no resgate, lado a lado", "A3 · a dedução adia o imposto", "A4 · o IOF dos aportes grandes no VGBL", "A5 · como escolher, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o PGBL deduz até doze por cento na declaração completa e paga imposto sobre tudo no fim; o VGBL não deduz e paga só sobre o ganho. Agora, cinco partes: a conta da dedução, o imposto no resgate lado a lado, por que a dedução só adia o imposto, o IOF dos aportes grandes e como escolher, com as crenças erradas.

#### A1 — A conta da dedução

**TELA:** a Ana, marcada "[exemplo]": "rendimentos tributáveis em 2026: R$ 100.000 · declaração completa · contribui para o INSS". "Limite: 12% × 100.000 = R$ 12.000 no PGBL". Duas contas com a tabela anual de 2026 (Receita): "sem PGBL: base R$ 100.000 → 27,5% × 100.000 − 10.904,66 = R$ 16.595,34"; "com PGBL de R$ 12.000: base R$ 88.000 → 27,5% × 88.000 − 10.904,66 = R$ 13.295,34". "Economia: R$ 3.300 = 27,5% × 12.000". Nota: "a economia vem pela alíquota da última faixa da sua base (alíquota marginal)". Ao lado: "rendimentos até R$ 60 mil no ano: imposto já é zero em 2026 (Lei 15.270) → a dedução não economiza nada". Rodapé: "simplificação: a Ana não tem outras deduções; na vida real, use o programa da Receita".

**NARRAÇÃO:**
A conta, com a Ana, um exemplo nosso. Ela tem cem mil reais de rendimentos tributáveis em 2026, faz a declaração completa e contribui para o INSS. O limite dela no PGBL é doze por cento de cem mil: doze mil reais.
Sem PGBL, pela tabela anual da Receita, a base de cem mil cai na faixa de vinte e sete e meio por cento, e o imposto do ano dá dezesseis mil quinhentos e noventa e cinco reais. Com doze mil no PGBL, a base cai para oitenta e oito mil, e o imposto vai para treze mil duzentos e noventa e cinco. Ela pagou três mil e trezentos a menos.
Repare de onde vêm esses três mil e trezentos: vinte e sete e meio por cento de doze mil. A economia é o aporte vezes a **alíquota marginal**, a alíquota da faixa mais alta em que a sua base termina. Quem está na faixa de vinte e sete e meio economiza vinte e sete e meio por cento do que aporta, até o limite.
E o outro lado. Em 2026, uma lei nova zerou o imposto de quem tem até sessenta mil reais de rendimentos tributáveis no ano. Para essa pessoa, a dedução do PGBL não economiza nada: não há imposto para reduzir. Para quem está entre sessenta mil e oitenta e oito mil e duzentos, a redução muda a conta; nesse caso, simule no programa da Receita antes de decidir.

#### A2 — O imposto no resgate, lado a lado

**TELA:** dois potes, marcados "[exemplo]", com o mesmo aporte de R$ 12.000 e o mesmo fundo, resgatados depois de 12 anos com R$ 36.000. "PGBL: IR sobre o valor total → base R$ 36.000". "VGBL: IR só sobre o rendimento → base R$ 24.000". Supondo a alíquota de 10% da tabela que a aula 16.3 explica: "PGBL: R$ 3.600 · VGBL: R$ 2.400". Embaixo: "e a Ana do PGBL recebeu R$ 3.300 de volta lá no começo (A1)". Rodapé: "Lei 11.053/2004, art. 3º, I e II; art. 1º, § 1º, II".

**NARRAÇÃO:**
Agora o fim da história. Doze mil reais aplicados, no mesmo fundo, viram trinta e seis mil em doze anos. No resgate, o imposto do PGBL incide sobre os trinta e seis mil inteiros; o do VGBL, só sobre os vinte e quatro mil de ganho.
Com uma alíquota de dez por cento, que é a menor possível e que a próxima aula explica, o PGBL paga três mil e seiscentos, e o VGBL, dois mil e quatrocentos.
Olhando só para o resgate, o VGBL parece melhor. Mas a Ana do PGBL recebeu três mil e trezentos de volta lá no começo, doze anos antes. A comparação honesta junta as duas pontas, e isso depende do que ela fez com esse dinheiro. É a próxima parte.

#### A3 — A dedução adia o imposto

**TELA:** uma seta do imposto "de 2026" para "o resgate, em 2038". Rótulo: "diferimento: o imposto não some, muda de data". Dois caminhos para os R$ 3.300 da restituição: "gastou → a vantagem do PGBL encolhe" × "investiu → a vantagem cresce junto". Embaixo, uma tabela "[exemplo]": "imposto evitado na entrada: 27,5% · imposto pago na saída: 10% a 35% conforme o regime e o prazo (aula 16.3)". E um alerta: "aporte acima de 12%: não deduziu e paga IR sobre o total no resgate → vai melhor no VGBL [análise]".

**NARRAÇÃO:**
O nome técnico do que o PGBL faz é **diferimento fiscal**: o imposto não é perdoado, ele muda de data. A Ana deixou de pagar vinte e sete e meio por cento sobre doze mil em 2026, e vai pagar imposto sobre esses doze mil, e sobre o que renderem, quando resgatar.
Por que isso pode ser bom? Por dois motivos. Primeiro, o dinheiro do imposto fica rendendo para você durante todos esses anos. Segundo, a alíquota da saída pode ser menor que a da entrada: ela economizou a vinte e sete e meio e pode pagar dez, dependendo do regime e do prazo, que a aula dezesseis ponto três ensina a escolher.
Mas há uma condição: o desconto precisa virar investimento. A restituição chega na conta, e se for gasta, metade da vantagem vai embora.
E um alerta que pega muita gente. O que você aplicar no PGBL **acima** dos doze por cento não deduz nada. Mesmo assim, no resgate, o imposto do PGBL incide sobre o valor total, inclusive sobre esse excesso. Raciocínio nosso, a partir da lei: o que passar do limite vai melhor num VGBL, que só cobra sobre o ganho.

#### A4 — O IOF dos aportes grandes no VGBL

**TELA:** a regra de 2026: "soma dos aportes em VGBL no ano, em todas as seguradoras: até R$ 600 mil → IOF zero · acima → 5% sobre o excedente". Quem cobra: "a seguradora; se ela não souber dos aportes em outras, o segurado calcula e recolhe (art. 20, § 3º)". Duas contas "[exemplo]": "R$ 450 mil no ano → R$ 0"; "R$ 1,1 milhão no ano → 5% × 500 mil = R$ 25 mil". Rodapé: "texto vigente no Planalto, com remissões ao Decreto Legislativo 176/2025 e à ADC 96; confira antes de aportar".

**NARRAÇÃO:**
Os detalhes do IOF do VGBL. A conta é anual e soma todos os seus planos VGBL, mesmo em seguradoras diferentes. Até seiscentos mil reais no ano, IOF zero. Acima, cinco por cento sobre o que passar. A seguradora cobra; se ela não tiver como saber dos seus aportes em outras seguradoras, a regra manda você mesmo calcular e recolher.
Quem aporta quatrocentos e cinquenta mil no ano não paga nada. Quem aporta um milhão e cem paga cinco por cento sobre quinhentos mil: vinte e cinco mil reais.
Essa regra foi muito contestada em 2025, no Congresso e no Supremo, e a página oficial da lei mostra essas remissões. Antes de um aporte grande, confira o texto em vigor.

#### A5 — Como escolher, e as crenças erradas

**TELA:** uma árvore de decisão. "Faz declaração completa e contribui para INSS ou regime próprio?" → "não: VGBL". "Sim: quanto é 12% dos seus rendimentos tributáveis?" → "até esse valor: PGBL faz sentido (se você reinvestir a restituição e não for resgatar cedo)" · "acima desse valor: o excedente no VGBL". "Renda tributável até R$ 60 mil (2026): o imposto já é zero → VGBL". Depois, quatro frases que ganham ✗: "PGBL é sempre melhor porque deduz", "VGBL não paga imposto", "posso deduzir o PGBL na declaração simplificada", "a dedução é dinheiro de graça".

**NARRAÇÃO:**
Como escolher, em três perguntas. Você faz a declaração completa e contribui para o INSS ou para um regime próprio? Se não, o PGBL não traz desconto nenhum, e o VGBL é o caminho. Se sim, até quanto vale o desconto? Até doze por cento dos seus rendimentos tributáveis, o PGBL faz sentido, desde que você reinvista a restituição e não pretenda resgatar cedo. O que passar disso vai para o VGBL. E se a sua renda é tão baixa que o imposto já é zero, não há o que deduzir: VGBL.
Agora, as crenças erradas.
"PGBL é sempre melhor porque deduz." Só para quem faz a declaração completa, contribui para a previdência oficial, fica dentro dos doze por cento e tem imposto a pagar. Fora disso, ele cobra imposto sobre tudo no fim e não deu desconto nenhum.
"VGBL não paga imposto." Paga, sobre o rendimento, no resgate ou no benefício.
"Posso deduzir o PGBL na declaração simplificada." Não: o desconto simplificado substitui todas as deduções.
"A dedução é dinheiro de graça." É imposto adiado. Ele volta no resgate.

### 7. Com a IA (≈ 1 min 5 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: a diferença entre PGBL e VGBL. Depois, o aprofundamento: a conta da dedução e o IOF.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique a diferença entre PGBL e VGBL para quem faz a declaração simplificada do imposto de renda. Cite a lei." A resposta aparece. Marcas: "PGBL deduz até 12% ✓ (mas só na completa)"; "'na simplificada você também deduz' ✗"; "VGBL: IR só sobre o rendimento ✓". Lista "confira": "1 · falou da declaração completa?"; "2 · falou da contribuição ao INSS/regime próprio?"; "3 · a base do imposto no resgate de cada um está certa?".

**NARRAÇÃO:**
Peça a diferença entre PGBL e VGBL para alguém que faz a declaração simplificada.
Confira três pontos. A IA disse que a dedução do PGBL só vale na declaração completa? Lembrou que é preciso contribuir para o INSS ou para um regime próprio? E acertou a base do imposto no resgate: tudo no PGBL, só o ganho no VGBL? Respostas genéricas costumam esquecer a primeira condição, que é justamente a que decide o seu caso.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Tenho R$ 150 mil de rendimentos tributáveis em 2026, declaração completa, contribuo para o INSS. Quanto posso pôr no PGBL e quanto economizo?" Confira: "12% × 150.000 = R$ 18.000 ✓; economia 27,5% × 18.000 = R$ 4.950 ✓; 'economiza 12% da renda' ✗ (confunde o limite com a economia)". "2 · Vou aportar R$ 700 mil em VGBL em 2026. Paga IOF?" Confira: "5% × 100.000 = R$ 5.000 ✓; 'R$ 300 mil por seguradora' ✗ (regra de 2025)".

**NARRAÇÃO:**
Dois pedidos do aprofundamento, com números novos.
Primeiro, quanto pôr no PGBL e quanto economizar. Confira se a IA separou o limite, doze por cento da renda, da economia, que é o aporte vezes a alíquota marginal. Um erro comum é dizer que você "economiza doze por cento".
Segundo, o IOF de um aporte grande. Confira o ano da regra. Em 2025, o limite era trezentos mil numa mesma seguradora; em 2026, é seiscentos mil no ano, somando todas. Uma IA treinada antes da mudança pode trazer a regra velha.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o PGBL deduz até doze por cento dos rendimentos tributáveis, só na declaração completa e para quem contribui para a previdência oficial, e paga imposto sobre o valor total no fim; o VGBL não deduz e paga só sobre o rendimento. A dedução adia o imposto, não o perdoa.
Na próxima aula: que tabela de imposto usar no resgate, a progressiva ou a regressiva, e como escolher pelo prazo e pela renda.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um colega tem R$ 200 mil de rendimentos tributáveis no ano, faz a declaração completa e contribui para o INSS. Quanto ele pode deduzir no PGBL e quanto de imposto deixa de pagar, se a base dele termina na faixa de 27,5%? *(→ A1)*
2. Uma amiga faz a declaração simplificada e quer "o plano que dá desconto no imposto". O que você explica a ela? *(→ §2, A5)*
3. Você aportou R$ 20 mil num PGBL e R$ 20 mil num VGBL; anos depois, cada um vale R$ 50 mil. Sobre quanto incide o imposto em cada resgate? *(→ §2, A2)*

<details><summary>Respostas</summary>

1. 12% × 200.000 = **R$ 24.000**; deixa de pagar 27,5% × 24.000 = **R$ 6.600** naquele ano (o imposto volta no resgate). (A1)
2. Na declaração simplificada não há dedução: o desconto simplificado substitui todas. Para ela, o PGBL não dá desconto e ainda cobra imposto sobre o valor total no fim; o VGBL, que cobra só sobre o rendimento, faz mais sentido. (§2, A5)
3. PGBL: sobre os **R$ 50 mil**; VGBL: sobre os **R$ 30 mil** de rendimento. (§2, A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Refaça a conta da Ana (A1) para rendimentos de R$ 130.000, com a tabela anual de 2026: imposto sem e com o PGBL no limite, e a economia. (A1)
2. Para a pessoa do item 1, escreva em três linhas o que precisa acontecer para o PGBL valer a pena (declaração, restituição, prazo). (A3, A5)
3. Uma pessoa aporta R$ 350 mil numa seguradora e R$ 400 mil em outra, em VGBL, em 2026. Calcule o IOF e diga quem deve recolher se a primeira seguradora não souber do outro aporte. (A4)
4. Sem valores seus: escreva qual declaração você faz e, pela árvore da A5, qual dos dois planos faria sentido no seu caso. Não registre renda nem valores em lugar nenhum. (A5)

## Frase-resumo

> **O PGBL deduz até 12% dos rendimentos tributáveis, só na declaração completa e para quem contribui para a previdência oficial, e paga imposto sobre o valor total no fim; o VGBL não deduz e paga só sobre o rendimento; a dedução adia o imposto, não o perdoa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| PGBL (Plano Gerador de Benefício Livre) | plano de previdência cujo aporte deduz até 12% dos rendimentos tributáveis; IR sobre o valor total no resgate |
| VGBL (Vida Gerador de Benefício Livre) | seguro de vida com cobertura por sobrevivência; não deduz; IR só sobre o rendimento |
| Base de cálculo do IR | rendimentos tributáveis do ano menos as deduções permitidas |
| Dedução | valor que a lei deixa tirar da base do imposto |
| Declaração completa / simplificada | com as deduções uma a uma / com um desconto padrão (20%, até R$ 17.640 em 2026) que substitui todas |
| Alíquota marginal | a alíquota da faixa mais alta em que a sua base termina; é a que o PGBL economiza |
| Diferimento fiscal | adiar o pagamento do imposto para o resgate ou o benefício |
| Restituição | imposto pago a mais devolvido pela Receita depois da declaração |
| IOF no VGBL (2026) | 5% sobre o que passar de R$ 600 mil de aportes no ano, somando todas as seguradoras |
