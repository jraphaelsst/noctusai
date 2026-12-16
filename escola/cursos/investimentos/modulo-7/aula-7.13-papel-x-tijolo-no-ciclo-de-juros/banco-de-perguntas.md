# Banco de perguntas — Aula 7.13 — Papel × tijolo no ciclo de juros

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 2.4 A3` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 7.13 da GRADE ("explicar o que acontece com a renda e a cota de um FII de papel e de um de tijolo quando a Selic sobe ou cai (comportamento do ativo; misturar os dois numa carteira é 17.14)"; cobre C-Pro I 2.6; vem de `02` §9, a antiga v0 9.4), com `10` §3 (encolhimento do prêmio; marcação do IPCA+), `05` §4a (cap ≈ r_real − g_real), `11` §3 (defasagem do IPCA), a matéria do Bora Investir de 21/04/2026, a série da Selic do BCB e os preços de 26/10 e 27/11/2026 (B3 COTAHIST, Tesouro Transparente).

**1. Conceitos**
- Selic (curta) × juro longo real (régua do preço) → §2, A4
- renda × cota: as duas perguntas → §2
- papel CDI+, papel IPCA+, tijolo no ciclo → §2, A1, A2, A3
- cap rate exigido sobe com o juro real → A3; aula 7.11 A2, A3

**2. Números e contas**
- CRI CDI + spread com o CDI subindo e caindo → A1
- encolhimento do prêmio: ~0,15 ponto por ponto de corte do CDI → A1; aula 7.7 A3
- renda do IPCA+ com inflações diferentes → A2; aula 7.9 A1
- queda do valor ≈ duration × alta da taxa → A2; aula 7.9 A4; aula 3.7 A1
- valor = NOI ÷ cap rate exigido, com o cap subindo → A3

**3. Como fazer**
- confirmar o indexador e o tipo do fundo na composição → Exercício; aula 6.12 A2; aula 7.9 A1
- completar as duas frases (cota com o juro longo; renda com a Selic) → §5, A4
- ler um dia de juros: taxa do IPCA+ longo × variação de fundos de cada tipo → §3, A4; aula 3.8 A2, A3

**4. Julgamento**
- a Selic e o juro longo nem sempre andam juntos (26/10/2026) → §3, A4
- o quadro mostra a força dos juros com o resto parado; crédito, vacância e cortes se somam → A4
- tijolo sofre duas vezes com juros altos (valor e dívida em CDI) → A3; aula 7.12 A4
- a valorização do tijolo com juros em queda depende da economia → A3
- a renda do CDI+ chega com prazo de cada contrato [não verificado o prazo] → A1

**5. Crenças erradas (e o caso que refuta)**
- "papel não sofre com juros" → KNIP11 −6,1% em 26/10/2026 → A5, §3
- "Selic subiu, todo FII cai" → renda do CDI+ sobe; KNCR11 −1,2% → A5, A1
- "tijolo protege dos juros" → HGLG11 −5,0%, KNRI11 −5,5% → A5, A3
- "Selic caindo é ótimo para todo FII" → renda do CDI+ cai, prêmio encolhe → A5, A1

**6. Casos reais**
- 26/10/2026: IPCA+ 2035 6,76% → 8,02%, Selic parada; KNCR11 −1,2%, KNIP11 −6,1%, HGLG11 −5,0%, KNRI11 −5,5% → §3
- 27/11/2026: IPCA+ 2035 7,73% → 7,22%; KNCR11 +0,1%, KNIP11 +1,2%, HGLG11 +0,9%, KNRI11 +1,1% → §3
- Selic 10,50% (mai/2024) → 15,00% (jun/2025) → 13,75% (set/2026) → §3, A1
- lajes com desconto de até 28% sobre o VP (Bora Investir, abr/2026) → A3
- KNIP11: IPCA com ~2 meses de defasagem no resultado → A2

**7. Ligações**
- vem de: aula 2.2 A3 (como a Selic chega), aula 2.4 A2–A4 (juros e preço; o pós-fixado não balança), aula 6.4 A2 (os juros movem todo o tijolo), aula 1.4 A1 (taxa real), aula 3.10 A3 (real com real), aulas 7.6 A2, 7.7 A3, 7.9 A1, A4, 7.11 A2, A3, 7.12 A4
- vai para: aula 7.14 (separar mercado, provento e fundo numa queda), módulo 8 (qualidade de crédito e de imóvel), módulo 17 (misturar papel e tijolo numa carteira: só menção)
- confunde-se com: Selic × juro longo; renda × cota; protege da inflação × protege dos juros

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar por que a Selic mexe na renda do CDI+ e o juro longo real mexe na cota do IPCA+ e do tijolo (§2, A4)
- **O2** calcular a renda de um CRI CDI+ no ciclo e o encolhimento do prêmio quando o CDI cai (A1)
- **O3** explicar o comportamento do papel IPCA+ (renda com a inflação, cota com o juro real) e calcular o efeito da marcação (A2)
- **O4** explicar e calcular o efeito do juro real sobre o valor do tijolo pelo cap rate exigido (A3)
- **O5** montar o quadro dos cenários e ler um dia real de juros (§3, A4)
- **O6** refutar as crenças erradas sobre papel, tijolo e juros com os casos de 2026 (A5)
- **O7** conferir a explicação e as contas de uma IA sobre o ciclo (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique com suas palavras por que "os juros subiram" não diz, sozinho, o que acontece com um FII.
- *Gabarito:* há dois juros: a Selic, que mexe na renda do que é atrelado ao CDI, e o juro longo real, que mexe no preço das cotas. E há dois efeitos, na renda e na cota. É preciso saber qual juro mudou e de que tipo é o fundo.
- *Erro típico:* "juros sobem, todo FII cai", tratando renda e cota como uma coisa só.

**P2 · O1 · diferenciar · → §2, A4**
Qual a diferença entre a Selic e o juro longo real do Tesouro IPCA+? Dê um exemplo de dia em que eles não andaram juntos.
- *Gabarito:* a Selic é a taxa básica decidida pelo Copom a cada reunião; o juro longo real é a taxa acima da inflação que o mercado pede em prazos longos, todo dia. Em 26/10/2026, a Selic estava parada em 13,75% e o IPCA+ 2035 saltou de 6,76% para 8,02%.
- *Erro típico:* achar que o juro longo só muda quando o Copom se reúne.

**P3 · O2 · calcular · → A1**
Um CRI paga CDI + 3% ao ano. O CDI está em 11,9% e cai para 9,9%. Quanto o CRI rende antes e depois? O que acontece com a cota de um fundo cheio de CRIs assim?
- *Gabarito:* 14,9% → 12,9% ao ano; o spread de 3 pontos fica. A cota quase não se mexe, porque a renda se ajusta ao CDI (como o Tesouro Selic, aula 2.4 A3).
- *Erro típico:* dizer que a cota sobe "porque os juros caíram", como num prefixado.

**P4 · O2 · calcular · → A1**
Um FII de papel CDI+ tem prêmio de 2,4 pontos sobre o CDI líquido. O CDI cai 3 pontos. Qual o prêmio aproximado depois, com o mesmo spread e o mesmo preço?
- *Gabarito:* o rendimento isento cai ~3 pontos; o CDI líquido cai 3 × 0,85 = 2,55. O prêmio encolhe ~0,45 ponto: ~1,95 ponto.
- *Erro típico:* "continua 2,4, porque os dois caem 3 pontos", esquecendo que a régua é líquida de imposto.

**P5 · O3 · explicar · → A2**
Num ano de inflação baixa, por que um FII de papel IPCA+ pode cortar o provento mesmo com a Selic alta?
- *Gabarito:* a renda dele segue a inflação, não a Selic. Inflação baixa = menos correção entrando no resultado (com atraso de uns dois meses, no caso do KNIP11). A Selic alta não aumenta essa renda.
- *Erro típico:* "Selic alta é bom para todo fundo de papel".

**P6 · O3 · calcular · → A2; aula 7.9 A4**
A carteira de CRIs IPCA+ de um fundo tem duration de 5 anos. A taxa de marcação dela sobe 0,6 ponto. Quanto, mais ou menos, cai o valor dos créditos? E o provento do mês?
- *Gabarito:* ≈ 5 × 0,6 = 3% de queda no valor (e no VP). O provento não muda por isso: vem do que os devedores pagam.
- *Erro típico:* achar que o provento cai 3% junto com o VP.

**P7 · O4 · calcular · → A3**
Um imóvel gera NOI de R$ 12 milhões por ano. O mercado exigia cap rate de 7,5% e passa a exigir 8,5%. Qual o valor antes e depois, e a variação?
- *Gabarito:* 12 ÷ 0,075 = R$ 160 milhões; 12 ÷ 0,085 ≈ R$ 141,2 milhões; ≈ −11,8%, com o mesmo aluguel.
- *Erro típico:* achar que o valor só cai se o aluguel cair.

**P8 · O4 · explicar · → A3**
Por que o tijolo "sofre duas vezes" quando os juros sobem, num fundo com dívida atrelada ao CDI?
- *Gabarito:* o juro real mais alto faz o comprador exigir cap rate maior, e o valor dos imóveis cai; e a Selic mais alta encarece a parcela da dívida em CDI, que sai antes do provento (aula 7.12 A4).
- *Erro típico:* "o aluguel é corrigido, então juros não afetam o tijolo".

**P9 · O5 · decidir · → A4**
Você estuda três fundos: papel CDI+, papel IPCA+ e tijolo. O cenário que preocupa é "corte forte da Selic, com juros longos parados". Em qual deles a **renda** é mais afetada, e em qual a **cota**?
- *Gabarito:* a renda mais afetada é a do papel CDI+ (cai com o CDI). Com juros longos parados, a cota de nenhum dos três tem motivo de juros para mudar muito: a do CDI+ quase não balança, e as do IPCA+ e do tijolo dependem do juro longo, que ficou parado.
- *Erro típico:* responder "o tijolo sobe muito" com base na Selic, sem olhar o juro longo.

**P10 · O5 · interpretar · → §3, A4**
Num dia, sem reunião do Copom, o Tesouro IPCA+ longo cai 0,4 ponto. Um FII de papel CDI+ varia +0,1%, um de papel IPCA+ +1,6% e um de tijolo +1,3%. O que esses números dizem?
- *Gabarito:* é o juro longo real agindo: o IPCA+ e o tijolo sobem com a régua mais baixa, e o CDI+ quase não se mexe, porque a renda dele já se ajusta. Bate com o quadro da aula. Não diz nada sobre melhora de algum fundo em particular.
- *Erro típico:* concluir que o fundo IPCA+ "melhorou os fundamentos".

**P11 · O5 · decidir · → A4**
Um colega montou o quadro dos cenários e escreveu "papel IPCA+: renda sobe quando a Selic sobe". Você aceita?
- *Gabarito:* não. A renda do papel IPCA+ segue a inflação. A Selic pode até influenciar a inflação com o tempo, mas o quadro da aula separa: renda do IPCA+ segue o IPCA; a cota segue o juro longo real.
- *Erro típico:* aceitar porque "papel é tudo juros".

**P12 · O6 · refutar · → A5, §3**
"Fundo de papel é renda fixa disfarçada: não sofre com juros." Responda com um caso real.
- *Gabarito:* depende do indexador. Em 26/10/2026, com o IPCA+ 2035 saltando 1,26 ponto, o KNIP11 (papel IPCA+) caiu 6,1% num dia. O KNCR11 (papel CDI+) caiu só 1,2%.
- *Erro típico:* responder só com o fundo CDI+ e concordar.

**P13 · O6 · refutar · → A5, A3**
"Com a Selic caindo, todo fundo imobiliário fica melhor." O que está errado?
- *Gabarito:* para a cota do IPCA+ e do tijolo, juros longos em queda ajudam; mas a renda do papel CDI+ cai na mesma proporção do CDI, e o prêmio encolhe. E a valorização do tijolo depende de a economia crescer.
- *Erro típico:* esquecer o lado da renda do CDI+.

**P14 · O7 · interpretar · → IA1**
A IA respondeu: "Com a Selic caindo, os FIIs de papel IPCA+ pagam menos, porque recebem juros menores." O que ela errou?
- *Gabarito:* misturou indexadores: a renda do IPCA+ segue a inflação, não a Selic. Quem paga menos com a Selic caindo é o papel CDI+.
- *Erro típico:* aceitar porque "papel recebe juros".

**P15 · O7 · calcular · → IA2, A1**
A IA disse: "O CDI caiu 1,5 ponto; o prêmio do seu fundo CDI+ sobre o CDI líquido continua igual." Confira.
- *Gabarito:* o rendimento isento cai ~1,5; o CDI líquido cai 1,5 × 0,85 ≈ 1,28. O prêmio encolhe ~0,22 ponto. A IA esqueceu o imposto da régua.
- *Erro típico:* aceitar porque "os dois caíram 1,5".

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5, P6 · O4: P7, P8 · O5: P9, P10, P11 · O6: P12, P13 · O7: P14, P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** Selic × juro longo em §2 e A4 (caso de 26/10 em §3); CDI+ e prêmio em A1 (régua líquida na aula 3.10, encolhimento já visto na aula 7.7 A3); IPCA+, defasagem e marcação em A2 (duration na aula 7.9 A4); cap rate exigido e dívida em A3 (aula 7.11 A2, aula 7.12 A4); quadro e leitura de um dia em A4 e §3; crenças em A5; IA1 e IA2 no §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta. A combinação de papel e tijolo numa carteira não é cobrada (módulo 17).
- **Contagem por tipo:** explicar 3 · calcular 5 · achar 0 (o "como fazer" é cobrado no exercício: indexador na composição, taxa do dia) · diferenciar 1 · decidir 2 · refutar 2 · interpretar 2. **Total: 15.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 15 perguntas, todas novas (a antiga v0 9.4 não tinha banco). Fatos conferidos com a página aberta (lidos 2026-12-15): série SGS 432 do BCB (meta Selic 2024–2026); matéria do Bora Investir de 21/04/2026 sobre papel × tijolo no ciclo; preços de 26/10 e 27/11/2026 (B3 COTAHIST) e taxas do Tesouro IPCA+ 2035 (Tesouro Transparente), pela skill `investimentos-cotacao-x-eventos`. [análise]: encolhimento do prêmio (`10` §3); "a cota segue o juro longo, a renda do CDI+ segue a Selic". [não verificado]: prazo de repasse da Selic à renda do CDI+ (depende de cada contrato). Não entrou: "em 2025 o papel bateu o tijolo" (`02` §9, fonte T4 sem número conferido) e o esqueleto de carteira de `02` §9 (estratégia → módulo 17).
