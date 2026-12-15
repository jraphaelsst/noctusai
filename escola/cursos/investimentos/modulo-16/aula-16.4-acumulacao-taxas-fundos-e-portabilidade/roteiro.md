# Aula 16.4 — Acumulação: taxas, fundos e portabilidade

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 16 · Previdência (PGBL/VGBL) |
| Duração-alvo | ~9,1 min de narração (≈ 1.601 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno compara planos pelas duas taxas: a **taxa de carregamento** (sobre as contribuições; no aporte, até 5%, ou no resgate/portabilidade, até 10%, soma até 10%) e a **taxa de administração** do FIE (anual, sai da cota); calcula o efeito de cada uma ao longo dos anos; explica por que o FIE não tem come-cotas e calcula a diferença contra um fundo comum; usa a **portabilidade** (carência de 60 dias no PGBL, intervalo mínimo de 60 dias, pedido na seguradora, sem passar pela mão do participante, sem IR, com o prazo dos aportes mantido, sem carregamento no plano que recebe, mas com o carregamento postecipado do plano que cede); lê no regulamento e na lâmina o que importa; e refuta "taxa de carregamento é pequena, não importa", "portabilidade paga imposto" e "trocar de plano zera o prazo da tabela". |
| Pré-requisito | Aulas 16.2 (PGBL × VGBL, base do imposto, → aula 16.2 §2) e 5.3 (taxas do fundo e efeito no tempo, → aula 5.3 §2, A2); usa o FIE (→ aula 16.1 A4), o come-cotas (→ aula 5.6 §2, A3) e o prazo de cada aporte na tabela regressiva (→ aula 16.3 A1) |
| Fontes (internas, não narradas) | GRADE: "a escrever" · ANBIMA, *Programa Detalhado C-Pro I* v1.2, https://www.anbima.com.br/data/files/9B/82/78/94/12793910A5947839EA2BA2A8/Programa-Detalhado-C-Pro-I.pdf (lido 2026-12-15): itens 3.3.2 ("ausência de come cotas e vencimento de papéis, transferência interna para alteração da política de investimento do fundo"), 3.3.3 e 3.4.1 (regras gerais e portabilidade), 3.3.5 e 3.4.5 (carregamento e administração), 3.9 (classificação), 3.10.1 (carências), 3.11 (FIE; taxa de administração; limites) · **Res. CNSP 463, de 19/02/2024** (vigor 01/04/2024), https://www2.susep.gov.br/safe/scripts/bnweb/bnmapi.exe?router=upload%2F28103 (lido 2026-12-15): art. 36 (carregamento "na data de pagamento da respectiva contribuição… e/ou no momento do resgate ou da portabilidade"), art. 38 (percentuais de carregamento "não poderão sofrer aumento"), art. 57 (a EAPC receptora "não poderá cobrar carregamento sobre o montante portado"), art. 59 ("vedado seu trânsito" pelo participante) · **Circular Susep 698, de 04/04/2024** (em vigor desde 15/04/2024; revogou a Circular 563/2017), https://www2.susep.gov.br/safe/scripts/bnweb/bnmapi.exe?router=upload%2F28312 (lido 2026-12-15): art. 10, §§ 2º–6º (carregamento "exclusivamente sobre o valor das contribuições"; antecipado ou postecipado "no resgate ou na portabilidade… proporcionalmente ao saldo do valor nominal dos prêmios pagos"; limites "5% (cinco por cento), no caso de cobrança antecipada… e de 10% (dez por cento), no caso de cobrança postecipada"; se as duas, "a soma dos percentuais não poderá superar o limite de 10%"); art. 22 (carência de resgate "entre 60 (sessenta) dias e 60 (sessenta) meses"); art. 30 (portabilidade "para outro plano de previdência complementar com cobertura por sobrevivência"; § 1º, PGBL: carência "de 60 (sessenta) dias"; § 5º, "Não poderão ser estipuladas portabilidades com intervalo inferior a 60 (sessenta) dias"); art. 34 (efetivação "até 2(dois) dias úteis após a disponibilização dos recursos… ou até o 26º (vigésimo sexto) dia útil do protocolo") · Susep, notícia de abril/2024, https://www.gov.br/susep/pt-br/central-de-conteudos/noticias/2024/abril/susep-publica-regulamentacao-complementar-sobre-os-produtos-pgbl-e-vgbl (lido 2026-12-15) · **Res. CVM 175, Anexo Normativo XI (fundos previdenciários)**, https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid_Anexo11.pdf (lido 2026-12-15): art. 10 ("Não é admitida a cobrança de taxa de performance, bem como de taxas de ingresso ou de saída de cotistas"); art. 6º (carteira segue as regras do CMN e do CNSP); nenhum teto numérico de taxa de administração · **Res. CMN 4.993, de 24/03/2022**, https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?tipo=Resolução%20CMN&numero=4993 (lido 2026-12-15): art. 13, I (planos de participante comum: "Renda Variável: até 70%"); II (participantes qualificados: até 100%) · **Lei 11.053/2004**, https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11053.htm (lido 2026-12-15): art. 5º ("ficam dispensados a retenção na fonte e o pagamento em separado do imposto de renda sobre os rendimentos e ganhos auferidos nas aplicações de recursos das provisões, reservas técnicas e fundos de planos de benefícios de entidade de previdência complementar, sociedade seguradora… bem como de seguro de vida com cláusula de cobertura por sobrevivência"); art. 1º, § 4º (portabilidade: o prazo de acumulação "será computado no plano receptor") · **Lei 11.196/2005**, art. 76, https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2005/lei/l11196.htm (lido 2026-12-15): FIE "vinculados exclusivamente a planos de previdência complementar ou a seguros de vida com cláusula de cobertura por sobrevivência" · **LC 109/2001**, https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp109.htm (lido 2026-12-15): art. 27, § 1º ("A portabilidade não caracteriza resgate"); art. 69, § 2º (portabilidade entre planos "titulados pelo mesmo participante, não incidem tributação e contribuições de qualquer natureza") · **Susep, Boletim de julho de 2026**, https://www.gov.br/susep/pt-br/boletimsusepjulho2026.pdf/@@display-file/file (lido 2026-12-15): provisões de acumulação (VGBL, PGBL e tradicional) de R$ 1.889,30 bilhões; arrecadação de "R$ 92,10 bilhões de janeiro a julho de 2026" · contas de taxas, carregamento e come-cotas: **[exemplo]**, contas nossas (rentabilidade bruta de 12,67% ao ano = IPCA+ 7,49% com IPCA de 4,82%, aula 3.10 A1) · "PGBL só porta para PGBL e VGBL para VGBL": **[análise]** a partir do art. 30 da Circular 698 ("outro plano… com cobertura por sobrevivência") e da base de imposto diferente; a norma não traz a proibição em termos expressos · "a isenção do art. 69, § 2º, da LC 109 vale também para o VGBL": **[análise]**; a Susep e a prática tratam a portabilidade como sem IR · troca de FIE dentro da mesma seguradora ("transferência interna", citada no PD C-Pro I 3.3.2): **[não verificado]** a regra; a aula manda conferir no regulamento |
| Caso real | As regras novas de abril de 2024: a Res. CNSP 463 e a Circular Susep 698 limitaram o carregamento a 5% no aporte ou 10% no resgate e na portabilidade (somados, no máximo 10%), proibiram aumentar o carregamento contratado e proibiram o plano que recebe uma portabilidade de cobrar carregamento sobre o valor portado. E o tamanho do que está em jogo: R$ 1,89 trilhão em provisões de acumulação e R$ 92,1 bilhões arrecadados de janeiro a julho de 2026 (Boletim Susep). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (a GRADE marca "a escrever"). A escolha do FIE por perfil e a diversificação entre planos são estratégia: ficam só mencionadas (módulo 17). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 17 s)

**TELA:** dois planos de previdência com o mesmo fundo por dentro e o mesmo aporte de R$ 50.000. Depois de 20 anos: "R$ 497 mil" e "R$ 347 mil". Pergunta: "onde foram parar R$ 150 mil?".

**NARRAÇÃO:**
Dois planos, o mesmo dinheiro, os mesmos investimentos por dentro. Vinte anos depois, um tem cento e cinquenta mil reais a mais que o outro. A diferença não é sorte: são as taxas. Esta aula ensina a encontrá-las, a fazer a conta e a sair de um plano caro.

### 2. O conceito: duas taxas, um benefício e uma porta (≈ 1 min)

**TELA:** um plano desenhado como um tubo. Na entrada, um pedágio: "taxa de carregamento: % das contribuições · no aporte (até 5%) ou no resgate/portabilidade (até 10%) · soma até 10%". No meio, um vazamento contínuo: "taxa de administração do FIE: % ao ano, sai da cota (aula 5.3)". Um selo: "sem come-cotas (Lei 11.053, art. 5º)". Uma porta lateral: "portabilidade: levar o saldo para outro plano, sem IR, sem perder o prazo dos aportes". Rodapé: "Res. CNSP 463/2024 · Circular Susep 698/2024".

**NARRAÇÃO:**
Durante a fase de **acumulação**, o tempo em que você põe dinheiro e ele rende, um plano tem dois custos.
O primeiro é a **taxa de carregamento**: um percentual das suas contribuições, que o plano cobra para cobrir os custos de venda e de operação. Ele pode ser cobrado na **entrada**, quando você aporta, até cinco por cento; ou na **saída**, quando você resgata ou leva o dinheiro para outro plano, até dez por cento. Somadas, as duas formas não passam de dez por cento.
O segundo é a **taxa de administração** do fundo, o FIE. Ela funciona como nos fundos do módulo cinco: um percentual ao ano, que sai do patrimônio antes de a cota ser calculada. Você não recebe boleto; recebe uma cota menor.
E há uma vantagem: dentro do plano, **não existe come-cotas**. O imposto só é cobrado no resgate ou no benefício.
Por fim, uma porta de saída: a **portabilidade**. Você pode levar o seu saldo para o plano de outra seguradora, sem pagar imposto nessa troca e sem perder o tempo de cada aporte na tabela regressiva.

### 3. Exemplo real: as regras de 2024 e o tamanho do dinheiro (≈ 42 s)

**TELA:** um cartão "abril de 2024 · Res. CNSP 463 e Circular Susep 698": "carregamento: até 5% no aporte, até 10% no resgate ou na portabilidade, soma até 10%"; "o carregamento contratado não pode aumentar"; "o plano que recebe a portabilidade não cobra carregamento sobre o valor portado". Ao lado: "previdência aberta, 2026: R$ 1,89 trilhão em provisões de acumulação · R$ 92,1 bilhões aportados de janeiro a julho (Boletim Susep, jul/2026)".

**NARRAÇÃO:**
Em abril de 2024, entraram em vigor as regras novas da Susep para o PGBL e o VGBL. Três delas mexem no seu bolso. O carregamento passou a ter limite: cinco por cento na entrada, dez na saída, e as duas formas somadas não passam de dez. O carregamento contratado não pode aumentar depois. E o plano que recebe uma portabilidade não pode cobrar carregamento sobre o dinheiro que chegou.
E o dinheiro em jogo é grande. Em 2026, os planos de acumulação somavam um trilhão e oitocentos e noventa bilhões de reais, e receberam noventa e dois bilhões de aportes só de janeiro a julho. Um ponto percentual de taxa sobre esse tamanho é muito dinheiro, que sai do bolso de alguém.

### 4. O que você abre mão (≈ 13 s)

**TELA:** uma balança. "Sem come-cotas, portabilidade sem IR, fundo exclusivo" × "carregamento, taxa de administração, carência para resgatar e para portar; escolha limitada aos FIEs da seguradora".

**NARRAÇÃO:**
Em troca de não ter come-cotas e de poder trocar de plano sem imposto, você aceita o carregamento, a taxa de administração, carências para resgatar e para portar, e uma escolha de fundos limitada ao que a seguradora oferece.

### 5. Da prática (≈ 17 s)

**TELA:** um cartão "[análise]": "antes de assinar: carregamento (quanto e quando), taxa de administração do FIE, carência de resgate e de portabilidade. Anote os quatro números".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de assinar qualquer plano, anote quatro números. O carregamento, e se ele é cobrado na entrada ou na saída. A taxa de administração do fundo. A carência para resgatar. E a carência para portar. Se o vendedor não souber dizer, o regulamento e a lâmina dizem.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o carregamento, na entrada e na saída", "A2 · a taxa de administração em 20 anos", "A3 · sem come-cotas: a conta", "A4 · a portabilidade, passo a passo", "A5 · ler o plano e o fundo, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o carregamento sobre as contribuições, a taxa de administração do fundo, nenhum come-cotas e a portabilidade sem imposto. Agora, cinco partes: a conta do carregamento, a taxa de administração em vinte anos, a conta do come-cotas que não existe, a portabilidade passo a passo, e como ler o plano e o fundo, com as crenças erradas.

#### A1 — O carregamento, na entrada e na saída

**TELA:** um aporte de R$ 1.000, marcado "[exemplo]", com o fundo rendendo 11,67% ao ano líquido de taxa de administração, por 10 anos. "Carregamento antecipado de 3%: entram R$ 970 → R$ 2.925,07". "Carregamento postecipado de 3%: entram R$ 1.000 → R$ 3.015,54; no resgate, 3% sobre os R$ 1.000 aportados = R$ 30 → R$ 2.985,54". "Sem carregamento: R$ 3.015,54". Regras: "incide só sobre as contribuições (não sobre o rendimento) · postecipado cobrado também na portabilidade · não pode aumentar · o receptor da portabilidade não cobra". Uma pergunta: "plano sem carregamento? existe; compare".

**NARRAÇÃO:**
O carregamento incide só sobre o que você **contribuiu**, nunca sobre o rendimento. Mas o momento da cobrança muda o resultado.
Um exemplo nosso: um aporte de mil reais, com carregamento de três por cento, num fundo que rende onze vírgula sessenta e sete por cento ao ano, por dez anos.
Na entrada, os três por cento saem na hora: entram novecentos e setenta, que viram dois mil novecentos e vinte e cinco. Na saída, entram os mil inteiros, que viram três mil e quinze; no resgate, saem três por cento dos mil aportados, trinta reais, e sobram dois mil novecentos e oitenta e cinco. O postecipado custou menos, porque os trinta reais ficaram rendendo para você.
Mas há uma pegadinha. O carregamento na saída também é cobrado quando você **porta** o dinheiro para outro plano. Um plano com carregamento na saída prende você: trocar custa caro.
E, para comparar: há planos sem carregamento nenhum. Antes de aceitar um, pergunte por que ele cobra.

#### A2 — A taxa de administração em 20 anos

**TELA:** três linhas de R$ 50.000 crescendo 20 anos, marcadas "[exemplo]", com rentabilidade bruta do fundo de 12,67% ao ano: "taxa de 0,5% → R$ 497.169" · "taxa de 1,5% → R$ 415.645" · "taxa de 2,5% → R$ 346.926". A diferença destacada: "0,5% × 2,5%: R$ 150.243 em 20 anos". Nota: "conta simplificada da aula 5.3 A2: bruto − taxa, composto ano a ano; antes do imposto". Rodapé: "o FIE não pode cobrar performance, ingresso nem saída (Res. CVM 175, Anexo XI, art. 10)".

**NARRAÇÃO:**
A taxa de administração é a que mais pesa, porque é cobrada todo ano sobre tudo. Use a conta da aula das taxas: tire a taxa da rentabilidade bruta e componha ano a ano.
Cinquenta mil reais, num fundo que rende doze vírgula sessenta e sete por cento bruto ao ano, por vinte anos. Com taxa de meio por cento: quatrocentos e noventa e sete mil. Com um e meio: quatrocentos e quinze mil. Com dois e meio: trezentos e quarenta e sete mil.
Entre a taxa de meio e a de dois e meio, a diferença passa de cento e cinquenta mil reais: três vezes o dinheiro que você colocou. Foi a pergunta da abertura.
Uma regra a seu favor: o fundo de previdência não pode cobrar taxa de performance, nem de entrada, nem de saída. As taxas que sobram são o carregamento e a administração. Por isso, é nelas que você compara.

#### A3 — Sem come-cotas: a conta

**TELA:** os mesmos R$ 50.000, 20 anos, bruto de 12,67%, taxa de 1% ao ano, marcados "[exemplo]". "Dentro do plano (VGBL, sem come-cotas): R$ 454.674 → IR de 10% só sobre o ganho no fim (aula 16.3) → R$ 414.207". "Fundo comum de renda fixa (come-cotas de 15% a cada semestre, aula 5.6 A3): R$ 329.019 já líquidos". Diferença: "≈ R$ 85 mil". Nota: "duas vantagens juntas: o imposto não sai no meio do caminho e a alíquota do fim é 10% (regressiva, mais de 10 anos), não 15%". Rodapé: "Lei 11.053/2004, art. 5º".

**NARRAÇÃO:**
Agora, o come-cotas que não existe. Mesmo dinheiro, mesmo prazo, mesma rentabilidade bruta, a mesma taxa de um por cento.
Dentro de um VGBL, sem come-cotas, os cinquenta mil viram quatrocentos e cinquenta e quatro mil. No fim, a tabela regressiva cobra dez por cento só sobre o ganho: sobram quatrocentos e catorze mil.
Num fundo comum de renda fixa, o come-cotas leva quinze por cento do rendimento a cada seis meses, como você viu no módulo cinco. Sobram trezentos e vinte e nove mil.
São uns oitenta e cinco mil reais de diferença, por dois motivos somados. O imposto não sai no meio do caminho, então tudo continua rendendo. E a alíquota final é dez por cento, não quinze.
Mas repare na condição: a mesma taxa de um por cento. Se o plano cobrar dois e meio, a vantagem some. E a comparação com o Tesouro direto, que também não tem come-cotas, é a última aula do módulo.

#### A4 — A portabilidade, passo a passo

**TELA:** um passo a passo. "1 · escolha o plano novo (mesmo tipo: PGBL → PGBL, VGBL → VGBL [análise])"; "2 · confira a carência de portabilidade do plano atual (PGBL: 60 dias desde a contratação) e o carregamento na saída"; "3 · peça a portabilidade na seguradora; o dinheiro vai de uma para a outra, nunca passa pela sua conta (Res. 463, art. 59)"; "4 · prazo: até o 26º dia útil do pedido (Circular 698, art. 34)"; "5 · confira no plano novo: saldo, datas dos aportes, regime de imposto". Três selos: "sem IR (portabilidade não é resgate: LC 109, arts. 27 e 69)"; "o prazo de cada aporte continua contando (Lei 11.053, art. 1º, § 4º)"; "o plano novo não cobra carregamento sobre o valor portado". Um aviso: "entre uma portabilidade e outra: pelo menos 60 dias".

**NARRAÇÃO:**
Como trocar de plano sem pagar imposto.
Um: escolha o plano novo, do mesmo tipo. PGBL vai para PGBL, VGBL para VGBL, porque o imposto de cada um é calculado de um jeito. Essa leitura é nossa: a norma fala em levar para outro plano com cobertura por sobrevivência, e a base de imposto diferente impede a mistura.
Dois: confira, no plano atual, a carência para portar, que no PGBL é de sessenta dias desde a contratação, e se há carregamento na saída.
Três: peça a portabilidade. O dinheiro vai direto de uma seguradora para a outra. Ele não pode passar pela sua conta. Se você resgatar e aplicar de novo, aquilo é um **resgate**, com imposto, e não uma portabilidade.
Quatro: o prazo para a troca acontecer vai até o vigésimo sexto dia útil do pedido.
Cinco: confira no plano novo o saldo, as datas dos aportes e o regime de imposto.
Feita assim, a portabilidade não paga imposto, o relógio de cada aporte na tabela regressiva continua correndo, e o plano novo não cobra carregamento sobre o que chegou. Só não dá para ficar trocando: entre uma portabilidade e outra, pelo menos sessenta dias.

#### A5 — Ler o plano e o fundo, e as crenças erradas

**TELA:** dois documentos lado a lado. "Regulamento do plano: carregamento (%, quando), carência de resgate (60 dias a 60 meses), carência de portabilidade, regime de imposto, formas de renda". "Lâmina do FIE (aula 5.5): taxa de administração, classe (renda fixa, multimercado, ações, balanceado), política, rentabilidade". Uma nota: "limite de renda variável nos planos para investidor comum: até 70% (Res. CMN 4.993, art. 13)". Rodapé: "qual fundo escolher para cada perfil e como dividir entre planos: módulo 17 (menção)". Depois, quatro frases que ganham ✗: "taxa de carregamento é pequena, não importa", "portabilidade paga imposto", "trocar de plano zera o prazo da tabela", "previdência sempre rende mais que um fundo comum".

**NARRAÇÃO:**
Onde achar os números? No **regulamento do plano**: o carregamento, quanto e quando; a carência de resgate, que pode ir de sessenta dias a sessenta meses; a carência de portabilidade; o regime de imposto; e as formas de receber. Na **lâmina do fundo**, como a do módulo cinco: a taxa de administração, a classe, a política e a rentabilidade. Os fundos de previdência para o investidor comum podem ter até setenta por cento em renda variável. Qual fundo escolher para o seu perfil é estratégia, e o último módulo trata.
Agora, as crenças erradas.
"Taxa de carregamento é pequena, não importa." Cinco por cento de cada aporte é muito, e o de saída prende você no plano.
"Portabilidade paga imposto." Não, se o dinheiro for direto de um plano para o outro.
"Trocar de plano zera o prazo da tabela." Não: o prazo de cada aporte vai junto.
"Previdência sempre rende mais que um fundo comum." Só se as taxas forem parecidas. Com taxa alta, a vantagem do come-cotas some.

### 7. Com a IA (≈ 1 min)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: as taxas de um plano. Depois, o aprofundamento: as contas e a portabilidade.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Que taxas um PGBL pode cobrar e quais são os limites? Cite a norma." A resposta aparece. Marcas: "carregamento e taxa de administração ✓"; "'carregamento até 10% no aporte' ✗ (no aporte, até 5%)"; "'taxa de performance' ✗ (proibida no FIE)"; "cita Circular Susep 563/2017 ✗ (revogada; vigente: 698/2024)". Lista "confira": "1 · limites de 5% e 10%"; "2 · sem performance, ingresso e saída"; "3 · a norma vigente (Res. CNSP 463 e Circular 698, de 2024)".

**NARRAÇÃO:**
Pergunte que taxas um PGBL pode cobrar, com a norma.
Confira três pontos. Os limites do carregamento: cinco na entrada, dez na saída. A proibição de performance, de entrada e de saída no fundo. E a norma: até páginas oficiais antigas ainda citam as regras de 2017, que foram revogadas em 2024. Uma IA que cite essas normas antigas pode trazer limites antigos.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · R$ 30.000 por 15 anos, fundo de 12% bruto ao ano, taxa de administração de 1% contra 2%. Quanto de diferença?" Confira: "1,11^15 × 30.000 ≈ R$ 143.538 · 1,10^15 × 30.000 ≈ R$ 125.317 · diferença ≈ R$ 18.220 ✓; 'diferença de 1% × 15 anos = R$ 4.500' ✗ (esqueceu os juros compostos)". "2 · Quero levar meu VGBL para um PGBL de outro banco, resgatando e aplicando de novo. Pago imposto?" Confira: "resgatar e aplicar é resgate: IR ✓; VGBL vai para VGBL ✓; portabilidade é direta entre seguradoras ✓".

**NARRAÇÃO:**
Dois pedidos do aprofundamento, com números novos.
Primeiro, o efeito de um ponto de taxa em quinze anos. Confira se a IA compôs ano a ano. Um erro comum é multiplicar a taxa pelos anos, como se fosse juros simples, e subestimar a diferença.
Segundo, uma troca de plano feita do jeito errado. Confira se a IA percebeu os dois problemas: resgatar e aplicar de novo é um resgate, com imposto, e o VGBL vai para outro VGBL. A portabilidade é pedida na seguradora, e o dinheiro não passa pela sua mão.

### 8. Fechamento (≈ 26 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: na acumulação, o plano cobra o carregamento, até cinco por cento na entrada ou dez na saída, e a taxa de administração do fundo, todo ano; em troca, não há come-cotas, e a portabilidade leva o saldo para outro plano sem imposto e sem perder o prazo dos aportes. Compare planos por essas taxas, na mesma conta.
Na próxima aula: a outra ponta, o benefício, e as formas de receber o dinheiro acumulado.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Dois planos com o mesmo fundo: o A cobra 4% de carregamento na entrada e 0,8% de taxa de administração; o B não cobra carregamento e cobra 1,8%. Para um aporte único de longo prazo, qual tende a sair mais barato, e que conta você faria para ter certeza? *(→ A1, A2)*
2. Você quer trocar de seguradora. Descreva o jeito certo e o jeito que faz você pagar imposto. *(→ A4)*
3. Seu plano tem carregamento de 6% na saída. O que isso muda na decisão de portar? *(→ A1, A4)*

<details><summary>Respostas</summary>

1. No longo prazo, tende a ser o A: o carregamento é cobrado uma vez sobre o aporte, a taxa de administração todo ano sobre tudo. A conta: compor o aporte líquido de carregamento (96%) a (bruto − 0,8%) e comparar com 100% a (bruto − 1,8%), no prazo que você vai ficar. (A1, A2)
2. Certo: pedir a portabilidade na seguradora, para um plano do mesmo tipo, depois da carência; o dinheiro vai direto, sem IR e com o prazo dos aportes mantido. Errado: resgatar e aplicar no plano novo; isso é resgate, com IR. (A4)
3. Na portabilidade, o plano atual cobra os 6% sobre as contribuições contidas no valor portado; a troca só compensa se a economia de taxa no plano novo pagar esse custo no prazo que você vai ficar. (A1, A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Numa planilha, refaça a A2 com R$ 20.000 por 25 anos e taxas de 0,7%, 1,2% e 2,0% ao ano. Anote a diferença entre a menor e a maior. (A2)
2. Refaça a A3 com taxa de 1,5% nos dois casos (plano e fundo comum), por 15 anos. A vantagem do plano aumenta ou diminui? (A3)
3. Pegue o regulamento e a lâmina de um plano qualquer, de exemplo, no site de uma seguradora, e anote os quatro números do "Da prática". Sem nenhum dado seu. (§5, A5)

## Frase-resumo

> **Na acumulação, o plano cobra o carregamento (até 5% na entrada ou 10% na saída) e a taxa de administração do fundo; em troca, não há come-cotas, e a portabilidade leva o saldo para outro plano do mesmo tipo sem imposto e sem perder o prazo dos aportes.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Fase de acumulação | período em que você aporta e o saldo rende, até a renda, o resgate total ou a portabilidade |
| Taxa de carregamento | % das contribuições para custos do plano; antecipada (até 5%) ou postecipada (até 10%) |
| Carregamento antecipado / postecipado | cobrado no aporte / cobrado no resgate ou na portabilidade |
| Taxa de administração do FIE | % ao ano sobre o patrimônio do fundo, descontado da cota |
| Carência de resgate | tempo mínimo antes do primeiro resgate (60 dias a 60 meses) |
| Portabilidade | transferência do saldo direto para outro plano, sem IR e com o prazo dos aportes mantido |
| Carência de portabilidade | tempo mínimo antes de portar (60 dias no PGBL); intervalo mínimo de 60 dias entre portabilidades |
| Regulamento do plano | documento com as regras do contrato: carregamento, carências, regime, formas de renda |
