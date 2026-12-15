# Tributação da carteira de FII — pessoa física

> Pesquisa `accountant`, run `carteira-fii-tributacao-2026-12-15`. Vale para o **ano-calendário 2026** (IRPF entregue em 2027). Base: "Perguntas e Respostas IRPF 2026" da Receita (v1.00, 23/04/2026) — https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf/p-r-irpf-2026-v1-00-2026-04-23.pdf/view — e as leis abaixo, lidas em 15/12/2026. Isenção do provento e PL 6.155/2026: `02-metodo-de-analise-fii.md` §7.

## 1 · Vender cotas com lucro

| Regra | Detalhe | Fonte |
|---|---|---|
| **Alíquota** | **20%** sobre o lucro, operação comum ou day trade (não existe os 15% das ações) | Lei 8.668 art. 18 https://www.planalto.gov.br/ccivil_03/leis/l8668.htm · P&R perg. 574 |
| **Sem isenção de R$ 20 mil/mês** | a isenção é só para ações à vista e ouro; **qualquer** lucro em FII é tributado | P&R perg. 707 · IN RFB 1.585 art. 59 |
| **DARF 6015** | até o **último dia útil do mês seguinte** à venda (fato gerador no pregão, prazo pela liquidação) | P&R pergs. 730, 745 |
| **"Dedo-duro"** | 0,005% do valor da venda (comum; dispensado até R$ 1) · 1% do resultado (day trade) — os dois **abatem do DARF** | IN 1.585 art. 63 · Lei 11.033 art. 2 §1 https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm |
| **Preço médio** | média ponderada das compras; corretagem e emolumentos somam ao custo e reduzem a venda; vender não muda o preço médio do que fica; proventos isentos não mexem no custo | P&R perg. 708 · IN 1.585 art. 58 |
| **Prejuízo** | **só compensa lucro de FII** (day trade só com day trade); não expira; não volta para meses anteriores; precisa estar no demonstrativo mensal da declaração | IN 1.585 art. 37 §§1–2, art. 64 · P&R pergs. 710, 711 |
| DARF < R$ 10 | prática de acumular para o mês seguinte | **[não verificado]** |

## 2 · Vender, o preço cair e recomprar — é legal?

- **É legal.** Compra e venda real em bolsa, a preço de mercado. **Evasão** = esconder ou mentir para não pagar imposto devido (ex.: não pagar o DARF, declarar custo falso) — é crime. **Elisão** = organizar as escolhas, dentro da lei, para dever menos ou mais tarde. Vender e recomprar não esconde nada: o imposto do lucro é pago e a recompra só gera um novo preço médio.
- **Reinvestir não adia nem isenta.** Não existe "rollover" para cota de FII; a isenção por reinvestimento em 180 dias (Lei 11.196 art. 39) é só para **imóvel residencial**. https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2005/lei/l11196.htm · P&R pergs. 575–576
- **Wash sale:** nenhuma norma brasileira encontrada que impeça vender com prejuízo e recomprar — é **ausência de fonte**, não regra confirmada.
- **Antielisão (CTN art. 116 § único):** permite desconsiderar atos que dissimulam o fato gerador; depende de lei ordinária não localizada. Operação real em bolsa = risco baixo; operação repetitiva e de alto valor → contador revisa. https://www.planalto.gov.br/ccivil_03/leis/l5172compilado.htm
- 🔴 **Armadilha do day trade:** venda e recompra **no mesmo dia, no mesmo fundo e na mesma corretora** viram day trade (retenção de 1%, prejuízo só compensa day trade). Recomprar **em outro dia** ou em outro fundo. P&R pergs. 705, 709, 712
- **Realizar lucro aos poucos:** cada mês com lucro líquido (já descontado o prejuízo acumulado de FII) tem seu DARF. Não há declaração mensal separada: o registro é o DARF pago e o demonstrativo mensal no IRPF do ano seguinte.

## 3 · Alternativas eficientes ao "só comprar e segurar"

| Estratégia | Classificação |
|---|---|
| Reinvestir os proventos isentos comprando mais cotas (sem venda, sem imposto) | padrão e legal |
| Rebalancear com **aportes novos** no fundo abaixo do peso, em vez de vender o que está acima | padrão e legal |
| Realizar prejuízo para compensar lucro de FII | legal; contador revisa se repetitivo ou alto valor |
| Espalhar vendas em meses diferentes | não economiza imposto (FII não tem faixa isenta); só organiza o caixa |
| Evitar day trade em FII | prudente |
| Guardar **todas** as notas de corretagem + planilha de preço médio | obrigação prática — o agente vai manter isso (camada M5) |

## 4 · Declaração anual

| Onde | O quê | Status |
|---|---|---|
| Bens e Direitos | Grupo **07** (Fundos), código **03** (FII), um item por fundo, CNPJ, **pelo custo** | prática (guia Santander), **não verificado no programa** |
| Rendimentos Isentos | proventos de FII — código **99 (Outros)** ou **26**, conforme a fonte | **contestado** → conferir no programa IRPF 2027 |
| Renda Variável | aba de operações com FII, mês a mês (resultado, prejuízo, IR retido, IR pago) | prática conhecida, não verificada na tela |
| Amortização | guias tratam como devolução de capital (reduz o custo) | **aberto** — nenhuma norma/Solução de Consulta; usar o informe do administrador e validar com contador |

Divergência: o espelho da IN 1.585 e o guia Santander dizem "50 cotistas"; a **lei em vigor diz 100** (Lei 11.033 §1 I, pela Lei 14.754/2023). A lei prevalece.

## 5 · Estrutura

- **A carteira fica na pessoa física.** A isenção é só de PF; numa PJ/holding o fundo retém 20% na distribuição (Lei 8.668 arts. 17 e 19) e a venda também paga 20%.
- **Escola:** Simples Nacional, Anexo III (LC 123 art. 18 §5º-B I) — CNAE ex. 8599-6/04 ou 8599-6/99 (contador escolhe).
- **Gestora:** **vedada no Simples** ("asset management", LC 123 art. 17 I) → Lucro Presumido ou Real; CNAE ex. 6630-4/00 **[não verificado]**. https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm
- Por isso **escola e gestora tendem a ser empresas separadas**, e a carteira pessoal separada das duas.

## 6 · O que exige contador (CRC)

- **Carteira na PF:** nada é reservado por lei a contador — o dono pode apurar, pagar DARF e declarar sozinho. **Revisão recomendada:** amortização; colheita de prejuízo repetitiva/alta; qualquer ideia de holding.
- **Quando as empresas existirem:** escrituração e responsabilidade técnica; ECD/ECF; DEFIS e demonstrações; enquadramento de regime, Anexo e CNAE da escola; regime e escrituração da gestora; distribuição de lucros acima do presumido; eventual exigência CVM de CRC para a gestora **[não verificado]**.

## 7 · Rechecar / próximos passos

- No programa IRPF 2027: código dos isentos, aba de FII, Bens e Direitos 07/03.
- Tratamento da amortização (Solução de Consulta ou administrador).
- PL 6.155/2026: texto sancionado e vetos (até 04/01/2027).
- **Destino nomeado:** absorver as linhas verificadas de §1–§2 e §5 em `KNOWLEDGE-BASE/CONTEXT/PATTERNS/finance/br-tax-advisor-canon.md` (seção "Pessoa física — FII") e propor chaves no registro fiscal via skill `noc-tax-params` (`ir.pf.fii.alienacao.aliquota=0.20`, `ir.pf.rv.irrf_comum=0.00005`, `ir.pf.rv.irrf_daytrade=0.01`, `darf.rv.codigo=6015`) — fatia própria, depois deste plano.
