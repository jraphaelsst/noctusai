# Aula 5.3 — As taxas do fundo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Fundos: a estrutura |
| Duração-alvo | ~9,6 min de narração (≈ 1.685 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica que as taxas do fundo saem do patrimônio antes de a cota ser calculada (não há boleto); calcula o custo da taxa de administração (e de gestão) sobre o próprio dinheiro, por ano e acumulado em vários anos com juros compostos; calcula uma taxa de performance com índice de referência e diz quando ela não pode ser cobrada (a cota abaixo da cota base, a "linha d'água"); reconhece taxa de ingresso, de saída, de distribuição, de custódia e os encargos, e a taxa total de despesas da lâmina; explica a taxa sobre taxa num fundo que compra cotas de outros fundos; compara a taxa com a renda do fundo e refuta "taxa de 1% é pouco". |
| Pré-requisito | Aula 5.2 (quem é remunerado: administrador, gestor, distribuidor, custodiante, → aula 5.2 §2); usa juros compostos (→ aula 1.1 §2, A1) e o ano de 252 dias úteis (→ aula 1.2 A2) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §0.1 (taxa de administração "um percentual ao ano, cobrado do fundo em parcelas"; "sai do caixa do fundo antes de ele distribuir. Você não recebe boleto"; MXRF11 0,90% ao ano; base: valor de mercado para fundos em índice como o IFIX, ou patrimônio, rendimentos ou receita, Res. CVM 175, Anexo III, art. 33 §1º; conta: PL R$ 300 milhões × 1,0% = R$ 3 milhões por ano, R$ 250 mil por mês; performance "só sobre o que o fundo render acima de um índice"; marca d'água; taxa sobre taxa no FoF; onde achar: regulamento e relatório gerencial; crença "taxa de 1% é pouco": num fundo que distribui 10% ao ano, 1% é um décimo da renda) e banco Q24, Q28, Q29, Q31 (GRADE: "§0.1 As taxas → 5.3") · `02-metodo-de-analise-fii.md` §3 (taxas: comparar com pares; performance: benchmark e marca d'água) · **Res. CVM 175, texto consolidado**, https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid.pdf (lido 2026-12-15): art. 3º, XXII (encargos: despesas debitadas direto da classe, fora das taxas dos prestadores essenciais), XXXIII (taxa de administração), XXXIV (taxa de gestão), XXXV (taxa de ingresso, "paga pelo cotista ao patrimônio da classe ao aplicar"), XXXVI (taxa de saída), XXXVII (taxa máxima de distribuição, "percentual anual do patrimônio líquido (base 252 dias)"); art. 48, § 2º, XI, XII e XIX (no anexo da classe: taxa máxima de distribuição, ingresso e saída; taxas de administração e de gestão "em um percentual anual fixo do patrimônio líquido (base 252 dias)" ou valor nominal); art. 98 (classe que compra cotas de outros fundos: as taxas "compreendem as taxas dos fundos investidos", com taxas máximas e mínimas; § 2º exclui fundos negociados em mercado organizado e fundos de gestores não relacionados); Anexo Normativo I, art. 15 (regulamento do FIF: taxa máxima de custódia e taxa de performance), art. 28 (performance: índice de referência verificável; vedado vincular a menos de 100% do índice; cobrança no mínimo semestral; após dedução de todas as despesas; § 2º "vedada a cobrança de taxa de performance quando o valor da cota for inferior ao valor da cota base"; § 3º cota comparada à cota base atualizada pelo índice), art. 29 (métodos do ativo, do passivo e do ajuste), art. 49 (renda fixa: performance vedada, salvo qualificados, longo prazo ou dívida externa); Suplemento B (lâmina: "taxa de administração", "taxa de entrada", "taxa de saída", "taxa de performance", "taxa total de despesas"; simulação de despesas com rentabilidade bruta hipotética de 10% ao ano: R$ 1.000 → R$ 1.331,00 em 3 anos e R$ 1.610,51 em 5 anos); Anexo Normativo III, art. 33, § 1º (FII listado: taxa de administração sobre o valor de mercado, se integra índice; ou sobre PL, rendimento distribuído ou receita, conforme o regulamento), https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid_Anexo03.pdf (lido 2026-12-15); Anexo Normativo V, art. 7º (ETF: "vedada a cobrança de qualquer taxa de performance") · **CVM, Dados Abertos, informe mensal FII 2026** (lido 2026-12-15): MXRF11, out/2026, "Percentual_Despesas_Taxa_Administracao" 0,000753 (0,0753% do PL no mês) sobre PL de R$ 5.197.799.914,65 · contas "≈ R$ 3,9 milhões no mês" e "× 12 ≈ 0,90% ao ano": nossas · simulações com 2% de despesas e performance: **[exemplo]**, contas nossas |
| Caso real | O MXRF11 em outubro de 2026: o informe mensal à CVM registra despesa de taxa de administração de 0,0753% do patrimônio no mês, perto de R$ 3,9 milhões, que vezes doze dá os 0,90% ao ano do regulamento (caderno M6). Ao lado, a regra da CVM para a lâmina dos fundos abertos: toda lâmina simula o efeito das despesas sobre R$ 1.000 com 10% de rentabilidade bruta hipotética (R$ 1.331,00 em 3 anos; R$ 1.610,51 em 5). Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 o §0.1 inteiro (taxa de administração, base de cálculo do FII, conta de R$ 300 milhões, performance, marca d'água, taxa sobre taxa, onde achar, crença "1% é pouco") e as perguntas Q24, Q28, Q29 e Q31 do banco. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma caixa de correio vazia com a etiqueta "boletos do fundo: 0". Ao lado, a cota do fundo descendo um tiquinho todo dia, como uma torneira pingando. Pergunta: "se ninguém me cobra, quem paga o gestor?".

**NARRAÇÃO:**
Quem tem dinheiro num fundo nunca recebe um boleto de taxa. E, no entanto, o gestor, o administrador e o banco que vendeu recebem todo mês. Quem paga é você, sem perceber, porque a taxa sai de dentro do fundo antes de a cota ser calculada. Esta aula mostra quanto isso custa.

### 2. O conceito: a taxa sai de dentro (≈ 1 min 50 s)

**TELA:** o cofre do fundo. Uma torneira pequena sai do cofre com a etiqueta "taxa de administração e de gestão · % ao ano sobre o patrimônio · descontada todo dia". Depois, a cota é calculada com o que sobrou. A conta: "R$ 10.000 num fundo com taxa de 1,5% ao ano → ≈ R$ 150 por ano saem da sua parte". Uma segunda torneira, com tampa: "taxa de performance · só sobre o que passar de um índice". Rodapé: "Res. CVM 175, art. 3º e Anexo I, art. 28".

**NARRAÇÃO:**
Cada prestador do fundo é pago por **taxas**, e elas saem do patrimônio do fundo, não do seu bolso direto.
A principal é a **taxa de administração**. Hoje, a regra separa a parte do administrador e a do gestor, a **taxa de gestão**, mas muitos documentos ainda mostram as duas somadas. Ela é um percentual **ao ano** sobre o patrimônio, e é descontada um pouquinho a cada dia útil. A cota que você vê já é a cota depois da taxa.
A conta de bolso é simples: taxa vezes o seu dinheiro. Dez mil reais num fundo de um e meio por cento ao ano: cerca de cento e cinquenta reais por ano saem da sua parte, todo ano, quer o fundo ganhe, quer perca.
Alguns fundos cobram também uma **taxa de performance**: uma porcentagem só sobre o que o fundo render **acima** de um índice combinado, como o CDI ou o Ibovespa. Se não passar do índice, não há performance.
Como as taxas não chegam como boleto, o único jeito de saber quanto você paga é ler os números no documento do fundo.

### 3. Exemplo real: 0,90% ao ano, mês a mês (≈ 1 min 25 s)

**TELA:** o informe mensal do MXRF11, outubro de 2026: "patrimônio líquido R$ 5.197.799.914,65 · despesas com taxa de administração: 0,0753% no mês". A conta: "0,0753% × 5,198 bi ≈ R$ 3,9 milhões no mês"; "0,0753% × 12 ≈ 0,90% ao ano ✓ (regulamento)". Depois, o quadro da lâmina dos fundos abertos: "Simulação de despesas: R$ 1.000 a 10% ao ano bruto → R$ 1.331,00 em 3 anos · R$ 1.610,51 em 5 anos · menos as despesas do fundo". Rodapé: "CVM, Dados Abertos e Res. CVM 175, Suplemento B · caso de estudo, não recomendação".

**NARRAÇÃO:**
Volte ao fundo do exemplo das aulas anteriores. O regulamento dele fixa uma taxa de administração de zero vírgula noventa por cento ao ano. Ela aparece no informe mensal à CVM: em outubro de 2026, a despesa com essa taxa foi de zero vírgula zero sete cinco três por cento do patrimônio. Parece nada. Sobre cinco bilhões, são uns três milhões e novecentos mil reais naquele mês. Vezes doze, os mesmos zero vírgula noventa por cento ao ano.
A CVM sabe que taxa pequena engana, e por isso obriga todo fundo aberto vendido ao público a mostrar, na lâmina, uma simulação: mil reais rendendo dez por cento ao ano, antes das despesas, viram mil trezentos e trinta e um em três anos e mil seiscentos e dez em cinco. A lâmina mostra quanto disso as despesas do fundo levariam. É o efeito da taxa com o tempo, que você vai calcular no aprofundamento.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "gestão profissional, diversificação, operação, auditoria". Do outro: "taxa todo ano, com o fundo ganhando ou perdendo", "efeito composto: a taxa come também o rendimento futuro". Uma conta: "fundo que distribui 10% ao ano com taxa de 1% → a taxa é 1/10 da renda".

**NARRAÇÃO:**
A taxa paga um trabalho real: gestão, operação, custódia, auditoria. Em troca, você aceita pagar todo ano, ganhe ou perca o fundo. E o custo cresce com o tempo, porque o que a taxa leva hoje deixa de render amanhã. Compare a taxa com a renda: num fundo que rende dez por cento ao ano, um por cento de taxa é um décimo da renda.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "compare a taxa só com fundos parecidos, e sempre contra o que o fundo entrega a mais".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: compare a taxa só com fundos parecidos, do mesmo tipo, e sempre contra o que o fundo entrega a mais. Taxa alta só se paga se o gestor entregar mais do que a alternativa barata.

### 6. Aprofundando (≈ 5 min 50 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · todas as taxas, uma por uma", "A2 · a taxa com o tempo", "A3 · a taxa de performance, passo a passo", "A4 · taxa sobre taxa", "A5 · onde achar, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a taxa sai do patrimônio, é um percentual ao ano, e a de performance só incide acima de um índice. Agora, cinco partes: todas as taxas e despesas, a taxa acumulada com o tempo, a conta da performance, a taxa sobre taxa, e onde achar, com as crenças erradas.

#### A1 — Todas as taxas, uma por uma

**TELA:** uma tabela. "Administração e gestão: % ao ano sobre o PL (base 252 dias úteis), ou valor fixo por faixa; sai do fundo". "Máxima de distribuição: % ao ano do PL, paga a quem vende as cotas; sai do fundo". "Máxima de custódia (fundos financeiros): % ao ano do PL; sai do fundo". "Performance: % sobre o que passar do índice; sai do fundo". "Ingresso: % sobre a aplicação; paga pelo cotista ao fundo". "Saída: % sobre o resgate; paga pelo cotista ao fundo". "Encargos: auditoria, taxas da CVM, corretagem do fundo… debitados direto do fundo". Embaixo, o campo da lâmina: "taxa total de despesas: tudo o que o fundo pagou ÷ PL médio".

**NARRAÇÃO:**
Agora, todas, uma por uma.
A **taxa de administração** e a **de gestão** são percentuais ao ano sobre o patrimônio, contados em dias úteis, os mesmos duzentos e cinquenta e dois do módulo um. Às vezes, em vez de percentual, um valor fixo por faixa de patrimônio.
A **taxa máxima de distribuição** paga o banco ou a corretora que vende o fundo. Também sai do patrimônio, todo ano. Nos fundos de renda fixa, ações e multimercado, há ainda uma **taxa máxima de custódia**.
A **taxa de performance** você já conhece.
Duas taxas funcionam diferente: a **de ingresso**, cobrada na entrada, e a **de saída**, no resgate. Essas saem do valor que você aplica ou recebe, e vão para o próprio fundo. São raras, mas existem.
E há os **encargos**: despesas que a regra permite debitar direto do fundo, por fora das taxas, como a auditoria e as taxas da CVM.
Para não somar tudo à mão, a lâmina dos fundos abertos traz a **taxa total de despesas**: tudo o que o fundo pagou no período, dividido pelo patrimônio médio. É o número mais honesto para comparar.

#### A2 — A taxa com o tempo

**TELA:** dois gráficos de R$ 1.000 crescendo, marcados "[exemplo]". "Sem despesas: 10% ao ano → 3 anos R$ 1.331,00 · 5 anos R$ 1.610,51 · 10 anos R$ 2.593,74". "Com 2% de despesas ao ano: ≈ 8% → 3 anos R$ 1.259,71 · 5 anos R$ 1.469,33 · 10 anos R$ 2.158,92". A diferença destacada: "3 anos: R$ 71 · 5 anos: R$ 141 · 10 anos: R$ 435". Nota: "conta simplificada: rentabilidade bruta − despesas, composta ano a ano (aula 1.1)".

**NARRAÇÃO:**
Agora, o efeito da taxa com o tempo, com a conta de juros compostos do módulo um. Uma simplificação honesta: tire as despesas da rentabilidade bruta e componha ano a ano.
Mil reais a dez por cento ao ano, sem despesas, viram mil trezentos e trinta e um em três anos, mil seiscentos e dez em cinco, e dois mil quinhentos e noventa e quatro em dez.
Agora, com dois por cento de despesas ao ano, sobram uns oito. Os mesmos mil reais viram mil duzentos e sessenta em três anos, mil quatrocentos e sessenta e nove em cinco, e dois mil cento e cinquenta e nove em dez.
A diferença começa em setenta e um reais e chega a quatrocentos e trinta e cinco em dez anos: quase metade do dinheiro que você colocou. Taxa não é um custo de um ano. É um custo que se compõe, porque o que ela leva deixa de render.

#### A3 — A taxa de performance, passo a passo

**TELA:** uma conta, marcada "[exemplo]". "Fundo com performance de 20% do que passar de 100% do CDI · cobrança semestral". "Cota base (última cobrança): R$ 100,00 · CDI no semestre: 6,5% → cota base atualizada: R$ 106,50". "Cota antes da performance: R$ 110,00 → excesso: R$ 3,50 → performance: 20% × 3,50 = R$ 0,70 por cota". Segundo quadro: "semestre ruim: a cota cai a R$ 95,00 → sem performance". "semestre seguinte: a cota volta a R$ 104,00 → ainda abaixo da cota base de R$ 110 → sem performance (linha d'água)". Regras na lateral: "índice verificável · nunca menos que 100% do índice · no mínimo semestral · depois de todas as despesas · vedada abaixo da cota base (Anexo I, art. 28)". Rodapé: "ETF: performance proibida (Anexo V, art. 7º)".

**NARRAÇÃO:**
A performance tem regras escritas, e vale fazer a conta uma vez.
O regulamento diz o índice, por exemplo o CDI, e a porcentagem, por exemplo vinte por cento do que passar dele. A regra proíbe usar menos de cem por cento do índice, e manda cobrar no máximo de seis em seis meses, depois de descontadas todas as outras despesas.
Um semestre. A cota base, a da última cobrança, era cem reais. O CDI rendeu seis e meio por cento no semestre: a cota base atualizada vai a cento e seis e cinquenta. A cota do fundo chegou a cento e dez. O excesso é três e cinquenta por cota; vinte por cento disso, setenta centavos, vão para o gestor.
Agora um semestre ruim: a cota cai a noventa e cinco. Não há performance. E, no semestre seguinte, a cota volta a cento e quatro. Ainda não há performance, porque a cota está abaixo da cota base da última cobrança, cento e dez. A regra proíbe cobrar performance com a cota abaixo dessa base. O mercado chama isso de **linha d'água**, ou marca d'água: o gestor primeiro recupera a perda, depois volta a cobrar.
Dois detalhes. Fundos de renda fixa vendidos ao público em geral, em regra, não podem cobrar performance. E fundos de índice, os ETFs, nunca podem.

#### A4 — Taxa sobre taxa

**TELA:** um fundo grande com três fundos pequenos dentro. "Fundo de fundos: taxa própria 0,5% + taxas dos fundos de dentro". Regra: "fundo que compra cotas de outros fundos: as taxas do regulamento devem incluir as dos fundos investidos; pode mostrar taxa máxima e mínima (art. 98)". Exceção destacada: "fundos negociados em bolsa (como FIIs) e de gestores não ligados ficam fora dessa soma (art. 98, § 2º)". Exemplo: "FoF de FII: taxa do FoF + taxas de cada FII dentro, por dentro dos proventos". Rodapé: "base da taxa do FII: valor de mercado, se está num índice; ou PL, rendimento ou receita (Anexo III, art. 33)".

**NARRAÇÃO:**
Alguns fundos compram cotas de outros fundos. São os **fundos de fundos**. Aí você paga duas camadas: a taxa do fundo que você comprou e, por dentro, a taxa de cada fundo que ele tem.
Para fundos de fundos comuns, a regra manda que o regulamento mostre a taxa já somando as dos fundos de dentro, com um máximo e um mínimo. Mas há uma exceção importante: fundos negociados em bolsa, como os fundos imobiliários, e fundos de gestores que não são ligados ficam fora dessa soma. Num fundo de fundos imobiliários, então, a taxa que aparece no regulamento é só a de cima, e as de baixo saem, por dentro, dos rendimentos de cada fundo investido. Você paga as duas.
E um detalhe do fundo imobiliário: a taxa pode ser calculada sobre o valor de mercado das cotas, se o fundo está num índice, ou sobre o patrimônio, os rendimentos ou a receita, conforme o regulamento. Leia qual é a base.

#### A5 — Onde achar, e as crenças erradas

**TELA:** três documentos com os campos destacados. "Regulamento (anexo da classe): taxas de administração, gestão, distribuição, ingresso, saída, performance (índice e regras)". "Lâmina (fundos abertos): as mesmas taxas + taxa total de despesas + simulação de despesas". "Informe mensal (FII): despesa de taxa de administração no mês, % do PL". Depois, quatro frases que ganham ✗: "taxa de 1% é pouco", "o fundo não me cobra nada", "taxa alta = gestor melhor", "fundo de fundos não tem custo extra".

**NARRAÇÃO:**
Onde achar? No **regulamento**, na parte que descreve a classe: todas as taxas e as regras da performance. Nos fundos abertos vendidos ao público, também na **lâmina**, com a taxa total de despesas e a simulação. E, nos fundos imobiliários, o informe mensal mostra quanto a taxa custou no mês. A aula de documentos mostra cada um.
Agora, as crenças erradas.
"Taxa de um por cento é pouco." Compare com a renda. Num fundo que rende dez por cento ao ano, é um décimo de tudo. Num fundo de renda fixa que rende pouco acima do CDI, pode ser quase todo o ganho extra.
"O fundo não me cobra nada, nunca vi boleto." A taxa sai da cota, todos os dias.
"Taxa alta é sinal de gestor melhor." Taxa é preço, não qualidade. Só o resultado depois das taxas diz se valeu.
"Fundo de fundos não tem custo extra." Tem duas camadas de taxa.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: quanto a taxa custa sobre o seu dinheiro. Depois, o aprofundamento: a taxa no tempo e a performance.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Tenho R$ 20.000 num fundo com taxa de administração de 1,2% ao ano. Quanto pago por ano? Como essa taxa é cobrada?" A resposta aparece. Marcas: "R$ 240 por ano ✓"; "descontada do patrimônio, dia a dia, já na cota ✓"; "'cobrada uma vez por ano na sua conta' ✗". Lista "confira": "1 · a conta: taxa × valor"; "2 · sai da cota, não de boleto"; "3 · pediu o número do regulamento ou da lâmina?".

**NARRAÇÃO:**
Peça à IA a conta da taxa sobre um valor de exemplo, e como ela é cobrada.
Confira três pontos. A conta: um vírgula dois por cento de vinte mil, duzentos e quarenta reais por ano. A forma: sai do patrimônio, todo dia, e já está na cota; se a IA disser que vem como cobrança separada, está errado. E, se você perguntar sobre um fundo real, a taxa tem de vir do regulamento ou da lâmina, não da memória da IA.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · R$ 5.000 por 10 anos: 11% ao ano bruto, com 0,5% e com 2,5% de despesas. Quanto sobra em cada caso?" Confira: "composto ano a ano ✓ (≈ R$ 13.570 × R$ 11.305); 'diferença de 2% × 10 anos = 20%' ✗ (soma simples)". "2 · Performance: 20% do que passar de 100% do CDI; cota base R$ 50,00; CDI no semestre 7%; cota R$ 54,10. Quanto é a performance por cota?" Confira: "base atualizada 53,50; excesso 0,60; performance R$ 0,12 ✓". "3 · E se a cota tivesse caído a R$ 49 e depois voltado a R$ 52, com a última cobrança em R$ 54,10?" Confira: "abaixo da cota base → sem performance ✓; 'cobra sobre a recuperação' ✗".

**NARRAÇÃO:**
Três pedidos do aprofundamento, com números novos.
Primeiro, a taxa no tempo. Confira se a IA compõe ano a ano; um erro comum é somar a diferença de taxa pelos anos, como se fosse juros simples.
Segundo, uma performance passo a passo. Confira a cota base atualizada pelo índice antes do excesso.
Terceiro, o caso da linha d'água. Se a IA cobrar performance sobre a recuperação de uma perda, abaixo da cota da última cobrança, ela errou a regra.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: as taxas saem de dentro do fundo, todos os dias, e já estão na cota; a de administração é um percentual ao ano sobre o patrimônio, a de performance só incide acima do índice e da linha d'água, e o efeito de tudo isso se compõe com os anos.
Na próxima aula, a porta de saída: fundo aberto, em que você resgata, e fundo fechado, em que você vende.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Dois fundos parecidos: A com taxa total de despesas de 0,4% ao ano, B com 1,9%. Ambos rendem 12% ao ano antes das despesas. Quanto vale R$ 10.000 em cada um depois de 8 anos? *(→ A2)*
2. Um fundo cobra 20% do que passar de 100% do Ibovespa. No semestre, o Ibovespa caiu 4% e o fundo caiu 1%. Ele pode cobrar performance? *(→ A3)*
3. Um amigo escolheu um fundo de fundos com "taxa de só 0,3%". O que você pergunta a ele? *(→ A4, A5)*

<details><summary>Respostas</summary>

1. A: 10.000 × 1,116⁸ ≈ **R$ 24.061**; B: 10.000 × 1,101⁸ ≈ **R$ 21.592**. Diferença ≈ R$ 2.469. (A2)
2. Pela conta, o fundo ficou acima do índice (−1% contra −4%), mas a cota caiu: se ela estiver abaixo da cota base da última cobrança, a regra proíbe a performance. Na prática, quase sempre não cobra. (A3)
3. Se esses 0,3% são só a taxa de cima: quais fundos ele tem dentro e quanto cada um cobra? Se forem fundos de bolsa ou de gestores não ligados, essas taxas não estão somadas. (A4, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Numa planilha, monte a conta da parte A2 com R$ 1.000, 10% ao ano bruto e três níveis de despesa (0,5%, 1,5% e 2,5%), por 3, 5 e 10 anos. Quanto cada nível custa em reais em 10 anos? (A2)
2. Refaça a conta da performance da parte A3 com outro semestre: cota base R$ 100,00, índice +4%, cota final R$ 106,00, performance de 20%. (A3)
3. Leia de novo os campos de taxas do quadro da parte A5 e escreva, para cada um, em que documento você o procuraria (A5). A aula 5.7 mostra onde baixar os documentos.

## Frase-resumo

> **As taxas saem de dentro do fundo, todos os dias, e já estão na cota; a de administração é um percentual ao ano sobre o patrimônio, a de performance só incide acima do índice e da linha d'água, e o efeito de tudo isso se compõe com os anos.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Taxa de administração | % ao ano do patrimônio que remunera o administrador e os serviços que ele contrata |
| Taxa de gestão | % ao ano do patrimônio que remunera o gestor |
| Taxa máxima de distribuição | % ao ano do patrimônio que remunera quem vende as cotas |
| Taxa máxima de custódia | % ao ano do patrimônio para a custódia (fundos financeiros) |
| Taxa de performance | % sobre o que o fundo render acima de um índice combinado |
| Índice de referência (benchmark) | a régua da performance, como CDI ou Ibovespa |
| Cota base | a cota da última cobrança de performance |
| Linha d'água (marca d'água) | regra que proíbe performance com a cota abaixo da cota base |
| Taxa de ingresso / de saída | % cobrado na aplicação / no resgate, pago ao próprio fundo |
| Encargos | despesas debitadas direto do fundo, por fora das taxas (auditoria, CVM…) |
| Taxa total de despesas | tudo o que o fundo pagou ÷ patrimônio médio, na lâmina |
| Fundo de fundos | fundo que compra cotas de outros fundos |
| Taxa sobre taxa | pagar a taxa do fundo de fundos e, por dentro, a de cada fundo investido |
