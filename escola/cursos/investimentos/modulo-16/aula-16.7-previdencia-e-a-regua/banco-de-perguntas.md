# Banco de perguntas — Aula 16.7 — Previdência × a régua: a mesma conta

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 3.10 A1` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula. Todas as contas usam as hipóteses da A1 (rendimento bruto 12,67% ao ano, IPCA 4,82%, custódia 0,2%), salvo quando a pergunta diz outra coisa.

## Mapa do assunto

Comparado com a linha 16.7 da GRADE ("comparar previdência com a régua, líquido e no mesmo prazo"; pré-requisitos 16.4, 16.3, 3.10; "a escrever") e com o Programa Detalhado ANBIMA C-Pro I v1.2, itens 3.3 (vantagens: diferimento, redução de impostos) e 3.10–3.11 (taxas, portabilidade).

**1. Conceitos**
- as três condições da régua: líquido, mesmo prazo, real com real → §2
- hipótese comum (rendimento bruto igual) → §2, A1
- taxa de empate; sensibilidade → A4
- restituição reinvestida → A3

**2. Números e contas**
- Tesouro: P × (1 + r − custódia)^N; IR 15% sobre o ganho → A2
- VGBL: P × (1 + r − adm)^N; IR 10% sobre o ganho (regressivo > 10 anos) → A2
- fundo comum: come-cotas de 15% a cada seis meses → A2
- PGBL: IR sobre o total + restituição reinvestida → A3
- em reais de hoje: ÷ (1 + IPCA)^N → A2
- empate ≈ 0,55% (15 anos); 0,64% (10); 0,49% (20); 0,44% (25) → A4

**3. Como fazer**
- os seis passos do método → A5
- rodar a conta com a taxa do próprio plano → §5, A4

**4. Julgamento**
- plano × fundo comum: ganha (sem come-cotas, alíquota menor) → §3
- plano × régua: depende da taxa e do prazo → §3, A4
- prazo curto: plano perde até do fundo → A2
- taxa de empate cai com o prazo [análise] → A4

**5. Crenças erradas (e o caso que refuta)**
- "previdência é sempre melhor por causa do imposto" → 1% perde da régua (A5)
- "previdência é sempre pior que o Tesouro" → taxa baixa, PGBL com restituição (A5)
- "o PGBL rende 27,5% a mais" → adiamento (A3, A5)
- "dá para comparar rentabilidade bruta" → só líquido, real, mesmo prazo (A5)

**6. Casos reais**
- régua de 15/12/2026: IPCA+ ≈ 7,49% real, IPCA 4,82% → §3

**7. Ligações**
- vem de: aula 3.10 (a régua, → aula 3.10 §2, A1), aula 16.4 (custos e sem come-cotas, → aula 16.4 A1, A2, A3), aula 16.3 (tabelas, → aula 16.3 §2, A1), aula 16.2 (dedução, → aula 16.2 A1)
- vai para: 17.21 (previdência como peça da carteira; só menção)
- confunde-se com: rentabilidade bruta × líquida; nominal × real; dedução × ganho

**Lacunas encontradas e o que foi feito:** a conta supõe rendimento bruto igual entre o fundo do plano e o título, o que não é garantido; a aula diz isso na tela e na narração. A restituição chega "um ano depois" é simplificação marcada [exemplo].

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar as condições de uma comparação justa e as hipóteses comuns (§2, A1)
- **O2** calcular o valor líquido e real de cada caminho (A2)
- **O3** interpretar o resultado: plano × fundo × régua, e o efeito do prazo (§3, A2)
- **O4** calcular e julgar o PGBL com e sem restituição reinvestida (A3)
- **O5** usar a sensibilidade (taxa de empate, carregamento) para decidir (§5, A4)
- **O6** aplicar o método e refutar as crenças erradas (A5)
- **O7** conferir uma comparação feita por IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2, A1**
Por que a aula supõe o mesmo rendimento bruto para o Tesouro, o plano e o fundo?
- *Gabarito:* para isolar o efeito das diferenças que se quer medir (custos e imposto); muda-se uma coisa de cada vez.
- *Erro típico:* "porque todos rendem igual".

**P2 · O1 · achar · → §2**
Quais as três condições para a comparação com a régua valer, e de que aula elas vêm?
- *Gabarito:* líquido de imposto, no mesmo prazo e real com real; aula 3.10.
- *Erro típico:* esquecer o prazo.

**P3 · O2 · calcular · → A2**
R$ 30.000 por 12 anos, com as hipóteses da aula. Quanto sobra no Tesouro (custódia 0,2%, IR 15%) e num VGBL com taxa de 0,7% (IR 10%)?
- *Gabarito:* Tesouro ≈ **R$ 108.979**; VGBL ≈ **R$ 107.865**. O VGBL fica um pouco abaixo.
- *Erro típico:* aplicar 15% ao VGBL.

**P4 · O2 · calcular · → A2**
Traga o valor do Tesouro da pergunta anterior para reais de hoje.
- *Gabarito:* 1,0482^12 ≈ 1,759; 108.979 ÷ 1,759 ≈ **R$ 61.945**.
- *Erro típico:* subtrair 12 × 4,82%.

**P5 · O3 · explicar · → §3, A2**
Por que o fundo comum fica bem atrás do VGBL, com a mesma taxa?
- *Gabarito:* o come-cotas leva 15% do ganho a cada seis meses, e o que sai deixa de render; o VGBL não tem come-cotas e paga 10% no fim.
- *Erro típico:* "o fundo tem taxa maior".

**P6 · O3 · decidir · → A2**
Alguém vai precisar do dinheiro em 3 anos e quer usar um VGBL com 1% de taxa "para pagar menos imposto". O que a conta mostra?
- *Gabarito:* em 3 anos, no regressivo, o imposto é de 35%; R$ 10 mil virariam ≈ R$ 12.552 no VGBL contra ≈ R$ 13.593 no Tesouro (IR 15%); previdência é para prazo longo.
- *Erro típico:* "previdência sempre paga menos imposto".

**P7 · O4 · calcular · → A3**
PGBL de R$ 15.000, taxa 0,5%, 20 anos, declarante completo na alíquota de 27,5%. Quanto sobra só do PGBL, e quanto rende a restituição reinvestida num VGBL por 19 anos?
- *Gabarito:* PGBL ≈ **R$ 134.260** (IR de 10% sobre o total); restituição de R$ 4.125 → ≈ **R$ 33.328**; total ≈ R$ 167.588, contra ≈ R$ 135.761 do VGBL e ≈ R$ 136.009 do Tesouro.
- *Erro típico:* aplicar o IR só sobre o ganho no PGBL.

**P8 · O4 · decidir · → A3**
O mesmo contribuinte usa a restituição para viajar. O PGBL ainda vale a pena contra um VGBL igual?
- *Gabarito:* não, no dinheiro: sem reinvestir a restituição, o PGBL paga IR sobre o total e fica abaixo do VGBL (≈ R$ 134.260 × R$ 135.761).
- *Erro típico:* "a restituição já foi o ganho".

**P9 · O4 · refutar · → A3, A5**
"O PGBL rende 27,5% a mais, porque eu recebo isso de volta." Responda.
- *Gabarito:* a dedução adia o imposto; no resgate, o IR incide sobre o total; o ganho é o rendimento do imposto adiado, e só se a restituição for reinvestida e a pessoa estiver na declaração completa.
- *Erro típico:* aceitar.

**P10 · O5 · interpretar · → A4**
Na tabela da A4, a taxa de empate é ≈ 0,64% em 10 anos e ≈ 0,44% em 25 anos. Por que ela cai com o prazo?
- *Gabarito:* a taxa de administração cobra todo ano e se acumula; o imposto menor é ganho uma vez, no fim; quanto mais anos, mais pesa a taxa.
- *Erro típico:* "o imposto sobe com o prazo".

**P11 · O5 · decidir · → A4, §5**
Dois VGBL para 15 anos: A cobra 0,5% e nenhum carregamento; B cobra 0,5% e 3% de carregamento na entrada. Qual escolher, e quanto custa o carregamento em R$ 10 mil?
- *Gabarito:* A; sobra ≈ R$ 51.403 em A e ≈ R$ 49.860 em B: o carregamento custa ≈ R$ 1.540 e deixa B abaixo do Tesouro (R$ 51.048).
- *Erro típico:* "carregamento é só 3%, não importa".

**P12 · O5 · decidir · → A4**
Um plano cobra 1,2% de taxa para 20 anos. O que a conta diz e o que você faria?
- *Gabarito:* está muito acima do empate (≈ 0,49% em 20 anos): perde da régua; procurar plano mais barato (portabilidade, aula 16.4) ou usar o Tesouro, salvo se outra vantagem (restituição reinvestida, sucessão) compensar.
- *Erro típico:* "abaixo de 1,5% está bom".

**P13 · O6 · refutar · → A5**
"Previdência é sempre melhor por causa do imposto." Responda com a aula.
- *Gabarito:* com 1% de taxa, perdeu da régua em 15 anos; em 5 anos, perdeu até do fundo comum; depende da taxa e do prazo.
- *Erro típico:* aceitar.

**P14 · O6 · refutar · → A4, A5**
"Previdência é sempre pior que o Tesouro." Responda.
- *Gabarito:* com taxa abaixo do empate e prazo longo, ou com a restituição do PGBL reinvestida, ela ganha da régua na mesma conta.
- *Erro típico:* aceitar.

**P15 · O6 · diferenciar · → A5, §2**
Qual a diferença entre comparar a rentabilidade bruta do fundo do plano com a do Tesouro e fazer a conta da aula?
- *Gabarito:* a bruta ignora taxa, carregamento, imposto e inflação; a da aula é líquida, real e no mesmo prazo.
- *Erro típico:* "a bruta basta, o imposto é igual".

**P16 · O7 · refutar · → IA1, IA2, A2, A4**
A IA comparou R$ 20 mil por 20 anos e escreveu: "o fundo comum e o VGBL, com 0,8% de taxa, deixam o mesmo valor, pois ambos pagam 15%; e qualquer taxa abaixo de 1% empata com o Tesouro". Corrija.
- *Gabarito:* o fundo tem come-cotas e o VGBL regressivo longo paga 10% no fim (≈ R$ 135.727 × ≈ R$ 171.678); o empate em 20 anos fica em ≈ 0,49%, não 1%.
- *Erro típico:* aceitar.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5, P6 · O4: P7, P8, P9 · O5: P10, P11, P12 · O6: P13, P14, P15 · O7: P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** condições e hipóteses em §2 e A1; contas, reais de hoje e prazo curto em A2; plano × fundo em §3; PGBL e restituição em A3; empate, prazo e carregamento em A4; método e crenças em A5; IA1 e IA2. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 2 · calcular 3 · achar 1 · diferenciar 1 · decidir 4 · refutar 4 · interpretar 1. **Total: 16.**
- **Teste da aula:** perguntas próprias (por que ganha/perde; taxa de 0,4%; declaração simplificada).

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Escrita do zero (GRADE: "a escrever"). Contas conferidas por script (hipóteses da A1). Marcados [exemplo]: todas as contas; [análise]: "a taxa de empate cai com o prazo" (conta nossa, com explicação) e a recomendação de rodar a conta com o próprio plano.
