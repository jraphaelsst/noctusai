# Banco de perguntas — Aula 12.5 — Modelos de dividendos: Gordon, Bazin e Graham

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 7.8 A4` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 12.5 da GRADE ("calcular Gordon e criticar Bazin e Graham"; cobre C-Pro I 1.8.13 · AF6; fontes `05` §3 e §6 item 9), com a leitura do CFA "Discounted Dividend Valuation" (2026, citada em `05`), com a DVA da DFP 2025 da WEG e com as aulas 7.8 (perpetuidade e Bazin em FII) e 11.3 (proventos). Sem seção do caderno destinada.

**1. Conceitos**
- valor = soma dos dividendos futuros trazidos a valor presente → §2
- modelo de Gordon; D0 × D1; r e g; r > g → §2, A1
- crescimento implícito × crescimento sustentável → A2
- modelo em estágios; modelo H (só menção) → A3
- preço-teto de Bazin; número de Graham → A4, A5

**2. Números e contas**
- V0 = D1 ÷ (r − g), com D1 = D0 × (1 + g) → §2, A1
- tabela de sensibilidade r × g → A1
- g implícito = (r × P − D0) ÷ (P + D0) → A2
- g sustentável = retenção × ROE → A2
- dois estágios: VP dos dividendos + VP do Gordon no fim do estágio → A3
- valor por R$ 1 de dividendo quando g → r → A3
- Bazin = dividendo ÷ 6%; leitura 6% = r − g → A4
- Graham = √(22,5 × LPA × VPA) → A5

**3. Como fazer**
- tirar o D0 da DVA (JCP + dividendos) e dividir pelo número de ações → §3 (e exercício; aula 10.6 A3)
- bruto com bruto, líquido com líquido; nominal com nominal → A1

**4. Julgamento**
- Gordon serve para maduras, bancos e FIIs; não para crescimento rápido nem para quem não paga → §4, A3
- comparar g implícito com o crescimento nominal da economia → A2
- valor como faixa, não número → A1
- Bazin pune o reinvestimento → A4
- Graham ignora juros, ROE e crescimento; não vale para FII nem lucro negativo → A5

**5. Crenças erradas (e o caso que refuta)**
- "dividend yield alto é ação barata" → yield alto pode anunciar corte (A5)
- "Gordon dá o valor exato" → tabela de sensibilidade (A1, A5)
- "preço acima do teto é ação cara" → WEG: o teto supõe crescimento baixo (§3, A2, A4)
- "a WEG está cinco vezes cara" → as três contas supõem empresa madura (§3)

**6. Casos reais**
- WEG: proventos de R$ 3,82 bi sobre 2025 (R$ 0,91/ação, payout 60%), DY 1,9%; Gordon R$ 9,56; Bazin R$ 15,17; Graham R$ 11,91; g implícito 12,8%; g sustentável 12,9% → §3, A2, A4, A5

**7. Ligações**
- vem de: 12.1 (valor intrínseco, → aula 12.1 A1), 1.5 (valor presente e real com real, → aula 1.5 A1, A3), 7.8 (perpetuidade com crescimento e Bazin, → aula 7.8 A4), 11.3 (JCP e dividendos, imposto, → aula 11.3 A2, A3), 10.7 (ROE, → aula 10.7 A2), 12.4 (P/VP justificado, → aula 12.4 A2), 12.3 (custo de capital como estimativa, → aula 12.3 A1)
- vai para: 12.6 (o r calculado), 12.7 (estágios com fluxo de caixa), 12.8 (cenários), módulo 17 (carteira de renda com dividendos, só menção)
- confunde-se com: D0 × D1; dividend yield × retorno exigido; preço-teto × preço justo

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o modelo de Gordon e por que r precisa ser maior que g (§2)
- **O2** calcular o valor por Gordon e a tabela de sensibilidade (§2, A1)
- **O3** calcular o crescimento implícito e o sustentável e julgá-los contra a economia (A2)
- **O4** calcular um modelo de dois estágios e dizer quando Gordon serve (A3, §4)
- **O5** criticar Bazin e Graham dizendo o que cada um supõe (A4, A5)
- **O6** refutar as crenças erradas sobre dividendos e preços-teto (§3, A5)
- **O7** conferir contas e conclusões de modelos de dividendos feitas por IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, com suas palavras, por que o modelo de Gordon só funciona com o retorno exigido maior que o crescimento.
- *Gabarito:* o valor é D1 ÷ (r − g); se g se aproxima de r, o denominador vai a zero e o valor explode; com g ≥ r, a soma infinita dos dividendos não tem fim (ou dá negativo), o que não faz sentido.
- *Erro típico:* "porque a empresa não pode crescer".

**P2 · O2 · calcular · → §2, A1**
Uma empresa pagou R$ 0,80 no último ano; o dividendo cresce 6% e você exige 14%. Quanto vale pelo Gordon?
- *Gabarito:* D1 = 0,80 × 1,06 = 0,848; 0,848 ÷ 0,08 = **R$ 10,60**.
- *Erro típico:* 0,80 ÷ 0,08 = R$ 10,00 (usou o D0).

**P3 · O2 · interpretar · → A1**
Com D1 de R$ 3, a tabela dá R$ 30 (r 14%, g 4%) e R$ 37,50 (r 14%, g 6%). O que isso diz sobre usar Gordon para tomar decisões?
- *Gabarito:* dois pontos de crescimento mudam o valor em 25%; o resultado é uma faixa e depende das premissas; a decisão precisa olhar a faixa, não um número.
- *Erro típico:* escolher o número da célula do meio como "o valor".

**P4 · O2 · achar · → §3**
Para usar Gordon numa empresa, você precisa do D0 por ação. Em que demonstração da DFP você acha o total de JCP e dividendos sobre o lucro do ano, em que linha, e o que faz com ele?
- *Gabarito:* na DVA, em "remuneração de capitais próprios": juros sobre o capital próprio e dividendos; soma os dois e divide pelo número de ações (página da empresa na B3 ou composição do capital da DFP). Use o bruto com retorno exigido bruto (A1).
- *Erro típico:* pegar o dividendo de um só pagamento no site da corretora e tratá-lo como o do ano.

**P5 · O3 · calcular · → A2**
Uma ação custa R$ 50 e pagou R$ 2,00 no último ano. Você exige 13%. Qual o crescimento perpétuo implícito?
- *Gabarito:* (0,13 × 50 − 2,00) ÷ (50 + 2,00) = 4,50 ÷ 52 ≈ **8,7%** ao ano.
- *Erro típico:* 13% − 4% = 9% sem dizer que é aproximação, ou 13% + 4%.

**P6 · O3 · calcular · → A2**
Uma empresa paga 70% do lucro e tem ROE de 20%. Qual o crescimento sustentável?
- *Gabarito:* retenção = 30%; g = 0,30 × 20% = **6%** ao ano.
- *Erro típico:* 0,70 × 20% = 14% (usou o payout no lugar da retenção).

**P7 · O3 · decidir · → A2, A3**
O preço de uma ação embute crescimento perpétuo de 14% ao ano. A economia cresce uns 7% em termos nominais. O que você conclui e o que faz?
- *Gabarito:* 14% para sempre é impossível (a empresa ficaria maior que a economia); o preço só se sustenta se o crescimento alto durar alguns anos e depois cair; faz um modelo em estágios (ou o DCF) para ver quantos anos de crescimento alto o preço exige.
- *Erro típico:* "está cara, vendo" ou "se o mercado paga, está certo".

**P8 · O4 · calcular · → A3**
D0 = R$ 2,00; crescimento de 10% por 2 anos, depois 4% para sempre; r = 12%. Calcule o valor.
- *Gabarito:* D1 = 2,20 (VP 1,964); D2 = 2,42 (VP 1,929); valor no ano 2 = 2,42 × 1,04 ÷ 0,08 = 31,46 (VP 25,08); total ≈ **R$ 28,97**.
- *Erro típico:* aplicar o Gordon de 4% direto (2,08 ÷ 0,08 = R$ 26,00) ou esquecer de trazer o valor do ano 2 a hoje.

**P9 · O4 · diferenciar · → A3, §4**
Para qual destas o Gordon de um estágio serve melhor: um banco grande que paga metade do lucro e cresce com a economia, ou uma empresa de tecnologia que não paga dividendos e cresce 30% ao ano? Por quê?
- *Gabarito:* o banco: pagadora madura com crescimento estável; a de tecnologia não paga dividendos e cresce muito acima de qualquer r possível no longo prazo (precisa de estágios ou fluxo de caixa).
- *Erro típico:* usar Gordon na de tecnologia com g = 30%.

**P10 · O5 · calcular · → A4**
Uma ação paga R$ 2,40 por ano. Qual o preço-teto de Bazin e, se você exige 14%, que crescimento perpétuo essa regra supõe?
- *Gabarito:* 2,40 ÷ 0,06 = **R$ 40**; 6% = 14% − g → g = **8%** ao ano, para sempre.
- *Erro típico:* tratar R$ 40 como preço justo sem ver a premissa de crescimento.

**P11 · O5 · refutar · → A4**
"O Bazin é seguro: só compra o que paga bem." Duas empresas: A paga todo o lucro e não cresce; B paga 25% e reinveste o resto a ROE alto. Use a regra para mostrar o problema.
- *Gabarito:* com o mesmo lucro, A tem dividendo quatro vezes maior e "teto" quatro vezes maior; a regra premia quem distribui tudo e pune o reinvestimento que cria valor (B).
- *Erro típico:* concordar que dividendo alto é sinal de segurança.

**P12 · O5 · calcular · → A5**
LPA de R$ 3,00 e VPA de R$ 20,00. Qual o número de Graham? Cite dois casos em que ele não deve ser usado.
- *Gabarito:* √(22,5 × 3 × 20) = √1.350 ≈ **R$ 36,74**; não usar com lucro negativo, em fundo imobiliário, ou em empresa de crescimento/ROE alto (ignora juros, ROE e crescimento).
- *Erro típico:* esquecer a raiz (22,5 × 3 × 20 = 1.350).

**P13 · O6 · refutar · → A5**
"Essa ação tem dividend yield de 15%, é a mais barata do setor." Responda.
- *Gabarito:* yield alto pode ser o mercado esperando corte do dividendo (o preço caiu antes); é preciso ver se o provento se sustenta (lucro, payout, caixa); yield alto não é valor.
- *Erro típico:* aceitar.

**P14 · O6 · interpretar · → §3, A2**
Na WEG, Gordon (15%, 5%) dá R$ 9,56, Bazin R$ 15,17, Graham R$ 11,91, e o preço é R$ 47,40. O que esses números dizem e o que não dizem?
- *Gabarito:* dizem que o preço supõe muito mais crescimento do que as três contas (crescimento implícito ≈ 12,8%, perto do sustentável de 12,9%); não dizem que a ação está "cinco vezes cara": as contas supõem empresa madura; a pergunta é por quanto tempo esse crescimento dura.
- *Erro típico:* "está cara, as três fórmulas concordam".

**P15 · O7 · refutar · → IA1**
A IA calculou o Gordon de uma ação que pagou R$ 1,00, com g = 5% e r = 10%, e respondeu "R$ 20,00". O que está errado?
- *Gabarito:* usou o D0; D1 = 1,05; valor = 1,05 ÷ 0,05 = **R$ 21,00**.
- *Erro típico:* aceitar, porque a fórmula parece certa.

**P16 · O7 · decidir · → IA2**
A IA calculou certo o preço-teto de Bazin e o número de Graham e concluiu "a ação está 40% acima do preço justo: venda". O que você faz com essa resposta?
- *Gabarito:* guarda as contas e descarta a conclusão: são filtros que supõem crescimento baixo, não preço justo; e o curso ensina método, não recomendação; o próximo passo é ver o crescimento implícito (A2).
- *Erro típico:* aceitar porque as contas estão certas.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3, P4 · O3: P5, P6, P7 · O4: P8, P9 · O5: P10, P11, P12 · O6: P13, P14 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** Gordon e r > g em §2; caso WEG em §3; limites em §4; passo a passo, sensibilidade e bruto/líquido em A1; DVA como fonte do D0 em §3; g implícito e sustentável e a economia em A2; explosão e estágios em A3; Bazin e a premissa de crescimento em A4; Graham e crenças em A5; IA1 e IA2.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 1 · calcular 6 · achar 1 · diferenciar 1 · decidir 2 · refutar 3 · interpretar 2. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Fatos conferidos com a página aberta (lidos 2026-12-15): DVA, DRE e balanço da DFP 2025 da WEG (CVM Dados Abertos); Graham number (Wikipedia, T4: 22,5 = 15 × 1,5; fórmula derivada, não escrita por Graham). Contas de Gordon, Bazin, Graham, crescimentos e estágios: [análise], nossas.
