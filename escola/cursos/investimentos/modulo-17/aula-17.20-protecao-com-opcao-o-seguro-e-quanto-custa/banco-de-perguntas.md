# Banco de perguntas — Aula 17.20 — Proteção com opção: o seguro e quanto custa

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 13.3 A3` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 17.20 da GRADE ("proteger uma carteira com opção e dizer o custo por ano"; C-Pro I 1.9; v0 14.4), com os preços de puts de BOVA11 na B3 em 14/12/2026 (COTAHIST diário), com a carteira histórica do módulo e com as aulas 13.3, 17.3, 17.9 e 17.18.

**1. Conceitos**
- put de proteção como apólice: segurado, cobertura, franquia, prêmio, vigência → §2
- perda máxima com put → A1
- collar e trava de baixa → A4

**2. Números e contas**
- tabela no vencimento; perda máxima = (preço − strike + prêmio) × quantidade → A1
- custo por ano = prêmio ÷ preço × 365 ÷ dias → A2
- franquia em % e o custo por strike → A3
- teste com 22 meses (prêmios 7,5% × indenizações 3,2%) → §3

**3. Como fazer**
- escolher a franquia pela perda que se aceita → A3; aula 17.9 A3
- escolher o prazo, olhando a liquidez → A3
- escrever a data e o motivo → §5

**4. Julgamento**
- seguro permanente come o retorno → §3, A2
- o prêmio sobe quando o medo sobe → §4; aula 13.3 A4
- quando uma alternativa mais barata serve → A4

**5. Crenças erradas (e o caso que refuta)**
- "com put não perco nada" → A5, A1
- "seguro permanente é prudência" → A5, §3
- "put perto do preço é a melhor" → A5, A3
- "collar é de graça" → A5, A4
- "compro quando começar a cair" → A5, §4

**6. Casos reais**
- puts de BOVA11 em 14/12/2026 (B3): 140/150/155/160 jan; 150 fev/abr/dez-2027 → §2, A3
- out/2026: BOVA11 −10,15%; com o seguro mensal, −7,46% → §3

**7. Ligações**
- vem de: 13.3 (opções, prêmio, imposto), 17.18 (proteger contra a queda), 17.9 (perda máxima), 17.3 (reserva e camada do meio)
- vai para: previdência como peça da carteira; comparar composições num caso (bloco D)
- confunde-se com: comprar put como aposta na queda

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar a put de proteção como apólice (§2)
- **O2** montar a tabela no vencimento e calcular a perda máxima (A1)
- **O3** converter o prêmio em custo por ano e ler o teste de 22 meses (A2, §3)
- **O4** escolher strike e prazo como franquia e vigência, olhando a liquidez (A3)
- **O5** comparar alternativas mais baratas (A4)
- **O6** refutar as crenças (A5)
- **O7** conferir as contas de proteção feitas por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Na put de proteção, o que corresponde à franquia, à vigência e ao prêmio de um seguro de carro?
- *Gabarito:* franquia = distância do preço de hoje até o strike; vigência = o prazo até o vencimento; prêmio = o preço da opção. Batida menor que a franquia, o seguro não paga.
- *Erro típico:* tratar o strike como o valor da indenização.

**P2 · O2 · calcular · → A1**
2.000 cotas a R$ 80; put de strike 72 comprada a R$ 0,90. Qual a perda máxima até o vencimento, em reais e em %?
- *Gabarito:* (80 − 72 + 0,90) × 2.000 = **R$ 17.800**; sobre R$ 160.000 = **11,1%**.
- *Erro típico:* (80 − 72) × 2.000 = R$ 16.000, esquecendo o prêmio.

**P3 · O2 · calcular · → A1**
Na mesma posição, qual o resultado total se a cota terminar a R$ 60? E a R$ 90?
- *Gabarito:* a R$ 60: cotas −R$ 40.000; put (72 − 60) × 2.000 = +R$ 24.000; prêmio −R$ 1.800 → **−R$ 17.800**. A R$ 90: cotas +R$ 20.000; put 0; prêmio −R$ 1.800 → **+R$ 18.200**.
- *Erro típico:* somar o valor da put na alta.

**P4 · O3 · calcular · → A2**
Uma put custa R$ 1,20 com a cota a R$ 60 e vence em 90 dias. Qual o custo por ano, se renovada pelo mesmo preço?
- *Gabarito:* 1,20 ÷ 60 = 2% em 90 dias → 2% × 365 ÷ 90 ≈ **8,1% ao ano**.
- *Erro típico:* responder 2% "porque é o preço".

**P5 · O3 · interpretar · → §3**
No teste com os 22 meses, o seguro mensal custou 7,5% em prêmios e pagou 3,2%; o BOVA11 foi de +43,1% para +37,6%, e o pior mês de −10,15% para −7,46%. O que o teste mostra?
- *Gabarito:* o seguro cumpriu o que promete (amorteceu o pior mês), e custou caro como estratégia permanente: em 20 de 22 meses o prêmio se perdeu. Ressalva: conta simplificada (prêmio fixo, mês-calendário).
- *Erro típico:* concluir que "a put não funciona".

**P6 · O3 · explicar · → A2; aula 13.3 A5**
O que acontece com o imposto quando (a) a put vence sem valor e (b) a put é exercida?
- *Gabarito:* (a) o prêmio vira perda em operações comuns, compensável com ganhos em renda variável; (b) as cotas são vendidas ao strike, e essa venda entra na apuração do imposto do ativo (no ETF, sem a isenção de R$ 20 mil).
- *Erro típico:* "opção para proteção não tem imposto".

**P7 · O4 · diferenciar · → A3**
Nos preços reais de 14/12/2026 (BOVA11 a R$ 161,50, vencimento em janeiro), compare a put 140 (R$ 0,18) com a put 160 (R$ 2,54): franquia e custo por ano.
- *Gabarito:* put 140: franquia 13,3%, custo ≈ 1,3% ao ano; put 160: franquia 0,9%, custo ≈ 17,9% ao ano. Franquia pequena custa muito mais.
- *Erro típico:* achar que a 160 é "melhor porque protege mais".

**P8 · O4 · decidir · → A3; aula 17.9 A3**
Você aceita perder no máximo R$ 10.000 numa posição de 1.000 cotas a R$ 100 até a data de uma despesa daqui a 2 meses. Puts de 2 meses: strike 92 a R$ 1,10; 95 a R$ 1,90. Qual atende?
- *Gabarito:* 92: (100 − 92 + 1,10) × 1.000 = R$ 9.100 ✓; 95: (100 − 95 + 1,90) × 1.000 = R$ 6.900 ✓, mais caro. A mais barata que respeita o limite é a de 92. A escolha é pela perda aceita, não pela "proteção máxima".
- *Erro típico:* escolher a 95 sem fazer a conta.

**P9 · O4 · achar · → A3**
Onde você confere o preço e o número de negócios de uma série de opções de um dia, e por que o número de negócios importa?
- *Gabarito:* nas séries históricas da B3 (arquivo COTAHIST diário) ou na tela do home broker; com poucos negócios (ex.: 1 a 3 no dia), o último preço é pouco confiável e pode ser difícil comprar ou vender pelo preço visto.
- *Erro típico:* usar o último preço sem olhar a liquidez.

**P10 · O5 · calcular · → A4**
Cota a R$ 50. Você compra a put 46 por R$ 0,60 e vende a call 55 por R$ 0,70 (collar). Qual o custo, o chão e o ganho máximo por cota até o vencimento?
- *Gabarito:* recebe 0,70 − 0,60 = R$ 0,10; chão: perda máxima (50 − 46 − 0,10) = R$ 3,90; ganho máximo (55 − 50 + 0,10) = R$ 5,10. Acima de 55, a alta não é sua.
- *Erro típico:* "custo zero, então só vantagem".

**P11 · O5 · diferenciar · → A4**
Diferencie a trava de baixa (comprar put 150, vender put 140) da put 150 sozinha.
- *Gabarito:* a trava custa menos (0,55 − 0,18 = 0,37 contra 0,55) mas só protege entre 150 e 140; abaixo de 140, a perda volta. A put sozinha protege qualquer queda abaixo de 150.
- *Erro típico:* achar que a trava "protege igual, mais barato".

**P12 · O5 · decidir · → A4, §5**
O Seu Jorge [exemplo] não tem nenhuma data para usar o dinheiro das cotas, mas tem medo de quedas. Seguro permanente com put ou outra alternativa?
- *Gabarito:* sem data, o seguro vira custo fixo (~4% ao ano no exemplo); a alternativa mais coerente é reduzir a posição para o tamanho cuja queda ele aguenta, e manter reserva e camada do meio (aula 17.3) para não precisar vender na queda. A decisão é dele; a aula mostra o custo.
- *Erro típico:* "put todo mês para sempre".

**P13 · O6 · refutar · → A5, A1**
"Comprei a put, então não perco nada se a bolsa cair." Responda com números da aula.
- *Gabarito:* perde até o strike mais o prêmio: com a put 150 sobre 1.200 cotas a R$ 161,50, a perda máxima é R$ 14.460 (7,5%).
- *Erro típico:* responder só "perde o prêmio".

**P14 · O6 · refutar · → A5, §4**
"Vou comprar a proteção quando a bolsa começar a cair." Por que é tarde?
- *Gabarito:* o prêmio sobe com a volatilidade e com o preço mais perto do strike (aula 13.3 A4): no medo, o seguro está mais caro; e a queda já ocorrida não é coberta.
- *Erro típico:* "dá para prever a queda".

**P15 · O7 · interpretar · → IA1**
A IA respondeu: "com a put de strike 92 sobre a cota de R$ 100, sua perda máxima é 8%". O que falta?
- *Gabarito:* o prêmio: a perda máxima é (100 − 92 + prêmio) por cota; com prêmio de R$ 0,80, 8,8%.
- *Erro típico:* aceitar a franquia como perda máxima.

**P16 · O7 · interpretar · → IA2**
A IA chamou o collar de "proteção sem custo". O que corrigir?
- *Gabarito:* o custo é a alta vendida: acima do strike da call, o ganho não é seu até o vencimento; "sem custo em dinheiro hoje" ≠ "sem custo".
- *Erro típico:* corrigir só a conta do prêmio.

### Conferência nos dois sentidos (2026-12-16)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3 · O3: P4, P5, P6 · O4: P7, P8, P9 · O5: P10, P11, P12 · O6: P13, P14 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** apólice em §2; teste dos 22 meses em §3; prêmio que sobe no medo em §4 (aula 13.3 A4); data e motivo em §5; tabela e perda máxima em A1; custo por ano e imposto em A2 (aula 13.3 A5); strike, prazo e liquidez em A3 (COTAHIST); collar, trava e reduzir a posição em A4; crenças em A5; IA no §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 2 · calcular 4 · achar 1 · diferenciar 2 · decidir 2 · refutar 2 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-16 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Preços reais de puts e call de BOVA11 (B3, COTAHIST diário de 14/12/2026); carteira histórica do módulo. [análise]/[exemplo]: custo por ano, teste com a put mensal, Seu Jorge, collar e trava.
