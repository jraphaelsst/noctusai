# Banco de perguntas — Aula 3.5 — Prefixado ou IPCA+: inflação implícita e curva de juros

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula (§5 Da prática, §6 Aprofundando, §7 Com a IA); `→ An` = parte do Aprofundando; `→ IA1/IA2` = partes do Com a IA; `→ aula 1.4 An` = aula anterior (nas aulas de M0–M2, o Aprofundando é o §5 e as partes A1–A5 não mudam). Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 3.5 da GRADE ("calcular a inflação implícita entre dois títulos e ler a curva (prazo diferente, taxa diferente)"; cobre C-Pro I 1.7; conteúdo de C-M3 §3.3 e §3.4), com `08` §2 (M3: "comparar Selic, Prefixado, IPCA+") e com a ementa C-Pro I v1.2 item 1.7 (estrutura temporal das taxas de juros).

**1. Conceitos**
- Prefixado trava taxa em reais; IPCA+ trava taxa real → §2
- inflação implícita = a inflação que empata os dois → §2, A1
- o Prefixado aposta contra a implícita; o IPCA+ não aposta (por isso é a régua do ganho real) → §2
- implícita = expectativa + prêmio pela incerteza [análise] → A2
- curva de juros (estrutura a termo); formas positiva, plana, invertida [análise] → A4
- prefixado curto × CDI de hoje como leitura da expectativa de juros [análise] → A4

**2. Números e contas**
- implícita = (1 + pré) ÷ (1 + real) − 1: 1,1383 ÷ 1,0714 − 1 = 6,24% → §3, A1
- prefixado que empata = (1 + real) × (1 + inflação esperada) − 1: 12,30% com 4,82% → A1
- cenários 3% / 4,82% / 6,24% / 7%: 10,35% / 12,30% / 13,83% / 14,64% → A2
- subtração exagera (6,69%) → A1
- par errado 2031 × 2035 → 6,23% (sem sentido) → A3
- curva: 13,54% (2027), 13,83% (2029), 14,32% (2032) → A4

**3. Como fazer**
- calcular a implícita e conferir pelo caminho de volta → A1
- montar a tabela de cenários → A2, exercício
- desenhar a curva com as taxas de um dia e dizer a forma → A4, exercício
- achar a expectativa de inflação no Focus (→ aula 1.4 A3) → A2
- (achar as taxas do dia sozinho: aula 3.8, posterior; o exercício dá os números)

**4. Julgamento**
- qual escolher depende da inflação esperada × implícita, e do risco que se prefere carregar → §2, §4, §5
- só vencimentos iguais ou próximos → A3
- comparar com o prazo parecido com o seu → A4
- o IR não muda o vencedor na mesma data e prazo [análise] → A2

**5. Crenças erradas (e o que refuta)**
- "o Prefixado paga mais porque 13,83 > 7,14" → nominal × real (A5)
- "IPCA+ é sempre melhor" → abaixo da implícita o Prefixado ganha (A2, A5)
- "a implícita é a previsão do mercado" → é preço com prêmio; previsão é o Focus (A2, A5)
- "o mais longo paga mais, então é melhor" → paga por prazo e oscilação (A5; → aula 2.4 A2)

**6. Casos reais**
- 14/12/2026: Prefixado 2029 × IPCA+ 2029 → 6,24% → §3
- curva prefixada de 14/12/2026 → A4
- comparação com meta (3%) e IPCA 12 meses (4,82%) → §3

**7. Ligações**
- vem de: aula 1.4 (caminho de volta, → aula 1.4 A1; Focus, → aula 1.4 A3; IR come a inflação, → aula 1.4 A4), aula 1.3 (meta, → aula 1.3 A4), aula 2.3 (pós × pré, → aula 2.3 A3), aula 2.4 (prazo e balanço, → aula 2.4 A2), aula 3.3 (os três títulos)
- vai para: 3.6 (o preço oscila), 3.8 (achar as taxas do dia), 3.10 (régua por prazo; IPCA+ como régua do ganho real)
- confunde-se com: taxa nominal × real; implícita × expectativa; curva × "o título longo é melhor"

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que é a inflação implícita e por que o IPCA+ não aposta (§2)
- **O2** calcular a inflação implícita e o prefixado que empata (A1)
- **O3** decidir entre Prefixado e IPCA+ com cenários de inflação (A2, §4)
- **O4** diferenciar inflação implícita de expectativa de inflação (A2)
- **O5** refutar a comparação entre vencimentos diferentes (A3)
- **O6** interpretar uma curva de juros e usá-la para escolher a taxa do prazo certo (A4)
- **O7** refutar as crenças erradas sobre Prefixado e IPCA+ (A5)
- **O8** criticar a resposta de uma IA sobre implícita e curva (§7, IA1, IA2)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique com suas palavras por que, entre um Prefixado e um IPCA+ de mesmo vencimento, existe uma inflação que faz os dois renderem o mesmo.
- *Gabarito:* o Prefixado rende um valor fixo em reais; o IPCA+ rende a taxa real mais a inflação que vier. Quanto maior a inflação, mais rende o IPCA+; em algum nível, ele alcança exatamente o Prefixado. Esse nível é a inflação implícita.
- *Erro típico:* "porque o governo ajusta as taxas para ficarem iguais" — ninguém ajusta; a igualdade vem da conta.

**P2 · O2 · calcular · → A1** (do caderno, P11 adaptada)
Prefixado 2030 a 12,8% e IPCA+ 2030 a IPCA + 6,9%. Qual a inflação implícita?
- *Gabarito:* 1,128 ÷ 1,069 − 1 = **5,52%** ao ano.
- *Erro típico:* 12,8 − 6,9 = 5,9% (subtração, que exagera).

**P3 · O2 · calcular · → A1**
Um IPCA+ paga IPCA + 6,2%. Você espera inflação de 4,5% ao ano até o vencimento. A partir de que taxa um Prefixado de mesmo vencimento passa a valer a pena?
- *Gabarito:* 1,062 × 1,045 − 1 = **10,98%**. Acima disso, na sua expectativa, o Prefixado rende mais.
- *Erro típico:* 6,2 + 4,5 = 10,7% (soma), que subestima.

**P4 · O3 · decidir · → A2, §2** (do caderno, P11 adaptada)
Com os títulos da P2 (implícita de 5,52%), você espera inflação de 5% ao ano. Qual rende mais na sua aposta, e qual o risco?
- *Gabarito:* o **Prefixado** (5% < 5,52%); o risco é a inflação média passar de 5,52% ao ano, e aí o IPCA+ teria rendido mais.
- *Erro típico:* escolher o Prefixado "porque 12,8 é maior que 6,9".

**P5 · O3 · calcular + decidir · → A2**
Prefixado 2031 a 13,2% e IPCA+ 2031 a IPCA + 6,8%. Calcule quanto o IPCA+ renderia por ano com inflação de 3% e de 8%, e diga em qual cenário cada um ganha.
- *Gabarito:* 3%: 1,068 × 1,03 − 1 = **10,00%** (Prefixado ganha); 8%: 1,068 × 1,08 − 1 = **15,34%** (IPCA+ ganha). Implícita: 1,132 ÷ 1,068 − 1 = 5,99%.
- *Erro típico:* esquecer de compor a inflação com a taxa real.

**P6 · O4 · diferenciar · → A2**
Qual a diferença entre a inflação implícita e a expectativa de inflação do Relatório Focus? Por que a implícita costuma ficar acima?
- *Gabarito:* a implícita é um preço de mercado, que junta a inflação esperada e um prêmio cobrado pela incerteza [análise]; o Focus é a mediana das projeções de instituições. O prêmio faz a implícita ficar, em geral, um pouco acima da expectativa.
- *Erro típico:* tratar as duas como a mesma coisa.

**P7 · O3 · decidir · → §4, §5**
Você não tem nenhuma opinião sobre a inflação dos próximos 6 anos e quer guardar dinheiro para uma meta com data. Qual dos dois combina com você, e o que você abre mão?
- *Gabarito:* o **IPCA+**: não exige apostar na inflação e garante o ganho real até o vencimento; abre mão de saber hoje o valor em reais e de ganhar mais se a inflação vier baixa.
- *Erro típico:* "o Prefixado, porque sei quanto vou ter" — sabe em reais, não em poder de compra.

**P8 · O5 · refutar · → A3**
Um amigo calcula a implícita entre o Prefixado 2028 (13,0%) e o IPCA+ 2045 (IPCA + 6,8%) e conclui que "o mercado vê 5,8% de inflação". O que está errado?
- *Gabarito:* os vencimentos são diferentes (2028 × 2045): a conta não tem uma data em comum e não diz nada, embora o número pareça razoável. A comparação exige vencimentos iguais ou próximos. (E implícita não é previsão: A2.)
- *Erro típico:* aceitar porque o número "tem cara de certo".

**P9 · O6 · interpretar · → A4**
Num dia, o Prefixado paga 11,9% (1 ano), 12,4% (3 anos) e 12,9% (6 anos). Que forma tem a curva, e o que ela sugere?
- *Gabarito:* **positiva** (a taxa sobe com o prazo): o mercado cobra mais para emprestar por mais tempo (inflação, incerteza) [análise].
- *Erro típico:* "o de 6 anos é o melhor porque paga mais".

**P10 · O6 · interpretar · → A4**
O CDI de hoje é 12,0% e o Prefixado de cerca de 1 ano paga 11,2%. O que isso sugere sobre o que o mercado espera para o CDI? Se você acha que o CDI vai ficar em 12%, qual rende mais?
- *Gabarito:* sugere que o mercado espera um CDI médio abaixo de 12% no próximo ano [análise]. Se o CDI ficar em 12%, o **pós-fixado** rende mais que os 11,2% travados.
- *Erro típico:* "o prefixado, porque a taxa é garantida".

**P11 · O6 · decidir · → A4**
Você tem uma meta para daqui a 2 anos. Na curva do dia, o Prefixado de 2 anos paga 12,6% e o de 8 anos, 13,4%. Contra qual taxa você mede um CDB que promete 12,8% ao ano por 2 anos?
- *Gabarito:* contra a de **2 anos** (12,6%), o prazo do seu dinheiro. A de 8 anos paga mais por prender o dinheiro mais tempo e oscilar mais.
- *Erro típico:* comparar com 13,4% e achar o CDB ruim.

**P12 · O7 · refutar · → A5**
"O Tesouro IPCA+ é sempre melhor que o Prefixado, porque protege contra a inflação." Responda com os números da aula.
- *Gabarito:* proteção não é retorno maior: em 14/12/2026, com implícita de 6,24% para 2029, se a inflação ficar em 4,82% o IPCA+ renderia ~12,30% contra 13,83% do Prefixado. O IPCA+ ganha só acima da implícita.
- *Erro típico:* concordar.

**P13 · O7 · refutar · → A5**
"Prefixado de 13% paga quase o dobro do IPCA+ de 7%." Responda.
- *Gabarito:* compara taxa nominal com taxa real: o IPCA+ ainda soma a inflação. Com inflação de 5%, por exemplo, o IPCA+ de 7% renderia 1,07 × 1,05 − 1 = 12,35%.
- *Erro típico:* aceitar a comparação direta.

**P14 · O8 · refutar · → §7, IA1**
Uma IA responde: "Prefixado 2029 a 13,83% e IPCA+ 2029 a 7,14%: a inflação implícita é 6,69%". Corrija.
- *Gabarito:* ela subtraiu. Pela divisão: 1,1383 ÷ 1,0714 − 1 = **6,24%**.
- *Erro típico:* aceitar, porque a diferença parece pequena.

**P15 · O8 · interpretar · → §7, IA2**
Você pede a uma IA "as taxas do Prefixado de hoje para montar a curva" e ela devolve três taxas sem data e sem fonte. O que você faz antes de usar a resposta?
- *Gabarito:* não usa: exige a data e a fonte (planilha oficial do Tesouro) ou fornece você mesmo os números do dia; a IA costuma usar taxas velhas da memória.
- *Erro típico:* usar os números porque "parecem atuais".

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3 · O3: P4, P5, P7 · O4: P6 · O5: P8 · O6: P9, P10, P11 · O7: P12, P13 · O8: P14, P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** empate e aposta em §2; divisão, caminho de volta e prefixado que empata em A1; cenários, prêmio, Focus e IR em A2; mesmo vencimento em A3; curva, formas, prefixado curto × CDI e prazo parecido em A4; crenças em A5; o que se abre mão em §4; conselho em §5; IA em §7 (IA1, IA2). A pergunta P10 usa a leitura "prefixado curto × CDI" ensinada em A4 (com marca [análise]).
- **Todo item do mapa tem seção:** sim. "Achar as taxas do dia sozinho" fica para a 3.8 (posterior) e não é cobrado: o exercício dá os números.
- **Contagem por tipo:** explicar 1 · calcular 3 (P2, P3, P5) · achar 0 · diferenciar 1 · decidir 3 (P4, P7, P11) · refutar 4 (P8, P12, P13, P14) · interpretar 3 (P9, P10, P15). **Total: 15.** Sem "achar": onde achar a taxa do dia é a aula 3.8; o único "onde achar" desta aula (Focus) já foi ensinado e cobrado na aula 1.4.
- **Do caderno:** P11 → P2 e P4 (números novos: 12,8 × 6,9 e inflação esperada de 5%); T2 → teste 1 do roteiro; pausa do §3 (implícita 12,5 × 6,5) → teste 1.

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O8; banco de 15 perguntas. Reescrita do caderno C-M3 §3.3 e §3.4 com P11, T2 e a pausa do §3. Taxas de 14/12/2026 da planilha oficial (Tesouro Transparente, via caderno); cenários, conta depois do IR e leitura da curva [conta nossa]/[análise]. Nenhum fato novo de fonte externa. Formato do dono de 2026-12-15 (§5 Da prática, §6 Aprofundando, §7 Com a IA com IA1/IA2) aplicado.
