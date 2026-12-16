# Aula 12.6 — Custo de capital: CAPM, beta e WACC

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Valuation básico |
| Duração-alvo | ~12,2 min de narração (≈ 2.134 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno monta a taxa de desconto de uma ação com dado brasileiro: explica o custo de capital como o retorno que o investidor exige para correr o risco daquela empresa (o custo de oportunidade da aula 1.5, com risco); aplica o CAPM (taxa livre de risco + beta × prêmio de risco); tira a taxa livre em reais da régua do curso (Tesouro IPCA+) e retira dela o risco de calote do país antes de somar o prêmio do Brasil, para não contar o risco-país duas vezes; calcula um beta (covariância ÷ variância, ou correlação × volatilidade da ação ÷ volatilidade do mercado) e diz por que ele é instável; usa o prêmio de risco do Brasil publicado por Damodaran (julho de 2026); calcula o WACC (custo do capital próprio e da dívida depois do imposto, pesados pelo valor de mercado); e refuta "a taxa de desconto é o CDI" e "beta baixo = empresa sem risco". |
| Pré-requisito | Aula 1.5 (taxa de desconto = custo de oportunidade, → aula 1.5 A2; real com real, → aula 1.5 A3); aula 1.4 (Fisher, → aula 1.4 A1); aula 2.7 (desvio padrão, → aula 2.7 A1, A2); aula 3.10 (a régua: IPCA+ 2035 a 7,49% real, 12,67% nominal, → aula 3.10 A1, A4); aula 10.3 (imposto, → aula 10.3 A4); aula 10.8 (dívida, → aula 10.8 A1); aula 11.7 (BOVA11, → aula 11.7 A4); aula 12.3 (ROIC × custo de capital, → aula 12.3 A1); aula 12.5 (a taxa r do Gordon, → aula 12.5 A1) |
| Fontes (internas, não narradas) | GRADE: `05` §6 item 6 · `09` AF6 (CFG 6.6) · `05-valuation-e-preco-justo.md` §2 (fórmula do WACC; exemplo E 70% / D 30%, kd = (CDI + 2%) × (1 − 34%) = 10,33%, ke 18,3% → WACC 15,9%; dois caminhos para o ke; erro do risco-país em dobro) · **Damodaran, Country Risk Premium, atualização de julho de 2026**, planilha https://pages.stern.nyu.edu/~adamodar/pc/datasets/ctrypremJuly26.xlsx e post https://aswathdamodaran.blogspot.com/2026/07/country-risk-drivers-measures-and.html (lidos 2026-12-15, via `05` §2): prêmio de mercado maduro 4,20%; Brasil Ba1, default spread 1,99%; prêmio de risco-país 3,10%; prêmio total do Brasil 7,30%; taxa livre em US$ 4,23% · **Damodaran, "What is the riskfree rate?"**, https://pages.stern.nyu.edu/~adamodar/pdfiles/papers/riskfreerate.pdf (método: taxa do título do governo em moeda local menos o default spread; via `05` §2) · **CFA Institute, Free Cash Flow Valuation (2026)**, https://cfainstitute.org/insights/professional-learning/refresher-readings/2026/free-cash-flow-valuation (WACC com pesos de mercado; via `05` §2) · régua: aula 3.10 (IPCA+ 2035 a IPCA + 7,49%, nominal 12,67% com IPCA 4,82%) · **B3, COTAHIST 2025 e 2026**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP e `_A2025.ZIP` (lidos 2026-12-15): fechamentos diários de WEGE3 e BOVA11, 02/01/2025–14/12/2026 · beta da WEG (0,41 diário; 0,32 semanal; correlação 0,28; volatilidades 31% e 21%): **[análise]**, conta nossa · **CVM Dados Abertos, DFP 2025 da WEG** (CVM 005410), https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (lido 2026-12-15): empréstimos R$ 4,59 bi (2.01.04 + 2.02.01); valor de mercado ≈ R$ 198,9 bi (aula 11.1) · alíquota de 34% (IRPJ + CSLL): herdada da aula 10.3, **[não verificado]** · ajuste de Blume (β ajustado = ⅔ β + ⅓): **[não verificado: fonte primária (Blume, 1975) não aberta]**, apresentado como prática de provedores de dados · inflação americana de 2,5% no caminho em dólar: **[exemplo]**, premissa da conta · kd da WEG (CDI + 1%): **[exemplo]** · caso base de 15% do módulo: **[análise]** |
| Caso real | A taxa de desconto da WEG em dezembro de 2026, com dado público: taxa livre em reais de 10,68% (IPCA+ 2035 nominal de 12,67% menos o default spread de 1,99%); prêmio do Brasil de 7,30% (Damodaran, julho de 2026); beta medido contra o BOVA11 em 2025–2026 de 0,41, com correlação de só 0,28. O custo do capital próprio sai entre 13,7% (beta medido) e 18,0% (beta 1). Como a dívida é só 2,3% do valor da empresa, o WACC fica colado no custo do capital próprio. O módulo usa 15% como caso base e testa 13% e 17%. Exercício de método, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: `05` §6 item 6 · `09` AF6). Não há seção do caderno destinada a esta aula. O risco sistemático × específico e o CAPM na carteira ficam para o módulo 17 (só mencionados). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a fórmula do Gordon da aula 12.5, "V = D1 ÷ (r − g)", com o "r" piscando. Um balão: "de onde sai esse r?". Embaixo, três candidatos riscados um a um: "CDI?", "a rentabilidade que eu quero?", "um número da internet?".

**NARRAÇÃO:**
Em todas as contas de valor deste módulo aparece a mesma letra: a taxa de desconto. Mude essa taxa em dois pontos e o valor de uma empresa pode mudar em um quarto. Então, de onde ela vem? Não é o CDI, nem a rentabilidade que você gostaria de ter. Esta aula monta essa taxa, peça por peça.

### 2. O conceito: o retorno que o risco exige (≈ 1 min 30 s)

**TELA:** uma escada de três degraus. Degrau 1: "taxa livre de risco (o que o dinheiro rende sem risco de calote)". Degrau 2: "+ beta × prêmio de risco (o extra que a bolsa exige)". Topo: "= custo do capital próprio (ke)". Ao lado, a fórmula: "ke = taxa livre + β × prêmio". Embaixo, uma segunda caixa: "WACC = peso do capital próprio × ke + peso da dívida × custo da dívida depois do imposto". Rodapé: "CAPM · WACC".

**NARRAÇÃO:**
Na aula um ponto cinco, você aprendeu que a taxa de desconto é o custo de oportunidade: o que você ganharia na melhor alternativa de risco parecido. Para uma ação, essa alternativa tem nome: **custo de capital**. É o retorno que o investidor exige para correr o risco daquela empresa.
O jeito mais usado de calcular chama-se **CAPM**, o modelo de precificação de ativos. Ele monta a taxa em três peças.
A primeira é a **taxa livre de risco**: o que o dinheiro rende sem risco de calote. É a régua do curso, com um ajuste que você vai ver.
A segunda é o **prêmio de risco**: quanto a bolsa, em média, paga acima da taxa livre, para compensar o sobe e desce.
A terceira é o **beta**: quanto aquela ação balança junto com a bolsa. Beta um balança igual à bolsa. Beta meio, a metade. Beta dois, o dobro.
A conta: taxa livre mais beta vezes o prêmio. O resultado é o **custo do capital próprio**, o retorno que o acionista exige.
Só que a empresa também se financia com dívida, e a dívida custa menos, porque o credor recebe antes e os juros abatem imposto. O **WACC**, o custo médio ponderado de capital, junta os dois: o custo do capital próprio e o custo da dívida depois do imposto, cada um pesado pela sua parte no valor da empresa.
Regra de uso: fluxo do acionista se desconta pelo custo do capital próprio; fluxo da empresa inteira, pelo WACC. A próxima aula usa os dois.

### 3. Exemplo real: a taxa da WEG em dezembro de 2026 (≈ 1 min 25 s)

**TELA:** uma ficha "WEG · taxa de desconto · caso de estudo". Linha 1: "taxa livre em R$: IPCA+ 2035 nominal 12,67% (aula 3.10) − default spread do Brasil 1,99% = 10,68%". Linha 2: "prêmio de risco do Brasil: 7,30% (Damodaran, jul/2026)". Linha 3: "beta medido contra o BOVA11, 2025–2026: 0,41". Duas contas lado a lado: "β = 0,41 → ke = 10,68% + 0,41 × 7,30% = 13,7%" e "β = 1 → ke = 10,68% + 7,30% = 18,0%". Embaixo: "dívida R$ 4,59 bi ÷ (R$ 198,9 bi + 4,59 bi) = 2,3% → WACC ≈ ke". Um carimbo: "caso base do módulo: 15% (testar 13% e 17%)". Rodapé: "B3, COTAHIST; CVM, DFP 2025; Damodaran, jul/2026".

**NARRAÇÃO:**
A WEG, de novo. Primeiro, a taxa livre. A régua de longo prazo do curso, o Tesouro IPCA mais dois mil e trinta e cinco, pagava doze vírgula seis sete por cento ao ano em termos nominais. Desse número, tiramos um vírgula nove nove ponto, a parte que paga o risco de o governo brasileiro dar calote, porque esse risco vai voltar na peça seguinte. Sobra dez vírgula seis oito.
Segundo, o prêmio. Aswath Damodaran, professor da Universidade de Nova York, publica todo ano o prêmio de risco de cada país. Em julho de dois mil e vinte e seis, o do Brasil era de sete vírgula três por cento.
Terceiro, o beta. Medimos com os preços da B3: de janeiro de dois mil e vinte e cinco a dezembro de dois mil e vinte e seis, a ação da WEG balançou zero vírgula quatro um vez o BOVA11, o fundo que copia o Ibovespa.
Com esse beta, o custo do capital próprio dá treze vírgula sete por cento. Com beta um, o da bolsa média, dá dezoito.
E a dívida? A WEG deve quatro vírgula seis bilhões, perto de duzentos de valor de mercado. A dívida pesa dois por cento. O WACC fica praticamente igual ao custo do capital próprio.
Treze vírgula sete ou dezoito? Você vai ver que o beta medido é pouco confiável. O módulo usa quinze por cento como caso base e testa treze e dezessete. É uma escolha nossa, e a aula mostra de onde ela vem.

### 4. O que você abre mão (≈ 20 s)

**TELA:** uma balança. De um lado: "uma taxa com cada peça justificada e datada". Do outro, três pesos: "cada peça é uma estimativa", "beta muda com o período", "prêmio muda com o ano". Embaixo, a tabela de sensibilidade de Gordon da aula 12.5 com a linha do r em destaque.

**NARRAÇÃO:**
O CAPM troca um número escolhido no chute por um número com peças que você pode defender. Mas cada peça é uma estimativa. O beta muda com o período medido, o prêmio muda a cada ano, a taxa livre muda todo dia. Por isso a taxa de desconto nunca é um número só: é uma faixa, e o valor da empresa que sai dela também.

### 5. Da prática (≈ 10 s)

**TELA:** um cartão "[análise]": "escreva a taxa com as três peças e as datas; teste o valor com dois pontos para cima e para baixo".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: escreva sempre a taxa com as três peças e a data de cada uma. E nunca entregue um valor sem testar a taxa dois pontos acima e dois abaixo.

### 6. Aprofundando (≈ 6 min 40 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o CAPM, peça por peça", "A2 · a taxa livre em reais", "A3 · o beta", "A4 · o prêmio do Brasil", "A5 · o WACC e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a taxa de desconto é o retorno que o risco exige, e o CAPM a monta em três peças. Agora, cinco partes: a fórmula peça por peça, como tirar a taxa livre em reais da régua sem contar o risco duas vezes, como se calcula um beta e por que ele engana, o prêmio do Brasil, e o WACC.

#### A1 — O CAPM, peça por peça

**TELA:** a fórmula "ke = rf + β × (prêmio)" com cada letra numa caixa. "rf: em reais, nominal, de longo prazo". "β: quanto a ação balança com o mercado". "prêmio: retorno extra exigido da bolsa sobre o título sem risco". Um exemplo inventado, marcado "[exemplo]": "rf 10% · β 1,2 · prêmio 7% → ke = 10% + 1,2 × 7% = 18,4%". Uma nota: "nominal com nominal, real com real (aula 1.5 A3)". Uma segunda nota: "o CAPM só cobra pelo risco que a diversificação não tira (módulo 17)".

**NARRAÇÃO:**
A fórmula do CAPM é curta: taxa livre, mais beta vezes o prêmio.
Num exemplo inventado: taxa livre de dez por cento, beta de um vírgula dois, prêmio de sete. Um vírgula dois vezes sete dá oito vírgula quatro. Somado aos dez, o custo do capital próprio é de dezoito vírgula quatro por cento.
Três cuidados. Primeiro, a moeda: se os fluxos estão em reais, a taxa é em reais. Segundo, a regra de ouro da aula um ponto cinco: fluxo nominal com taxa nominal, fluxo real com taxa real. Se quiser a taxa real, use a conta de Fisher da aula um ponto quatro: um vírgula um oito quatro dividido por um vírgula zero quatro oito dois, menos um, dá uns treze por cento reais. Terceiro, o prazo: a taxa livre deve ter prazo parecido com o dos fluxos, e os fluxos de uma empresa duram décadas. Por isso, título longo.
Uma ideia por trás do modelo: o mercado só paga prêmio pelo risco que não some quando você junta muitas ações. O risco de uma fábrica pegar fogo some numa carteira grande; o de uma recessão, não. O beta mede essa segunda parte. A conta de carteira por trás disso é assunto do módulo dezessete.

#### A2 — A taxa livre em reais, da régua ao CAPM

**TELA:** três linhas. "Régua de longo prazo: IPCA+ 2035 = IPCA + 7,49% → nominal 1,0749 × 1,0482 − 1 = 12,67% (aula 3.10 A1)". "− default spread do Brasil (rating Ba1): 1,99% → taxa livre em R$ ≈ 10,68%". "+ β × prêmio total do Brasil (7,30%, que já inclui o risco-país)". Um ✗ vermelho sobre uma quarta linha: "12,67% + 7,30% = 19,97% → risco-país contado duas vezes". Rodapé: "método: Damodaran, 'What is the riskfree rate?'".

**NARRAÇÃO:**
Você já conhece a régua de longo prazo do curso: o Tesouro IPCA mais dois mil e trinta e cinco, a IPCA mais sete vírgula quatro nove. Com a inflação de quatro vírgula oito dois, o nominal é doze vírgula seis sete, a conta da aula três ponto dez.
Mas o título do governo brasileiro não é livre de risco no sentido do CAPM. Parte dos doze vírgula seis sete paga o risco de calote do país. Damodaran mede essa parte pelo **default spread**: o quanto um país com a nota de crédito do Brasil paga a mais que um país sem risco. Em julho de dois mil e vinte e seis, um vírgula nove nove ponto.
Tirando esse pedaço, a taxa livre em reais fica em dez vírgula seis oito por cento.
Por que tirar, se depois vamos somar o risco do Brasil de novo? Porque o prêmio do Brasil, a peça seguinte, já inclui o risco do país. É o erro mais comum desta aula: somar o prêmio inteiro do Brasil ao título cheio. Doze vírgula seis sete mais sete vírgula três daria quase vinte por cento, com o risco do país cobrado duas vezes.
Escolha um caminho e seja coerente: ou título limpo com prêmio do Brasil, ou título cheio com prêmio de mercado maduro.

#### A3 — O beta: a conta e os limites

**TELA:** um gráfico de pontos: cada ponto é um dia, eixo X "retorno do BOVA11", eixo Y "retorno da WEGE3", 486 pontos espalhados, e uma reta quase deitada no meio. Três contas: "β = covariância(ação, mercado) ÷ variância(mercado)" · "ou β = correlação × σ da ação ÷ σ do mercado = 0,28 × 31% ÷ 21% ≈ 0,41" · "semanal no mesmo período: β ≈ 0,32, correlação 0,25". Um cartão: "correlação: de −1 a +1; mede o quanto as duas sobem e descem juntas (0,28 = pouco)". Outro: "β ajustado (prática de provedores de dados) = ⅔ × 0,41 + ⅓ ≈ 0,60 → ke ≈ 10,68% + 0,60 × 7,30% ≈ 15,1%". Rodapé: "B3, COTAHIST 2025–2026; conta nossa".

**NARRAÇÃO:**
O beta se calcula com os retornos da ação e do mercado no mesmo período. Na aula dois ponto sete, você mediu o desvio padrão, a volatilidade. Falta uma peça: a **correlação**, um número de menos um a mais um que diz o quanto as duas sobem e descem juntas. Um é sempre juntas; zero é sem relação.
O beta é a correlação vezes a volatilidade da ação, dividida pela do mercado. Na WEG, de janeiro de dois mil e vinte e cinco a dezembro de dois mil e vinte e seis, com retornos diários: correlação de zero vírgula dois oito, volatilidade de trinta e um por cento ao ano contra vinte e um do BOVA11. Zero vírgula dois oito vezes trinta e um, dividido por vinte e um: beta de zero vírgula quatro um.
Na planilha, é a função de inclinação, com os retornos da ação e do mercado.
Agora os limites. Com correlação de zero vírgula dois oito, o mercado explica pouco do movimento da ação: o beta tem muito ruído. Com retornos semanais, no mesmo período, o beta cai para zero vírgula três dois. Mudou o período ou a frequência, mudou o beta.
Por isso, analistas raramente usam o beta cru. Uma prática de provedores de dados é puxar o beta para um: dois terços do medido mais um terço. Na WEG, zero vírgula seis, e o custo do capital próprio fica em uns quinze por cento. Outra saída é usar o beta médio do setor, de muitas empresas parecidas. É daqui que vem o caso base de quinze por cento do módulo.

#### A4 — O prêmio de risco do Brasil

**TELA:** uma pilha de três blocos. "Prêmio de mercado maduro (EUA): 4,20%". "+ prêmio de risco-país: default spread 1,99% × 1,55 (a bolsa balança mais que os títulos) ≈ 3,10%". "= prêmio total do Brasil: 7,30%". Ao lado, o caminho em dólar: "4,23% (taxa livre em US$) + 1 × 7,30% = 11,53% em US$ → em R$: 1,1153 × 1,0482 ÷ 1,025 − 1 ≈ 14,1% (inflação americana de 2,5%: premissa)". Rodapé: "Damodaran, Country Risk Premium, jul/2026".

**NARRAÇÃO:**
O prêmio de risco é o retorno extra que se exige da bolsa sobre o título sem risco. Ninguém o observa direto: ele é estimado. Damodaran parte do mercado americano, que ele chama de maduro: quatro vírgula dois por cento em julho de dois mil e vinte e seis.
Para o Brasil, ele soma o **prêmio de risco-país**: o default spread de um vírgula nove nove, aumentado porque a bolsa balança mais que os títulos do governo. Dá três vírgula um. Total do Brasil: sete vírgula três por cento.
Existe outro caminho: fazer a conta toda em dólar e converter. Taxa livre em dólar de quatro vírgula dois três, mais sete vírgula três: onze vírgula cinco três em dólar. Para passar a reais, multiplique pela inflação brasileira e divida pela americana. Com dois e meio de inflação americana, que é uma premissa nossa, dá uns catorze por cento.
O caminho em dólar dá menos que o caminho local com beta um, dezoito. A diferença de uns quatro pontos é o juro real alto do Brasil. Não há resposta única: escolha um caminho, escreva qual e não misture.

#### A5 — O WACC, e as crenças erradas

**TELA:** a fórmula "WACC = E/(D+E) × ke + D/(D+E) × kd × (1 − t)". Um exemplo, marcado "[exemplo]": "70% capital próprio, 30% dívida; ke 18,3%; kd = (CDI 13,65% + 2%) × (1 − 34%) = 10,33% → WACC = 0,7 × 18,3% + 0,3 × 10,33% ≈ 15,9%". A WEG: "E 198,9 · D 4,59 → peso da dívida 2,3% · kd (CDI + 1%, [exemplo]) depois do imposto ≈ 9,7% · ke 15% → WACC ≈ 14,9%". Três frases que ganham ✗: "a taxa de desconto é o CDI" → "o CDI é a régua sem risco; a ação exige prêmio (§2)"; "beta baixo = empresa sem risco" → "beta mede só o que balança com a bolsa (A3)"; "mais dívida barata sempre baixa o WACC" → "a dívida aumenta o risco do acionista, e o ke sobe".

**NARRAÇÃO:**
O WACC junta as duas fontes de dinheiro da empresa. Num exemplo: setenta por cento de capital próprio a dezoito vírgula três, trinta por cento de dívida. A dívida custa CDI mais dois, quinze vírgula seis cinco, mas os juros abatem o imposto de trinta e quatro por cento: sobra dez vírgula três três. O WACC dá quinze vírgula nove.
Dois detalhes. Os pesos são pelo **valor de mercado**: o capital próprio vale o valor de mercado das ações, não o patrimônio do balanço. E o imposto que importa é o que os juros economizam.
Na WEG, a dívida é dois vírgula três por cento do total. Mesmo com o custo da dívida bem mais baixo, o WACC fica em catorze vírgula nove, quase os quinze do capital próprio.
Três crenças erradas.
"A taxa de desconto é o CDI." O CDI é a régua sem risco de bolsa. Quem compra uma ação exige mais, e esse extra é o prêmio.
"Beta baixo quer dizer empresa sem risco." O beta mede só o quanto a ação anda junto com a bolsa. A WEG tem beta baixo e uma volatilidade de trinta e um por cento ao ano.
"Mais dívida barata sempre baixa o WACC." Até certo ponto. Quanto mais dívida, mais arriscado fica o lucro do acionista, e o custo do capital próprio sobe junto.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". Num canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro o básico: montar o custo de capital pelo CAPM. Depois o aprofundamento: o beta com dados de verdade e o WACC.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Monte o custo do capital próprio de uma empresa brasileira pelo CAPM. Use: Tesouro IPCA+ longo a IPCA + 7,49%, IPCA 4,82%, default spread do Brasil 1,99%, prêmio total do Brasil 7,30%, beta 0,8. Mostre cada peça." Uma resposta plausível com duas marcas: "taxa livre 12,67% − 1,99% = 10,68% ✓ · ke = 10,68% + 0,8 × 7,30% = 16,5% ✓"; em outra versão, "ke = 12,67% + 0,8 × 7,30% = 18,5% ✗ (risco-país em dobro)". Cartão "confira": "1 · tirou o default spread? · 2 · nominal com nominal? · 3 · disse a data de cada peça?".

**NARRAÇÃO:**
Dê à IA as peças, com números, e peça a conta mostrando cada uma.
Confira três pontos. Ela tirou o default spread do título antes de somar o prêmio do Brasil? Se somou tudo no título cheio, contou o risco do país duas vezes, o erro da parte A2. Ela manteve tudo nominal? E ela disse de que data é cada número? Uma taxa sem data não serve para nada.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Calcule o beta desta ação contra o BOVA11 com estes 100 retornos semanais (planilha anexa) e diga se ele é confiável." Confira: "usou a inclinação (cov ÷ var) ✓ · informou a correlação ✓ · 'beta 0,35, a ação é de baixo risco' ✗ (A3, A5) · trocou o eixo, calculando o beta do mercado contra a ação ✗". "2 · Calcule o WACC: valor de mercado R$ 50 bi, dívida R$ 20 bi a CDI + 1,5%, ke 16%, imposto 34%." Confira: "peso da dívida 20 ÷ 70 = 28,6% ✓ · kd depois do imposto (13,65% + 1,5%) × 0,66 = 10,0% ✓ · WACC ≈ 14,3% ✓ · pesou pelo patrimônio do balanço ✗ · esqueceu o (1 − t) ✗".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, o beta da parte A3, com retornos que você baixou. Erros típicos: inverter os eixos e calcular o beta do mercado contra a ação; e concluir que beta baixo é risco baixo, a crença da parte A5. Peça sempre a correlação junto: se ela for baixa, o beta é pouco confiável.
O segundo, o WACC. Valor de mercado de cinquenta bilhões e dívida de vinte: a dívida pesa vinte sobre setenta, uns vinte e oito vírgula seis por cento. O custo da dívida, CDI mais um e meio, depois do imposto, fica em uns dez. O WACC dá uns catorze vírgula três. Os erros típicos da IA: pesar pelo patrimônio do balanço em vez do valor de mercado, e esquecer que os juros abatem imposto.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a taxa de desconto de uma ação é o retorno que o risco dela exige. O CAPM a monta com a taxa livre em reais, sem o risco do país, mais beta vezes o prêmio do Brasil; o WACC mistura esse custo com o da dívida depois do imposto. Cada peça tem data e é uma estimativa, por isso a taxa é uma faixa.
Na próxima aula, a taxa encontra os fluxos: o fluxo de caixa descontado.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. O título longo do governo paga 13,20% nominais; o default spread do país é 2,10% e o prêmio total do país, 7,80%. Uma ação tem beta 0,9. Qual o custo do capital próprio? E quanto daria somando o prêmio ao título cheio? *(→ A1, A2)*
2. Um colega mediu o beta de uma ação em 0,25, com correlação de 0,15, e conclui que ela "quase não tem risco". O que você responde? *(→ A3, A5)*
3. Uma empresa vale R$ 30 bi na bolsa e deve R$ 10 bi a um custo de 15% antes do imposto (34%). O ke é 17%. Qual o WACC? *(→ A5)*

<details><summary>Respostas</summary>

1. Taxa livre limpa: 13,20% − 2,10% = **11,10%**; ke = 11,10% + 0,9 × 7,80% = **18,12%**. Somando ao título cheio: 13,20% + 7,02% = 20,22%, com o risco do país contado duas vezes. (A1, A2)
2. O beta mede só o quanto a ação anda junto com a bolsa; com correlação de 0,15, ele quase não explica o movimento da ação e é pouco confiável. A volatilidade própria pode ser alta. Use um beta ajustado ou o do setor. (A3, A5)
3. Pesos: 30 ÷ 40 = 75% e 10 ÷ 40 = 25%. kd depois do imposto = 15% × 0,66 = 9,9%. WACC = 0,75 × 17% + 0,25 × 9,9% = 12,75% + 2,475% ≈ **15,2%**. (A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Atualize a taxa livre em reais com a régua do dia: a taxa do Tesouro IPCA+ mais longo no site do Tesouro Direto e o IPCA de 12 meses (→ aula 3.10 A1); converta para nominal e tire o default spread (A2).
2. Escolha uma companhia aberta (como caso de estudo). Baixe um ano de fechamentos da ação e do BOVA11 (arquivo COTAHIST da B3 ou outra fonte de preços, → aula 11.7 A4), calcule os retornos e o beta pela inclinação na planilha; anote a correlação (A3).
3. Monte o ke com o beta medido e com o beta ajustado; com o valor de mercado (→ aula 11.1 A3) e a dívida do balanço (→ aula 10.8 A1), calcule o WACC (A5). Escreva a taxa com as três peças e as datas.

## Frase-resumo

> **A taxa de desconto é o retorno que o risco exige: taxa livre em reais sem o risco do país, mais beta vezes o prêmio do Brasil; misturada com a dívida, vira o WACC. Cada peça tem data e é uma estimativa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Custo de capital | o retorno que o investidor exige para correr o risco de uma empresa; a taxa de desconto |
| Custo do capital próprio (ke) | o retorno exigido pelo acionista |
| CAPM | modelo que monta o ke: taxa livre + beta × prêmio de risco |
| Taxa livre de risco | o que o dinheiro rende sem risco de calote; em reais, o título longo do governo menos o default spread |
| Default spread | o quanto um país com a nota de crédito do Brasil paga a mais por risco de calote (1,99% em jul/2026) |
| Prêmio de risco (de mercado) | o retorno extra que se exige da bolsa sobre o título sem risco |
| Prêmio de risco-país | a parte do prêmio que paga o risco de investir num país específico (3,10% para o Brasil em jul/2026) |
| Beta (β) | quanto uma ação balança junto com o mercado; covariância ÷ variância do mercado |
| Correlação | número de −1 a +1 que mede o quanto dois retornos sobem e descem juntos |
| Beta ajustado | beta puxado para 1 (⅔ do medido + ⅓), para reduzir o ruído |
| Custo da dívida (kd) | os juros que a empresa paga; depois do imposto, kd × (1 − t) |
| WACC | custo médio ponderado de capital: ke e kd depois do imposto, pesados pelo valor de mercado |
