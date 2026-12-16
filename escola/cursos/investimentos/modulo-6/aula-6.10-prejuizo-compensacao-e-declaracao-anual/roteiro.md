# Aula 6.10 — Prejuízo, compensação e declaração anual

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · FII I: o que é |
| Duração-alvo | ~11,1 min de narração (≈ 1.942 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno compensa prejuízo de venda de cotas de FII dentro da lei (prejuízo de FII só abate lucro de FII, acumula mês a mês, não expira, não volta para meses anteriores; day trade só com day trade), sabe que vender e recomprar cotas é legal, não muda a isenção do provento e só cria um novo preço médio (desde que não vire day trade), diz onde cada coisa entra na declaração anual (Bens e Direitos, rendimentos isentos, renda variável mês a mês) e por que a carteira de renda com FII fica na pessoa física e não numa holding. |
| Pré-requisito | Aula 6.9 (isenção do provento, 20% sobre o lucro, DARF 6015); usa o preço médio e o resultado da venda (→ aula 4.6 A3, A4) e os relatórios da B3 × informe de rendimentos (→ aula 4.7 A3) |
| Fontes (internas, não narradas) | `project-history/plans/escola-investimentos/06-tributacao-pf.md` §1 (prejuízo: "só compensa lucro de FII (day trade só com day trade); não expira; não volta para meses anteriores; precisa estar no demonstrativo mensal da declaração", IN RFB 1.585 art. 37 §§1–2 e art. 64; P&R IRPF 2026 pergs. 710, 711; dedo-duro 0,005% e 1% abatem do DARF, IN 1.585 art. 63 e Lei 11.033 art. 2º §1º), §2 (vender, cair e recomprar é legal; evasão × elisão; reinvestir não adia nem isenta, Lei 11.196 art. 39 só para imóvel residencial, P&R pergs. 575–576; wash sale: "nenhuma norma brasileira encontrada", ausência de fonte; CTN art. 116 parágrafo único; day trade: mesmo dia, mesmo fundo, mesma corretora, P&R pergs. 705, 709, 712), §3 (o que é padrão e legal; reinvestir e rebalancear com aportes ficam só como menção ao módulo 17), §4 (declaração: Bens e Direitos grupo 07 código 03, pelo custo; rendimentos isentos código 99 ou 26, contestado; aba de renda variável mês a mês; amortização em aberto), §5 (PF × PJ/holding: retenção de 20% na distribuição, Lei 8.668 arts. 17 e 19), §6 (o que exige contador) · caderno `M6-fii-o-que-e.md` §4 (armadilha do day trade, isento só na PF) e banco Q16, Q17, Q18 (GRADE: "a pergunta da holding ('organizar a carteira') → 6.10") · **Receita Federal, Perguntas e Respostas IRPF 2026** (v1.00, 23/04/2026), https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf/p-r-irpf-2026-v1-00-2026-04-23.pdf/view (lido 2026-12-15 pela pesquisa `06`) · **Lei 8.668/1993**, arts. 17, 18 e 19 (rendimentos distribuídos retidos a 20% "a qualquer beneficiário"; venda a 20%; tributação exclusiva nos demais casos), https://www.planalto.gov.br/ccivil_03/leis/l8668.htm (lido 2026-12-15; a página marca os arts. 17–19 com referência à MP 1.303/2025, de vigência encerrada) · **Lei 11.033/2004**, art. 2º §1º (0,005%) e art. 3º III e §§1º–4º, https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm (lido 2026-12-15) · **CTN**, art. 116 parágrafo único, https://www.planalto.gov.br/ccivil_03/leis/l5172compilado.htm (lido pela pesquisa `06`, 2026-12-15) · código dos rendimentos isentos de FII na ficha "Rendimentos Isentos e Não Tributáveis": **[não verificado: busca de 2026-12-15 achou guias de mercado divergindo (código 99 "Outros" na maioria; 26 em alguns) e nenhuma página da Receita que confirme; conferir no programa IRPF 2027]** · Bens e Direitos 07/03 e a aba de renda variável: prática dos guias de bancos e corretoras, **[não verificado no programa]** · acumular DARF abaixo de R$ 10 para o mês seguinte: **[não verificado]** · uso do dedo-duro retido num mês sem imposto devido: **[não verificado]** (a aula manda anotar e perguntar) · tratamento da amortização no IR: **em aberto** (nenhuma norma nem solução de consulta achada, `06` §4) |
| Caso real | As regras são da Receita e da lei, não de um fundo: a aula usa contas [exemplo]. O caso de quem paga a mais é o da pessoa que abate prejuízo de ações no lucro de FII, ou que vende e recompra no mesmo pregão: as duas situações estão nas Perguntas e Respostas do IRPF 2026 (pergs. 705, 709–712). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Vem de `06` §1–§6 (era a aula v0 9.7, "Imposto na gestão da carteira"; a GRADE v1 trouxe para cá porque a regra é do imposto do FII, não de estratégia) e do caderno M6 §4 (day trade, PF × holding) com as perguntas Q16, Q17 e Q18. As estratégias de `06` §3 (reinvestir proventos, rebalancear com aportes) ficam só como menção ao módulo 17. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um calendário com dois meses marcados. "Março: vendi cotas de um FII com prejuízo de R$ 600". "Junho: vendi cotas de outro FII com lucro de R$ 1.500". Pergunta: "pago 20% sobre R$ 1.500?".

**NARRAÇÃO:**
Em março, você vendeu cotas de um fundo imobiliário e perdeu seiscentos reais. Em junho, vendeu cotas de outro e ganhou mil e quinhentos. O imposto de junho é sobre os mil e quinhentos? Não precisa ser. A lei deixa o prejuízo de março abater o lucro de junho. Esta aula mostra como, até onde vai essa regra e onde tudo isso aparece na declaração do ano seguinte.

### 2. O conceito: o prejuízo fica guardado (≈ 1 min 50 s)

**TELA:** um cofrinho com a etiqueta "prejuízo de FII a compensar". Três regras ao lado: "1 · só abate lucro de FII (não de ações, não de outra coisa)"; "2 · não vence: passa de mês em mês, de ano em ano"; "3 · só vale para frente: não volta para meses já pagos". Embaixo, uma caixa separada: "day trade: cofrinho próprio".

**NARRAÇÃO:**
Na aula anterior você viu que o lucro na venda de cotas de FII paga vinte por cento, mês a mês, por DARF. Agora, o outro lado: o **prejuízo**.
Quando um mês termina com prejuízo nas vendas de FII, esse valor não se perde. Ele fica guardado, como num cofrinho, para **compensar**, isto é, abater, o lucro de FII dos meses seguintes. Três regras.
Primeira: prejuízo de FII só abate lucro de FII. Não abate lucro de ações, nem de nada mais; e prejuízo de ações também não abate lucro de FII.
Segunda: ele não vence. Pode ficar guardado por meses ou anos, até aparecer um lucro para abater.
Terceira: ele só vale para frente. Um prejuízo de agosto não devolve o imposto que você pagou em maio.
E uma exceção que vira armadilha: se a compra e a venda acontecem no mesmo dia, isso é **day trade**, e o day trade tem cofrinho próprio. Prejuízo de day trade só abate lucro de day trade.
Mais uma ideia, porque ela costuma assustar: vender cotas e comprar de novo é legal. Não muda a isenção dos rendimentos mensais, que depende do fundo e de você, não do seu histórico de vendas. Só muda o seu preço médio.

### 3. Exemplo: março e junho, com as contas (≈ 1 min 15 s)

**TELA:** uma tabela marcada "[exemplo]". "Março · FII A: −R$ 600 · ações: −R$ 250 · IR de FII: R$ 0 · cofrinho de FII: R$ 600". "Junho · FII B: +R$ 1.500 · base = 1.500 − 600 = R$ 900 · IR = 20% × 900 = R$ 180 · cofrinho: R$ 0". Ao lado, riscado: "1.500 − 600 − 250 = 650 → R$ 130 ✗". Rodapé: "DARF 6015 até o último dia útil de julho".

**NARRAÇÃO:**
Com números. Em março, você perdeu seiscentos reais vendendo cotas do fundo A, e também perdeu duzentos e cinquenta em ações. Não há imposto em março. Seiscentos reais vão para o cofrinho de FII. Os duzentos e cinquenta das ações vão para outro cofrinho, o das ações, que tem regras próprias e aula própria no módulo de ações.
Em junho, você ganhou mil e quinhentos vendendo cotas do fundo B. A base do imposto é mil e quinhentos menos seiscentos: novecentos reais. Vinte por cento de novecentos: cento e oitenta reais, num DARF com o código que você viu na aula anterior, até o último dia útil de julho.
O erro comum é abater também os duzentos e cinquenta das ações e pagar cento e trinta. Isso é pagar imposto a menos, e a diferença vem depois, com multa e juros.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "compensar prejuízo: imposto menor e mais tarde, dentro da lei". Do outro: "anotar tudo, mês a mês", "guardar as notas de corretagem por anos", "vender para realizar o prejuízo tem custo (corretagem, spread) e risco no intervalo".

**NARRAÇÃO:**
Compensar prejuízo é um direito, e economiza imposto. Em troca, você vira o seu próprio contador de bolso: anota cada venda, guarda as notas de corretagem por anos e controla o cofrinho mês a mês. E, se você vende só para registrar um prejuízo, paga os custos da operação e fica um tempo fora do fundo, sujeito ao preço do dia em que voltar.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "abra a planilha na primeira venda, não na época da declaração: colunas mês · resultado do mês · prejuízo acumulado · base · IR · DARF pago".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: comece a planilha de apuração na primeira venda, não em abril do ano seguinte. Reconstruir doze meses de notas na época da declaração é onde nascem os erros.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a apuração mês a mês", "A2 · vender e recomprar: legal, e o que muda", "A3 · a armadilha do day trade", "A4 · a declaração anual", "A5 · pessoa física × holding, o contador, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o prejuízo de FII fica guardado e abate lucro de FII, para frente. Agora, cinco partes: a apuração mês a mês, vender e recomprar, o day trade, a declaração anual e a pergunta da holding, com as crenças erradas.

#### A1 — A apuração mês a mês

**TELA:** uma planilha de quatro meses, "[exemplo]". Colunas: "mês · resultado das vendas de FII no mês · prejuízo acumulado antes · base · IR 20% · dedo-duro retido · DARF". Linhas: "jan · −R$ 800 · 0 · 0 · 0 · — · — (cofrinho: 800)"; "fev · +R$ 300 · 800 · 0 · 0 · R$ 0,10 · — (cofrinho: 500)"; "mar · 0 · 500 · — · — · — · —"; "abr · +R$ 2.000 · 500 · R$ 1.500 · R$ 300,00 · R$ 0,40 · R$ 299,60". Uma nota: "dentro do mês, somam-se todas as vendas de FII: lucro de um fundo e prejuízo de outro se anulam".

**NARRAÇÃO:**
A apuração é sempre por **mês**. Passo a passo.
Primeiro, some o resultado de todas as vendas de cotas de FII do mês. O resultado de cada venda é o que você aprendeu no módulo quatro: valor de venda menos custos, menos preço médio vezes cotas vendidas. Dentro do mesmo mês, o lucro de um fundo e o prejuízo de outro já se anulam.
Segundo, se a soma do mês for negativa, ela entra no cofrinho e não há imposto.
Terceiro, se for positiva, tire o cofrinho dela. O que sobrar é a base; o imposto é vinte por cento da base.
Na tela: janeiro, prejuízo de oitocentos; cofrinho com oitocentos. Fevereiro, lucro de trezentos; o cofrinho come tudo, não há imposto, e sobram quinhentos guardados. Março, nenhuma venda. Abril, lucro de dois mil; base de mil e quinhentos; imposto de trezentos reais.
Quarto: o **dedo-duro**, os cinco milésimos por cento que a corretora retém sobre o valor de cada venda, abate do DARF. Em abril, quarenta centavos retidos: o DARF fica em duzentos e noventa e nove e sessenta. E os dez centavos retidos em fevereiro, um mês sem imposto? O que fazer com eles a escola não conferiu na regra; anote e pergunte ao contador.
Por fim, o cofrinho precisa aparecer na declaração anual, no demonstrativo mensal, para valer no ano seguinte. Prejuízo que não está declarado não tem como ser comprovado.

#### A2 — Vender e recomprar: legal, e o que muda

**TELA:** dois carimbos. "ELISÃO · organizar as escolhas, dentro da lei, para dever menos ou mais tarde · ✓". "EVASÃO · esconder ou mentir para não pagar o que é devido (não pagar o DARF, inventar custo) · crime ✗". Embaixo, o que muda e o que não muda ao vender e recomprar em outro dia: "muda: o preço médio das cotas novas"; "não muda: a isenção do rendimento mensal". Uma etiqueta: "reinvestir o dinheiro da venda não adia nem isenta o imposto (o prazo de 180 dias vale só para imóvel residencial)".

**NARRAÇÃO:**
Às vezes a cota cai e você pensa em vender, registrar o prejuízo e comprar de volta. É legal? A pesquisa da escola não achou nenhuma regra brasileira que proíba vender com prejuízo e recomprar o mesmo ativo. Note o cuidado da frase: é a falta de proibição encontrada, não uma permissão escrita.
A distinção que importa é entre **elisão** e **evasão**. Elisão é organizar as escolhas, dentro da lei, para pagar menos ou mais tarde. Evasão é esconder ou mentir para não pagar: não recolher o DARF, declarar um custo falso. Evasão é crime. Uma venda real, em bolsa, a preço de mercado, com tudo declarado, não esconde nada.
O Código Tributário tem uma regra que permite desconsiderar atos feitos só para disfarçar o fato que gera o imposto. Ela depende de uma lei que a pesquisa não localizou. Para uma operação real em bolsa, o risco é baixo; se a prática for repetida e de valor alto, peça a revisão de um contador.
O que muda com a recompra? Só o seu preço médio: as cotas novas entram pelo preço novo.
O que não muda? A isenção do rendimento mensal. Ela depende de o fundo ter as cotas negociadas em bolsa e pelo menos cem cotistas, e de você ter menos de dez por cento das cotas. O seu histórico de vendas não entra.
E um engano comum: reinvestir o dinheiro da venda em outro fundo não adia o imposto. A regra dos cento e oitenta dias que você viu na comparação com o imóvel direto vale para venda de imóvel residencial, não para cota de fundo.

#### A3 — A armadilha do day trade

**TELA:** três ícones que se acendem juntos: "mesmo dia", "mesmo fundo", "mesma corretora" → "DAY TRADE". Duas colunas. "Operação comum: retenção 0,005% da venda · prejuízo abate lucro comum de FII". "Day trade: retenção 1% do resultado · prejuízo só abate lucro de day trade · alíquota continua 20%". Embaixo, o plano corrigido: "vende segunda às 11h → recompra terça (ou em outro fundo)".

**NARRAÇÃO:**
Agora o detalhe que transforma uma boa ideia num problema. Se você vende e recompra **no mesmo dia, o mesmo fundo, na mesma corretora**, a Receita trata como **day trade**.
O day trade de FII paga os mesmos vinte por cento. Mas a retenção na fonte passa a ser de um por cento sobre o resultado, e, o pior, o prejuízo vai para o cofrinho do day trade, que só abate lucro de day trade. Quem queria registrar um prejuízo para abater lucros comuns no futuro fica com um prejuízo que talvez nunca use.
A saída é simples: recompre em outro dia, ou compre outro fundo.

#### A4 — A declaração anual

**TELA:** a tela do programa da declaração, desenhada, com três fichas destacadas. "1 · Bens e Direitos: grupo 07 (Fundos), código 03 (FII) · um item por fundo · CNPJ do fundo, quantidade de cotas · valor = custo de aquisição (preço médio × cotas), não o preço de mercado [prática dos guias; conferir no programa]". "2 · Rendimentos Isentos e Não Tributáveis: os rendimentos de FII do ano · código 99 ou 26 [guias divergem; conferir no programa e no informe]". "3 · Renda Variável: operações comuns e day trade, mês a mês · resultado, prejuízo a compensar, IR retido, IR pago". Rodapé: "base: informe de rendimentos da corretora e do administrador; relatório da B3 só para conferir (aula 4.7)". Um cartão: "amortização: tratamento em aberto · pergunte ao contador".

**NARRAÇÃO:**
No ano seguinte, tudo isso vai para a declaração, em três lugares.
Em **Bens e Direitos**, cada fundo é um item, no grupo dos fundos, com o código do fundo imobiliário, o CNPJ e a quantidade de cotas. O valor é o **custo**: o seu preço médio vezes as cotas que você tem em trinta e um de dezembro. Não é o preço da bolsa. Esse é o caminho que os guias de bancos e corretoras ensinam; confira no programa do ano.
Em **Rendimentos Isentos**, entram os rendimentos mensais de FII que você recebeu no ano. Aqui há uma divergência: a maioria dos guias usa o código "outros", noventa e nove; alguns usam outro código. A escola não achou a regra na página da Receita. Confira no programa e no informe de rendimentos.
Na ficha de **Renda Variável**, mês a mês, entram as vendas: o resultado, o prejuízo a compensar, o imposto retido e o pago. É ali que o cofrinho fica registrado.
O documento de base é o **informe de rendimentos** que a corretora e o administrador mandam. O relatório da área do investidor da B3 serve para conferir, como você viu no módulo quatro.
Duas pontas soltas, ditas com honestidade. A **amortização**, aquele capital devolvido que você viu na aula sete do módulo: os guias tratam como devolução que reduz o custo, mas não há norma clara; siga o informe do administrador e confirme com um contador. E o DARF abaixo de dez reais, que o mercado costuma somar ao mês seguinte: não conferimos a regra.

#### A5 — Pessoa física × holding, o contador, e as crenças erradas

**TELA:** duas colunas. "Pessoa física (nas condições da isenção): rendimento mensal isento · venda: 20%". "Empresa ou holding: rendimento retido a 20% pelo fundo · venda: 20%". Seta: "para renda de FII, a carteira fica na pessoa física". Um cartão: "contador: nada é obrigatório por lei para a carteira na pessoa física; revisão recomendada: amortização, prejuízo realizado com frequência ou valor alto, qualquer ideia de holding". Depois, quatro frases que ganham ✗: "prejuízo em ações abate lucro de FII"; "vender e recomprar faz perder a isenção"; "vender e recomprar é sonegação"; "uma holding paga menos imposto sobre FII".

**NARRAÇÃO:**
Uma sugestão que aparece muito: abrir uma **holding**, uma empresa, para "organizar" a carteira de fundos imobiliários. Para renda de FII, ela piora as coisas. A isenção do rendimento mensal é só da **pessoa física**. Quando quem recebe é uma empresa, o próprio fundo retém vinte por cento na distribuição, e a venda das cotas continua pagando vinte por cento. Por isso, para renda de FII, a carteira fica na pessoa física.
Precisa de contador? Para a carteira na pessoa física, a lei não obriga: você pode apurar, pagar o DARF e declarar sozinho. A revisão de um contador é recomendada em três casos: amortizações, prejuízo realizado com frequência ou em valor alto, e qualquer ideia de empresa.
Agora, as crenças erradas.
"Prejuízo em ações abate lucro de FII." Não: cada um no seu cofrinho.
"Vender e recomprar faz perder a isenção." Não: a isenção depende do fundo e da sua participação, não das suas vendas.
"Vender e recomprar é sonegação." Não, se a operação é real, em bolsa, e tudo é declarado. Sonegar é esconder.
"Holding paga menos imposto sobre FII." Para o rendimento de FII, é o contrário.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: fazer a conta de um mês com prejuízo guardado. Depois, o aprofundamento: montar a planilha do ano e pedir o caminho da declaração sem deixar a IA inventar regra.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Tenho prejuízo acumulado de R$ 700 em vendas de FII (operações comuns) e R$ 400 de prejuízo em ações. Neste mês tive R$ 2.100 de lucro vendendo cotas de FII. Calcule o IR e diga o código do DARF e o prazo. Cite a regra." A resposta aparece. Marcas: "base 2.100 − 700 = 1.400; IR R$ 280 ✓"; "DARF 6015 até o último dia útil do mês seguinte ✓"; "abateu os R$ 400 das ações ✗"; "'isento até R$ 20 mil' ✗". Lista "confira": "1 · só FII com FII"; "2 · 20%, sem faixa isenta"; "3 · código e prazo".

**NARRAÇÃO:**
Peça a conta de um mês com prejuízo guardado, com dados inventados, nunca os seus.
Confira três pontos. Só o prejuízo de FII pode abater o lucro de FII; se a IA misturar o prejuízo das ações, ela errou. A alíquota é vinte por cento, sem a faixa isenta de vinte mil reais, que é das ações. E o DARF tem código e prazo: se ela não disser, ou disser outro, volte à aula anterior.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Monte uma planilha de apuração mensal de FII com estas vendas [exemplo: datas, fundo, corretora, quantidade, preço médio, preço de venda, custos]. Marque as que são day trade." Confira: "separou day trade por mesmo dia + mesmo fundo + mesma corretora ✓; cofrinhos separados ✓; dedo-duro abatendo ✓; chamou de day trade uma recompra no dia seguinte ✗". "2 · Onde declaro FII no IRPF? Diga ficha, grupo e código, e marque o que é incerto." Confira: "Bens e Direitos 07/03 pelo custo ✓; isentos: diz que há divergência e manda conferir ✓; afirma um código como certo sem fonte ✗; manda declarar pelo preço de mercado ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, dê à IA uma lista de vendas de exemplo e peça a planilha do ano. Confira se ela separou o day trade pelas três condições juntas, se manteve dois cofrinhos e se abateu o dedo-duro. Um erro típico é chamar de day trade uma recompra feita no dia seguinte.
Segundo, peça o caminho da declaração. Uma boa resposta diz Bens e Direitos pelo custo e avisa que o código dos rendimentos isentos tem divergência. Se a IA afirmar um código com certeza, sem fonte, ou mandar declarar as cotas pelo preço da bolsa, corrija. Regra de imposto muda: a IA pode estar lembrando de um ano antigo.

### 8. Fechamento (≈ 30 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: por que FII é renda variável, e o IFIX".

**NARRAÇÃO:**
Resumindo: prejuízo na venda de FII fica guardado e abate só lucro de FII, mês a mês, para frente e sem prazo; day trade tem cofrinho próprio; vender e recomprar em outro dia é legal, não muda a isenção e só cria um preço médio novo; e tudo vai para a declaração, com as cotas pelo custo, na pessoa física.
Você já sabe o que é um FII, de onde vem a renda, como ela chega e quanto imposto ela paga. Falta a pergunta que mais confunde quem começa: se ele paga todo mês, por que não é renda fixa? É a próxima aula.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você tem R$ 900 de prejuízo de FII guardado de 2025 e, em outubro de 2026, lucra R$ 1.300 vendendo cotas de FII. O prejuízo ainda vale? Quanto paga? *(→ §2, A1)*
2. Para registrar um prejuízo, você planeja vender 200 cotas às 10h e recomprar as mesmas às 16h, na mesma corretora. O que acontece, e o que você faria diferente? *(→ A3)*
3. Um parente sugere passar seus FIIs para uma empresa "para pagar menos imposto". Responda. *(→ A5)*

<details><summary>Respostas</summary>

1. Vale: o prejuízo de FII não expira. Base 1.300 − 900 = R$ 400; IR = 20% × 400 = **R$ 80**, DARF até o último dia útil de novembro. (§2, A1)
2. Vira day trade (mesmo dia, mesmo fundo, mesma corretora): retenção de 1% e o prejuízo só abate lucro de day trade. Recompraria em outro dia, ou compraria outro fundo. (A3)
3. Para FII é o contrário: na empresa o fundo retém 20% do rendimento, que na pessoa física é isento, e a venda continua pagando 20%. A carteira de renda com FII fica na pessoa física. (A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

Apuração de um semestre, com dados de exemplo (nunca os seus numa IA).

| Mês | Vendas de FII no mês (operações comuns) | Day trade de FII |
|---|---|---|
| jan | fundo A: −R$ 420; fundo B: +R$ 150 | — |
| fev | — | fundo C: −R$ 90 |
| mar | fundo B: +R$ 980 | — |
| abr | fundo D: −R$ 1.100 | — |
| mai | — | fundo C: +R$ 200 |
| jun | fundo A: +R$ 1.600 | — |

1. Faça a planilha de A1 para as operações comuns: resultado do mês, prejuízo acumulado, base e IR (A1).
2. Faça a mesma conta, separada, para o day trade (A3).
3. Diga em que meses há DARF, de quanto (antes do dedo-duro) e até quando (§2, A1, aula 6.9).
4. Diga o que vai para a ficha de renda variável da declaração e o que fica guardado para o ano seguinte (A4).

*(Gabarito para conferir: comum: jan −270 → cofrinho 270; mar +980 − 270 = 710 → IR R$ 142,00; abr −1.100 → cofrinho 1.100; jun +1.600 − 1.100 = 500 → IR R$ 100,00. Day trade: fev −90; mai +200 − 90 = 110 → IR R$ 22,00. Nada fica guardado no fim de junho.)*

## Frase-resumo

> **Prejuízo na venda de FII fica guardado e abate só lucro de FII, mês a mês, para frente e sem prazo; day trade tem cofrinho próprio; vender e recomprar em outro dia é legal, não muda a isenção e só cria um preço médio novo; e tudo vai para a declaração, com as cotas pelo custo, na pessoa física.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Compensação de prejuízo | abater o prejuízo de meses anteriores do lucro de um mês, antes do imposto |
| Prejuízo a compensar (acumulado) | o "cofrinho": soma dos prejuízos de FII ainda não usados |
| Apuração mensal | a conta, mês a mês, do resultado das vendas, da base e do imposto |
| Day trade | compra e venda do mesmo ativo no mesmo dia, na mesma corretora; regras próprias |
| Dedo-duro | imposto retido na fonte pela corretora (0,005% da venda; 1% do resultado no day trade); abate do DARF |
| Elisão | organizar as escolhas, dentro da lei, para pagar menos ou mais tarde |
| Evasão | esconder ou mentir para não pagar imposto devido; crime |
| Bens e Direitos | ficha da declaração onde as cotas entram pelo custo de aquisição |
| Rendimentos isentos | ficha onde entram os rendimentos mensais de FII recebidos no ano |
| Informe de rendimentos | documento anual da corretora e do administrador, base da declaração |
| Holding | empresa criada para guardar bens; para FII, perde a isenção do rendimento |
