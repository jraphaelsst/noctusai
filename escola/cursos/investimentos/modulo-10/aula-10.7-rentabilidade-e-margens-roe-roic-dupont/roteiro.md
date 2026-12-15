# Aula 10.7 — Rentabilidade e margens: ROE, ROIC e DuPont

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Contabilidade para investidor |
| Duração-alvo | ~9,1 min de narração (≈ 1593 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula e interpreta as margens (bruta, operacional, EBITDA e líquida) comparando anos e empresas do mesmo setor; calcula o ROE com o lucro e o PL certos (dos controladores, PL médio) e diz por que ele pode enganar (dividendo grande, PL pequeno ou negativo, alavancagem); calcula o ROA e o ROIC (NOPAT ÷ capital investido); decompõe o ROE pela DuPont (margem × giro × alavancagem) e diz de onde vem a rentabilidade; e compara o ROE com o custo de oportunidade do acionista. |
| Pré-requisito | Aula 10.6 (de onde vêm os números, → aula 10.6 A3; consolidado, → aula 10.6 A4); usa a DRE e a análise vertical (→ aula 10.3 A2, A4), o PL e os não controladores (→ aula 10.2 A4) e o custo de oportunidade (→ aula 1.5 A2) |
| Fontes (internas, não narradas) | `09-analise-fundamentalista.md` AF3 ("rentabilidade, margens… ROIC/ROE/DuPont") e §3 (núcleo comum: "índices de… rentabilidade, margens · ROE/DuPont"); ementas CFG 3.2 e Livro TOP cap. 4 (DuPont), citadas em `09` §1–§2 · **CVM Dados Abertos, DFP 2025**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (DRE, BPA, BPP, DFC consolidados da WEG, 2025 e 2024, R$ mil; lido 2026-12-15): receita 40.804.110 / 37.986.941; resultado bruto 13.681.633 / 12.813.845; resultado antes do financeiro 7.998.741 / 7.690.528; depreciação 1.001.296 / 812.485; resultado antes dos tributos 8.147.677; IR/CS 1.371.719; lucro 6.775.958 / 6.318.763; controladores 6.376.219; ativo total 42.645.030 / 41.489.701; PL consolidado 18.553.364 / 23.125.217; não controladores 1.136.179 / 920.996; empréstimos 4.590.822 / 3.595.237; caixa e aplicações (CP e LP) 7.294.128 / 8.013.210 · **CVM Dados Abertos, DFP 2022** (Americanas: prejuízo de 2022 −12.911.538; PL −26.666.621; lido 2026-12-15) · CDI de referência 13,65% a.a. (15/12/2026, macro de referência do curso) · contas de margens, ROE, ROA, ROIC e DuPont: nossas, com esses números · exemplo das empresas A e B: **[exemplo]** |
| Caso real | A WEG em 2025: margem bruta de 33,5%, operacional de 19,6%, EBITDA de 22,1% e líquida de 16,6%, quase iguais às de 2024; ROE de 32,2% sobre o PL médio dos acionistas (36,6% sobre o PL do fim do ano, inflado por um dividendo grande); ROIC de cerca de 38%; DuPont: 16,6% de margem × 0,97 de giro × 2,0 de alavancagem = 32,5%. E a Americanas de 2022: prejuízo e PL negativo dão um "ROE" positivo que não quer dizer nada. Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). O ROIC comparado ao custo de capital (WACC) e o fosso competitivo ficam para as aulas 12.3 e 12.6 (só menção); aqui a comparação é com o custo de oportunidade da aula 1.5. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas empresas com o mesmo lucro, "R$ 100 milhões". Embaixo de uma, "patrimônio dos sócios: R$ 500 milhões"; da outra, "R$ 5 bilhões". Legenda: "qual é o melhor negócio?".

**NARRAÇÃO:**
Duas empresas lucram cem milhões de reais por ano. Uma usou quinhentos milhões dos sócios para isso; a outra, cinco bilhões. São negócios iguais? Nem perto: a primeira rende vinte por cento sobre o dinheiro dos sócios; a segunda, dois. Lucro sozinho não diz se o negócio é bom. Esta aula ensina a medir quanto ele rende.

### 2. O conceito: margens e retorno (≈ 1 min 50 s)

**TELA:** duas famílias de indicadores. "Margens: quanto sobra de cada R$ 100 vendidos (lucro ÷ receita): bruta · operacional · EBITDA · líquida". "Retornos: quanto o negócio rende sobre o dinheiro que usa (lucro ÷ capital): ROE (sobre o PL) · ROA (sobre o ativo) · ROIC (sobre o capital investido)". Ao lado, a fórmula de ouro: "ROE = lucro dos controladores ÷ PL médio dos controladores".

**NARRAÇÃO:**
Há duas famílias de indicadores de rentabilidade.
As **margens** respondem: de cada cem reais vendidos, quanto sobra? Você já calculou na aula de DRE: é a análise vertical. Margem bruta, sobre o lucro bruto. Margem operacional, sobre o resultado operacional. Margem EBITDA. E margem líquida, sobre o lucro.
Os **retornos** respondem outra pergunta: quanto o negócio rende sobre o dinheiro que usa? O mais conhecido é o **ROE**, retorno sobre o patrimônio líquido: o lucro do acionista dividido pelo patrimônio do acionista. É a taxa de juros que o dinheiro dos sócios está rendendo dentro da empresa.
Há também o **ROA**, sobre o ativo inteiro, e o **ROIC**, sobre o capital investido no negócio, que você vai ver no aprofundamento.
Uma margem alta não basta: um joalheiro tem margem alta e vende pouco; um supermercado tem margem baixa e vende muito. O retorno junta as duas coisas. E é ele que você compara com o que o acionista ganharia em outro lugar.

### 3. Exemplo real: a WEG em 2025 (≈ 1 min 30 s)

**TELA:** um painel da WEG, consolidado. "Margens 2025 (2024): bruta 33,5% (33,7%) · operacional 19,6% (20,2%) · EBITDA 22,1% (22,4%) · líquida 16,6% (16,6%)". Abaixo: "ROE 2025 = 6,38 ÷ PL médio dos controladores 19,81 = 32,2%". Ao lado, a régua: "CDI 13,65% (15/12/2026)". Rodapé: "CVM, Dados Abertos, DFP 2025; contas nossas. Caso de estudo".

**NARRAÇÃO:**
A WEG em 2025. De cada cem reais vendidos, sobraram trinta e três e meio depois do custo, dezenove e meio no operacional, e dezesseis e meio de lucro líquido. Quase iguais a 2024: margens estáveis num ano de crescimento.
Agora o ROE. O lucro dos acionistas da WEG foi seis vírgula três oito bilhões. O patrimônio dos acionistas foi, em média no ano, dezenove vírgula oito bilhões. Dividindo: trinta e dois por cento.
Para ter uma régua, lembre da aula de custo de oportunidade: o CDI está em treze vírgula seis cinco por cento ao ano. A WEG rendeu, sobre o dinheiro dos sócios, mais que o dobro da aplicação sem risco.
Um cuidado que vale desde já: esse é o retorno sobre o patrimônio contábil. Quem compra a ação na bolsa paga o preço de mercado, que costuma ser bem maior que o patrimônio. O retorno de quem compra hoje é outra conta, do módulo de valuation.

### 4. O que você abre mão (≈ 30 s)

**TELA:** um ROE alto com três etiquetas que se acendem uma por vez: "dívida alta?", "PL encolhido por dividendos?", "lucro de um ano bom?". Legenda: "o mesmo número, histórias diferentes".

**NARRAÇÃO:**
Um indicador resume muito em um número, e é aí que mora o risco. Um ROE alto pode vir de um negócio excelente, de muita dívida, de um patrimônio que encolheu porque a empresa distribuiu reservas, ou de um ano fora da curva. O número não diz qual. A decomposição, no aprofundamento, diz.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "rentabilidade se lê em série (5 anos) e contra pares do mesmo setor".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: nunca julgue uma margem ou um ROE sozinho. Leia cinco anos da mesma empresa e compare com empresas do mesmo setor. Margem de varejo e margem de software não se comparam.

### 6. Aprofundando (≈ 5 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as margens, uma por uma", "A2 · o ROE: que lucro, que PL", "A3 · ROA e ROIC", "A4 · DuPont: de onde vem o ROE", "A5 · quando o ROE engana, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: margens dizem quanto sobra das vendas; retornos, quanto rende o capital; e o ROE da WEG em 2025 foi de trinta e dois por cento. Agora, cinco partes: as margens uma por uma, os detalhes do ROE, o ROA e o ROIC, a decomposição DuPont, e os casos em que o ROE engana.

#### A1 — As margens, uma por uma

**TELA:** a escada da DRE com uma margem em cada degrau e a pergunta que ela responde. "Bruta = lucro bruto ÷ receita líquida: o produto tem preço acima do custo? (poder de preço, custo de insumos)". "Operacional = EBIT ÷ receita: a empresa inteira é eficiente? (despesas de vendas e administração)". "EBITDA = EBITDA ÷ receita: a operação antes da depreciação (útil para comparar empresas com idades de máquinas diferentes)". "Líquida = lucro ÷ receita: depois de juros e impostos". Na WEG, a variação 2024 → 2025: "bruta −0,2 p.p. · operacional −0,6 p.p. · líquida 0,0".

**NARRAÇÃO:**
Cada margem responde a uma pergunta.
A **bruta** diz se o produto é vendido bem acima do custo de fazê-lo. Cai quando insumos encarecem e a empresa não consegue repassar. É um termômetro de poder de preço.
A **operacional** inclui vendas e administração. Uma empresa pode ter margem bruta ótima e operacional ruim, se gasta demais para vender.
A **margem EBITDA** tira a depreciação. Serve para comparar empresas com fábricas de idades diferentes, mas lembre que máquina se gasta e precisa ser reposta.
A **líquida** inclui juros e impostos. Duas empresas com a mesma operacional podem ter líquidas muito diferentes, por causa da dívida.
Na WEG, de 2024 para 2025, a bruta caiu dois décimos de ponto percentual, e a operacional, seis décimos. A líquida ficou igual, porque o imposto efetivo caiu. A lição da aula de ponto percentual vale aqui: diferença de margem se diz em pontos percentuais.

#### A2 — O ROE: que lucro, que PL

**TELA:** três contas do ROE da WEG em 2025. "Lucro dos controladores 6,38 ÷ PL dos controladores no início (23,13 − 0,92 = 22,20) = 28,7%". "÷ PL no fim (18,55 − 1,14 = 17,42) = 36,6%". "÷ PL médio ((22,20 + 17,42) ÷ 2 = 19,81) = 32,2% ✓". Duas regras: "lucro dos controladores com PL dos controladores (sem não controladores)"; "PL médio quando o PL muda muito no ano". Um cartão: "por quê mudou? R$ 5,2 bi de reservas distribuídas (DMPL, aula 10.5)".

**NARRAÇÃO:**
O ROE parece simples, mas tem duas escolhas que mudam o número.
Primeira: o lucro e o patrimônio têm de ser do mesmo dono. Lucro dos controladores com patrimônio dos controladores, sem a parte dos não controladores. Misturar inflaciona ou derruba o resultado.
Segunda: que patrimônio? O do começo do ano, o do fim, ou a média? Na WEG, a escolha muda muito, porque o PL caiu de vinte e dois vírgula dois para dezessete vírgula quatro, depois da distribuição de reservas que você viu na DMPL. Com o PL do começo, o ROE dá vinte e oito vírgula sete. Com o do fim, trinta e seis vírgula seis. Com a média, trinta e dois vírgula dois.
A regra prática: use a média do início e do fim do ano. E, quando o PL mudar muito, pergunte por quê. Um ROE que sobe porque o patrimônio encolheu não é a empresa ficando melhor.

#### A3 — ROA e ROIC

**TELA:** duas contas. "ROA = lucro ÷ ativo médio = 6,78 ÷ 42,07 = 16,1%". "ROIC = NOPAT ÷ capital investido médio". "NOPAT = EBIT × (1 − alíquota efetiva) = 8,00 × (1 − 16,8%) = 6,65". "Capital investido = dívida + PL − caixa e aplicações: 2024: 3,60 + 23,13 − 8,01 = 18,71 · 2025: 4,59 + 18,55 − 7,29 = 15,85 · média 17,28". "ROIC = 6,65 ÷ 17,28 = 38,5%". Uma nota: "com arrendamentos na dívida, o capital sobe e o ROIC cai um pouco; diga a sua escolha".

**NARRAÇÃO:**
O **ROA**, retorno sobre o ativo, divide o lucro pelo ativo médio. Mostra quanto rendem todos os recursos, não importa de onde vieram. Na WEG, dezesseis por cento.
O **ROIC**, retorno sobre o capital investido, é o preferido dos analistas, porque olha só para o negócio. No numerador, o **NOPAT**: o resultado operacional depois do imposto, como se a empresa não tivesse dívida nem caixa aplicado. Na WEG: oito bilhões, menos dezesseis vírgula oito por cento de imposto efetivo, seis vírgula seis cinco.
No denominador, o **capital investido**: o dinheiro que está, de fato, trabalhando no negócio. Uma forma simples de calcular: dívida mais patrimônio líquido, menos o caixa e as aplicações, que não estão na operação. Na WEG, em média, dezessete vírgula três bilhões.
ROIC: trinta e oito e meio por cento. Mais alto que o ROE, porque a WEG tem mais caixa do que dívida: parte do patrimônio está parada em aplicações, rendendo menos que o negócio.
O ROIC só faz sentido comparado ao custo do capital, assunto do módulo de valuation. Por ora, guarde: ROIC alto e estável por muitos anos é a marca de um negócio difícil de copiar.

#### A4 — DuPont: de onde vem o ROE

**TELA:** a decomposição. "ROE = (lucro ÷ receita) × (receita ÷ ativo) × (ativo ÷ PL) = margem líquida × giro do ativo × alavancagem". Na WEG (consolidado, médias): "16,6% × 0,97 × 2,02 = 32,5% (= 6,78 ÷ PL médio 20,84)". Depois, o exemplo "[exemplo] empresas A e B, ROE de 20%": "A: 20% × 0,5 × 2,0 (margem alta, gira pouco)"; "B: 2% × 4,0 × 2,5 (margem baixa, gira muito, mais dívida)".

**NARRAÇÃO:**
A **decomposição DuPont**, criada na empresa americana de mesmo nome, quebra o ROE em três pedaços que se multiplicam.
A **margem líquida**: quanto sobra de cada real vendido.
O **giro do ativo**: quantos reais a empresa vende para cada real de ativo. Supermercado gira muito; siderúrgica gira pouco.
E a **alavancagem**: quantos reais de ativo para cada real de patrimônio. Quanto mais o ativo é financiado por terceiros, maior esse número.
Multiplique os três e você tem o ROE. Na WEG, com o lucro total e o patrimônio total, para os números baterem: dezesseis vírgula seis por cento de margem, vezes zero vírgula nove sete de giro, vezes dois de alavancagem. Trinta e dois e meio por cento.
O valor da decomposição é mostrar de onde vem o retorno. Duas empresas com ROE de vinte por cento podem ser opostas: uma com margem alta e pouco giro, outra com margem baixa, muito giro e mais dívida. A segunda é mais frágil: se as vendas caírem, a margem fina some. E o pedaço da alavancagem é o que mais pede cuidado.

#### A5 — Quando o ROE engana, e as crenças erradas

**TELA:** três armadilhas. "Alavancagem: mesmo negócio, mais dívida → ROE maior e mais risco". "PL encolhido: dividendos com reservas ou recompras sobem o ROE sem melhorar o negócio". "PL negativo: Americanas 2022, prejuízo −12,91 ÷ PL −26,67 → '+48%' sem sentido". Depois, três frases que ganham ✗: "margem alta = empresa boa", "ROE alto = negócio melhor", "ROE de 30% = eu vou ganhar 30% ao ano com a ação".

**NARRAÇÃO:**
Três situações em que o ROE engana.
A **alavancagem**: o mesmo negócio, com mais dívida e menos patrimônio, mostra ROE maior. O retorno subiu, e o risco também.
O **patrimônio encolhido**: quando a empresa distribui reservas ou recompra ações, o patrimônio cai e o ROE sobe, sem o negócio mudar nada.
O **patrimônio negativo**: a Americanas terminou 2022 com prejuízo de doze vírgula nove bilhões e patrimônio líquido negativo de vinte e seis vírgula sete. Dividindo um negativo por outro, a conta dá um ROE positivo de quarenta e oito por cento. Não quer dizer nada. Com patrimônio negativo, o ROE não se calcula.
E as crenças erradas.
"Margem alta é empresa boa." Sem giro, margem alta pode render pouco.
"ROE alto é negócio melhor." Pode ser só dívida ou patrimônio encolhido: decomponha.
"ROE de trinta por cento quer dizer que eu ganho trinta por cento ao ano com a ação." Não: o ROE é sobre o patrimônio contábil; você paga o preço de mercado.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: margens e ROE de números dados. Depois, o aprofundamento: ROIC, DuPont e a leitura.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Receita 3.000; lucro bruto 1.050; EBIT 450; lucro 300, dos quais 30 de não controladores; PL dos controladores no início 1.600 e no fim 2.000. Calcule as margens e o ROE." A resposta. Marcas: "bruta 35%, operacional 15%, líquida 10% ✓"; "ROE = 270 ÷ 1.800 = 15% ✓"; "ROE = 300 ÷ 2.000 ✗". Lista "confira": "1 · lucro dos controladores"; "2 · PL médio"; "3 · diferença de margem em p.p.".

**NARRAÇÃO:**
Dê à IA uma DRE curta e os patrimônios do início e do fim, e peça margens e ROE.
Confira três pontos. Se o ROE usou o lucro dos controladores, não o total. Se usou o patrimônio médio, não só o do fim. E, se pedir a variação de uma margem entre dois anos, se ela respondeu em pontos percentuais.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · ROIC com EBIT 450, alíquota efetiva 30%, dívida 900, PL 2.000, caixa 400." Confira: "NOPAT 315; capital 2.500; ROIC 12,6% ✓; usou o lucro líquido no lugar do NOPAT ✗; não tirou o caixa ✗". "2 · DuPont com lucro 300, receita 3.000, ativo médio 4.000, PL médio 1.900." Confira: "10% × 0,75 × 2,11 = 15,8% ✓; o produto bate com 300 ÷ 1.900 ✓". "3 · O ROE subiu de 15% para 22%. A empresa melhorou?" Confira: "pede a decomposição e a DMPL ✓; 'sim' direto ✗".

**NARRAÇÃO:**
Três pedidos.
Primeiro, o ROIC. Os erros típicos: usar o lucro líquido no lugar do NOPAT, que é o operacional depois do imposto, e esquecer de tirar o caixa do capital investido.
Segundo, a DuPont. Confira se o produto dos três fatores bate com o ROE calculado direto. Se não bater, algum denominador está misturado.
Terceiro, a pergunta que importa: o ROE subiu, a empresa melhorou? Uma boa resposta não diz sim. Pede a decomposição, para ver se foi margem, giro ou alavancagem, e a DMPL, para ver se o patrimônio encolheu.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: margens dizem quanto sobra das vendas; o ROE, quanto rende o patrimônio do acionista, com o lucro e o PL dos controladores, na média; o ROIC, quanto rende o negócio. A DuPont mostra se o retorno vem de margem, giro ou dívida.
Na próxima aula, o outro lado: endividamento, liquidez e capital de giro.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Lucro dos controladores R$ 420 mi; PL dos controladores R$ 2.600 mi no início do ano e R$ 3.000 mi no fim. Qual o ROE? Como ele se compara a um CDI de 13,65%? *(→ §3, A2)*
2. Empresa X: margem 4%, giro 3,0, alavancagem 1,5. Empresa Y: margem 12%, giro 0,8, alavancagem 1,9. Calcule o ROE de cada uma e diga de onde vem o retorno de cada. *(→ A4)*
3. O ROE de uma empresa saltou de 18% para 27% num ano em que o lucro ficou igual. O que você investiga? *(→ A2, A5)*

<details><summary>Respostas</summary>

1. PL médio = 2.800; ROE = 420 ÷ 2.800 = **15%**, pouco acima do CDI de 13,65% (sobre o patrimônio contábil, não sobre o preço da ação). (§3, A2)
2. X = 4% × 3,0 × 1,5 = **18%** (giro); Y = 12% × 0,8 × 1,9 = **18,2%** (margem). (A4)
3. Lucro igual e ROE maior: o patrimônio encolheu. Ver a DMPL (dividendos com reservas, recompras) e a alavancagem; o negócio não melhorou. (A2, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo)

1. Com a empresa que você escolheu no exercício da aula 10.6, calcule as quatro margens de dois anos e a variação em pontos percentuais (A1).
2. Calcule o ROE com o PL do início, do fim e médio, e explique a diferença (A2).
3. Faça a DuPont e confira se o produto bate com o ROE direto (A4).
4. Calcule o ROIC pela forma simples da parte A3 e diga a sua escolha sobre os arrendamentos (A3).

## Frase-resumo

> **Margens dizem quanto sobra das vendas; o ROE, quanto rende o patrimônio do acionista; o ROIC, quanto rende o negócio. A DuPont mostra se o retorno vem de margem, giro ou dívida.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Margem bruta | lucro bruto ÷ receita líquida |
| Margem operacional | resultado operacional (EBIT) ÷ receita líquida |
| Margem EBITDA | EBITDA ÷ receita líquida |
| Margem líquida | lucro ÷ receita líquida |
| ROE | retorno sobre o patrimônio líquido: lucro dos controladores ÷ PL médio dos controladores |
| ROA | retorno sobre o ativo: lucro ÷ ativo médio |
| NOPAT | resultado operacional depois do imposto, como se não houvesse dívida |
| Capital investido | dinheiro trabalhando no negócio; forma simples: dívida + PL − caixa e aplicações |
| ROIC | retorno sobre o capital investido: NOPAT ÷ capital investido médio |
| Giro do ativo | receita ÷ ativo médio |
| Alavancagem (DuPont) | ativo médio ÷ PL médio |
| Decomposição DuPont | ROE = margem líquida × giro do ativo × alavancagem |
| Ponto percentual (p.p.) | a diferença entre duas porcentagens |
