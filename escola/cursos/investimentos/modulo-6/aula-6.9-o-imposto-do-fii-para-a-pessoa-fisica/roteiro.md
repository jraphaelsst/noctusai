# Aula 6.9 — O imposto do FII para a pessoa física

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · FII I: o que é |
| Duração-alvo | ~10 min de narração (≈ 1.750 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diz as condições da isenção do rendimento de FII para a pessoa física (cotas só em bolsa ou balcão organizado; pelo menos 100 cotistas; menos de 10% das cotas e dos rendimentos; grupo ligado abaixo de 30%; 180 dias para o fundo novo; 30 dias para retomar) e onde conferi-las; calcula o imposto de 20% sobre o lucro na venda a partir do preço médio, sem a faixa isenta das ações; preenche o DARF (código 6015, prazo) e desconta o "dedo-duro"; sabe que a isenção é só da pessoa física e o que as leis de 2025–2026 mudaram ou podem mudar; e refuta "isento é sem imposto nenhum". |
| Pré-requisito | Aula 6.7 (rendimento × amortização: só o rendimento é a renda isenta); usa o preço médio e o resultado da venda (→ aula 4.6 §3, A3, A4), o relatório da B3 e o informe de rendimentos (→ aula 4.7 A3), o imposto da renda fixa e o equivalente bruto (→ aula 3.2 §2; aula 3.9 A3; aula 3.10 A3), a lei nova das LCI (→ aula 3.9 A2) e o informe mensal (→ aula 5.5 A3) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §4 (GRADE: "§4 Imposto para PF → 6.9 (preço médio, parte geral → 4.6)"): isenção e as 4 condições; "Fundo novo tem 180 dias para chegar a 100 cotistas"; "Onde conferir o número de cotistas: informe mensal"; venda 20%, DARF 6015, último dia útil do mês seguinte; sem a isenção de R$ 20 mil das ações; preço médio com custos; exemplo 200 cotas (R$ 2.004 → R$ 2.196, lucro R$ 192, IR R$ 38,40); dedo-duro 0,005% abate; isento só na PF; PL 6.155/2026 (contestado); "confirme com um contador"; banco Q15; crença do §8.3 (IA "esquecer que a venda paga 20% sem faixa isenta") · **Lei 11.033/2004**, art. 3º, III, §§ 1º (I a III), 2º e 4º, e art. 2º, § 1º (0,005%), https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm (lido 2026-12-15): "admitidas à negociação exclusivamente em bolsas de valores ou no mercado de balcão organizado"; "no mínimo, 100 (cem) cotistas"; não se aplica a quem tem "10% (dez por cento) ou mais da totalidade das cotas" ou direito a mais de 10% dos rendimentos; nem a grupo ligado com "30% (trinta por cento) ou mais"; "prazo até 180 (cento e oitenta) dias, contado da data da primeira integralização"; mantém o tratamento se "retome a quantidade mínima de cotistas dentro de 30 (trinta) dias" · **Lei 8.668/1993**, arts. 17, 18 e 19 (20% na distribuição e na alienação; tributação exclusiva fora de PJ do lucro real/presumido/arbitrado), https://www.planalto.gov.br/ccivil_03/leis/l8668.htm (lido 2026-12-15; a página marca esses artigos com "vigência encerrada" em referência à MP 1.303/2025, que caducou: reler antes de gravar) · `06-tributacao-pf.md` §1 (P&R IRPF 2026, pergs. 574, 707, 708, 730, 745; IN RFB 1.585 arts. 58, 59, 63: 0,005% do valor da venda, dispensado até R$ 1, abate do DARF; preço médio; proventos isentos não mexem no custo), §5 (PJ: o fundo retém 20% na distribuição) · `02-metodo-de-analise-fii.md` §7 (isenção; venda 20%; MP 1.303 caducou; Lei 15.270/2025: provento de FII fora da base do IRPFM se cumprir bolsa e ≥ 100 cotistas, https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15270.htm; PL 6.155/2026 aguardando sanção até 04/01/2027, 5% em LCI/LCA/LIG/RCI/RCA emitidos a partir de 2027, também na renda que o FII tira desses papéis; contestado se CRI e CRA entram) · **Fundos.NET, aviso estruturado do MXRF11**, id 1365016, https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id=1365016 (lido 2026-12-15): campo "RendimentoIsentoIR: Sim" · **CVM, Dados Abertos, informe mensal FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_2026.zip (lido 2026-12-15, via aula 5.1): MXRF11, out/2026, 1.617.116 cotistas, 567.206.273 cotas · "para ter 10% do MXRF11, seriam mais de 56 milhões de cotas, perto de meio bilhão de reais": **[análise]**, conta nossa · "isento não é sem imposto nenhum" (GRADE, lacuna L1): crença marcada **[análise]**, sem fonte própria · data de vencimento do DARF do exemplo (30/04/2027, sexta-feira): calendário conferido; feriados locais **[não verificado]** · exemplos inventados: **[exemplo]** |
| Caso real | Dois documentos do mesmo fundo, o MXRF11: o aviso de rendimento de outubro de 2026 traz o campo "rendimento isento de IR: sim", e o informe mensal do mesmo mês declara 1.617.116 cotistas, muito acima dos 100 que a lei exige. A isenção é do cotista pessoa física que cumpre as condições; o documento só ajuda a conferir. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M6 §4 no formato módulo → aulas (a parte geral do preço médio já está na aula 4.6; aqui, o imposto); banco Q15 (como P6). Prejuízo e compensação, vender e recomprar, day trade, holding e declaração anual ficam para a aula 6.10 (GRADE), só mencionados aqui. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas manchetes. "Renda de FII é isenta de imposto." "Vendeu FII com lucro? Pague 20%." Um aluno olha de uma para a outra. Pergunta: "as duas são verdade?".

**NARRAÇÃO:**
Você já ouviu que a renda de fundo imobiliário é isenta de imposto. E já ouviu que vender com lucro paga vinte por cento. As duas frases são verdade, mas cada uma vale para uma coisa diferente, e a primeira só vale com condições. Esta aula separa as duas.

### 2. O conceito: dois impostos, duas regras (≈ 1 min 50 s)

**TELA:** um FII com duas saídas de dinheiro para a pessoa física. Saída 1, "rendimento mensal → isento de IR", com quatro cadeados: "1 · cotas negociadas só em bolsa ou balcão organizado", "2 · fundo com 100 cotistas ou mais", "3 · você com menos de 10% das cotas e dos rendimentos", "4 · seu grupo ligado com menos de 30%". Saída 2, "venda da cota com lucro → 20% sobre o lucro · DARF 6015 · sem faixa isenta". Rodapé: "Lei 11.033/2004, art. 3º · Lei 8.668/1993, art. 18".

**NARRAÇÃO:**
Um fundo imobiliário te paga de dois jeitos, e cada um tem a sua regra.
O primeiro é o **rendimento** mensal, aquele que a aula anterior separou da amortização. Para a pessoa física, ele é **isento** de imposto de renda. Mas a lei põe quatro condições. As cotas do fundo têm de ser negociadas só em bolsa ou em balcão organizado. O fundo tem de ter pelo menos **cem cotistas**. Você tem de ter menos de **dez por cento** das cotas e receber menos de dez por cento dos rendimentos. E o seu grupo de pessoas ligadas, menos de trinta por cento.
Para quem investe valores comuns num fundo grande, as quatro estão atendidas. Mas são condições, não um presente automático.
O segundo jeito é o **ganho na venda**. Se você vende a cota por mais do que pagou, o lucro paga **vinte por cento** de imposto. Sem exceção de valor: não existe, para fundo imobiliário, a isenção de vendas pequenas que as ações têm. Você mesmo calcula e paga, numa guia chamada **DARF**, com o código **seis zero um cinco**.

### 3. Exemplo real e a conta da venda (≈ 1 min 30 s)

**TELA:** à esquerda, o aviso do MXRF11 de outubro de 2026: "rendimento R$ 0,095 · isento de IR: Sim". Ao lado, o informe mensal do mesmo mês: "total de cotistas: 1.617.116". Uma marca: "≥ 100 ✓". Rodapé: "Fundos.NET (aviso id 1365016) e CVM, Dados Abertos · caso de estudo, não recomendação". À direita, a conta do caderno, marcada "[exemplo]": "comprou 200 cotas a R$ 10,00 + R$ 4 de custos = R$ 2.004 (preço médio, aula 4.6)" · "vendeu 200 a R$ 11,00 − R$ 4 de custos = R$ 2.196" · "lucro: R$ 192" · "IR: 20% × 192 = R$ 38,40 · DARF 6015".

**NARRAÇÃO:**
Um caso real, do fundo que acompanha o curso. O aviso de rendimento de outubro de 2026 traz um campo que diz: rendimento isento de imposto de renda, sim. E o informe mensal do mesmo mês declara um milhão e seiscentos mil cotistas. A condição dos cem cotistas está mais do que cumprida.
Agora, a venda. Você já fez esta conta na aula de custos e preço médio. Comprou duzentas cotas a dez reais, pagou quatro de custos: dois mil e quatro reais. Vendeu as duzentas a onze, com quatro de custos: recebeu dois mil cento e noventa e seis. Lucro: cento e noventa e dois reais.
O que faltava é o imposto. Vinte por cento de cento e noventa e dois: trinta e oito reais e quarenta centavos, pagos num DARF com o código seis zero um cinco. O valor é pequeno, mas a regra é a mesma para qualquer lucro.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "renda mensal isenta", "sem declarar imposto mês a mês sobre o rendimento". Do outro: "condições que dependem do fundo e de você", "20% sobre qualquer lucro na venda", "o cálculo e o DARF são seus", "regras que mudam com a lei".

**NARRAÇÃO:**
A isenção do rendimento é uma vantagem grande. Em troca, ela depende de condições que você precisa conferir, e a venda com lucro não tem faixa isenta: qualquer ganho paga vinte por cento. Ninguém calcula por você. E as regras de imposto mudam com a lei; o que vale hoje pode não valer amanhã.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "guarde todas as notas de corretagem e uma planilha de preço médio desde a primeira compra; o imposto da venda depende delas".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: guarde cada nota de corretagem e mantenha a planilha de preço médio desde a primeira compra. Quando você vender, o imposto sai dela. Reconstruir anos depois é difícil.

### 6. Aprofundando (≈ 5 min 25 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as condições da isenção, uma por uma", "A2 · o imposto da venda, passo a passo", "A3 · o DARF e o dedo-duro", "A4 · isento só na pessoa física, e as leis que mudam", "A5 · isento não é sem imposto nenhum, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: rendimento isento com condições, venda com lucro a vinte por cento. Agora, cinco partes: as condições em detalhe e onde conferir, a conta da venda, o DARF, quem perde a isenção e o que as leis novas mudam, e as crenças erradas.

#### A1 — As condições da isenção, uma por uma

**TELA:** os quatro cadeados viram fichas. "1 · Bolsa ou balcão organizado: fundo listado na B3 ✓; fundo que não negocia em bolsa ✗". "2 · 100 cotistas: confira no informe mensal (aula 5.5); fundo novo tem 180 dias desde a primeira integralização; se cair abaixo, 30 dias para voltar". "3 · Menos de 10%: no MXRF11, 10% seriam mais de 56 milhões de cotas, perto de meio bilhão de reais [análise]". "4 · Grupo ligado: a lei soma você e as pessoas ligadas a você; abaixo de 30%". No canto: "o aviso de rendimento traz 'isento de IR: sim/não'".

**NARRAÇÃO:**
Primeira condição: o fundo tem de ter as cotas negociadas só em bolsa ou balcão organizado. Um fundo imobiliário listado na B3 cumpre.
Segunda: pelo menos cem cotistas. Onde conferir? No informe mensal, que você conheceu na aula de documentos: ele traz o número de cotistas. A lei dá a um fundo novo cento e oitenta dias, contados da primeira integralização de cotas, para chegar a cem. E, se um fundo cair abaixo disso, ele tem trinta dias para voltar ao mínimo sem perder o tratamento.
Terceira: você com menos de dez por cento das cotas e dos rendimentos. Para o investidor comum, isso está longe. Raciocínio nosso: no fundo do exemplo, dez por cento seriam mais de cinquenta e seis milhões de cotas, perto de meio bilhão de reais.
Quarta: o grupo de pessoas ligadas a você, somado, abaixo de trinta por cento.
Um atalho de conferência: o aviso de rendimento de cada mês tem o campo "isento de imposto de renda". Ele informa o que o administrador entende sobre o fundo. As condições pessoais, como os dez por cento, são suas.

#### A2 — O imposto da venda, passo a passo

**TELA:** quatro passos, marcados "[exemplo]". "1 · custo das cotas vendidas = preço médio × quantidade (aula 4.6)". "2 · valor líquido da venda = preço × quantidade − custos da venda". "3 · lucro = 2 − 1". "4 · IR = 20% × lucro do mês". Um exemplo com duas compras: "300 cotas a R$ 95,00 + R$ 8 = R$ 28.508 · 200 a R$ 101,00 + R$ 6 = R$ 20.206 → 500 cotas, R$ 48.714, preço médio R$ 97,428". "Vende 250 a R$ 104,00 − R$ 8 = R$ 25.992 · custo = 250 × 97,428 = R$ 24.357 · lucro R$ 1.635 · IR R$ 327". Uma nota: "prejuízo de meses anteriores entra nesta conta: aula 6.10".

**NARRAÇÃO:**
A conta da venda tem quatro passos, e os dois primeiros você já sabe da aula de preço médio.
Um: o custo das cotas que você vendeu é o preço médio vezes a quantidade vendida. Dois: o valor líquido da venda é o preço vezes a quantidade, menos os custos da venda. Três: o lucro é a diferença. Quatro: o imposto é vinte por cento do lucro do mês.
Um exemplo com duas compras. Trezentas cotas a noventa e cinco, mais oito de custos; duzentas a cento e um, mais seis. Quinhentas cotas, quarenta e oito mil setecentos e catorze reais: preço médio de noventa e sete e quarenta e três, aproximando.
Você vende duzentas e cinquenta a cento e quatro, com oito de custos: recebe vinte e cinco mil novecentos e noventa e dois. O custo das vendidas é duzentas e cinquenta vezes o preço médio: vinte e quatro mil trezentos e cinquenta e sete. Lucro: mil seiscentos e trinta e cinco. Imposto: trezentos e vinte e sete reais.
As duzentas e cinquenta que ficaram mantêm o preço médio. E se você tiver prejuízo de vendas anteriores? Ele entra nesta conta, com regras próprias, na próxima aula.

#### A3 — O DARF e o dedo-duro

**TELA:** um DARF preenchido, "[exemplo]": "código da receita: 6015 · período de apuração: o mês da venda · vencimento: último dia útil do mês seguinte". Uma linha do tempo: "venda em 10/03/2027 → DARF até 30/04/2027 (sexta-feira)". Ao lado, o "dedo-duro": "a corretora retém 0,005% do valor da venda; abaixo de R$ 1, não retém; o retido abate do DARF". Duas contas: "venda de R$ 2.200 → 0,005% = R$ 0,11 → não retém" · "venda de R$ 50.000 → R$ 2,50 retidos → DARF = IR − 2,50". Rodapé: "ferramenta da B3 com a Receita: ReVar (aula 4.7)".

**NARRAÇÃO:**
O imposto da venda se paga num DARF, a guia de recolhimento da Receita. O código é seis zero um cinco. O vencimento é o **último dia útil do mês seguinte** ao da venda. Vendeu em dez de março de 2027, paga até trinta de abril, uma sexta-feira.
Existe também o chamado **dedo-duro**: a corretora retém zero vírgula zero zero cinco por cento do valor da venda e informa a Receita. Não é o seu imposto; é um aviso, com um troco que você desconta no DARF. Numa venda de cinquenta mil reais, ficam retidos dois reais e cinquenta, e o seu DARF é o imposto menos isso. Numa venda pequena, de dois mil e duzentos, o valor seria onze centavos, e a regra dispensa a retenção abaixo de um real.
Para conferir as contas, a área do investidor da B3 tem a ferramenta feita com a Receita que você viu no módulo quatro. Ela ajuda; a responsabilidade continua sua.

#### A4 — Isento só na pessoa física, e as leis que mudam

**TELA:** dois cartões. "Pessoa física, nas condições: rendimento isento". "Empresa ou holding: o fundo retém 20% na distribuição, e a venda também paga 20% (Lei 8.668, arts. 17 e 18) → aula 6.10". Depois, uma linha do tempo de leis: "MP 1.303/2025: propunha 5% no rendimento de FII → caducou". "Lei 15.270/2025 (desde 01/01/2026): imposto mínimo para renda anual acima de R$ 600 mil; rendimento de FII fica fora da conta se o fundo cumprir bolsa e 100 cotistas". "PL 6.155/2026: aprovado, aguardando sanção até 04/01/2027 · 5% em LCI, LCA e parecidos emitidos a partir de 2027, também dentro dos FIIs · contestado: CRI e CRA entram? Só o texto sancionado resolve".

**NARRAÇÃO:**
A isenção é da **pessoa física**. Se as cotas estiverem numa empresa, o fundo retém vinte por cento na distribuição, e a venda também paga vinte por cento. A aula seis ponto dez volta a isso, com a pergunta da holding.
E as leis mudam. Três movimentos recentes.
Em 2025, uma medida provisória propôs cobrar cinco por cento sobre o rendimento de fundo imobiliário. Ela **caducou**: não virou lei.
Também em 2025, uma lei criou um imposto mínimo para quem tem renda muito alta, acima de seiscentos mil reais por ano. O rendimento de fundo imobiliário fica fora dessa conta quando o fundo cumpre as condições de bolsa e de cem cotistas.
E, em dezembro de 2026, o Congresso aprovou um projeto, que aguarda sanção, com cinco por cento de imposto nas letras de crédito, as LCI e LCA da aula do módulo três, emitidas a partir de 2027, inclusive quando estão dentro de um fundo imobiliário. O rendimento para você continuaria isento, mas o fundo poderia ter menos renda para distribuir. Há uma dúvida: a imprensa diz que os certificados imobiliários, os CRI, também entram; as páginas oficiais citam só as letras. Só o texto sancionado resolve.
Por isso a regra de ouro desta aula: na hora de declarar ou vender, confirme com um contador.

#### A5 — Isento não é sem imposto nenhum, e as crenças erradas

**TELA:** três "impostos escondidos" na vida de um FII isento, marcados "[análise]": "1 · a venda com lucro paga 20%", "2 · imposto dentro do fundo (ex.: PL 6.155, se sancionado) reduz a renda distribuível", "3 · a taxa de administração não é imposto, mas também sai antes do rendimento (aula 5.3)". Depois, a comparação certa: "rendimento isento × renda fixa tributada: compare líquido com líquido (aula 3.10) ou converta para o bruto (aula 3.9)". Três frases que ganham ✗: "isento é sem imposto nenhum", "vendi menos de R$ 20 mil no mês, então é isento", "a corretora já retém o imposto, não preciso pagar nada".

**NARRAÇÃO:**
Isento quer dizer que o **rendimento** não paga imposto de renda para a pessoa física. Não quer dizer que o fundo imobiliário viva sem imposto. A venda com lucro paga vinte por cento. E um imposto cobrado dentro do fundo, se a lei nova vier, reduz a renda antes de ela chegar a você.
E, para comparar um rendimento isento com a renda fixa tributada, você já tem as ferramentas: líquido com líquido, da aula da régua, ou o equivalente bruto, da aula das letras de crédito.
Agora, as crenças erradas.
"Isento é sem imposto nenhum." É o rendimento que é isento, e com condições.
"Vendi menos de vinte mil reais no mês, então é isento." Essa faixa existe para ações, não para fundo imobiliário. Qualquer lucro paga.
"A corretora já retém o imposto." Ela retém o dedo-duro, uma fração mínima. O imposto, você calcula e paga no DARF.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: as regras. Depois, o aprofundamento: a conta de uma venda e o DARF.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Quais as condições para o rendimento de um fundo imobiliário ser isento de IR para a pessoa física, e quanto paga a venda com lucro? Cite a lei e o artigo." A resposta aparece. Marcas: "quatro condições, Lei 11.033 art. 3º ✓"; "'50 cotistas' ✗ (a lei em vigor diz 100)"; "'isento até R$ 20 mil por mês na venda' ✗"; "venda 20%, DARF 6015 ✓". Lista "confira": "1 · 100 cotistas, não 50", "2 · nenhuma faixa isenta na venda", "3 · a lei citada, com o artigo".

**NARRAÇÃO:**
Peça à IA as condições da isenção e o imposto da venda, com a lei e o artigo. Confira três pontos. O número de cotistas é cem; versões antigas de guias e de normas dizem cinquenta, e a lei em vigor prevalece. A venda não tem faixa isenta de vinte mil reais; isso é de ações. E a resposta tem de citar a lei e o artigo, não "a regra da Receita".

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Comprei 120 cotas a R$ 88,00 com R$ 5 de custos e 80 a R$ 92,50 com R$ 4. Vendi 150 a R$ 96,00 com R$ 7 de custos em 05/08/2027. Sem prejuízo anterior. Calcule preço médio, lucro, IR, código e vencimento do DARF." Confira: "preço médio ≈ R$ 89,845 ✓; lucro ≈ R$ 916,25 ✓; IR ≈ R$ 183,25 ✓; 6015 até 30/09/2027 ✓; usou a média simples dos preços ✗; aplicou 15% ✗". "2 · Que leis de 2025–2026 mexem no imposto do FII?" Confira: "MP 1.303 caducou ✓; Lei 15.270 ✓; PL 6.155 aguardando sanção, com dúvida sobre CRI e CRA ✓; 'o rendimento de FII passou a pagar 5%' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, a conta. Dê as compras, a venda e a data, e peça preço médio, lucro, imposto, código e vencimento. Refaça com os quatro passos da parte A dois. Erros típicos: usar a média simples dos preços, em vez da média ponderada com custos, ou aplicar quinze por cento, a alíquota das ações.
Segundo, as leis. Pergunte o que mudou em 2025 e 2026. Confira se a IA diz que a medida provisória caducou e que o projeto das letras de crédito ainda aguardava sanção. Se ela disser que o rendimento de fundo imobiliário passou a pagar cinco por cento, está errada, ou está usando uma notícia velha.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: prejuízo, compensação e declaração anual".

**NARRAÇÃO:**
Resumindo: o rendimento de fundo imobiliário é isento para a pessoa física, se o fundo e você cumprirem as condições; a venda com lucro paga vinte por cento sobre qualquer ganho, por DARF seis zero um cinco, até o último dia útil do mês seguinte; e as regras mudam, então confirme com um contador.
E se a venda der prejuízo? Na próxima aula: como compensar o prejuízo dentro da lei, o que acontece ao vender e recomprar, e como declarar tudo no imposto de renda anual.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você comprou 150 cotas a R$ 80,00 pagando R$ 6 de custos e vendeu as 150 a R$ 86,00 com R$ 6 de custos, em 14/06. Não tem prejuízo anterior. Quanto paga de IR, com que código e até quando? *(→ §3, A2, A3)*
2. Um FII lançado há quatro meses tem 63 cotistas. O rendimento dele é isento para você? O que você confere? *(→ A1)*
3. Você quer comparar um FII que rende 11% ao ano isento com um CDB de 2 anos que paga 13% bruto. Como compara? *(→ A5; aula 3.10 A3)*

<details><summary>Respostas</summary>

1. Custo = 12.000 + 6 = 12.006; venda líquida = 12.900 − 6 = 12.894; lucro R$ 888; IR = 20% × 888 = **R$ 177,60**, DARF 6015, até o último dia útil de julho (o dedo-duro retido, se houver, abate). (§3, A2, A3)
2. Pode ser: fundo novo tem 180 dias desde a primeira integralização para chegar a 100 cotistas. Conferir no informe mensal o número de cotistas e a data de início, e o campo "isento" no aviso. (A1)
3. Líquido com líquido: o CDB de mais de 720 dias paga 15%, então 13% × 0,85 = 11,05% líquido, contra 11% isento do FII; ou converter o FII para o bruto: 11% ÷ 0,85 ≈ 12,9%. E lembrar que o FII não tem rendimento contratado. (A5; aula 3.10 A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha um fundo imobiliário do IFIX (caso de estudo, não recomendação). No último informe mensal, ache o número de cotistas e confira a condição dos 100 (A1; aula 5.5 A3).
2. No último aviso de rendimentos, ache o campo "isento de IR" (A1; aula 5.7 A3).
3. Invente duas compras e uma venda parcial desse fundo, com custos. Calcule preço médio, lucro, IR, código e vencimento do DARF e o dedo-duro (A2, A3).
4. Escreva em duas linhas por que "isento" não quer dizer "sem imposto nenhum" (A5).
Não use dados seus reais neste exercício, nem os cole numa IA.

## Frase-resumo

> **O rendimento de FII é isento para a pessoa física, se o fundo e você cumprirem as condições; a venda com lucro paga 20% sobre qualquer ganho, por DARF 6015, até o último dia útil do mês seguinte; e as regras mudam: confirme com um contador.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Isenção do rendimento | o rendimento de FII não paga IR para a pessoa física, se cumpridas as condições da Lei 11.033 |
| Condições da isenção | cotas só em bolsa ou balcão organizado; ≥ 100 cotistas; você com < 10%; grupo ligado com < 30% |
| Ganho de capital (na venda) | o lucro na venda da cota; paga 20% |
| DARF | guia de recolhimento de tributos federais; para FII, código 6015 |
| Prazo do DARF | último dia útil do mês seguinte ao da venda |
| Dedo-duro | retenção de 0,005% do valor da venda pela corretora; abate do DARF; dispensada até R$ 1 |
| Pessoas ligadas | o grupo que a lei soma para o limite de 30% das cotas |
| IRPFM | imposto mínimo da Lei 15.270/2025 para renda anual muito alta; o rendimento de FII que cumpre as condições fica fora |
| PL 6.155/2026 | projeto aprovado, aguardando sanção, que cria 5% em LCI, LCA e parecidos emitidos a partir de 2027 |
