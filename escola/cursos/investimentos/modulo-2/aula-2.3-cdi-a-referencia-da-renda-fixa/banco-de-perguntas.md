# Banco de perguntas — Aula 2.3 — CDI: a referência da renda fixa

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando"; `→ aula 1.2 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 2.3 da GRADE ("explicar o que é o CDI, por que anda colado na Selic e ler '100% do CDI'"; cobre CPA 1), com `08` §2 (M2: "explicar Selic, Copom, CDI") e com o caderno M3 §0 (item "CDI", que vem para esta aula).

**1. Conceitos**
- empréstimo de um dia entre bancos; DI; taxa DI = CDI → §2, A1
- por que colado na Selic efetiva (mesmo prazo, com × sem garantia; regra de contingência) → §2, A1
- % do CDI; CDI + x% → §2, A2
- pós-fixado × prefixado × híbrido → §2, A3
- CDI como régua (benchmark) → A4

**2. Números e contas**
- CDI diário = (1 + CDI)^(1/252) − 1 (→ aula 1.2 A2) → A2
- % do CDI pela taxa diária: 110% → 15,11% (bolso 15,02%) → A2
- CDI + 2% = 1,1365 × 1,02 − 1 = 15,92% → A2
- % do CDI de um resultado = rendimento ÷ CDI do mesmo período (12,0 ÷ 14,14 = 85%) → A4
- CDI 12m dez/2025–nov/2026 = 14,14% (= Selic) → §3

**3. Como fazer**
- SGS 4389, 4391, 12; taxa DI no site da B3 → A5
- Calculadora do Cidadão, aba CDI, com percentual → A5
- comparar líquido com líquido, mesmo período → A4

**4. Julgamento**
- pós acompanha os juros para cima e para baixo → §4
- prefixado × pós = aposta sobre o CDI médio do prazo → A3
- render mais que o CDI pode ser só mais risco → A4, A5
- conta de bolso basta para comparar; diária para conferir extrato → A2

**5. Crenças erradas (e o caso que refuta)**
- "CDI é um investimento" (A5)
- "100% do CDI = taxa garantida no ano" → CDI de 1,90% (2020) a 14,65% (2025) (§4, A5)
- "110% do CDI = CDI + 10 pontos" (A2, A5)
- "CDI = meta Selic" → 13,65% × 13,75% (§3, A5)
- "maior % do CDI = melhor" (A5)

**6. Casos reais**
- CDI e Selic iguais mês a mês, dez/2025–nov/2026 (14,14%) → §3
- meta × CDI em 2020, 2025, 2026 → §3
- regra da B3 (100 operações, R$ 30 bi, fallback Selic over) → A1

**7. Ligações**
- vem de: aula 2.2 (Selic efetiva, → aula 2.2 A2), aula 1.1 (compor, → aula 1.1 A1), aula 1.2 (base 252, → aula 1.2 A2), aula 0.4 (IR do CDB, → aula 0.4 A3)
- vai para: 2.4 (prefixado e preço), 2.5 e 2.6 (taxa alta = risco), 3.1 (indexadores), 3.2 (IR), 3.9 (CDB, LCI, LCA), 3.10 (CDI líquido como régua)
- confunde-se com: % do CDI × CDI + x%; CDI × Selic meta; bruto × líquido

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que é o CDI e por que anda colado na Selic (§2, A1)
- **O2** calcular o rendimento de um % do CDI e de CDI + x% (A2)
- **O3** diferenciar pós-fixado, prefixado e híbrido e dizer a aposta de cada um (A3, §4)
- **O4** usar o CDI como régua: calcular o % do CDI de um resultado, mesmo período, líquido com líquido (A4)
- **O5** encontrar o CDI em fonte oficial e conferir um rendimento (A5)
- **O6** refutar as crenças erradas sobre o CDI (§3, A5)
- **O7** criticar a conta de CDI feita por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique com suas palavras o que é o CDI e por que os bancos usam o "% do CDI" para pagar um CDB.
- *Gabarito:* é a taxa média dos empréstimos de um dia entre bancos (taxa DI, B3); é o custo do dinheiro de curtíssimo prazo para o banco, então ele paga ao cliente uma fração ou múltiplo desse custo.
- *Erro típico:* "é a taxa que o governo paga".

**P2 · O1 · explicar · → A1**
Por que o CDI e a Selic efetiva ficam praticamente iguais? Cite a regra da B3 que reforça isso.
- *Gabarito:* são empréstimos de um dia entre os mesmos bancos, um com e outro sem garantia de título público; e, se no dia houver menos de 100 operações ou menos de R$ 30 bilhões, a taxa DI passa a ser a Selic efetiva.
- *Erro típico:* "porque o Copom define os dois".

**P3 · O1 · explicar · → A1**
Por que a B3 deixa de fora os empréstimos entre bancos do mesmo grupo?
- *Gabarito:* porque dentro do grupo a taxa pode ser combinada sem relação com o mercado; só operações entre grupos diferentes (extragrupo) refletem o preço real.
- *Erro típico:* "porque são poucas".

**P4 · O2 · calcular · → A2**
CDI de 12% ao ano. Quanto rende 108% do CDI em um ano, pela conta diária? E pela conta de bolso?
- *Gabarito:* diária: (1 + 1,08 × (1,12^(1/252) − 1))^252 − 1 ≈ **13,02%**; bolso: 1,08 × 12% = **12,96%**.
- *Erro típico:* 12% + 8 = 20%.

**P5 · O2 · calcular · → A2**
CDI de 10% ao ano. Compare "103% do CDI" com "CDI + 3%".
- *Gabarito:* 103% ≈ **10,31%**; CDI + 3% = 1,10 × 1,03 − 1 = **13,30%**. "CDI + 3%" rende muito mais.
- *Erro típico:* achar que são iguais.

**P6 · O3 · diferenciar · → A3**
Diferencie pós-fixado, prefixado e híbrido, com um exemplo de cada.
- *Gabarito:* pós: índice conhecido depois (CDB de 100% do CDI, Tesouro Selic); pré: taxa fixa hoje (13% ao ano); híbrido: inflação + taxa fixa (IPCA + 6%).
- *Erro típico:* chamar o IPCA + 6% de prefixado "porque tem um número fixo".

**P7 · O3 · decidir · → A3, §4**
Você vai precisar de um dinheiro em 3 anos. Um prefixado de 3 anos paga 11,5%; o CDI hoje é 12,5% e o Copom sinaliza juros altos por mais tempo. Qual a aposta implícita de cada escolha?
- *Gabarito:* o prefixado ganha se o CDI médio dos 3 anos ficar abaixo de ~11,5%; o pós ganha se ficar acima. Sinal de juros altos por mais tempo favorece o pós, mas é aposta, não certeza.
- *Erro típico:* "o pós é sempre melhor porque hoje rende mais".

**P8 · O4 · calcular · → A4**
Um fundo rendeu 9,2% em 12 meses. O CDI do mesmo período rendeu 11,0%. Quanto o fundo rendeu em % do CDI?
- *Gabarito:* 9,2 ÷ 11,0 ≈ **84% do CDI**.
- *Erro típico:* subtrair e dizer "−1,8%".

**P9 · O4 · decidir · → A4**
Um conhecido mostra: "rendi 12% em 2025 e o CDI de 2026 está em 13,65%, perdi para o CDI". O que está errado na comparação?
- *Gabarito:* períodos diferentes: compare com o CDI acumulado do mesmo período (2025), não com a taxa anual de hoje. E compare líquido com líquido.
- *Erro típico:* aceitar a comparação.

**P10 · O4 · diferenciar · → A4**
Por que comparar um investimento isento de IR com o CDI bruto engana?
- *Gabarito:* o CDB de 100% do CDI paga IR; o que sobra é menos que o CDI cheio (aula 0.4 A3); contra algo isento, a régua justa é o CDI líquido.
- *Erro típico:* "o CDI não paga imposto" (o CDI é a taxa; o produto que rende CDI paga).

**P11 · O5 · achar · → A5**
Em que fonte e série você acha o CDI de cada mês? E como confere, sem planilha, quanto R$ 1.000 a 95% do CDI teriam virado entre duas datas?
- *Gabarito:* SGS do Banco Central, série 4391; Calculadora do Cidadão, aba CDI, informando valor, datas e o percentual 95%.
- *Erro típico:* usar o número de uma notícia sem data.

**P12 · O5 · calcular · → A5, §3**
O CDI rendeu 1,05%, 1,02% e 0,98% em três meses. Quanto rendeu no trimestre?
- *Gabarito:* 1,0105 × 1,0102 × 1,0098 − 1 ≈ **3,08%** (compondo, como no §3 e na aula 1.1).
- *Erro típico:* somar (3,05%).

**P13 · O6 · refutar · → A5, §3**
"O CDI é a Selic." Responda com números de dezembro de 2026.
- *Gabarito:* meta Selic 13,75%; Selic efetiva e CDI 13,65%. O CDI anda colado na efetiva, em geral um décimo abaixo da meta; são taxas de operações diferentes (com e sem garantia).
- *Erro típico:* "são iguais por lei".

**P14 · O6 · refutar · → §4, A5**
"Cem por cento do CDI é rendimento garantido de 13,65% no ano." Responda com um caso real.
- *Gabarito:* o CDI muda com a Selic: foi de 1,90% (ago/2020) a 14,65% (jun/2025). O pós-fixado acompanha para cima e para baixo.
- *Erro típico:* confundir taxa de hoje com taxa contratada.

**P15 · O6 · interpretar · → §1, A4, A5**
Três ofertas: CDB do banco X a 100% do CDI, do banco Y a 112%, do banco Z a 135%. O que a diferença de percentuais pode estar dizendo, antes de qualquer conta?
- *Gabarito:* quem paga muito acima dos outros pode estar com mais dificuldade de captar: o percentual promete, não diz o risco. Ver aulas 2.5–2.8.
- *Erro típico:* escolher o maior sem olhar o emissor.

**P16 · O7 · refutar · → §7**
Uma IA calcula: "115% do CDI com CDI a 10% = 25% ao ano". Corrija e diga o erro.
- *Gabarito:* tratou o percentual como pontos somados; o certo é ~1,15 × 10% ≈ 11,5% (bolso), um pouco mais pela diária.
- *Erro típico:* corrigir só o número sem ver o raciocínio.

**P17 · O7 · interpretar · → §7, A2**
Com o CDI a 13,65%, a IA escreveu: "CDI + 2% = 102% do CDI = 13,92% ao ano". Está certo?
- *Gabarito:* não. "CDI + 2%" é o CDI inteiro mais 2% ao ano, compostos: 1,1365 × 1,02 − 1 ≈ 15,92%. 102% do CDI é outra coisa, perto de 13,9%. A diferença passa de dois pontos.
- *Erro típico:* achar que "mais 2" e "102%" são o mesmo.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2, P3 · O2: P4, P5 · O3: P6, P7 · O4: P8, P9, P10 · O5: P11, P12 · O6: P13, P14, P15 · O7: P16, P17.
- **Toda pergunta aponta seção que existe e ensina aquilo:** conceito em §2; metodologia e extragrupo em A1; conta diária, bolso e CDI + x% em A2 (base 252 da aula 1.2 A2); três formas e aposta em A3; régua, mesmo período, líquido em A4 (IR da aula 0.4 A3); séries e calculadora em A5; caso 2020–2026 em §3 e §4; erros da IA em §7; demonstração com IA (IA1, IA2) e a saída da IA de P17 em §7.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 3 · calcular 4 · achar 1 · diferenciar 2 · decidir 2 · refutar 3 · interpretar 2. **Total: 17.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Traz do caderno M3 §0 o item "CDI". Fatos novos conferidos com a página aberta (lidos 2026-12-15): metodologia da Taxa DI (B3), SGS 4389, 1178, 4390 e 4391 (BCB).
- **2026-12-15 (ordem nova):** a aula passa a seguir Da prática → Aprofundando → Com a IA; o §7 Com a IA vira demonstração (IA1 básico, IA2 aprofundando) e mantém os erros típicos da versão anterior, então as perguntas que apontam para §7 continuam válidas. Acrescentada P17 (O7, interpretar a saída da IA na IA2, → §7). Total: 17.
