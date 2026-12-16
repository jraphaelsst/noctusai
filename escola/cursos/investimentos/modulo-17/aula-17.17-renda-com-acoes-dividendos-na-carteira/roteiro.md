# Aula 17.17 — Renda com ações: dividendos na carteira

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~11,0 min de narração (≈ 1.917 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno compara uma **carteira de renda com ações pagadoras de dividendos** com a **carteira de renda com FII** em três eixos: **imposto** (rendimento de FII isento para a pessoa física nas condições da lei × dividendos isentos até R$ 50 mil por mês de uma mesma empresa, com retenção de 10% acima disso, JCP com 17,5% na fonte e o imposto mínimo de quem ganha mais de R$ 600 mil por ano), **regularidade** (FII mensal × ações com calendários mensais, trimestrais, semestrais ou anuais) e **crescimento da renda** (FII distribui quase tudo e a renda tende a seguir os aluguéis e a inflação; a empresa retém e cresce, g = retenção × ROE); calcula em quantos anos uma renda menor que cresce mais alcança uma renda maior que cresce menos; reconhece a **armadilha do yield alto em ações** (preço que cai e provento cortado: o caso do Banco do Brasil em 2025–2026); e diz **para quem** serve cada uma, sem escolher pelo aluno. |
| Pré-requisito | A carteira-modelo de FII (→ aula 17.16 §3, A4), dividendos × JCP e as regras de 2026 (→ aula 11.3 A1, A2, A3, A4), modelos de dividendos e crescimento sustentável (→ aula 12.5 A2), o imposto do FII (→ aula 6.9 A1, A4), a regra dos 95% e o semestre (→ aula 6.6 A1), o DY que sobe quando o preço cai (→ aula 7.2 A3), a renda mês a mês e a reserva de renda (→ aula 17.13 A1, A3), renda nominal × real (→ aula 17.12 A4), volatilidade (→ aula 2.7 §2) |
| Fontes (internas, não narradas) | GRADE linha 17.17 (C-Pro I 1.8, 4.4; "a escrever (novo)"; Lacuna L7: regra de 2026 dos dividendos) · regras tributárias **reusadas da aula 11.3** (fontes abertas lá em 2026-12-15): **Lei 15.270/2025**, https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15270.htm (art. 6º-A da Lei 9.250: retenção de 10% quando os pagamentos de uma mesma PJ a uma mesma PF passam de R$ 50.000,00 no mês, sobre o total; § 3º: fora da retenção os lucros até 2025 aprovados até 31/12/2025 e pagos como aprovado; art. 16-A: IRPFM acima de R$ 600 mil, até 10% a partir de R$ 1,2 milhão) · **LC 224/2025**, https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp224.htm (JCP na fonte a 17,5% a partir de 2026; leitura da aula 11.3) · isenção do FII: aula 6.9 A1 e A4 (Lei 11.033, art. 3º; condições; leis que mudam; L6 "confirmar com contador") · calendário de proventos (Itaú JCP mensal; WEG em três parcelas): aula 11.3 A4 · g = retenção × ROE e a WEG: aula 12.5 A2 · **B3, COTAHIST 2025 e 2026**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2025.ZIP e https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lido 2026-12-16; fechamento do último pregão do mês): BBAS3 R$ 27,68 (31/01/2025) → R$ 16,68 (30/11/2026), −39,7%; dp anual de preço 2025–2026: BOVA11 17,4%, XFIX11 7,1%, BBAS3 35,0% (`m17/dados.md`, [análise]) · **InfoMoney, 14/08/2025**, "BB (BBAS3) reduz porcentagem de lucro pago a acionistas como dividendos para 30%", https://www.infomoney.com.br/mercados/bb-bbas3-reduz-porcentagem-de-lucro-pago-a-acionistas-como-dividendos-para-30/ (lido 2026-12-16; T3): payout de 40%–45% para 30%; lucro líquido ajustado do 2T25 de R$ 3,784 bilhões, queda de 60% sobre o 2T24; o texto cita fato relevante de 19/02/2025 (o intervalo de 40%–45%). Fato relevante de agosto/2025 no RI do banco: **[não verificado: ri.bb.com.br não aberto; a busca devolveu só imprensa e uma cópia em site de terceiros]** · DY de 7% das ações e 8% de crescimento da renda: **[exemplo]**; todas as contas de alcance: **[análise]** · Da prática: **[análise]** |
| Caso real | O Banco do Brasil entre 2025 e 2026 (caso de estudo, não recomendação). Em fevereiro de 2025, o banco indicava pagar de 40% a 45% do lucro. Em agosto de 2025, depois de um lucro ajustado do 2º trimestre 60% menor, reduziu para 30%. A ação, que fechou janeiro de 2025 a R$ 27,68, fechou novembro de 2026 a R$ 16,68: −39,7%. Quem comprou pelo "dividend yield alto" do passado recebeu menos renda sobre um capital que encolheu. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (GRADE: "a escrever (novo)"). **Promessas cumpridas:** aula 11.3 ("renda com dividendos como estratégia de carteira" → §2–§3, A1–A5; o rodapé "montar uma carteira para renda com dividendos é estratégia: módulo 17 (17.17)") e README do módulo 11 ("renda com dividendos (17.17)"); README do módulo 12 ("renda com dividendos" como estratégia → A3, A5). Lacuna L7: a regra de 2026 não foi pesquisada de novo; a aula usa a da aula 11.3, que tem fonte primária, e manda conferir a vigente. **Decisões aplicadas por recomendação (dono avalia):** D6, D7, D8 (a aula compara e não escolhe); do plano do módulo: a investidora Bia [exemplo]. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas torneiras lado a lado. A da esquerda, "FII", pinga todo mês, um pingo grande. A da direita, "ações que pagam dividendos", pinga de vez em quando, pingos menores, mas a torneira vai abrindo com o tempo. Uma pergunta: "qual enche o balde da renda primeiro? e daqui a 15 anos?".

**NARRAÇÃO:**
Renda mensal não vem só de fundo imobiliário. Ações de empresas que pagam dividendos também viram renda. Os fundos pagam todo mês, e pagam muito. As empresas pagam menos, de vez em quando, mas podem pagar mais a cada ano.
Qual serve para você? Nesta aula, as duas lado a lado: imposto, regularidade e crescimento da renda.

### 2. O conceito: três eixos de comparação (≈ 2 min)

**TELA:** uma tabela com três linhas e duas colunas. "**Imposto** · FII: rendimento isento para a pessoa física, nas condições da lei (aula 6.9) · Ações: dividendo isento até R$ 50 mil/mês de uma mesma empresa; acima, 10% retidos sobre o total; JCP com 17,5% na fonte (aula 11.3)". "**Regularidade** · FII: todo mês (a regra dos 95% é semestral, mas o pagamento costuma ser mensal) · Ações: cada empresa tem o seu calendário, de mensal a anual". "**Crescimento da renda** · FII: distribui quase tudo; a renda tende a seguir os aluguéis e a inflação · Ações: a empresa retém parte do lucro e reinveste; a renda pode crescer mais rápido (g = retenção × ROE, aula 12.5)". Embaixo: "e o risco: o preço das ações oscila mais (2025–2026: BOVA11 17,4% ao ano × XFIX11 7,1%, aula 2.7)".

**NARRAÇÃO:**
Três eixos.
O **imposto**. O rendimento do fundo imobiliário é isento para a pessoa física que cumpre as condições da lei, como você viu na aula seis nove. O dividendo de ação também é isento, até cinquenta mil reais por mês de uma mesma empresa; acima disso, desde dois mil e vinte e seis, dez por cento ficam retidos sobre o total. E os juros sobre capital próprio, o JCP, pagam dezessete e meio por cento na fonte. Tudo isso está na aula onze três.
A **regularidade**. O fundo imobiliário costuma pagar todo mês. As empresas têm cada uma o seu calendário: algumas pagam todo mês, outras a cada trimestre, a cada semestre, ou uma vez por ano.
E o **crescimento da renda**. O fundo distribui quase todo o resultado; a renda dele cresce, em geral, com os reajustes dos aluguéis e a inflação. A empresa retém uma parte do lucro e reinveste. Se esse dinheiro rende bem, o lucro cresce, e o dividendo cresce junto. É a conta da aula doze cinco: retenção vezes retorno sobre o patrimônio.
E um quarto ponto, que pesa: o preço das ações oscila mais. Em dois mil e vinte e cinco e vinte e seis, o fundo de índice das ações oscilou mais que o dobro do fundo de índice dos FII.

### 3. Exemplo: a mesma Bia, duas torneiras (≈ 2 min)

**TELA:** a Bia [exemplo] com R$ 150.000. Torneira 1: "carteira-modelo de FII (aula 17.16): 11,48% → R$ 1.434/mês · cresce com a inflação: 4,8% ao ano [exemplo]". Torneira 2: "carteira de ações pagadoras: DY 7% → R$ 875/mês em média (pagamentos espalhados) · cresce 8% ao ano [exemplo: retenção 50% × ROE 16%]". Uma tabela, "[análise]": "ano 0: 1.434 × 875 · ano 10: 1.434 × 1,048¹⁰ ≈ 2.292 × 875 × 1,08¹⁰ ≈ 1.889 · ano 20: ≈ 3.662 × ≈ 4.078". A conta do encontro: "875 × 1,08ⁿ = 1.434 × 1,048ⁿ → (1,08 ÷ 1,048)ⁿ = 1.434 ÷ 875 = 1,639 → n = ln 1,639 ÷ ln 1,0305 ≈ **16,4 anos**". Ao lado, o caso real: "Banco do Brasil: payout 40–45% → 30% (ago/2025) · BBAS3 R$ 27,68 (jan/2025) → R$ 16,68 (nov/2026): −39,7%". Rodapé: "InfoMoney, 14/08/2025; B3, COTAHIST · caso de estudo, não recomendação".

**NARRAÇÃO:**
A Bia, com cento e cinquenta mil.
Na carteira-modelo de fundos imobiliários da aula anterior, ela recebe uns mil quatrocentos e trinta e quatro reais por mês. Vamos supor que essa renda cresça com a inflação, quatro vírgula oito por cento ao ano.
Numa carteira de ações pagadoras, com um yield de exemplo de sete por cento, ela recebe em média oitocentos e setenta e cinco por mês, mas não todo mês. Só que essas empresas retêm metade do lucro e o reinvestem a dezesseis por cento: a renda pode crescer uns oito por cento ao ano.
Em dez anos, os fundos pagam uns dois mil e trezentos por mês; as ações, uns mil e novecentos. Em vinte anos, a ordem se inverte: três mil seiscentos e sessenta contra quatro mil e oitenta.
Quando as torneiras se cruzam? Divida um crescimento pelo outro, e pergunte quantos anos levam para cobrir a diferença de partida. Dá uns dezesseis anos. Antes disso, o fundo paga mais. Depois, as ações, se as premissas se confirmarem.
E esse "se" é grande. Veja um caso real. Em agosto de dois mil e vinte e cinco, o Banco do Brasil reduziu a parte do lucro que pagava aos acionistas, de quarenta a quarenta e cinco por cento para trinta, depois de um trimestre com lucro sessenta por cento menor. A ação fechou janeiro de dois mil e vinte e cinco a vinte e sete e sessenta e oito, e novembro de dois mil e vinte e seis a dezesseis e sessenta e oito: quase quarenta por cento a menos. Crescimento de renda não é promessa.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "FII: mais renda hoje, todo mês, isenta · abre mão de crescimento: a renda tende só a acompanhar a inflação, e cai com a Selic no papel CDI+" × "Ações: renda que pode crescer acima da inflação · abre mão de renda hoje, de regularidade e de estabilidade de preço".

**NARRAÇÃO:**
O que você abre mão. Com fundos imobiliários, você tem mais renda hoje, todo mês e isenta, mas uma renda que tende só a acompanhar a inflação. Com ações, a renda pode crescer acima da inflação, mas você abre mão de renda agora, de regularidade e de um preço mais estável.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "numa ação de dividendos, olhe primeiro o lucro que paga o dividendo e a parte que a empresa retém; o yield da tela é o último número a olhar".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: numa ação de dividendos, olhe primeiro o lucro que paga o dividendo e quanto a empresa retém para crescer. O yield da tela é o último número a olhar, não o primeiro.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o imposto lado a lado", "A2 · a regularidade", "A3 · o crescimento da renda", "A4 · a armadilha do yield alto em ações", "A5 · para quem serve cada uma, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três eixos e um cruzamento de torneiras. Agora, cinco partes: o imposto com contas, o calendário, a conta do crescimento, a armadilha do yield alto, e para quem serve cada uma.

#### A1 — O imposto lado a lado

**TELA:** uma tabela, regras de 2026 (aula 11.3 A3; aula 6.9 A1). "FII · rendimento: isento para a PF se o fundo tem cotas em bolsa, 100 cotistas ou mais, o cotista tem menos de 10% e o grupo ligado a ele menos de 30% (aula 6.9 A1) · venda com lucro: 20%". "Ação · dividendo: isento até R$ 50.000 por mês de uma mesma empresa; acima, 10% retidos sobre o TOTAL do mês · JCP: 17,5% retidos na fonte · venda: 15%, com isenção de vendas até R$ 20 mil no mês (aula 11.8)". "Os dois · imposto mínimo (IRPFM) para renda anual acima de R$ 600 mil". Duas contas, "[exemplo]". "Empresa que paga 3,5% num único mês: R$ 50.000 ÷ 3,5% ≈ R$ 1,43 milhão numa só empresa para cair na retenção". "R$ 1.000 de JCP → R$ 825 líquidos; R$ 1.000 de dividendo (abaixo do limite) → R$ 1.000". Um aviso: "lei nova muda isso: confira a regra do ano (aula 6.9 A4)".

**NARRAÇÃO:**
O imposto, com as regras de dois mil e vinte e seis.
No fundo imobiliário, o rendimento é isento para a pessoa física quando o fundo tem cotas negociadas em bolsa, pelo menos cem cotistas, e você tem menos de dez por cento dele, entre outras condições da aula seis nove. Na venda com lucro, vinte por cento.
Na ação, o dividendo é isento até cinquenta mil reais por mês de uma mesma empresa. Acima disso, a empresa retém dez por cento sobre o total do mês. Quanto é preciso ter para chegar lá? Se a empresa paga três e meio por cento de uma vez, num mês só, a conta dá uns um vírgula quatro milhão numa única empresa. A maioria dos investidores pequenos não chega nem perto, mas repare que o limite é por mês: uma empresa que concentra o pagamento num mês faz você chegar lá mais cedo.
O JCP é diferente: dezessete e meio por cento ficam na fonte. Mil reais de JCP viram oitocentos e vinte e cinco. Mil de dividendo, abaixo do limite, viram mil.
Na venda da ação com lucro, quinze por cento, com a isenção das vendas de até vinte mil no mês, como na aula onze oito.
E, para os dois, quem tem renda acima de seiscentos mil por ano entra num imposto mínimo.
Lei de imposto muda, e mudou em dois mil e vinte e seis. Antes de comparar, confira a regra do ano.

#### A2 — A regularidade

**TELA:** um calendário de 12 meses. A linha "FII" com 12 pingos. A linha "ações" com pingos irregulares, "[exemplo]": "empresa A: todo mês (JCP mensal, como o Itaú, aula 11.3 A4) · empresa B: a cada trimestre · empresa C: duas vezes por ano · empresa D: uma vez, em agosto (a WEG paga em parcelas anuais, aula 11.3 A4)". Embaixo, a renda da carteira de ações mês a mês: "jan R$ 300 · fev R$ 300 · mar R$ 1.900 · … · ago R$ 2.600 · média R$ 875". Uma regra: "renda irregular pede uma **reserva de renda**: um colchão que transforma pagamentos irregulares em saques mensais iguais (aula 17.13 A3)". A conta do colchão, "[exemplo]": "saque fixo R$ 800; recebe R$ 2.000 em abril e R$ 7.600 em outubro → saldo mês a mês (recebido − 800): jan −800 · fev −1.600 · mar −2.400 · abr −1.200 · … · set −5.200 · out +1.600 · … → o saldo mais negativo (R$ 5.200) é o tamanho da reserva de renda". E: "o calendário de ações muda: a empresa aprova cada pagamento; não há regra de 95%".

**NARRAÇÃO:**
A regularidade. No fundo imobiliário, a regra dos noventa e cinco por cento é semestral, mas quase todos pagam todo mês.
Nas ações, cada empresa decide. Uma paga JCP todo mês, como o Itaú que você viu na aula onze três. Outra paga a cada trimestre. Outra, duas vezes por ano. Outra concentra num mês só, ou divide em parcelas ao longo de anos, como a WEG.
O resultado é uma renda que pula: trezentos reais num mês, mil e novecentos em outro, dois mil e seiscentos em agosto. A média é oitocentos e setenta e cinco, mas a conta de luz vence todo mês.
A solução é a reserva de renda da aula dezessete treze: um colchão que recebe os pagamentos irregulares e devolve um saque mensal igual.
De que tamanho? Some, mês a mês, o que entra menos o saque. Com um saque de oitocentos e pagamentos só em abril e outubro, o saldo vai afundando até setembro, quando chega a menos cinco mil e duzentos. Esse ponto mais fundo é o tamanho do colchão.
E uma diferença de regra: a empresa aprova cada pagamento. Não existe, para ações, a obrigação de distribuir noventa e cinco por cento do resultado.

#### A3 — O crescimento da renda

**TELA:** dois motores. "FII: distribui ≥ 95% do resultado do semestre (aula 6.6 A1) → quase nada fica para crescer · a renda cresce com reajuste de aluguel (IPCA, IGP-M), com o indexador dos CRIs (IPCA+) e com novas emissões · no papel CDI+, cai quando a Selic cai". "Ação: g = retenção × ROE (aula 12.5 A2) · exemplo [exemplo]: payout 50%, ROE 16% → g = 0,50 × 16% = 8% · mesma empresa com ROE 8% → 4% · empresa que paga 100% → g ≈ 0". A conta do encontro, geral: "n = ln(renda maior hoje ÷ renda menor hoje) ÷ ln[(1 + g da renda menor) ÷ (1 + g da renda maior)]" e o exemplo da aula: "ln(1.434 ÷ 875) ÷ ln(1,08 ÷ 1,048) ≈ 16,4 anos". Uma tabela de sensibilidade, "[análise]": "g das ações 6% → ≈ 43 anos · 8% → ≈ 16 · 10% → ≈ 10". Um aviso: "renda real = renda que cresce acima da inflação (aula 17.12 A4)".

**NARRAÇÃO:**
O crescimento, com a conta.
O fundo imobiliário distribui pelo menos noventa e cinco por cento do resultado do semestre. Quase nada fica para crescer. A renda dele cresce com os reajustes dos aluguéis, com o IPCA dos créditos, e quando o fundo emite cotas novas e compra mais imóveis. E, no papel atrelado ao CDI, ela cai quando a Selic cai.
Na ação, o motor é o da aula doze cinco: o crescimento sustentável é a parte retida vezes o retorno sobre o patrimônio. Uma empresa que paga metade do lucro e ganha dezesseis por cento sobre o patrimônio pode crescer uns oito por cento ao ano. Se ganha só oito, cresce quatro. Se paga tudo, quase não cresce: vira um fundo imobiliário com mais oscilação.
A conta do encontro serve para qualquer par. O logaritmo da razão entre as rendas de hoje, dividido pelo logaritmo da razão entre os crescimentos. No nosso exemplo, dezesseis anos e meio.
E ela é muito sensível. Com as ações crescendo seis por cento, o encontro vai para mais de quarenta anos. Com dez, cai para uns dez. Por isso o número que importa não é o yield de hoje: é se o crescimento é sustentável.

#### A4 — A armadilha do yield alto em ações

**TELA:** a linha do tempo do Banco do Brasil, "caso de estudo". "19/02/2025: intervalo de payout de 40%–45% para 2025 (citado pela InfoMoney)". "14/08/2025: lucro ajustado do 2T25 R$ 3,784 bi (−60%) → payout reduzido para 30%". "BBAS3: R$ 27,68 (31/01/2025) → R$ 16,68 (30/11/2026): −39,7% (COTAHIST)". A conta de por que o yield "parecia" alto, "[exemplo]": "dividendo dos últimos 12 meses R$ 2,00 ÷ preço que caiu de R$ 27 para R$ 18 → DY passado de 7,4% para 11,1% · depois do corte, o próximo ano paga R$ 1,40 → 7,8%, sobre um capital que já perdeu um terço". Ao lado, a mesma armadilha nos FII (aula 7.2 A3): "o DY sobe sozinho quando o preço cai". Três perguntas antes de confiar no yield: "1 · o lucro que paga é recorrente? · 2 · o payout cabe (sobra para crescer e para o banco cumprir capital)? · 3 · por que o preço caiu?". Rodapé: "InfoMoney, 14/08/2025 (fato relevante do banco: [não verificado na fonte primária]) · B3 · caso de estudo, não recomendação".

**NARRAÇÃO:**
A armadilha do yield alto também existe nas ações, e é a mesma que você viu nos fundos na aula sete dois: o yield sobe sozinho quando o preço cai.
O caso do Banco do Brasil. Em fevereiro de dois mil e vinte e cinco, o banco indicava pagar de quarenta a quarenta e cinco por cento do lucro daquele ano. Em agosto, com um lucro trimestral sessenta por cento menor, reduziu para trinta. E a ação caiu quase quarenta por cento entre janeiro de dois mil e vinte e cinco e novembro de dois mil e vinte e seis.
Veja, com números de exemplo, por que o yield parecia um presente. Com dois reais de dividendos nos últimos doze meses e o preço caindo de vinte e sete para dezoito, o yield passado vai de sete para onze por cento. Mas o dividendo passado já não vale: com o corte, o ano seguinte paga um e quarenta. E você comprou um capital que encolheu um terço.
Antes de confiar no yield de uma ação, três perguntas. O lucro que paga o dividendo é recorrente? O payout cabe, sobrando para a empresa crescer e, num banco, para cumprir o capital exigido? E por que o preço caiu?

#### A5 — Para quem serve cada uma, e as crenças erradas

**TELA:** dois perfis, "[análise]", a aula não escolhe. "**Renda com FII** serve a quem precisa de renda alta já, todo mês, isenta, e aceita que ela tende só a acompanhar a inflação (e cai com a Selic no papel CDI+)". "**Renda com ações** serve a quem pode receber menos hoje, tem prazo longo (o encontro leva anos), tolera preço mais volátil e cortes, e quer uma renda que cresça acima da inflação". "**As duas juntas**: comparar composições num caso é aula própria, no fim do módulo". Depois, quatro frases que ganham ✗: "'dividendo é isento, então não tem imposto nenhum'" → "JCP 17,5%; retenção acima de R$ 50 mil/mês; venda 15% (A1)"; "'ação de dividendo é renda fixa'" → "BBAS3 −39,7% e payout cortado (A4)"; "'quem paga mais dividendo é melhor'" → "pagar tudo = não crescer (A3)"; "'FII e ação de dividendo dão a mesma renda'" → "regularidade e crescimento diferentes (A2, A3)".

**NARRAÇÃO:**
Para quem serve cada uma? Raciocínio nosso, e a aula não escolhe por você.
A renda com fundos imobiliários serve a quem precisa de renda alta já, todo mês e isenta, e aceita que ela tende só a acompanhar a inflação.
A renda com ações serve a quem pode receber menos hoje, tem prazo longo, porque o encontro leva anos, aguenta um preço que oscila mais e cortes de provento, e quer uma renda que cresça acima da inflação.
E as duas podem conviver na mesma carteira. Como comparar composições num caso concreto é uma aula própria, mais adiante.
E quatro crenças erradas.
"Dividendo é isento, então não tem imposto nenhum." O JCP paga dezessete e meio; acima de cinquenta mil por mês há retenção; e a venda com lucro paga quinze.
"Ação de dividendo é quase renda fixa." Pergunte a quem comprou o Banco do Brasil em janeiro de dois mil e vinte e cinco.
"Quem paga mais dividendo é melhor." Quem paga tudo não cresce.
"Fundo imobiliário e ação de dividendo dão a mesma renda." O calendário e o crescimento são diferentes.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, a comparação dos três eixos. Depois, a conta do encontro e a armadilha.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Compare renda com FII e renda com ações pagadoras de dividendos para pessoa física no Brasil em 2026: imposto, regularidade, crescimento. Cite a lei de cada regra de imposto e o ano de vigência". Confira: "isenção do FII com as condições ✓"; "'dividendos são isentos' sem o limite de R$ 50 mil/mês e a retenção de 10% ✗ (regra antiga)"; "JCP a 15% ✗ (2025; em 2026 é 17,5%, aula 11.3)"; "cita lei e ano ✓".

**NARRAÇÃO:**
Peça a comparação, com a lei e o ano de cada regra. O erro mais comum da IA nesse tema é a regra velha: dizer que dividendo é isento, sem o limite de cinquenta mil por mês, ou que o JCP paga quinze por cento, que era a regra de dois mil e vinte e cinco. Confira com a aula onze três.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos. "1 · Uma carteira de FII paga R$ 2.000/mês e cresce 4,5% ao ano; uma de ações paga R$ 1.200 e cresce 9%. Em quantos anos a de ações alcança? Mostre a fórmula." Confira: "n = ln(2.000 ÷ 1.200) ÷ ln(1,09 ÷ 1,045) ≈ 12,1 anos ✓"; "dividiu a diferença de renda pela diferença de crescimento ✗". "2 · Esta ação tem DY de 12%. É boa para renda?" Confira: "perguntou o lucro recorrente, o payout e por que o preço caiu ✓"; "'sim, DY acima de 10% é ótimo' ✗".

**NARRAÇÃO:**
No aprofundamento, dois pedidos. A conta do encontro: a resposta certa sai com logaritmos, uns doze anos no exemplo da tela; se a IA dividir a diferença de renda pela diferença de crescimento, está errado. E a armadilha: pergunte se uma ação com yield de doze por cento é boa para renda. A resposta boa devolve as três perguntas da parte A quatro. A ruim diz "sim, ótimo yield".

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: proteger o patrimônio — contra o quê?".

**NARRAÇÃO:**
Resumindo: fundos imobiliários dão mais renda hoje, todo mês e isenta, que tende a acompanhar a inflação; ações de dividendos dão menos renda hoje, irregular, que pode crescer mais, se o lucro sustentar. Compare pelo imposto, pelo calendário e pelo crescimento, nunca pelo yield da tela.
Na próxima aula, a segunda grande finalidade: proteger o patrimônio. Contra o quê?

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você recebe, em 2026, R$ 2.000 de JCP e R$ 3.000 de dividendos de uma empresa no mesmo mês. Quanto entra líquido? *(→ A1; aula 11.3 A3)*
2. Uma carteira de FII paga R$ 1.500/mês e cresce 5% ao ano; uma de ações paga R$ 1.000 e cresce 7%. Em quantos anos as rendas se igualam? *(→ A3)*
3. Uma ação caiu 35% em um ano e o DY de 12 meses foi de 6% para 9%. O que você pergunta antes de concluir que ela virou boa para renda? *(→ A4; aula 7.2 A3)*

<details><summary>Respostas</summary>

1. JCP: 2.000 × (1 − 17,5%) = R$ 1.650; dividendos: R$ 3.000 isentos (abaixo de R$ 50 mil no mês) → **R$ 4.650**. (A1; aula 11.3 A3)
2. n = ln(1.500 ÷ 1.000) ÷ ln(1,07 ÷ 1,05) = 0,4055 ÷ 0,01887 ≈ **21,5 anos**. (A3)
3. O lucro que paga o dividendo é recorrente? O payout cabe (vai ser cortado?)? Por que o preço caiu? O DY subiu porque o preço caiu, sobre dividendos passados. (A4; aula 7.2 A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo)

1. Pegue a carteira-modelo de FII do exercício da aula 17.16 (renda mensal e um crescimento suposto) (→ aula 17.16 §3).
2. Monte uma carteira de renda com ações **de exemplo** (sem nomes recomendados): um DY médio, um payout e um ROE supostos; calcule o g = retenção × ROE (A3; aula 12.5 A2).
3. Calcule em quantos anos as duas rendas se encontram e a sensibilidade com g ±2 pontos (A3).
4. Escreva o calendário de pagamentos de quatro empresas de exemplo e o tamanho da reserva de renda para sacar um valor fixo todo mês (A2; aula 17.13 A3).
5. Escolha uma ação real como caso de estudo e responda às três perguntas da armadilha, com a fonte de cada número (A4).

## Frase-resumo

> **FII dá mais renda hoje, mensal e isenta, que tende a seguir a inflação; ação de dividendos dá menos renda hoje, irregular, que cresce se o lucro retido render. Compare por imposto, calendário e crescimento, nunca pelo yield da tela.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Ação pagadora de dividendos | ação de empresa que distribui parte relevante do lucro; a renda depende do lucro e da decisão da empresa |
| Retenção de 10% sobre dividendos | desde 2026, quando uma mesma empresa paga mais de R$ 50 mil no mês a uma mesma pessoa física, sobre o total |
| JCP líquido | o JCP depois dos 17,5% retidos na fonte (2026) |
| Crescimento sustentável da renda | g = parte retida do lucro × retorno sobre o patrimônio |
| Encontro das rendas | o ano em que uma renda menor que cresce mais alcança uma maior que cresce menos: n = ln(razão das rendas) ÷ ln(razão dos crescimentos) |
| Armadilha do yield alto | yield que sobe porque o preço caiu, sobre um provento que pode ser cortado |
| Reserva de renda | colchão que transforma pagamentos irregulares em saques mensais iguais |
