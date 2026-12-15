# Banco de perguntas — Aula 7.9 — Métricas de papel: a carteira de CRIs

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 3.7 A1` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 7.9 da GRADE ("explicar indexador, spread, LTV, concentração, taxa de aquisição × marcação e duration de uma carteira de CRIs"; cobre C-Pro I 2.6 e AF7; vem de C-M7 §6, §6.1, §6.2, `02` §5 e `05` §4b), com o caderno M7 §6–§6.2, o banco do caderno (B2, B3, B10, B16, B21, B25) e a Checagem 7, e com os itens C-Pro I 2.6.18 (indexadores) e 2.6.20 (high yield, high grade e middle risk; middle risk só nomeado aqui, o módulo 8 aprofunda).

**1. Conceitos**
- as cinco perguntas da carteira de CRIs → §2
- indexador CDI+ × IPCA+; inflação repassada → §2, A1; aula 1.4 A1
- spread e spread de crédito; ponto-base → A2; aula 1.2 A4
- LTV, maior devedor em % do PL → A3
- high grade × high yield; permutas → A3; aula 6.3 A3
- taxa de aquisição × marcação; duration → A4; aula 3.7 A1; aula 2.4 A1
- provento é caixa, VP é marcação → A4
- tabela de sensibilidade (taxa implícita para quem compra) → A5

**2. Números e contas**
- rendimento nominal e real de um CRI IPCA+ → A1
- bps ÷ 100 = pontos → A2
- LTV e LTV depois de a garantia cair → A3
- queda ≈ duration × alta da taxa → A4
- P/VP justo ≈ 1 + (spread − spread exigido) × duration → A5

**3. Como fazer**
- ler a composição do portfólio e a tabela de CRIs no relatório gerencial → §2, §3; aula 7.1 A1
- achar o maior devedor (maior % do PL, não maior taxa) → A3
- conferir a referência de um spread antes de comparar → A2
- acompanhar 4 números por mês → §5

**4. Julgamento**
- carteira IPCA+ longa × CDI+ curta (o que se abre mão) → §4
- gastar a inflação repassada come o capital → A1
- P/VP baixo: desconfiança justa ou oportunidade, se os devedores pagarem → A5; aula 7.6 A3

**5. Crenças erradas (e o caso que refuta)**
- "o provento do IPCA+ é todo renda" → A1, A5
- "a marcação subiu, o provento vai cair" (MXRF11: VP cai, provento não) → A4, A5
- "P/VP 0,70 é barato" (calote de março de 2023) → A5; aula 7.7 A3
- "LTV maior é mais seguro" → A3

**6. Casos reais**
- MXRF11 em números, out/2026 (composição, indexadores, taxas, spread 213 bps, LTV 60%, maior CRI 4,86%, permutas 13,81%, VP 9,16 × 9,35) → §3, A2–A4
- CRI HBR ComVem II, CDI + 2,75% → A2
- tabela de sensibilidade (R$ 9,05 / 8,90 / 8,80) → A5

**7. Ligações**
- vem de: aula 7.6 (P/VP; VP do papel é marcação), aula 3.7 A1 (duration), aula 2.4 (taxa sobe, preço cai), aula 3.6 A1 (marcação), aula 1.4 A1 (taxa real), aula 1.2 A4 (pontos-base), aula 6.3 A1, A3 (papel, permutas), aula 2.6 A2 (crédito), aula 7.7 A3 (prêmio e calote), aula 7.1 A1 (seções do relatório)
- vai para: aula 7.13 (papel no ciclo de juros), aula 7.14 (por que a cota caiu), módulo 8 (qualidade do crédito: garantias, subordinação, permutas)
- confunde-se com: provento × VP; taxa de aquisição × marcação; spread × taxa total; bps × porcentagem; "DY real" × taxa real

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o indexador e por que, no IPCA+, parte do provento não é renda (§2, A1)
- **O2** converter pontos-base e ler um spread, conferindo a referência (A2)
- **O3** calcular o LTV e achar o maior devedor, e diferenciar high grade de high yield (A3)
- **O4** explicar aquisição × marcação e duration, e o que muda no provento e no VP (A4)
- **O5** interpretar a tabela de sensibilidade, estimar o P/VP justo e refutar "P/VP baixo é barato" (A5)
- **O6** conferir o resumo de carteira feito por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → A1** (era a Checagem 7 do caderno)
Num fundo IPCA+, por que parte do provento não é renda de verdade?
- *Gabarito:* parte do provento vem da correção pela inflação e só repõe o poder de compra que o capital perdeu. Gastar essa parte é comer o capital. Renda de verdade é o que sobra acima da inflação.
- *Erro típico:* "o fundo paga X%, então rendo X%".

**P2 · O1 · explicar · → A1; aula 1.4 A1** (era B2 do caderno)
Um CRI paga IPCA + 6% e a inflação do ano foi de 4%. Explique por que nem todo o provento é renda que você pode gastar sem empobrecer.
- *Gabarito:* ~4 dos ~10 pontos só repõem o poder de compra perdido pelo capital. Gastar essa parte é comer o capital. Renda de verdade é ~6%, o ganho real.
- *Erro típico:* "o fundo paga 10%, então rendo 10%". Ignora a taxa real.

**P3 · O1 · diferenciar · → §2, A1, §4**
Qual a diferença entre um CRI CDI+ e um CRI IPCA+ no que acontece com a renda e com o preço? Dê um exemplo de cada.
- *Gabarito:* CDI+ (ex.: CDI + 2,5%): a renda acompanha a Selic e cai quando ela cai; o preço quase não balança. IPCA+ (ex.: IPCA + 7%): a renda acompanha a inflação (parte é só reposição); o preço balança com os juros reais, mais quanto maior a duration.
- *Erro típico:* "os dois são renda fixa, então se comportam igual".

**P4 · O2 · calcular · → A2; aula 1.2 A4**
Um relatório diz: "spread médio da carteira: 185 bps; maior CRI: CDI + 340 bps". Quantos pontos são cada um? O que você precisa saber antes de comparar o 185 bps com o spread de outro fundo?
- *Gabarito:* 1,85 ponto e 3,40 pontos. Antes de comparar, saber **sobre qual referência** o spread foi medido (e se é pela taxa de aquisição ou de marcação); sem isso, os números não são comparáveis.
- *Erro típico:* ler 185 bps como 18,5%.

**P5 · O3 · calcular · → A2, A3** (era B10 do caderno)
Um CRI paga IPCA + 350 bps sobre uma referência. (a) Quantos pontos são? (b) A dívida é de R$ 70 milhões e a garantia vale R$ 100 milhões: qual o LTV? (c) Se a garantia perder 20% do valor, qual o novo LTV?
- *Gabarito:* (a) **3,5 pontos**. (b) **70%**. (c) 70 ÷ 80 = **87,5%**: sobra pouca folga.
- *Erro típico:* ler 350 bps como 35%, ou achar que LTV maior é mais seguro.

**P6 · O3 · achar · → A3; aula 7.1 A1**
Em que parte do relatório gerencial você acha o maior devedor de um fundo de papel, e como o reconhece?
- *Gabarito:* na **tabela de CRIs** (e na composição do portfólio): o maior devedor é o de maior **% do PL**, não o de maior taxa nem o de maior prazo.
- *Erro típico:* escolher o CRI de taxa mais alta.

**P7 · O3 · diferenciar · → A3**
Qual a diferença entre high grade e high yield? Por que um fundo high yield costuma pagar mais?
- *Gabarito:* high grade: devedores de primeira linha, pagam menos, menos calote; high yield: devedores mais arriscados (incorporadoras, pulverizados, permutas), pagam mais. Paga mais porque o risco de calote é maior: o spread é o preço do risco.
- *Erro típico:* "high yield é melhor porque rende mais".

**P8 · O4 · explicar · → A4; aula 3.7 A1** (era B3 do caderno)
Por que um CRI com duration de 6 anos perde mais valor que um com duration de 2 anos quando os juros sobem?
- *Gabarito:* a queda de preço é mais ou menos duration × alta da taxa. Quanto mais tempo o dinheiro demora a voltar, mais tempo você fica preso à taxa antiga. Com +1 ponto: ~−6% contra ~−2%.
- *Erro típico:* "os dois caem igual, porque a taxa subiu igual". Ignora o prazo.

**P9 · O4 · calcular · → A4**
Um fundo tem uma carteira IPCA+ de R$ 800 milhões com duration média de 4,5 anos. A taxa de marcação sobe de 8,9% para 9,5%. Quanto, aproximadamente, a carteira perde de valor? E o provento do mês seguinte?
- *Gabarito:* 4,5 × 0,6 ≈ **−2,7%** → ~R$ 21,6 milhões a menos no patrimônio. O provento não muda por causa da marcação: vem do que os devedores pagam.
- *Erro típico:* dizer que o provento cai 0,6 ponto.

**P10 · O4 · diferenciar · → A4** (era B16 do caderno)
Qual a diferença entre taxa de aquisição e taxa de marcação de um CRI? Se a marcação sobe, o que muda no provento e o que muda no VP?
- *Gabarito:* aquisição é a taxa da compra; marcação, a que o mercado pede hoje. Com a marcação em alta, o **VP cai** (o CRI vale menos), mas o **provento não muda**, porque vem do que o devedor paga.
- *Erro típico:* achar que o provento cai junto com o VP.

**P11 · O4 · interpretar · → A4, §3**
No relatório do fundo do curso, a carteira CDI+ tem aquisição de 2,49% e marcação de 2,56%; a IPCA+, 8,53% e 9,60%. Por que a diferença é tão menor no CDI+?
- *Gabarito:* a taxa do CDI+ já acompanha os juros: quando a Selic sobe, a renda sobe junto, e o preço quase não precisa cair (como o pós-fixado da aula 2.4). No IPCA+, a taxa real é fixa na compra; quando o juro real do mercado sobe, só o preço ajusta.
- *Erro típico:* "o gestor comprou melhor os CDI+".

**P12 · O5 · interpretar · → A5** (era B25 do caderno)
Na tabela de sensibilidade do MXRF11, a cota a R$ 9,05 dá taxa IPCA+ implícita de 9,92%, e a R$ 8,80, de 10,61%; a marcação da carteira é 9,60%. O que esses números dizem para quem compra a cota?
- *Gabarito:* quem compra com desconto sobre o VP leva a mesma carteira a uma taxa maior: a R$ 8,80, ~1 ponto acima da marcação. É de onde vem o prêmio no papel (aula 7.6 A4). O relatório avisa que é estimativa, não promessa.
- *Erro típico:* achar que a taxa da carteira muda quando a cota cai. O que muda é a taxa **para quem compra**.

**P13 · O5 · calcular · → A5**
A carteira de um fundo paga spread de 2,2 pontos; você exige 3,0 pontos; a duration é de 3 anos. Qual o P/VP justo aproximado? Com VP de R$ 95, qual o preço máximo?
- *Gabarito:* 1 + (0,022 − 0,030) × 3 = 1 − 0,024 = **0,976** → R$ 95 × 0,976 ≈ **R$ 92,72**.
- *Erro típico:* somar a diferença com o sinal trocado (1,024).

**P14 · O5 · refutar · → A5; aula 7.6 A3; aula 7.7 A3** (era B21 do caderno)
Um amigo diz: "esse FII de papel está com P/VP 0,70, está barato". Responda com o que as aulas ensinaram.
- *Gabarito:* P/VP baixo pode ser desconfiança justa: o mercado pode não acreditar no valor dos CRIs (aula 7.6). Quando o crédito falha, a queda é rápida: em março de 2023, um FII caiu 18% num dia (aula 7.7). O desconto também tem um lado bom: quem compra abaixo do VP leva a carteira a uma taxa maior (A5), **se** os devedores pagarem. Antes de dizer "barato", veja maior devedor, LTV, high grade × high yield (A3) e resultado × distribuição (aula 7.4). O módulo 8 aprofunda.
- *Erro típico:* aceitar o P/VP como prova de pechincha.

**P15 · O6 · interpretar · → IA1**
A IA resumiu: "spread de 213 bps = 21,3% sobre o CDI; maior devedor: o CRI de IPCA + 12%, com 1,2% do PL". O relatório mostra que o maior % do PL é 4,86%. Quais os erros?
- *Gabarito:* 213 bps = 2,13 pontos, não 21,3%; "sobre o CDI" é invenção, o relatório não diz a referência; o maior devedor é o de 4,86% do PL, não o de maior taxa.
- *Erro típico:* corrigir só o bps.

**P16 · O6 · decidir · → IA2, A4**
A IA disse: "a marcação da carteira subiu 1 ponto, então o provento vai cair 1 ponto no próximo mês". O que você responde e o que pede?
- *Gabarito:* está errado: a marcação mexe no VP (≈ duration × alta), não no provento, que vem do que os devedores pagam. Peça a conta do efeito no VP com a duration da carteira.
- *Erro típico:* aceitar porque "taxa subiu, tudo cai".

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2, P3 · O2: P4, P5 · O3: P5, P6, P7 · O4: P8, P9, P10, P11 · O5: P12, P13, P14 · O6: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** indexador e inflação repassada em §2 e A1 (com a aula 1.4 A1); bps e referência do spread em A2 (com a aula 1.2 A4); LTV, maior devedor e high grade × high yield em A3 (com a aula 7.1 A1 para achar a tabela); aquisição × marcação e duration em A4 (com a aula 3.7 A1); sensibilidade, P/VP justo e crenças em A5 (com as aulas 7.6 A3, 7.7 A3; "resultado × distribuição" é menção à aula 7.4, já anterior); IA1 e IA2 no §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Releitura como aluno:** P14 cita a aula 7.4 (resultado × distribuição) como aula anterior já vista; P11 usa o pós-fixado da aula 2.4 A3.
- **Contagem por tipo:** explicar 3 · calcular 4 · achar 1 · diferenciar 3 · decidir 1 · refutar 1 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O6; banco de 16 perguntas. Traz do caderno M7 o §6, o §6.1 (tabela do MXRF11 inteira) e o §6.2 (aquisição × marcação, duration, sensibilidade, P/VP justo com duration de `05` §4b). Do banco do caderno: B2 → P2, B3 → P8, B10 → P5, B16 → P10, B21 → P14, B25 → P12; Checagem 7 → P1. Números do MXRF11 do relatório gerencial de out/2026 (Fundos.NET id 1399950, lido pelo caderno em 2026-12-15; nova abertura nesta aula sem resposta do servidor, mantidos os números do caderno, que releu o PDF). [não verificado]: referência do spread de crédito de 213 bps (o relatório não informa). [análise]: inflação repassada de ~4,8 pontos no MXRF11 (`02` §6); P/VP justo com duration (`05` §4b).
