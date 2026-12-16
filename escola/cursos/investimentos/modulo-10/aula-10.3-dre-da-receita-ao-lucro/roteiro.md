# Aula 10.3 — DRE: da receita ao lucro

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Contabilidade para investidor |
| Duração-alvo | ~8,7 min de narração (≈ 1517 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno lê a demonstração do resultado (DRE) linha por linha, da receita líquida ao lucro líquido (custo, lucro bruto, despesas de vendas e administrativas, outras receitas e despesas, equivalência patrimonial, resultado antes do financeiro, resultado financeiro, imposto corrente e diferido, lucro atribuído aos controladores e aos não controladores, lucro por ação); faz a análise vertical (cada linha em % da receita); calcula o EBITDA pela regra da CVM a partir da DRE e da depreciação, e diz por que EBITDA não é caixa e o que é um "EBITDA ajustado"; calcula a alíquota efetiva de imposto; e sabe que a forma da DRE muda a partir de 2027 (CPC 51). |
| Pré-requisito | Aula 10.2 (o lucro vai para o PL, → aula 10.2 A1; não controladores, → aula 10.2 A4); usa a depreciação (→ aula 10.1 A2) |
| Fontes (internas, não narradas) | `09-analise-fundamentalista.md` AF2 e §3 (EBITDA no núcleo comum) · **Lei 6.404/1976, art. 187** (a DRE discrimina "a receita bruta das vendas e serviços", deduções, "a receita líquida", custo, lucro bruto, despesas, "o resultado do exercício antes do Imposto sobre a Renda", participações, "o lucro ou prejuízo líquido do exercício e o seu montante por ação"), https://www.planalto.gov.br/ccivil_03/leis/l6404consol.htm (lido 2026-12-15) · **Resolução CVM 156/2022**, arts. 1º–5º e 8º (LAJIDA = "resultado líquido do período, acrescido dos tributos sobre o lucro, das despesas financeiras líquidas das receitas financeiras e das depreciações, amortizações e exaustões"; não pode excluir itens não recorrentes; o "ajustado" é opcional, sempre identificado pelo termo "ajustado", com conciliação; divulgado fora das demonstrações), https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/100/resol156.pdf (lido 2026-12-15) · **Resolução CVM 237/2025** (torna obrigatório o CPC 51, correlato à IFRS 18, para exercícios iniciados a partir de 01/01/2027; revoga a Res. CVM 156 nessa data; CPC 51 substitui o CPC 26; DRE em categorias operacional, de investimento e de financiamento, com os subtotais "lucro ou prejuízo operacional" e "lucro ou prejuízo antes de financiamento e tributos sobre o lucro"; "medidas de desempenho definidas pela administração" com conciliação), https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/200/resol237.pdf (lido 2026-12-15) · **CVM Dados Abertos, DFP 2025**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (`..._DRE_con_2025.csv`, `..._DFC_MI_con_2025.csv`, `..._DVA_con_2025.csv`; WEG S.A., consolidado, 2025 e 2024, R$ mil; lido 2026-12-15): receita líquida 40.804.110 (2024: 37.986.941); custo 27.122.477; resultado bruto 13.681.633; despesas com vendas 3.353.431; gerais e administrativas 1.513.882; outras receitas 222.777; outras despesas 1.026.740; equivalência −11.616; resultado antes do financeiro e dos tributos 7.998.741 (2024: 7.690.528); receitas financeiras 2.322.314; despesas financeiras 2.173.378; resultado antes dos tributos 8.147.677; IR/CS 1.371.719 (corrente 1.270.231; diferido 101.488); lucro consolidado 6.775.958 (controladores 6.376.219; não controladores 399.739); lucro básico por ação ON R$ 1,51971 (2024: R$ 1,44026); depreciação, amortização e exaustão 1.001.296 (2024: 812.485); na DVA, "vendas de mercadorias, produtos e serviços" 44.583.403 · alíquotas nominais de IRPJ (15% + adicional de 10%) e CSLL (9%): **[não verificado: página oficial da Receita não aberta nesta revisão; só cópia secundária da IN RFB 1.515/2014]** · exemplo da Padaria: **[exemplo]**, contas nossas |
| Caso real | A DRE consolidada da WEG de 2025: receita líquida de R$ 40,8 bilhões, lucro bruto de R$ 13,7 bilhões (33,5% da receita), resultado antes do financeiro de R$ 8,0 bilhões, lucro de R$ 6,8 bilhões, dos quais R$ 6,4 bilhões dos acionistas da WEG; EBITDA pela regra da CVM de R$ 9,0 bilhões; imposto efetivo de 16,8%. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). A análise vertical entra como leitura; as margens como indicador, a comparação entre anos e empresas e o ROE são da aula 10.7. Recorrente × não recorrente (que o "ajustado" tenta separar) é aprofundado na 10.9. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma manchete inventada: "Empresa X fatura R$ 10 bilhões". Embaixo, uma escada que desce, degrau por degrau, de "R$ 10 bi" até "R$ 0,4 bi". Legenda: "quanto sobra no fim?".

**NARRAÇÃO:**
"Empresa fatura dez bilhões." Parece muito. Mas, entre a venda e o que sobra para o acionista, há uma escada inteira: custo, despesas, juros, impostos. Às vezes sobram dois bilhões; às vezes, quatrocentos milhões; às vezes, nada. Esta aula desce essa escada, degrau por degrau.

### 2. O conceito: a escada da DRE (≈ 1 min 50 s)

**TELA:** a escada da DRE, com um rótulo por degrau. "Receita líquida" → "− Custo do que foi vendido" → "= Lucro bruto" → "− Despesas de vendas, administrativas, outras" → "= Resultado operacional (antes do financeiro e dos impostos), o EBIT" → "± Resultado financeiro (juros recebidos e pagos)" → "= Lucro antes do imposto" → "− Imposto de renda e contribuição social" → "= Lucro líquido". Rodapé: "Lei 6.404/1976, art. 187".

**NARRAÇÃO:**
A **demonstração do resultado do exercício**, a DRE, é o filme do ano. Mostra, pela competência, quanto a empresa vendeu e o que foi saindo até o lucro.
Começa na **receita líquida**: o que a empresa vendeu, já sem os impostos sobre a venda e as devoluções.
Tira o **custo** do que foi vendido: matéria-prima, mão de obra da fábrica, a depreciação das máquinas. Sobra o **lucro bruto**.
Tira as **despesas**: de vendas, como comissões e fretes; administrativas, como a sede e a diretoria; e outras receitas e despesas. Sobra o **resultado operacional**, o lucro do negócio antes de juros e impostos. Em inglês, EBIT.
Depois vem o **resultado financeiro**: o que a empresa ganhou com o caixa aplicado, menos os juros que pagou nas dívidas.
Sobra o **lucro antes do imposto**. Tira o imposto de renda e a contribuição social sobre o lucro. Chega ao **lucro líquido**.
Cada degrau responde a uma pergunta diferente: o produto dá margem? A operação é eficiente? A dívida pesa? Quanto fica com o governo? Quanto fica para os sócios?

### 3. Exemplo real: a DRE da WEG (≈ 1 min 30 s)

**TELA:** a escada com os números da WEG em 2025, R$ bilhões, consolidado: "receita líquida 40,80 → custo −27,12 → lucro bruto 13,68 → vendas −3,35 · administrativas −1,51 · outras −0,82 → resultado operacional 8,00 → financeiro +0,15 → antes do imposto 8,15 → imposto −1,37 → lucro 6,78 → dos acionistas da WEG 6,38 · dos não controladores 0,40". Ao lado: "lucro por ação: R$ 1,52". Rodapé: "CVM, Dados Abertos, DFP 2025. Caso de estudo".

**NARRAÇÃO:**
A WEG em 2025, em bilhões de reais.
Receita líquida: quarenta vírgula oito. Custo dos produtos: vinte e sete vírgula um. Lucro bruto: treze vírgula sete.
Despesas de vendas, três vírgula quatro; administrativas, um vírgula cinco; e outras despesas líquidas, quase zero vírgula oito. Resultado operacional: oito bilhões.
O resultado financeiro foi levemente positivo, quinze centésimos de bilhão: com mais caixa que dívida, a WEG recebeu de juros um pouco mais do que pagou.
Lucro antes do imposto: oito vírgula um. Imposto: um vírgula quatro. Lucro líquido: seis vírgula oito.
E o último degrau, que muita gente pula: desses seis vírgula oito, seis vírgula quatro são dos acionistas da WEG. Quatro décimos são dos sócios minoritários das filiais, os não controladores da aula passada. Dividindo a parte dos acionistas pelo número de ações, um real e cinquenta e dois centavos de lucro por ação.

### 4. O que você abre mão (≈ 30 s)

**TELA:** a escada com dois degraus em destaque e um cadeado: "o que a DRE não mostra: quando o dinheiro entrou (aula 10.1) · quanto a empresa investiu em máquinas (só a depreciação aparece)". Uma etiqueta: "o lucro é um número de competência".

**NARRAÇÃO:**
A DRE é o melhor resumo de quanto a empresa ganhou, mas não diz quando o dinheiro entrou, nem quanto ela gastou comprando máquinas no ano: só a depreciação, que espalha esse gasto. E cada linha carrega estimativas. Por isso a DRE se lê ao lado do caixa, nunca sozinha.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "comece pela última linha que é sua: o lucro atribuído aos controladores".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: quando for calcular qualquer coisa por ação, use o lucro atribuído aos acionistas da empresa, não o lucro total. A diferença parece pequena, e às vezes não é.

### 6. Aprofundando (≈ 5 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · da receita bruta à líquida", "A2 · a análise vertical", "A3 · o EBITDA, pela regra da CVM", "A4 · abaixo do operacional: juros e imposto", "A5 · a DRE a partir de 2027, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a escada da receita ao lucro, e a parte do lucro que é do acionista. Agora, cinco partes: as deduções da receita, a análise vertical, o EBITDA, o que acontece abaixo do resultado operacional, e a DRE nova que começa em 2027, com as crenças erradas.

#### A1 — Da receita bruta à líquida

**TELA:** uma conta "[exemplo] Padaria, um mês": "vendas brutas R$ 100.000 − impostos sobre a venda R$ 9.000 − devoluções e descontos R$ 1.000 = receita líquida R$ 90.000". Ao lado, a WEG: "na DVA, vendas com impostos: 44,58 · na DRE, receita líquida: 40,80 · diferença ≈ 3,78 (impostos sobre vendas, devoluções, descontos) [composição exata nas notas]".

**NARRAÇÃO:**
A lei manda a DRE partir da **receita bruta**, o valor cheio das vendas, e tirar as **deduções**: impostos que incidem sobre a venda, devoluções e descontos dados. O que sobra é a **receita líquida**. Numa padaria que vende cem mil reais no mês, com nove mil de impostos sobre a venda e mil de devoluções, a receita líquida é noventa mil.
Nas demonstrações publicadas, a DRE costuma começar direto na receita líquida, e a ponte fica nas notas explicativas. Na WEG, uma outra demonstração, que você vai ver na aula dez ponto cinco, mostra as vendas com os impostos: quarenta e quatro vírgula seis bilhões. A receita líquida é quarenta vírgula oito. A diferença, quase três vírgula oito, é principalmente imposto sobre vendas.
A regra prática: compare sempre receita líquida com receita líquida.

#### A2 — A análise vertical

**TELA:** a DRE da WEG com uma coluna "% da receita": "receita 100% · custo 66,5% · lucro bruto 33,5% · vendas 8,2% · administrativas 3,7% · resultado operacional 19,6% · lucro líquido 16,6%". Ao lado, a fórmula: "linha ÷ receita líquida × 100".

**NARRAÇÃO:**
Números em bilhões são difíceis de comparar. A **análise vertical** resolve: divida cada linha pela receita líquida.
Na WEG de 2025, o custo foi sessenta e seis e meio por cento da receita, então o lucro bruto foi trinta e três e meio por cento. As despesas de vendas, oito vírgula dois. As administrativas, três vírgula sete. O resultado operacional, dezenove vírgula seis por cento da receita. O lucro líquido, dezesseis vírgula seis.
Lido assim, a pergunta fica simples: de cada cem reais vendidos, quanto sobra em cada degrau? Esses percentuais têm um nome, margem, e a aula dez ponto sete ensina a compará-los entre anos e entre empresas.

#### A3 — O EBITDA, pela regra da CVM

**TELA:** a conta da Resolução CVM 156: "EBITDA = lucro líquido + tributos sobre o lucro + (despesas financeiras − receitas financeiras) + depreciação, amortização e exaustão". Na WEG: "6,78 + 1,37 − 0,15 + 1,00 = 9,00". Atalho: "resultado operacional 8,00 + depreciação 1,00 = 9,00". Um cartão: "a depreciação não está numa linha da DRE: busque na demonstração do caixa ou nas notas". Outro: "'EBITDA ajustado': a empresa tira o que quiser, tem de dizer o quê e conciliar".

**NARRAÇÃO:**
**EBITDA** é o lucro antes de juros, impostos, depreciação e amortização. Em português, LAJIDA. A CVM tem uma regra para quem divulga esse número: parte do lucro líquido, devolve os tributos sobre o lucro, devolve o resultado financeiro líquido, e devolve a depreciação, a amortização e a exaustão.
Na WEG: seis vírgula setenta e oito, mais um vírgula trinta e sete de imposto, menos quinze centésimos de resultado financeiro, que foi positivo, mais um bilhão de depreciação. Nove bilhões. O atalho dá o mesmo: resultado operacional mais depreciação.
Um detalhe prático: a depreciação não aparece numa linha da DRE, porque está espalhada dentro do custo e das despesas. Você a encontra na demonstração do caixa, assunto da próxima aula, ou nas notas.
E duas cautelas. Pela regra, o EBITDA não pode tirar itens não recorrentes. A empresa pode divulgar também um **EBITDA ajustado**, tirando o que considera fora do normal, mas tem de chamá-lo de ajustado, explicar cada ajuste e conciliar com o número da regra. Compare sempre os dois.
A segunda cautela: EBITDA não é caixa. Ignora o imposto pago, o dinheiro preso em clientes e estoques e o que a empresa gasta para trocar as máquinas.

#### A4 — Abaixo do operacional: juros e imposto

**TELA:** três blocos. "Resultado financeiro: receitas financeiras 2,32 − despesas financeiras 2,17 = +0,15 (inclui juros e variação cambial)". "Imposto: corrente 1,27 (a pagar sobre o ano) + diferido 0,10 (efeito de diferenças de prazo) = 1,37". "Alíquota efetiva = 1,37 ÷ 8,15 = 16,8% · referência nominal: 15% + 10% de adicional de IR + 9% de CSLL = 34% [não verificado nesta revisão]". Por fim: "lucro dos controladores 6,38 ÷ ações em circulação ≈ 4,196 bi = R$ 1,52".

**NARRAÇÃO:**
Três coisas abaixo do resultado operacional.
O **resultado financeiro** junta juros recebidos sobre o caixa, juros pagos nas dívidas, e outros itens, como a variação do câmbio. Por isso, uma empresa com pouca dívida pode ter despesas financeiras grandes: na WEG, dois vírgula dois bilhões, quase empatados com as receitas financeiras.
O **imposto** vem dividido em **corrente**, o que é devido sobre o lucro do ano, e **diferido**, o efeito de diferenças de prazo entre a contabilidade e as regras fiscais. Divida o imposto total pelo lucro antes do imposto: é a **alíquota efetiva**. Na WEG, dezesseis vírgula oito por cento. A referência para uma empresa comum no Brasil é bem maior, em torno de trinta e quatro por cento. A diferença vem de incentivos, dos juros sobre capital próprio, que são dedutíveis, e de filiais em países com outras alíquotas. Uma alíquota efetiva muito baixa pede que você leia a nota de impostos: o benefício pode acabar.
Por fim, o **lucro por ação**: o lucro dos controladores dividido pelo número de ações em circulação. Na WEG, um e cinquenta e dois.

#### A5 — A DRE a partir de 2027, e as crenças erradas

**TELA:** a escada atual ao lado da escada do CPC 51: "categoria operacional → lucro operacional · categoria de investimento → lucro antes de financiamento e tributos · categoria de financiamento → lucro antes dos tributos · imposto → lucro líquido". Etiquetas: "vale para exercícios iniciados a partir de 01/01/2027 (Res. CVM 237/2025)"; "a Res. CVM 156 (EBITDA) é revogada na mesma data"; "'medidas de desempenho da administração' com conciliação obrigatória nas notas". Depois, três frases que ganham ✗: "faturamento alto = lucro alto", "EBITDA é o caixa da empresa", "o lucro líquido inteiro é do acionista".

**NARRAÇÃO:**
Uma mudança que você vai encontrar logo. A partir dos exercícios que começam em primeiro de janeiro de dois mil e vinte e sete, as companhias abertas seguem uma norma nova de apresentação, o CPC cinquenta e um, igual à norma internacional IFRS dezoito. A DRE passa a ter categorias fixas, operacional, de investimento e de financiamento, e um subtotal obrigatório chamado lucro operacional. Os números que a administração usa fora das demonstrações, como lucros ajustados, passam a ter conciliação nas notas. E a regra da CVM sobre o EBITDA é revogada na mesma data. Os anos antigos continuam no formato velho: ao comparar, cuide para comparar o mesmo degrau.
E as crenças erradas.
"Faturamento alto é lucro alto." A escada mostra que não: o que importa é quanto sobra em cada degrau.
"EBITDA é o caixa da empresa." Não é: falta o imposto pago, o capital de giro e o investimento.
"O lucro líquido inteiro é do acionista." Só a parte dos controladores.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: montar uma DRE. Depois, o aprofundamento: EBITDA, alíquota efetiva e a parte do acionista.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Monte a DRE com: receita líquida R$ 500 mil, custo R$ 300 mil, despesas de vendas R$ 60 mil, administrativas R$ 40 mil, despesas financeiras líquidas R$ 20 mil, imposto de 34% sobre o lucro antes do imposto." A resposta. Marcas: "lucro bruto 200 ✓; operacional 100 ✓; antes do imposto 80 ✓; imposto 27,2 ✓; lucro 52,8 ✓"; "imposto calculado sobre o operacional ✗". Lista "confira": "1 · a ordem dos degraus"; "2 · a base do imposto"; "3 · a análise vertical soma certo?".

**NARRAÇÃO:**
Dê à IA os números de uma empresa pequena e peça a DRE com análise vertical.
Confira três pontos. A ordem dos degraus: custo antes das despesas, financeiro antes do imposto. A base do imposto: o lucro antes do imposto, depois do resultado financeiro, e não o operacional. E os percentuais da análise vertical: cada um sobre a receita líquida.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Calcule o EBITDA pela Resolução CVM 156 com: lucro 520, IR 180, despesas financeiras 150, receitas financeiras 40, depreciação 210." Confira: "520 + 180 + 110 + 210 = 1.020 ✓; somou as receitas financeiras ✗; tirou um 'não recorrente' ✗ (isso é ajustado)". "2 · A alíquota efetiva com IR de 180 e lucro antes do imposto de 700." Confira: "25,7% ✓". "3 · Lucro de 900, dos quais 120 dos não controladores, 400 milhões de ações. Lucro por ação?" Confira: "R$ 1,95 ✓; R$ 2,25 ✗".

**NARRAÇÃO:**
Três pedidos.
Primeiro, o EBITDA pela regra da CVM, com números dados. A IA erra de dois jeitos típicos: soma as receitas financeiras em vez de descontá-las, ou tira por conta própria um item que acha não recorrente. Isso já seria um EBITDA ajustado, e precisa dessa etiqueta.
Segundo, a alíquota efetiva: imposto dividido pelo lucro antes do imposto.
Terceiro, o lucro por ação. O erro clássico é dividir o lucro total, esquecendo os não controladores. Novecentos menos cento e vinte, setecentos e oitenta, dividido por quatrocentos milhões de ações: um real e noventa e cinco.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a DRE desce da receita líquida ao lucro, degrau por degrau, e cada degrau responde a uma pergunta. O EBITDA é o operacional mais a depreciação, não é caixa, e o lucro do acionista é só a parte dos controladores.
Na próxima aula, o caixa: a demonstração do dinheiro que entrou e saiu.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma empresa tem receita líquida de R$ 2.000 mi, lucro bruto de R$ 700 mi e resultado operacional de R$ 260 mi. Qual o custo e quanto do que ela vende sobra no operacional, em %? *(→ §2, A2)*
2. Com resultado operacional de R$ 260 mi e depreciação e amortização de R$ 90 mi, qual o EBITDA pela regra da CVM? A empresa divulga "EBITDA ajustado de R$ 410 mi". O que você faz? *(→ A3)*
3. O lucro líquido foi de R$ 150 mi, dos quais R$ 30 mi dos não controladores, e a empresa tem 600 milhões de ações em circulação. Qual o lucro por ação? *(→ §3, A4)*

<details><summary>Respostas</summary>

1. Custo = 2.000 − 700 = **R$ 1.300 mi**; operacional = 260 ÷ 2.000 = **13%** da receita. (§2, A2)
2. EBITDA = 260 + 90 = **R$ 350 mi**. O ajustado tira R$ 60 mi a mais: ler a conciliação, item por item, e decidir se cada ajuste é mesmo fora do normal. (A3)
3. (150 − 30) ÷ 600 = **R$ 0,20** por ação. (§3, A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Com os números da WEG da seção 3, refaça a escada e a coluna de análise vertical (§3, A2).
2. Calcule o EBITDA da WEG pelos dois caminhos da parte A3 e confira se dão o mesmo (A3).
3. Calcule a alíquota efetiva de 2025 e diga, em uma frase, por que ela é menor que a referência nominal (A4).

## Frase-resumo

> **A DRE desce da receita líquida ao lucro, degrau por degrau. O EBITDA é o operacional mais a depreciação e não é caixa; e o lucro do acionista é só a parte dos controladores.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| DRE | demonstração do resultado do exercício: da receita ao lucro, pela competência |
| Receita bruta | o valor cheio das vendas |
| Deduções | impostos sobre a venda, devoluções e descontos |
| Receita líquida | receita bruta menos deduções |
| Custo dos produtos vendidos (CPV) | o que custou produzir o que foi vendido |
| Lucro bruto | receita líquida menos custo |
| Despesas operacionais | vendas, administrativas e outras receitas e despesas |
| Equivalência patrimonial | a parte que cabe à empresa no lucro de coligadas e controladas |
| Resultado operacional (EBIT, LAJIR) | lucro antes do resultado financeiro e dos impostos |
| EBITDA (LAJIDA) | lucro antes de juros, impostos, depreciação e amortização; pela regra da CVM, a partir do lucro líquido |
| EBITDA ajustado | EBITDA sem itens que a empresa considera fora do normal; tem de ser identificado e conciliado |
| Resultado financeiro | receitas financeiras (juros recebidos, etc.) menos despesas financeiras (juros pagos, câmbio, etc.) |
| Imposto corrente e diferido | o devido sobre o lucro do ano, e o efeito de diferenças de prazo entre contabilidade e fisco |
| Alíquota efetiva | imposto do ano ÷ lucro antes do imposto |
| Lucro atribuído aos controladores | a parte do lucro que é do acionista da empresa |
| Lucro por ação (LPA) | lucro dos controladores ÷ ações em circulação |
| Análise vertical | cada linha da DRE em % da receita líquida |
| CPC 51 | norma de apresentação que vale a partir de 2027 (IFRS 18): DRE em categorias e subtotal de lucro operacional |
