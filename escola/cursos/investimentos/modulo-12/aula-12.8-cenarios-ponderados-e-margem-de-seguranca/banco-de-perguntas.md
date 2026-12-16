# Banco de perguntas — Aula 12.8 — Cenários ponderados e margem de segurança

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 12.7 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 12.8 da GRADE ("combinar 3 cenários com probabilidades e ligar narrativa a números"; cobre CFA · AF6; conteúdo de `09` AF6 e `07` §4), com `05` §1 (margem de segurança), a carta de 1992 de Buffett, o DCF da 12.7 e as aulas 9.2, 9.4 e 9.5. Sem seção do caderno destinada.

**1. Conceitos**
- cenário = narrativa + números; pessimista, base, otimista → §2, A1
- alavancas do modelo (crescimento, duração, ROIC, taxa) → A1
- valor esperado; assimetria → §2, A2
- margem de segurança e preço máximo → §2, A3
- cenário que o preço compra → A4
- sensibilidade ≠ cenário → A1

**2. Números e contas**
- valor esperado = Σ p × valor → §3, A2
- preço máximo = valor × (1 − margem) → §3, A3
- tabela taxa × crescimento e leitura da célula do preço → A4
- reponderação após fato novo → A5

**3. Como fazer**
- escrever a narrativa, testar (possível, plausível, provável) e traduzir em alavancas → A1 (aula 9.2 A1)
- escolher e registrar os pesos → A2
- escolher a margem pela largura da faixa; comparar com o pessimista → A3
- montar o DCF reverso em tabela → A4 (aula 12.7 A5)
- registrar a atualização sem apagar o original → A5 (aula 9.5 A3)

**4. Julgamento**
- probabilidades são subjetivas; margem pode deixar você de fora → §4
- escrever o pessimista primeiro → §5
- quando o preço não cabe, desconfiar primeiro das premissas (taxa) → A4
- margem maior para negócio mais incerto → A3

**5. Crenças erradas (e o caso que refuta)**
- "o valor esperado é o cenário mais provável" → R$ 18,72 não é nenhum cenário (A2, A5)
- "margem de segurança é pessimismo" → é seguro contra o próprio erro (A3, A5)
- "se meu valor está longe do preço, o mercado está errado" → WEG: com 12% e 18% por 10 anos, o preço cabe (A4, A5)
- "cenário = base ± 10%" → isso é sensibilidade (A1)

**6. Casos reais**
- WEG: 12,07 / 17,06 / 28,70; pesos 25/50/25 → 18,72; margem 30% → 13,11; preço 47,40; 12% × 18% → 46,39; 13% × 22% → 49,65 → §3, A1–A4
- receita 2020–2025 ≈ 18,5% a.a. (CVM) → A1
- lucro de 12 meses até set/2026 R$ 6,27 bi → reponderação 30/50/20 → 17,89 → A5
- Buffett 1992 → §2

**7. Ligações**
- vem de: 12.7 (DCF, sensibilidade, reverso), 12.6 (taxa, caminho em dólar), 12.3 (ROIC × custo de capital), 12.1 (o que o preço embute), 9.2 (narrativa, dois métodos, margem, cenários), 9.4 (pré-mortem), 9.5 (vereditos)
- vai para: 12.9 (a tese e o relatório da empresa); módulo 17 (estratégias, só menção)
- confunde-se com: cenário × sensibilidade; valor esperado × cenário base; preço máximo × preço-alvo

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar cenário, valor esperado e margem de segurança e para que servem (§2)
- **O2** construir três cenários com narrativa e alavancas e testá-los (A1)
- **O3** calcular valor esperado e preço máximo (§3, A2, A3)
- **O4** descobrir e interpretar que cenário o preço de hoje compra (A4)
- **O5** atualizar os cenários com fato novo e registrar (A5)
- **O6** refutar as crenças erradas (A2, A3, A5)
- **O7** conferir cenários e tabelas feitos por IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que três cenários informam mais que um único valor de DCF.
- *Gabarito:* um valor vem de uma só história; os cenários mostram a faixa de resultados possíveis e a assimetria, ou seja, o tamanho da incerteza.
- *Erro típico:* "porque a média de três é mais precisa".

**P2 · O2 · diferenciar · → A1**
Qual a diferença entre análise de sensibilidade e análise de cenários? Dê um exemplo de cada.
- *Gabarito:* sensibilidade mexe uma premissa por vez (ex.: taxa 13/15/17%); cenário muda a história inteira, mexendo várias alavancas de forma coerente (ex.: "concorrência chega": crescimento menor e ROIC caindo ao custo do capital).
- *Erro típico:* dizer que são a mesma coisa com nomes diferentes.

**P3 · O2 · decidir · → A1**
Uma narrativa otimista diz: "a empresa dobra a participação de mercado em 3 anos num setor que não cresce". Aplique o teste possível, plausível, provável.
- *Gabarito:* possível (não viola nenhuma lei); plausível só se houver um motivo concreto (produto, preço, concorrente saindo); provável exige evidência de que já está acontecendo; sem isso, não serve como otimista realista.
- *Erro típico:* aceitar por ser "otimista mesmo".

**P4 · O3 · calcular · → A2**
Cenários de R$ 15, R$ 24 e R$ 40, com pesos 25%, 55% e 20%. Calcule o valor esperado.
- *Gabarito:* 3,75 + 13,20 + 8,00 = **R$ 24,95**.
- *Erro típico:* fazer a média simples (R$ 26,33).

**P5 · O3 · calcular · → A3**
Valor esperado de R$ 64. Qual o preço máximo com margem de 20%? E de 35%?
- *Gabarito:* 64 × 0,80 = **R$ 51,20**; 64 × 0,65 = **R$ 41,60**.
- *Erro típico:* dividir por 1,20 (R$ 53,33).

**P6 · O3 · interpretar · → A2**
Cenários: pessimista R$ 30, base R$ 36, otimista R$ 60. O que a assimetria diz sobre o valor esperado em relação ao base?
- *Gabarito:* o lado bom (+24) é maior que o ruim (−6); com pesos razoáveis, o valor esperado fica acima do base; é bom saber disso antes de escolher os pesos.
- *Erro típico:* "o valor esperado é sempre o base".

**P7 · O3 · decidir · → A3**
Duas empresas: A tem cenários de R$ 48 a R$ 55; B, de R$ 20 a R$ 90. Você usaria a mesma margem de segurança para as duas? Por quê?
- *Gabarito:* não: B é muito mais incerta, pede margem maior; A, com faixa estreita, aceita margem menor.
- *Erro típico:* "sim, a margem é uma regra fixa".

**P8 · O4 · interpretar · → A4**
Numa tabela taxa × crescimento, o preço de hoje cai na célula "11% e 20% ao ano por 10 anos". Seus cenários usam 14%. O que você conclui e o que investiga?
- *Gabarito:* o preço exige taxa menor e crescimento alto por muito tempo; investigar se 11% se justifica (risco, moeda da receita, beta) e se 20% por 10 anos é provável; só depois julgar.
- *Erro típico:* "o mercado está errado; a ação está cara".

**P9 · O4 · calcular · → A4**
Na tabela da aula, com taxa de 13%, qual crescimento por 10 anos faz o valor passar de R$ 47,40? E com 15%, algum crescimento da tabela chega lá?
- *Gabarito:* a 13%, entre 18% (R$ 38,88) e 22% (R$ 49,65): perto de 22%; a 15%, nenhum: o máximo da tabela é R$ 35,83.
- *Erro típico:* ler a linha errada ou achar que 18% a 13% basta.

**P10 · O5 · achar · → A1, A5**
Onde você encontra (a) o crescimento passado que apoia um cenário otimista do tipo "repete a década" e (b) o fato novo que leva a mudar os pesos?
- *Gabarito:* (a) a receita de cada ano nas DFPs da CVM (dados abertos), para calcular o crescimento anual composto, como os ≈ 18,5% da WEG em 2020–2025; (b) o ITR mais recente (lucro de 12 meses) e os fatos relevantes e comunicados da empresa na CVM.
- *Erro típico:* tirar o crescimento passado de manchete ou de site de terceiros sem conferir o arquivo.

**P11 · O5 · decidir · → A5**
Saiu um resultado trimestral fraco. Seu colega reescreve o cenário base para manter o valor esperado igual. O que está errado e o que você faria?
- *Gabarito:* reescrever para manter o número é autoengano; mantenha os cenários originais, mude os pesos (ou o cenário, se a história mudou) e registre a data e o motivo.
- *Erro típico:* achar razoável "para não mexer na tese".

**P12 · O5 · calcular · → A5**
Cenários R$ 10, R$ 16, R$ 26 com pesos 20/60/20. Um fato novo leva você a 35/50/15. Qual era e qual fica o valor esperado?
- *Gabarito:* antes: 2 + 9,6 + 5,2 = **R$ 16,80**; depois: 3,5 + 8 + 3,9 = **R$ 15,40**.
- *Erro típico:* esquecer de conferir que os pesos somam 100%.

**P13 · O6 · refutar · → A2, A5**
"O valor esperado da minha análise é R$ 18,72, então é isso que a ação vai valer." Responda.
- *Gabarito:* o valor esperado é uma média ponderada; nenhum cenário dá exatamente esse número; o que se sabe é a faixa (ex.: 12 a 29) e as probabilidades que você atribuiu.
- *Erro típico:* aceitar.

**P14 · O6 · refutar · → A3, A5**
"Margem de segurança é coisa de pessimista; empresa boa não precisa." Responda.
- *Gabarito:* a margem protege contra o erro de quem avalia, que existe em qualquer empresa; Buffett chamou o princípio de pedra fundamental; numa empresa boa, o erro mais comum é pagar caro demais pela qualidade.
- *Erro típico:* responder só que "toda empresa tem risco", sem falar do erro da avaliação.

**P15 · O7 · refutar · → IA2**
A planilha feita pela IA para a tabela taxa × crescimento dá valores muito maiores que os da aula. Que dois erros você procura primeiro?
- *Gabarito:* reinvestimento esquecido (FCFF = NOPAT inteiro) e perpetuidade com crescimento ≥ taxa (ou valor terminal mal descontado); conferir uma célula à mão com o modelo da 12.7.
- *Erro típico:* aceitar porque "a planilha calculou".

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3 · O3: P4, P5, P6, P7 · O4: P8, P9 · O5: P10, P11, P12 · O6: P13, P14 · O7: P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** conceito em §2; narrativa, teste e sensibilidade × cenário em A1; valor esperado e assimetria em A2; margem e preço máximo em A3; tabela e "desconfiar das premissas" em A4; crescimento passado da receita em A1; atualização e crenças em A5; IA2.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 1 · calcular 4 · achar 1 · diferenciar 1 · decidir 3 · refutar 3 · interpretar 2. **Total: 15.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 15 perguntas. Fatos conferidos com a página aberta (lidos 2026-12-15): carta de 1992 de Buffett (margem de segurança, "cornerstone"); DFP 2021 e 2025 e ITR 2026 da WEG (CVM, dados abertos); release 4T25 da WEG. Cenários, pesos, valores e tabela: [análise], nossos, com o modelo da aula 12.7.
