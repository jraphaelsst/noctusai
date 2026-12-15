# Aula 0.4 — Reserva de emergência

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Dinheiro e você |
| Duração-alvo | ~13,1 min de narração (≈ 2294 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno calcula o tamanho da reserva em meses de custo essencial, escolhe o número de meses pela estabilidade da renda, diz o que a reserva precisa ter (liquidez, baixo risco, e só depois rendimento), compara onde guardá-la (conta, poupança, CDB de liquidez diária, Tesouro Selic) com contas de rendimento líquido, calcula o prazo para montá-la e sabe quando usá-la e como repor. |
| Pré-requisito | Aula 0.3 (e 0.2 para o custo das necessidades) |
| Fontes (internas, não narradas) | BCB, *Caderno de Educação Financeira* (2ª ed. rev. 2026, T1; `08` §1: "poupança e investimento: liquidez, risco, rentabilidade"), ementa citada pela GRADE como BCB M3 · ANBIMA CPA, item 3 · caderno `M3-renda-fixa-e-tesouro.md` §0 (Selic e CDI), §2 (IR regressivo, Lei 11.033 art. 1; IOF nos primeiros 30 dias), §2.1 (custódia de 0,20% a.a.; Tesouro Selic isento até R$ 10 mil), §3 (Tesouro Selic: Selic + 0,11%, taxa de compra de 14/12/2026, Tesouro Transparente), §5 (caso da eleição de 2026: Selic 2031 +0,05% × Prefixado 2031 −10,0% de 23/10 para 26/10), §7.2 (FGC: R$ 250 mil por CPF por instituição, teto de R$ 1 milhão a cada 4 anos), §7.3 (caso Banco Master: liquidação em 18/11/2025, Atos do Presidente do BC 1.369, 1.371, 1.372, 1.373; FGC começou a pagar em 17/01/2026, ~800 mil credores, R$ 40,6 bi; comunicado do FGC e Agência Brasil), §7.4 (liquidez) · `02` §0 (Selic 13,75%, CDI 13,65%, IPCA 12m 4,82%, BCB/SGS) · poupança: Lei 8.177/1991 art. 12, com a redação da Lei 12.703/2012 (TR + 0,5% ao mês enquanto a meta da Selic estiver acima de 8,5% a.a., senão 70% da Selic; crédito no aniversário mensal para pessoa física), https://www.planalto.gov.br/ccivil_03/leis/l8177.htm e https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12703.htm, lido 2026-12-15; isenção de IR da poupança da pessoa física: Lei 8.981/1995 art. 68, III, https://www.planalto.gov.br/ccivil_03/leis/l8981.htm, lido 2026-12-15 (o Planalto marca o art. 68 com "vigência encerrada" ligada à MP 1.303/2025; conferir se a nota ainda vale antes de gravar) · TR: 0,1705% ao mês para o período iniciado em 01/12/2026 (SGS 7811), https://api.bcb.gov.br/dados/serie/bcdata.sgs.7811/dados/ultimos/4?formato=json, lido 2026-12-15 · tamanho em meses (3 a 6 para renda estável, 6 a 12 para instável): **regra prática de mercado, sem fonte institucional**; o *Caderno de Educação Financeira* do BCB (versão 2026, 2ª ed. revisada) recomenda a reserva "em um investimento de alta liquidez e baixo risco" mas não fixa número de meses, https://www.bcb.gov.br/content/cidadaniafinanceira/documentos_cidadania/Cuidando_do_seu_dinheiro_Gestao_de_Financas_Pessoais/caderno_cidadania_financeira.pdf, lido 2026-12-15; ANBIMA e CVM: nenhuma recomendação de meses achada · resgate do Tesouro Direto: pedido até 13h em dia útil liquida no mesmo dia (D+0), depois disso no dia útil seguinte (B3, notícia de 13/09/2021), https://www.b3.com.br/pt_br/noticias/liquidacao-do-tesouro-direto-passa-a-ser-em-d-0.htm, lido 2026-12-15; pedidos em fim de semana e feriado usam o preço de abertura do dia útil seguinte, https://b3.com.br/pt_br/produtos-e-servicos/tesouro-direto/informacoes-tecnicas.htm, lido 2026-12-15 · custódia: 0,20% a.a.; Tesouro Selic sem taxa até R$ 10.000 por CPF e, acima disso, "cobrada apenas sobre o excedente" (B3), https://www.b3.com.br/pt_br/produtos-e-servicos/tarifas/tarifas-de-tesouro-direto/, lido 2026-12-15 |
| Caso real | Banco Master (liquidação em 18/11/2025; FGC começou a pagar em 17/01/2026, quase dois meses depois). Eleição de 2026: Tesouro Selic 2031 +0,05% num dia, Prefixado 2031 −10,0%. Exemplo da aula: a reserva da Bia (inventada, continua as aulas 0.2 e 0.3). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Os fatos de renda fixa vêm do caderno M3 (que será reescrito como módulo 3); aqui são explicados na hora, numa versão curta, e o módulo 3 aprofunda. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). v1.1 (2026-12-15): checagem de fatos; custódia acima de R$ 10 mil só sobre o excedente; resgate D+0 até 13h; TR de dez/2026 (~0,17% a.m.) entra na conta da poupança (~8,4% no ano, antes "6,17% + TR"); meses da reserva narrados como regra prática; duração não recontada. · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 19 s)

**TELA:** três cartões caem na tela, um de cada vez: "demissão", "dentista: R$ 2.500", "carro parado: R$ 1.800". Embaixo, duas saídas: "cheque especial" e "reserva".

**NARRAÇÃO:**
Você perde o emprego. Ou o dente quebra. Ou o carro, que você usa para trabalhar, para na rua.
Nessa hora, de onde sai o dinheiro? Se a resposta for "do cheque especial" ou "do cartão", a emergência vira uma dívida cara. Se a resposta for "da minha reserva", ela vira só um susto.

### 2. O conceito: a reserva de emergência (≈ 1 min 15 s)

**TELA:** um cofre rotulado "reserva = custo essencial do mês × meses". Ao lado, três cadeados em ordem: "1 · liquidez", "2 · baixo risco", "3 · rendimento", com o terceiro menor que os outros.

**NARRAÇÃO:**
A **reserva de emergência** é um dinheiro guardado para o imprevisto: perder a renda, um problema de saúde, um conserto urgente. Ela não é para o gasto eventual, aquele que você já sabe que vem, como o imposto do carro. Esse está no orçamento. A reserva é para o que você não sabe quando vem.
O tamanho dela se mede em meses. A conta é: o seu **custo essencial** do mês, vezes o número de meses que você quer aguentar sem renda. Custo essencial são as necessidades, aquele pote da aula de necessidade e desejo. Numa emergência, os desejos param.
Quantos meses? É costume, na educação financeira, falar em três a seis meses para quem tem renda estável, e seis a doze para quem tem renda instável, como autônomos. Isso é regra prática, não norma: nem o Banco Central fixa um número de meses. Quanto mais difícil for recuperar a renda, mais meses.
E o mais importante: onde a reserva fica. Ela precisa de três coisas, nesta ordem.
Primeiro, **liquidez**: o dinheiro precisa voltar rápido, no mesmo dia, e sem perder valor.
Segundo, **baixo risco**: o valor não pode oscilar, e quem guarda o seu dinheiro precisa ser sólido.
E só em terceiro, **rendimento**. A reserva deve render, para não perder para a inflação. Mas rendimento nunca vem antes dos outros dois.

### 3. Exemplo real: quando a reserva fica presa (≈ 1 min 10 s)

**TELA:** uma linha do tempo: "18/11/2025: Banco Central decreta a liquidação do Banco Master" → um intervalo marcado "quase 2 meses" → "17/01/2026: FGC começa a pagar · ~800 mil credores · R$ 40,6 bilhões". Rótulo: "fontes: comunicado do FGC de 17/01/2026; Agência Brasil, 18/11/2025".

**NARRAÇÃO:**
Um caso real. Em dezoito de novembro de 2025, o Banco Central decretou a liquidação do Banco Master, um banco que pagava taxas bem acima das dos outros. Quem tinha investimentos ali, como os CDBs, que são empréstimos que você faz a um banco, estava protegido pelo **FGC**, o Fundo Garantidor de Créditos, até duzentos e cinquenta mil reais por pessoa por instituição.
Só que o FGC começou a pagar em dezessete de janeiro de 2026. Quase dois meses depois. Cerca de oitocentas mil pessoas, quarenta bilhões e seiscentos milhões de reais.
O dinheiro não sumiu. Mas ficou parado. E quem tinha ali a sua reserva de emergência ficou quase dois meses sem ela. Exatamente o que uma reserva não pode fazer.

**TELA:** uma tabela de um dia, 23/10 para 26/10/2026 (eleição): "Tesouro Selic 2031: +0,05%" em verde; "Tesouro Prefixado 2031: −10,0%" em vermelho. Rótulo: "preço de resgate, Tesouro Transparente".

**NARRAÇÃO:**
Um segundo caso, sobre o risco de oscilar. Na eleição de 2026, de uma sexta para uma segunda-feira, o título do Tesouro Prefixado com vencimento em 2031 perdeu dez por cento do valor de venda. O Tesouro Selic, no mesmo dia, subiu cinco centésimos de um por cento.
Os dois são do governo, os dois são seguros quanto a pagar. A diferença é que um oscila e o outro quase não. Para a reserva, que pode ser precisa em qualquer dia, só serve o que não oscila.

### 4. O que você abre mão (≈ 25 s)

**TELA:** dois potes de moedas crescendo em anos: "reserva, rendendo perto do CDI" e "investimento de risco, podendo render mais". Uma etiqueta sobre a diferença: "o preço do seguro".

**NARRAÇÃO:**
A reserva tem um custo. Ela fica num lugar seguro e líquido, que rende menos do que investimentos de mais risco poderiam render ao longo dos anos. Esse rendimento a menos é o preço do **seguro**. É isso que a reserva é: um seguro que você paga a si mesmo.
E ela leva tempo para montar. Enquanto você monta, sobra menos para outras coisas. Esse é o outro custo, e ele é real.

### 5. Da prática (≈ 14 s)

**TELA:** um cartão "[análise]" com a frase: "a reserva não é investimento; é o que deixa você investir com calma".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: não julgue a reserva pelo rendimento. Ela não é investimento. É o que deixa você investir com calma. Quem não tem reserva vende o investimento de longo prazo no pior dia, porque precisa do dinheiro. Quem tem, espera.

### 6. Aprofundando (≈ 7 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · calcular o tamanho", "A2 · onde guardar", "A3 · as contas do rendimento e do prazo", "A4 · usar e repor", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o que é a reserva, o tamanho em meses, e as três qualidades, liquidez, baixo risco e rendimento. Agora, vamos aprofundar em cinco partes. Como calcular o tamanho, passo a passo. Onde guardar, comparando as opções. As contas do rendimento e do tempo para montar. Como usar e repor. E as crenças erradas mais comuns.

#### A1 — Calcular o tamanho, passo a passo

**TELA:** a classificação da Bia (aula 0.2): "necessidades R$ 2.680". Mais "óculos e dentista ÷ 12 = R$ 50". Igual a "custo essencial R$ 2.730". Depois, três linhas: "× 3 = R$ 8.190", "× 6 = R$ 16.380", "× 12 = R$ 32.760". Uma régua com fatores: "renda estável ou instável", "dependentes", "facilidade de achar trabalho", "outras rendas da casa".

**NARRAÇÃO:**
O passo a passo é este.
Um: pegue as suas necessidades do mês, da classificação da aula de necessidade e desejo. Para a Bia, dois mil seiscentos e oitenta reais.
Dois: some a parte mensal dos eventuais que são necessidade. A Bia tem seiscentos por ano de óculos e dentista, cinquenta por mês. O custo essencial dela é de dois mil setecentos e trinta.
Três: inclua as parcelas de dívidas que continuariam vencendo. A Bia não tem nenhuma.
Quatro: escolha os meses. Pense em quanto tempo levaria para recuperar a renda. A Bia tem carteira assinada, numa área com vagas, e não tem dependentes. Três a seis meses fazem sentido. Seis meses dão dezesseis mil trezentos e oitenta reais.
Agora, um autônomo com dois filhos e renda que oscila deveria ir para o lado mais alto. E uma casa com duas rendas independentes pode ficar no lado mais baixo.
Use o custo essencial, nunca a renda inteira. Se a Bia usasse a renda de quatro mil, a meta subiria para vinte e quatro mil, e ela levaria muito mais tempo para montá-la sem necessidade.

#### A2 — Onde guardar

**TELA:** uma tabela com quatro linhas e quatro colunas. "Conta corrente: liquidez imediata · sem risco de oscilar · rende 0". "Poupança: liquidez imediata · garantida pelo FGC · 0,5% ao mês + TR, isenta de IR, rende no aniversário". "CDB de liquidez diária (≥ 100% do CDI) de banco sólido: resgate no dia · FGC até R$ 250 mil · CDI menos IR". "Tesouro Selic: resgate em dia útil · garantido pelo Tesouro Nacional · Selic + ~0,1%, menos IR e custódia (isento até R$ 10 mil; acima, só sobre o excedente) · pedido até 13h de dia útil cai no mesmo dia".

**NARRAÇÃO:**
Quatro lugares comuns para a reserva, com os números de dezembro de 2026.
A **conta corrente**. Liquidez imediata, não oscila, mas não rende nada. Com a inflação de quatro vírgula oito por cento em doze meses, o dinheiro parado perde poder de compra todo ano.
A **poupança**. Liquidez imediata e coberta pelo FGC. Quando a Selic está acima de oito e meio por cento ao ano, como agora, ela rende meio por cento ao mês mais uma taxa chamada TR, e não paga imposto de renda. Mas ela rende só no **aniversário**: no mesmo dia do mês em que o dinheiro entrou. Se você tira antes, perde o rendimento daquele mês.
O **CDB de liquidez diária**. É um empréstimo a um banco, que paga um percentual do **CDI**, a taxa de referência da renda fixa, hoje de treze vírgula sessenta e cinco por cento ao ano. Para a reserva, procure um que pague pelo menos cem por cento do CDI, que deixe resgatar no mesmo dia, e de um banco sólido, coberto pelo FGC. Tudo isso aparece na tela da oferta do CDB, no aplicativo ou no internet banking: o nome do banco emissor, o percentual do CDI, a liquidez, a carência, se houver, e o vencimento. Paga imposto de renda sobre o ganho.
E o **Tesouro Selic**. É um empréstimo ao governo federal, que paga a Selic mais um pequeno prêmio, de zero vírgula onze ponto percentual ao ano em dezembro de 2026. Quase não oscila, como você viu no caso da eleição. Paga imposto de renda e uma taxa de custódia da bolsa de zero vírgula vinte por cento ao ano, da qual o Tesouro Selic é isento até dez mil reais aplicados; acima disso, a taxa incide só sobre o que passar de dez mil. O resgate é feito em dia útil: pedido até a uma da tarde cai na conta no mesmo dia; depois disso, no dia útil seguinte.
Os dois últimos costumam ser os melhores lugares para a reserva. O módulo de renda fixa aprofunda cada um deles.

#### A3 — As contas do rendimento e do prazo

**TELA:** a tabela do imposto de renda: "até 180 dias: 22,5%", "181 a 360: 20%", "361 a 720: 17,5%", "acima de 720: 15%", com o rodapé "IOF nos primeiros 30 dias". Depois, as contas de um ano: "conta corrente: 0% · perde ~4,6% de poder de compra"; "poupança: 1,005¹² − 1 = 6,17% + TR (TR de dez/2026: ~0,17% ao mês → ~8,4% no ano)"; "CDB 100% do CDI, 1 ano: 13,65% × (1 − 0,175) = 11,26%". Por fim, "prazo = meta ÷ sobra mensal": "R$ 16.380 ÷ R$ 210 = 78 meses".

**NARRAÇÃO:**
Agora as contas.
O imposto de renda do CDB e do Tesouro cai com o tempo. Até cento e oitenta dias, vinte e dois e meio por cento do ganho. De cento e oitenta e um a trezentos e sessenta dias, vinte. De trezentos e sessenta e um a setecentos e vinte, dezessete e meio. Acima disso, quinze. E nos primeiros trinta dias ainda existe outro imposto, o IOF, que vai a zero no trigésimo dia.
Com um ano aplicado, um CDB de cem por cento do CDI rende treze vírgula sessenta e cinco vezes, um menos zero vírgula cento e setenta e cinco. Dá onze vírgula vinte e seis por cento líquidos.
A poupança rende meio por cento ao mês, composto doze vezes: seis vírgula dezessete por cento ao ano, mais a TR, sem imposto. A TR muda todo mês; em dezembro de 2026 estava perto de zero vírgula dezessete por cento ao mês, segundo o Banco Central. Se ficasse nesse nível o ano inteiro, a poupança renderia uns oito vírgula quatro por cento. Ainda abaixo do CDB, mesmo depois do imposto.
A conta corrente rende zero. Com inflação de quatro vírgula oitenta e dois, cem reais parados compram, um ano depois, o que noventa e cinco e quarenta comprariam hoje. A conta é dividir: cem, dividido por um vírgula zero quatro oito dois. Uma perda de uns quatro vírgula seis por cento de poder de compra.
E o prazo para montar a reserva: a meta dividida pela sobra mensal. A Bia quer dezesseis mil trezentos e oitenta e sobra duzentos e dez por mês. Setenta e oito meses. Mais de seis anos, sem contar o rendimento.
Esse número assusta, e ensina duas coisas. Primeira: monte em **etapas**. Uma primeira meta de um mês de custo essencial, dois mil setecentos e trinta, a Bia alcança em uns treze meses. Já tira ela do cheque especial na maioria dos sustos. Segunda: o prazo cai muito se a sobra sobe. Com quinhentos por mês, os seis meses saem em menos de três anos.

#### A4 — Usar e repor

**TELA:** dois cartões. "É emergência?": "perda de renda ✓", "saúde ✓", "conserto que impede trabalhar ✓", "IPVA ✗ (eventual: está no orçamento)", "promoção imperdível ✗". Depois, uma seta "usou" → "repor primeiro, antes de voltar a investir".

**NARRAÇÃO:**
Quando usar? Na emergência de verdade: perda de renda, saúde, um conserto que impede você de trabalhar ou de morar. Não para o gasto eventual, que deveria estar no orçamento. E nunca para a promoção.
Uma pergunta ajuda: se eu não tivesse a reserva, isso viraria dívida cara? Se sim, e não dava para prever, é emergência.
Depois de usar, a prioridade é **repor**. A sobra do mês volta para a reserva antes de ir para qualquer outro investimento.
E onde fica fisicamente, raciocínio nosso: em uma aplicação separada da conta do dia a dia, com nome, para não misturar. Se o Tesouro Selic é a sua escolha, como o resgate é em dia útil, pode valer deixar uma parte num CDB de liquidez diária que resgate na hora, para uma emergência de fim de semana. No Tesouro Direto, o pedido feito até a uma da tarde de um dia útil cai no mesmo dia; o feito no sábado só é processado na segunda. Confira no seu banco e no site do Tesouro Direto se a regra continua a mesma antes de contar com ela.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham um ✗ uma a uma: "reserva em fundo imobiliário rende mais", "meu limite é a minha reserva", "com FGC, risco zero", "a poupança é o lugar mais seguro".

**NARRAÇÃO:**
Quatro crenças erradas, com a resposta de cada uma.
"Vou deixar a reserva num fundo imobiliário, que rende mais." O fundo imobiliário é negociado na bolsa, e o preço da cota sobe e desce todo dia. É renda variável. No dia da emergência, ela pode estar em queda, e você vende no prejuízo. O módulo de fundos imobiliários mostra por quê, em detalhe.
"O limite do cartão e do cheque especial é a minha reserva." Limite é dívida, e das mais caras do país. Na próxima aula você vai ver quanto ela custa.
"Com FGC, o risco é zero." O caso Master mostrou: o FGC cobre até o limite, mas o dinheiro pode ficar parado por semanas. E acima de duzentos e cinquenta mil reais por instituição, não há garantia.
"A poupança é o lugar mais seguro, e pronto." Ela é segura e líquida, mas, com os juros de hoje, rende bem menos que um CDB de cem por cento do CDI, mesmo depois do imposto: uns oito vírgula quatro por cento com a TR de dezembro de 2026, contra onze vírgula vinte e seis em um ano. E perde o rendimento do mês se você tira antes do aniversário. É uma opção aceitável, não a melhor. Essa comparação é análise nossa sobre os números de hoje: se a Selic cair muito, ela muda.

### 7. Com a IA (≈ 1 min 40 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Meu custo essencial é de R$ 2.730 por mês. De quanto deve ser a minha reserva de emergência, e que qualidades o lugar onde ela fica precisa ter? Não recomende produto." Um cartão "a IA devolveu" (exemplo): "Recomenda-se seis meses de despesas: R$ 16.380. O lugar precisa de liquidez, segurança e rendimento." Um cartão "confira": "conta pelo custo essencial ✓"; "as três qualidades ✓"; "seis meses sem perguntar a estabilidade da renda ✗".

**NARRAÇÃO:**
Agora, a reserva feita com um assistente de IA. Primeiro, o básico. Passe o custo essencial da Bia e peça: "de quanto deve ser a minha reserva, e que qualidades o lugar onde ela fica precisa ter? Não recomende produto".
Uma resposta típica: seis meses, dezesseis mil trezentos e oitenta reais, num lugar com liquidez, segurança e rendimento.
Confira com a seção dois. As três qualidades estão lá, e a conta usou o custo essencial. Mas repare: ela respondeu "seis meses" sem perguntar se a sua renda é estável ou se você tem dependentes. Diga a ela, e a resposta muda.
E se você passar a renda inteira, ela costuma calcular pela renda, e não pelo custo essencial. A meta sobe à toa. Peça a conta com as necessidades.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Compare, para um ano: poupança, CDB de liquidez diária a 100% do CDI e Tesouro Selic. Rendimento líquido de imposto, com a fonte e a data de cada taxa. E em quanto tempo junto R$ 16.380 guardando R$ 210 por mês?" Resposta de exemplo: "CDI de 10,4% ao ano: o CDB rende 8,6% líquidos (IR de 17,5%). Poupança: 6,17% ao ano. Melhor opção: CDB de 120% do CDI, com carência de 2 anos, de um banco pequeno. Prazo: 78 meses." Marcas: "CDI sem data, antigo ✗ (dez/2026: 13,65%)"; "poupança sem a TR ✗"; "maior taxa com carência ✗: a reserva fica presa"; "IR de 17,5% em 1 ano ✓"; "78 meses ✓".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A dois e A três: peça a comparação entre poupança, CDB de liquidez diária e Tesouro Selic, com o rendimento líquido de um ano, a fonte e a data de cada taxa, e o prazo para montar a reserva.
Três erros típicos para pegar na revisão. Ela usa um CDI antigo, de dez vírgula quatro por cento, sem data; o de dezembro de 2026 é treze vírgula sessenta e cinco. Confira as taxas do dia, porque as que ela conhece podem ser velhas. Ela calcula a poupança sem a TR. E ela aponta como melhor o CDB de maior taxa, com carência de dois anos, de um banco pequeno. Lembre da ordem: liquidez, baixo risco, e só depois rendimento. Uma reserva presa por dois anos não é reserva.
O que ela acertou: a alíquota de dezessete e meio por cento para um ano, e os setenta e oito meses. Quem escolhe onde guardar é você.

### 8. Fechamento (≈ 23 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a reserva é o custo essencial do mês vezes os meses que você precisa aguentar, mais meses quanto mais instável a renda. Ela fica onde o dinheiro volta no dia, sem oscilar, num devedor sólido, e só depois se olha o rendimento. Monte em etapas e, se usar, reponha primeiro.
Na próxima aula: as dívidas. Qual pagar primeiro, e quando quitar vale mais do que investir.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um autônomo tem custo essencial de R$ 3.500 e renda que oscila muito. Qual faixa de reserva a aula sugere, em reais, e por quê? *(→ §2, A1)*
2. Um banco pequeno oferece CDB de 125% do CDI com carência de 2 anos. Serve para a reserva? *(→ §2, §3, A2)*
3. Você quer R$ 12.000 de reserva e sobra R$ 400 por mês. Em quanto tempo monta, sem contar o rendimento, e qual seria uma primeira etapa razoável se o seu custo essencial for R$ 2.000? *(→ A3)*

<details><summary>Respostas</summary>

1. Pela convenção citada na aula, 6 a 12 meses para renda instável: de R$ 21.000 a R$ 42.000. Quanto mais difícil recuperar a renda, mais meses. (§2, A1)
2. Não. A carência prende o dinheiro (falha na liquidez), e taxa muito acima das outras costuma ser preço de risco: no caso Master, o FGC levou quase dois meses para pagar. A reserva pede liquidez e devedor sólido antes de rendimento. (§2, §3, A2)
3. 12.000 ÷ 400 = **30 meses**. Primeira etapa: um mês de custo essencial, R$ 2.000, em 5 meses. (A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo)

Este exercício fecha o exercício do módulo: **a meta de reserva**.

1. Calcule o seu custo essencial: necessidades (aula 0.2) + eventuais que são necessidade ÷ 12 + parcelas de dívida que continuariam (A1).
2. Escolha o número de meses e escreva o porquê, com os fatores da A1. Calcule a meta.
3. Com a sua sobra do orçamento (aula 0.3), calcule o prazo para a meta e para uma primeira etapa de um mês (A3).
4. Escolha onde guardar e confira, no seu banco ou no site do Tesouro Direto: liquidez (o resgate cai no mesmo dia?), garantia (FGC ou Tesouro), taxa e imposto (A2, A3).
5. Escreva em uma linha o que, para você, conta como emergência (A4).

Os seus números ficam com você. Nada disso vai para o curso nem para o repositório.

## Frase-resumo

> **Reserva = custo essencial × meses (mais meses, renda mais instável). Liquidez e baixo risco antes do rendimento. Monte em etapas; se usar, reponha primeiro.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Reserva de emergência | dinheiro guardado para o imprevisto (perda de renda, saúde, conserto urgente) |
| Custo essencial | as necessidades do mês, mais a parte mensal dos eventuais que são necessidade e as parcelas que continuariam |
| Liquidez | a facilidade de transformar o investimento em dinheiro: em quanto tempo e sem perder valor |
| Carência | prazo mínimo antes do qual o dinheiro não pode ser resgatado |
| CDB | Certificado de Depósito Bancário: um empréstimo que você faz a um banco |
| CDI | taxa de referência da renda fixa, colada na Selic; 13,65% a.a. em 14/12/2026 |
| Tesouro Selic | título do governo que paga a Selic mais um pequeno prêmio; quase não oscila |
| FGC | Fundo Garantidor de Créditos: entidade privada que garante CDB e poupança até R$ 250 mil por CPF por instituição (teto de R$ 1 milhão a cada 4 anos) |
| Poupança | aplicação isenta de IR que rende 0,5% ao mês + TR quando a Selic passa de 8,5% a.a.; rende no aniversário |
| TR | Taxa Referencial, calculada pelo Banco Central, somada ao rendimento da poupança; ~0,17% ao mês em dez/2026 (muda todo mês) |
| IR regressivo | imposto de renda sobre o ganho da renda fixa, de 22,5% (até 180 dias) a 15% (acima de 720 dias) |
| IOF | imposto sobre resgates nos primeiros 30 dias; zera no 30º dia |
| Taxa de custódia | 0,20% a.a. cobrados pela B3 no Tesouro Direto; o Tesouro Selic é isento até R$ 10 mil por CPF e, acima disso, paga só sobre o excedente |
| Renda variável | investimento cujo preço sobe e desce todo dia no mercado (ex.: cota de fundo imobiliário, ação) |
