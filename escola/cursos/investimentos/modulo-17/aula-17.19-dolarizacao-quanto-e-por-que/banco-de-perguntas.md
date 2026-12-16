# Banco de perguntas — Aula 17.19 — Dolarização: quanto e por quê

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 13.1 A1` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 17.19 da GRADE ("explicar por que dolarizar parte da carteira e calcular o efeito de 20% dolarizado numa queda do real"; CGA; v0 14.3; Lacuna L9), com `08` §2 e `00`, com a PTAX do BCB e a carteira histórica do módulo (2025–2026), e com as aulas 13.1, 13.2, 13.3, 17.3, 17.9, 17.11 e 17.18.

**1. Conceitos**
- dolarizar = parte do patrimônio em ativos que acompanham o dólar → §2
- os três motivos e por que não tudo → §2, §4
- dólar "puro" × ativo em dólar → A3

**2. Números e contas**
- converter "real perde x" em variação do dólar → A1; aula 13.1 A1
- efeito da fatia em reais e em dólares → §3, A1
- piso (gastos ÷ patrimônio) e teto (dor ÷ queda do dólar) → A2
- custo de juros por ano → A4; aula 13.1 A2

**3. Como fazer**
- escolher o número entre o piso e o teto, com os três ajustes → A2
- transformar a fatia em peso-alvo com faixa → A2; aula 17.9 A1
- escolher o caminho como composição → A3; aula 13.2 A5

**4. Julgamento**
- ETF com proteção cambial não dolariza → A3
- contrato futuro: ferramenta de despesa certa, não de carteira comum → A3
- decidir numa semana calma → §5

**5. Crenças erradas (e o caso que refuta)**
- "dólar sempre sobe" (2025 −11,4%) → A5, §3
- "ETF de ações americanas = dólar" → A5, A3
- "real −20% → minha fatia +20%" → A5, A1
- "hora de dolarizar é quando dispara" → A5, §5
- "dolarizar tudo é a proteção máxima" → A5, §4

**6. Casos reais**
- out/2026: dólar +4,64%, C1 −2,27% × C2 −0,88% → §3, A4
- fev/2025–nov/2026: dólar −4,80%, CDI +27,64%, C1 +29,1% × C2 +26,9% → §3, A4
- correlação BOVA11 × dólar −0,61 → §2
- novembro de 2026: −7,2% em 4 dias → §5; aula 13.1 §3

**7. Ligações**
- vem de: 17.18 (proteger contra o quê), 13.1 (câmbio), 13.2 (caminhos), 13.3 (hedge), 17.9 (pesos e faixas), 17.11 (C1 × C2)
- vai para: proteção com opção (próxima aula); rebalanceamento (bloco C)
- confunde-se com: especular com o câmbio; proteger com ETF que protege o câmbio

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar por que dolarizar uma parte, e por que não tudo (§2, §4)
- **O2** calcular o efeito de uma fatia em dólar numa queda e numa alta do real, em reais e em dólares (§3, A1)
- **O3** calcular o piso e o teto e decidir a fatia (A2)
- **O4** escolher o caminho como composição (A3)
- **O5** somar o custo da dolarização com dados reais (A4)
- **O6** refutar as crenças (A5)
- **O7** conferir as contas de dolarização feitas por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Dê os três motivos para dolarizar parte da carteira.
- *Gabarito:* gastos futuros em dólar; não depender de um país só (emprego, casa e investimentos sofrem juntos numa crise); o dólar costuma subir quando a bolsa daqui cai (correlação −0,61 em 2025–2026).
- *Erro típico:* "porque o dólar sobe no longo prazo".

**P2 · O1 · explicar · → §2, §4**
Por que não dolarizar tudo?
- *Gabarito:* o real também se valoriza (2025: dólar −11,4%); quem fica em dólar abre mão dos juros altos daqui; e as despesas são em reais, então tudo em dólar troca o risco do país pelo risco do câmbio contra as próprias despesas.
- *Erro típico:* "porque o dólar é caro hoje".

**P3 · O2 · calcular · → A1; aula 13.1 A1**
O real perde 30%. Quanto sobe o dólar? E uma fatia de 15% parada em dólar, quanto acrescenta à carteira em reais?
- *Gabarito:* d = 1 ÷ 0,70 − 1 = **+42,9%**; 15% × 42,9% = **+6,4%** na carteira.
- *Erro típico:* +30% no dólar e +4,5% na carteira.

**P4 · O2 · calcular · → A1**
Mesma situação (real −30%, fatia de 15%): qual a variação da carteira medida em dólares?
- *Gabarito:* 0,85 ÷ 1,429 + 0,15 − 1 = 0,595 + 0,15 − 1 ≈ **−25,5%** (sem fatia: −30%).
- *Erro típico:* achar que a fatia zera a perda em dólares.

**P5 · O2 · calcular · → §3, A1**
Carteira de R$ 700.000 com 20% em dólar parado. O real se valoriza 25%. Quanto a fatia perde, em reais e em % da carteira?
- *Gabarito:* dólar = 1 ÷ 1,25 − 1 = −20%; fatia R$ 140.000 × 20% = **−R$ 28.000**, **−4%** da carteira.
- *Erro típico:* usar −25% no dólar.

**P6 · O3 · calcular · → A2**
Uma família vai gastar US$ 30.000 em 6 anos (intercâmbio), com dólar a R$ 5,80, e tem R$ 1.200.000. Qual o piso da fatia em dólar?
- *Gabarito:* 30.000 × 5,80 = R$ 174.000 → 174.000 ÷ 1.200.000 = **14,5%**.
- *Erro típico:* 30.000 ÷ 1.200.000 = 2,5% (mistura dólar com real).

**P7 · O3 · decidir · → A2**
A mesma família aceita perder no máximo 2% da carteira num ano em que o dólar caia 20%. O teto cabe no piso? O que ela pode fazer?
- *Gabarito:* teto = 2% ÷ 20% = 10% < piso 14,5%: não cabe. Opções: aceitar mais dor (escrever), reduzir/adiar o gasto, ou cobrir o gasto mais perto da data (comprando o dólar aos poucos, ou com um contrato futuro casado com a despesa, aula 13.3 A2). É uma decisão escrita, não automática.
- *Erro típico:* escolher 14,5% sem perceber que fura o teto.

**P8 · O3 · decidir · → A2; aula 17.3 A1**
Uma pessoa vai dar a entrada de um apartamento em reais daqui a 2 anos. Esse dinheiro entra na conta da fatia em dólar?
- *Gabarito:* não: dinheiro com data marcada em reais fica na camada do meio, casado com a data, em reais; dolarizá-lo põe risco de câmbio numa despesa em reais.
- *Erro típico:* "dolariza para proteger".

**P9 · O4 · diferenciar · → A3**
Diferencie dólar "puro" de ativo em dólar, com os dados de 2025–2026.
- *Gabarito:* dólar puro só tem o risco do câmbio (desvio de 9,2% ao ano); um ETF de ações americanas tem o risco das ações mais o do câmbio (13,8% ao ano). Numa queda forte das ações lá fora, o ativo em dólar pode cair mesmo com o dólar subindo.
- *Erro típico:* "os dois são dólar".

**P10 · O4 · achar · → A3; aula 13.2 A3**
Onde você confere se um ETF internacional da B3 protege o câmbio, antes de usá-lo para dolarizar?
- *Gabarito:* no regulamento e no material do fundo (política de investimento: "com/sem hedge cambial"), na página do fundo na B3 ou do gestor, e no nome/índice de referência; se tiver proteção cambial, ele não dolariza.
- *Erro típico:* olhar só a rentabilidade passada.

**P11 · O4 · decidir · → A3**
Uma pessoa quer uma fatia de 10% em dólar, sem querer escolher empresas e sem abrir conta lá fora. Que caminhos servem, e qual não serve?
- *Gabarito:* servem: ETF internacional sem proteção cambial na B3 (um índice num código), ou um conjunto de BDRs (mais trabalho para diversificar). Não serve: ETF com proteção cambial (não dolariza). O contrato futuro de dólar não é caminho de carteira comum (margem, ajuste diário, rolagem).
- *Erro típico:* "qualquer ETF de fora serve".

**P12 · O5 · calcular · → A4; aula 13.1 A2**
Selic de 12%, juro lá fora de 3% [exemplo]. Quanto o dólar precisa subir num ano para a fatia empatar com o CDI? Numa fatia de R$ 250.000, quanto é isso em reais?
- *Gabarito:* 1,12 ÷ 1,03 − 1 ≈ **8,7%**; R$ 250.000 × 8,7% ≈ **R$ 21.800** por ano de juros certos trocados por câmbio.
- *Erro típico:* "o custo é zero se o dólar não cair".

**P13 · O5 · interpretar · → A4, §3**
De fev/2025 a nov/2026, o CDI rendeu 27,64% e o dólar caiu 4,80%; em outubro de 2026, C2 caiu 0,88% contra 2,27% de C1. O que esses dois números dizem juntos?
- *Gabarito:* a dolarização custou muito no período (o CDI rendeu ~34% a mais que o dólar parado) e protegeu no mês do susto (a fatia amorteceu a queda). É o padrão de um seguro: custa sempre um pouco, paga às vezes.
- *Erro típico:* olhar só um dos dois números e concluir "dolarizar é ruim" ou "é ótimo".

**P14 · O6 · refutar · → A5, §5**
"O dólar disparou 18% em um mês; agora é a hora de dolarizar." Responda com o caso de 2026.
- *Gabarito:* de 23/10 a 23/11/2026 a PTAX subiu 18,5% e, em 4 dias úteis, caiu 7,2%: quem dolarizou no pânico comprou perto do topo. A fatia se decide antes, numa semana calma, com piso e teto escritos.
- *Erro típico:* responder só "não dá para prever", sem caso.

**P15 · O7 · interpretar · → IA1**
A IA disse: "o real perdeu 25%, então o dólar subiu 25% e sua fatia de 15% acrescentou 3,75%". O que corrigir?
- *Gabarito:* o dólar sobe 1 ÷ 0,75 − 1 = 33,3%; a fatia acrescenta 15% × 33,3% = 5%. A armadilha da aula 13.1 A1.
- *Erro típico:* aceitar porque "a diferença é pequena".

**P16 · O7 · interpretar · → IA2**
A IA calculou o piso como "US$ 20.000 ÷ R$ 1.000.000 = 2%" e recomendou "um ETF de S&P 500". O que está errado?
- *Gabarito:* misturou moedas: o piso é 20.000 × 5,80 ÷ 1.000.000 = 11,6%; e recomendou produto pelo nome, quando o pedido era o método (piso, teto, custo).
- *Erro típico:* corrigir a conta e deixar a recomendação.

### Conferência nos dois sentidos (2026-12-16)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4, P5 · O3: P6, P7, P8 · O4: P9, P10, P11 · O5: P12, P13 · O6: P14 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** motivos e "não tudo" em §2/§4; conta em reais e em dólares em §3/A1 (aula 13.1 A1); piso, teto e ajustes em A2; caminhos, dólar puro e proteção cambial em A3 (aula 13.2 A3); custo e os 22 meses em A4 (aula 13.1 A2); crenças em A5 (caso de novembro em §5 e aula 13.1 §3); IA no §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 2 · calcular 5 · achar 1 · diferenciar 1 · decidir 3 · refutar 1 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-16 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. PTAX do BCB (série 1) e carteira histórica do módulo (B3, BCB); caminhos e imposto das aulas 13.2 e 13.3. [análise]/[exemplo]: piso, teto, faixa do Seu Jorge, custo de juros, contas de 20%.
