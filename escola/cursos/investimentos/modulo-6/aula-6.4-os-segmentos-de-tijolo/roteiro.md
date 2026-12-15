# Aula 6.4 — Os segmentos de tijolo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · FII I: o que é |
| Duração-alvo | ~9,8 min de narração (≈ 1.719 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diz o que é cada segmento de FII de tijolo (logística, lajes corporativas, shoppings, renda urbana e varejo, hospitais, agro, e os menos comuns: residencial, hotel, educacional) e o que costuma mover a renda e o preço de cada um; explica por que os juros movem todos os segmentos ao mesmo tempo; calcula o efeito do indexador (IPCA × IGP-M) sobre um aluguel; acha o segmento declarado e a parte da receita por indexador nos informes da CVM; e refuta "todo tijolo é igual, é aluguel". |
| Pré-requisito | Aula 6.3 (os tipos de FII; o tijolo vive de aluguel); usa a lógica "juros sobem, preço cai" além da renda fixa (→ aula 2.4 A4), o FII marcado a mercado para sempre (→ aula 3.6 A5), o IGP-M (→ aula 1.3 A1), o risco de concentração (→ aula 2.6 A4) e os dados abertos da CVM (→ aula 5.7 A2) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §2.1 (GRADE: "§2.1 Segmentos de tijolo → 6.4"): tabela dos segmentos ("Os segmentos vêm da classificação de mercado… O 'o que move' é [análise]"), "O que move todos de tijolo: os juros", "Indexador do aluguel: IPCA ou IGP-M", contrato de shopping com aluguel mínimo + percentual sobre vendas; banco Q32, Q33 · `02-metodo-de-analise-fii.md` §4 (tabela de tijolo: indexador, crédito do locatário, "logística cheia de varejistas = risco setorial"; "IGP-M e IPCA divergem (out/26: 5,24% × 4,63%)") e §2 (classificação ANBIMA: mandato × gestão × segmento) · **Malls Brasil Plural FII, informe trimestral 1T2020, item 1.1.2.1.4** (aluguel mínimo + percentual sobre as vendas), https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?cvm=true&id=96605 (conferido no caderno, lido 2026-12-15) · **BCB SGS, série 189 (IGP-M mensal)**, https://api.bcb.gov.br/dados/serie/bcdata.sgs.189/dados?formato=json&dataInicial=01/11/2025&dataFinal=30/11/2026 (lido 2026-12-15): de nov/2025 a out/2026, acumulado de 12 meses = 5,25%; de dez/2025 a nov/2026 = 6,26%; meses negativos em 2026: fev −0,73%, jun −0,50%, jul −1,16%, ago −0,22% (conta nossa sobre a série) · **BCB SGS, série 13522 (IPCA 12 meses)**, https://api.bcb.gov.br/dados/serie/bcdata.sgs.13522/dados?formato=json&dataInicial=01/09/2026&dataFinal=30/11/2026 (lido 2026-12-15): out/2026 4,63%; nov/2026 4,82% · **CVM, Dados Abertos, Informe Mensal FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_2026.zip (arquivo de 12/12/2026, lido 2026-12-15), tabela `geral`, campo `Segmento_Atuacao`, referência out/2026, 1.395 linhas: Multicategoria 671 · Outros 351 · Logística 101 · Residencial 87 · Escritórios 73 · Shoppings 69 · Hospital 17 · Varejo 13 · Hotel 11 · Educacional 2; exemplos: Pátria Log (HGLG11) declara "Multicategoria"; Pátria Renda Urbana (HGRU11) declara "Outros"; Bresco Logística (BRCO11) declara "Logística"; VBI Prime (PVBI11) "Escritórios"; XP Malls (XPML11) "Shoppings" · **CVM, Dados Abertos, Informe Trimestral FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_TRIMESTRAL/DADOS/inf_trimestral_fii_2026.zip (arquivo de 12/12/2026, lido 2026-12-15), tabela `complemento`, referência 30/09/2026, campos `Percentual_Indexador_Receita_FII_IGPM` / `_IPCA` e `Percentual_Vencimento_Receita_FII_Faixa_Acima_36Meses`: BRCO11 IPCA 99,4% · IGP-M 0,6%; PVBI11 (versão 2) IPCA 66,3% · IGP-M 15,3%; RBVA11 IPCA 73,3% · IGP-M 21,9%, campo `Caracteristicas_Contratuais`: "Os contratos são atualizados anualmente pela variação positiva dos principais indices do mercado, como IGP-M e IPCA" · o "o que move" de cada segmento: **[análise]** (como no caderno) · "a regra 'variação positiva' impede o aluguel de cair quando o índice é negativo" lida do texto de um fundo: vale para aquele contrato; se é a regra geral, **[não verificado]** |
| Caso real | O mesmo ano, dois índices: nos 12 meses até outubro de 2026, o IGP-M subiu 5,25% e o IPCA 4,63% (BCB); e, no informe trimestral de setembro de 2026, três fundos de tijolo mostram quanto da receita segue cada índice: um de logística com 99,4% em IPCA, um de escritórios com 66,3% em IPCA e 15,3% em IGP-M, um de varejo com 73,3% em IPCA e 21,9% em IGP-M (CVM, dados abertos). Casos de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 o §2.1 inteiro (tabela dos segmentos, juros movem todo o tijolo, indexador, contrato de shopping) e as perguntas Q32 e Q33 (P5 e P7 deste banco). Concentração (§2.3) fica para a aula 8.3, como manda a GRADE; aqui, só a ligação com a aula 2.6. Fiagro só mencionado. Novos: o IGP-M de 12 meses (BCB), o segmento declarado e o indexador por fundo nos informes da CVM. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois cartões lado a lado. "Fundo A: galpões alugados a empresas de comércio eletrônico". "Fundo B: andares de escritório na Avenida Paulista". Os dois com a etiqueta "tijolo · renda de aluguel". Pergunta: "a mesma notícia afeta os dois do mesmo jeito?".

**NARRAÇÃO:**
Dois fundos de tijolo. Um tem galpões alugados para empresas de comércio eletrônico. O outro tem andares de escritório. Os dois vivem de aluguel. Mas uma notícia como "as vendas pela internet bateram recorde" ou "as empresas estão devolvendo escritórios" mexe com um e quase nada com o outro. Esta aula mostra por quê: cada segmento tem o seu motor.

### 2. O conceito: o segmento é o tipo de imóvel, e cada um tem o seu motor (≈ 2 min)

**TELA:** uma tabela que se monta linha por linha. "Logística · galpões · aluga para comércio, varejo e indústria". "Lajes corporativas · andares de escritório · aluga para empresas". "Shoppings · participações em shopping centers · aluga para lojistas". "Renda urbana e varejo · supermercados, agências, escolas, lojas de rua · aluga para varejistas, bancos, escolas". "Hospitais e saúde · hospitais, clínicas, laboratórios · aluga para operadores de saúde". "Agro · terras e armazéns · aluga para o agronegócio (muitos usam o Fiagro)". Embaixo, um cartão: "o que vale para todos: os juros".

**NARRAÇÃO:**
Na aula passada, você viu que o fundo de tijolo vive de aluguel. O **segmento** diz que tipo de imóvel ele aluga, e, portanto, de quem vem o aluguel.
**Logística** são galpões de armazenagem e distribuição, alugados a empresas de comércio, varejo e indústria.
**Lajes corporativas** são andares de prédios de escritório, alugados a empresas.
**Shoppings**: o fundo tem participações em shopping centers e recebe dos lojistas.
**Renda urbana**, ou varejo, são imóveis de rua: supermercados, agências bancárias, escolas, lojas.
**Hospitais** e imóveis de saúde são alugados a operadores de saúde.
E **agro** são terras e armazéns do agronegócio; boa parte desse mercado usa outro tipo de fundo, o Fiagro, que esta aula não aprofunda.
Cada segmento tem um motor diferente. O galpão depende de quanto o comércio precisa guardar e entregar. O escritório depende de quantas empresas querem ocupar aquela região. O shopping depende de quanto as lojas vendem.
E há um motor que vale para todos ao mesmo tempo: os **juros**. Quando a renda fixa passa a pagar mais, o aluguel do fundo passa a valer menos, comparado com ela, e a cota tende a cair. Você viu essa lógica na aula sobre juros e preço; aqui, ela vale para galpão, escritório e shopping de uma vez.
E um segundo detalhe comum: o aluguel é corrigido por um índice de inflação, quase sempre o **IPCA** ou o **IGP-M**. Os dois não andam juntos.

### 3. Exemplo real: o mesmo ano, dois índices (≈ 1 min 25 s)

**TELA:** duas barras, "12 meses até out/2026": "IGP-M: +5,25%" e "IPCA: +4,63%". Rodapé: "Banco Central, séries 189 e 13522". Depois, uma tabela de três linhas, "informe trimestral, set/2026, parte da receita de aluguel por índice": "fundo de logística (BRCO11) · IPCA 99,4% · IGP-M 0,6%"; "fundo de escritórios (PVBI11) · IPCA 66,3% · IGP-M 15,3%"; "fundo de varejo (RBVA11) · IPCA 73,3% · IGP-M 21,9%". Rodapé: "CVM, dados abertos · casos de estudo, não recomendação".

**NARRAÇÃO:**
Um exemplo real de que o índice importa.
Nos doze meses até outubro de 2026, o IGP-M subiu cinco vírgula vinte e cinco por cento. O IPCA, quatro vírgula sessenta e três. Um aluguel corrigido pelo IGP-M nesse mês teria um reajuste maior que o de um aluguel corrigido pelo IPCA.
E cada fundo diz à CVM quanto da receita segue cada índice. No informe trimestral de setembro de 2026, um fundo de logística tinha noventa e nove por cento da receita corrigida pelo IPCA. Um de escritórios, sessenta e seis por cento pelo IPCA e quinze pelo IGP-M. Um de varejo, setenta e três pelo IPCA e vinte e dois pelo IGP-M.
O mesmo ano de inflação chega diferente em cada fundo, conforme o índice dos contratos.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "um segmento: você entende bem o motor, a análise é mais simples". Do outro: "toda a renda depende desse motor". Etiqueta: "fundo com vários segmentos: motores misturados, análise mais trabalhosa".

**NARRAÇÃO:**
Um fundo de um segmento só é mais fácil de entender: você acompanha um motor. Em troca, toda a renda depende dele. Um fundo com vários segmentos espalha esse risco, mas pede mais trabalho para analisar, porque cada parte responde a coisas diferentes. Como juntar segmentos numa carteira é assunto do último módulo do curso.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de olhar o rendimento, escreva numa linha: 'a renda deste fundo sobe quando…'".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de olhar o rendimento de um fundo de tijolo, complete a frase "a renda deste fundo sobe quando…". Se você não consegue completar, ainda não entendeu o segmento.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o motor de cada segmento", "A2 · os juros movem todos", "A3 · IPCA × IGP-M, com a conta", "A4 · onde achar o segmento e o indexador", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: segmento é o tipo de imóvel, cada um tem o seu motor, os juros mexem com todos e o índice do aluguel faz diferença. Agora, cinco partes: o motor de cada segmento em detalhe, a conta dos juros, a conta do índice, onde achar esses dados nos documentos, e as crenças erradas.

#### A1 — O motor de cada segmento

**TELA:** a tabela do caderno, com a coluna "o que costuma mover a renda e o preço", marcada "[análise]". "Logística: demanda do comércio e da indústria; quantos galpões novos estão sendo construídos na região; saúde dos inquilinos". "Lajes: vacância da região; aluguel por m² no bairro". "Shoppings: vendas das lojas, consumo das famílias; contrato com aluguel mínimo + % das vendas (ex.: informe do Malls Brasil Plural FII, 1º tri/2020)". "Renda urbana: prazo e tipo dos contratos; crédito do inquilino". "Hospitais: poucos inquilinos, contratos longos". "Agro: safras, saúde do setor; Fiagro". Rodapé: "a CVM também lista: residencial, hotel, educacional".

**NARRAÇÃO:**
Segmento por segmento. Este é o raciocínio para começar, não uma regra.
**Logística.** A renda acompanha a necessidade de guardar e distribuir mercadoria. Dois sinais: quantos galpões novos estão sendo construídos na mesma região, porque oferta nova disputa os mesmos inquilinos, e a saúde financeira dos inquilinos. Um fundo de galpões cheio de varejistas depende do varejo.
**Lajes corporativas.** O que manda é a **vacância** da região, a parte dos escritórios que está vazia, e o aluguel por metro quadrado no bairro. Escritório vazio demora a alugar.
**Shoppings.** A renda acompanha as vendas das lojas e o consumo das famílias. Um detalhe: o contrato do lojista costuma juntar um **aluguel mínimo** com um **percentual sobre as vendas**. Um fundo de shoppings descreveu exatamente isso no informe à CVM de 2020. Se as vendas sobem, o fundo ganha mais; se caem, o mínimo segura parte da renda.
**Renda urbana.** Supermercados, agências, escolas: aqui pesam o prazo e o tipo dos contratos, assunto da próxima aula, e o crédito do inquilino.
**Hospitais.** Poucos inquilinos e contratos longos. A renda é estável enquanto o operador vai bem, mas o risco fica concentrado em poucos nomes. Concentração é um risco que você conheceu no módulo dois e que o módulo oito mede.
**Agro.** Preço das safras e saúde do setor.
E a própria CVM lista outros segmentos menos comuns: residencial, hotel e educacional.

#### A2 — Os juros movem todos

**TELA:** uma conta marcada "[exemplo]". "Aluguel distribuído: R$ 8 por cota ao ano". "Se o investidor exige 8% ao ano: preço ≈ 8 ÷ 0,08 = R$ 100". "Se a renda fixa sobe e ele passa a exigir 10%: preço ≈ 8 ÷ 0,10 = R$ 80". Uma seta: "−20%, com o mesmo aluguel". Rodapé: "lógica da aula 2.4; o aluguel também muda na vida real".

**NARRAÇÃO:**
Por que os juros mexem com todo o tijolo de uma vez? A conta é a da aula de juros e preço, com números de exemplo.
Um fundo distribui oito reais por cota por ano, vindos de aluguel. Se o investidor aceita receber oito por cento ao ano por esse risco, ele paga por volta de cem reais pela cota: oito dividido por zero vírgula zero oito.
Agora a renda fixa passa a pagar mais, e ele passa a exigir dez por cento. Com o mesmo aluguel, a cota precisa cair para perto de oitenta reais: oito dividido por zero vírgula dez. Uma queda de vinte por cento sem que nenhum inquilino tenha saído.
Isso vale para galpão, escritório e shopping ao mesmo tempo, porque a comparação com a renda fixa vale para todos. É por isso que, num dia de juros subindo, todos os fundos de tijolo tendem a cair juntos. E a cota nunca para de ser marcada a mercado, porque não tem vencimento.
Na vida real, a renda também se mexe: aluguel é reajustado, imóvel vaga. A conta mostra só a força dos juros.

#### A3 — IPCA × IGP-M, com a conta

**TELA:** um aluguel de exemplo: "R$ 100.000 por mês, reajuste anual". Duas contas: "pelo IGP-M de 12 meses até out/2026 (5,25%): 100.000 × 1,0525 = R$ 105.250"; "pelo IPCA de 12 meses até out/2026 (4,63%): 100.000 × 1,0463 = R$ 104.630". Diferença: "R$ 620 por mês · R$ 7.440 no ano". Depois, o IGP-M de 2026 mês a mês, com quatro meses em vermelho: "fev −0,73% · jun −0,50% · jul −1,16% · ago −0,22%". Um cartão: "contrato com 'variação positiva': o aluguel não cai quando o índice é negativo (texto de um fundo de varejo no informe trimestral)".

**NARRAÇÃO:**
A conta do reajuste é a mesma de qualquer correção pela inflação: o aluguel vezes um mais o índice do período.
Um aluguel de cem mil reais por mês, reajustado em outubro de 2026. Pelo IGP-M de doze meses, cinco vírgula vinte e cinco por cento: cento e cinco mil, duzentos e cinquenta reais. Pelo IPCA, quatro vírgula sessenta e três: cento e quatro mil, seiscentos e trinta. Seiscentos e vinte reais por mês de diferença, sete mil quatrocentos e quarenta no ano, num só contrato.
Mas a diferença pode ir para o outro lado. O IGP-M é um índice da Fundação Getulio Vargas, que você conheceu na aula de inflação, e balança mais que o IPCA. Em 2026, ele teve quatro meses negativos. Em anos assim, um aluguel pelo IGP-M pode ter reajuste menor que um pelo IPCA, ou até nenhum.
E o contrato decide o que acontece quando o índice fica negativo. Um fundo de varejo escreveu no informe à CVM que os aluguéis são atualizados pela **variação positiva** dos índices: se o índice cair, o aluguel não cai. Isso vale para os contratos daquele fundo; não presuma que todo contrato tem essa cláusula.

#### A4 — Onde achar o segmento e o indexador

**TELA:** dois arquivos dos dados abertos da CVM. "Informe mensal · tabela geral · campo 'Segmento de atuação'": a lista oficial "Logística · Escritórios · Shoppings · Varejo · Hospital · Residencial · Hotel · Educacional · Multicategoria · Outros", com a contagem de out/2026: "Multicategoria 671 · Outros 351 · Logística 101 · Residencial 87 · Escritórios 73 · Shoppings 69 · Hospital 17 · Varejo 13 · Hotel 11 · Educacional 2". Dois exemplos com ✗ no rótulo de mercado: "Pátria Log (HGLG11): galpões, mas declara 'Multicategoria'"; "Pátria Renda Urbana (HGRU11): declara 'Outros'". Depois: "Informe trimestral · tabela complemento · % da receita por índice (IGP-M, INPC, IPCA, INCC) · % da receita por prazo de vencimento". Rodapé: "relatório gerencial: lista de imóveis e inquilinos".

**NARRAÇÃO:**
Onde achar o segmento de um fundo.
No **informe mensal**, que todo fundo imobiliário manda à CVM, há um campo chamado segmento de atuação. A CVM tem uma lista fechada: logística, escritórios, shoppings, varejo, hospital, residencial, hotel, educacional, multicategoria e outros. Você baixa tudo nos dados abertos, como aprendeu na aula de onde achar um fundo.
Um cuidado: o rótulo declarado nem sempre é o nome que o mercado usa. Em outubro de 2026, quase metade dos fundos se declarava "multicategoria". Um fundo grande de galpões, com "logística" no nome, se declarava multicategoria. Um de renda urbana se declarava "outros", porque "renda urbana" nem existe na lista da CVM. Por isso, o segmento de verdade se confere olhando os imóveis: a lista do relatório gerencial diz o que o fundo tem.
No **informe trimestral**, há duas informações desta aula: quanto da receita é corrigida por cada índice, IGP-M, INPC, IPCA ou INCC, e quanto da receita vence em cada faixa de prazo. Foi daí que saíram os números do exemplo real.

#### A5 — As crenças erradas

**TELA:** três frases que ganham ✗. "Todo tijolo é igual: é aluguel." "Aluguel corrigido pela inflação sempre ganha da inflação." "O nome do fundo diz o segmento." Cada uma com a resposta ao lado.

**NARRAÇÃO:**
Três crenças erradas.
"Todo tijolo é igual, é aluguel." O aluguel do galpão, o do escritório e o do shopping dependem de coisas diferentes. Uma onda de escritórios novos no mesmo bairro derruba o aluguel de lajes e não muda nada num galpão.
"Aluguel corrigido pela inflação sempre ganha da inflação." O reajuste vem uma vez por ano, depois que a inflação já aconteceu; o índice do contrato pode ser diferente da inflação que você sente; e, quando o mercado está fraco, o inquilino pode pedir para baixar o aluguel na renovação ou na revisão, assunto da próxima aula.
"O nome do fundo diz o segmento." O nome é marketing; o segmento declarado à CVM pode ser "multicategoria"; e o que manda é a lista de imóveis.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: entender o motor de um segmento. Depois, o aprofundamento: a conta do índice e a leitura dos informes.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique para um iniciante o que move a renda de um fundo imobiliário de lajes corporativas e de um de shoppings. Separe o que é regra do que é opinião." A resposta aparece. Marcas: "lajes: vacância da região, aluguel por m² ✓"; "shopping: vendas das lojas, aluguel mínimo + % ✓"; "'shopping é sempre mais seguro' ✗ (opinião vendida como fato)"; "esqueceu os juros, que movem os dois ✗". Lista "confira": "1 · o motor de cada segmento"; "2 · os juros aparecem?"; "3 · opinião marcada como opinião".

**NARRAÇÃO:**
Peça à IA o que move dois segmentos e que separe regra de opinião.
Confira três pontos. O motor de cada um tem de estar lá: vacância e preço por metro quadrado nas lajes, vendas das lojas no shopping. Os juros, que movem os dois, têm de aparecer. E frases como "shopping é mais seguro" são opinião; se a IA as apresenta como fato, desconfie.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Um aluguel de R$ 80.000 por mês é reajustado pelo IGP-M de 12 meses de 6,26% e outro pelo IPCA de 4,82%. Quanto fica cada um, e a diferença no ano?" Confira: "80.000 × 1,0626 = 85.008 ✓; 80.000 × 1,0482 = 83.856 ✓; diferença R$ 1.152/mês, R$ 13.824/ano ✓; somou os índices ou usou o índice do ano errado ✗". "2 · Este é o trecho do informe trimestral do fundo [cole]. Quanto da receita segue cada índice? Qual o segmento declarado no informe mensal?" Confira: "cita o campo ✓; inventou o segmento pelo nome do fundo ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, a conta do reajuste com dois índices. Refaça você mesmo: o aluguel vezes um mais o índice. A IA às vezes soma índices, ou pega o índice de outro período; confira de que mês é o número.
Segundo, cole o trecho do informe trimestral e peça a parte da receita por índice, e o segmento declarado. A IA tende a "adivinhar" o segmento pelo nome do fundo. Exija o campo de onde saiu cada número; se não houver campo, volte ao documento.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "6.5 · contrato típico × atípico".

**NARRAÇÃO:**
Resumindo: o segmento é o tipo de imóvel, e cada segmento tem o seu motor; os juros movem todos ao mesmo tempo, e o índice do aluguel, IPCA ou IGP-M, muda o reajuste de cada um; o segmento de verdade se confere nos imóveis, não no nome.
Na próxima aula, o que está escrito no contrato de aluguel: o típico e o atípico.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Sai a notícia: "três prédios de escritórios novos serão entregues na mesma região no ano que vem". Que fundo isso tende a afetar mais: um de lajes corporativas naquela região ou um de galpões logísticos? Por quê? *(→ §2, A1)*
2. Num ano, o IGP-M de 12 meses foi 3,1% e o IPCA 5,0%. Um fundo tem 80% da receita pelo IGP-M; outro, 80% pelo IPCA. Qual tende a ter reajuste maior naquele ano? *(→ A3, §3)*
3. A Selic sobe forte e, no mesmo dia, cotas de fundos de galpões, de escritórios e de shoppings caem. Nenhum inquilino saiu. Como você explica? *(→ A2, §2)*

<details><summary>Respostas</summary>

1. O de lajes: oferta nova de escritório disputa os mesmos inquilinos, aumenta a vacância e pressiona o aluguel por m² da região; não muda a demanda por galpões. (§2, A1)
2. O que tem a receita pelo IPCA (5,0% contra 3,1%), mantidas as demais coisas; o índice do contrato decide o reajuste. (A3, §3)
3. Os juros movem todo o tijolo: com a renda fixa pagando mais, o investidor exige mais renda da cota, e, com o mesmo aluguel, o preço cai. (A2, §2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha dois fundos de tijolo de segmentos diferentes (caso de estudo, não recomendação). Para cada um, escreva a frase "a renda deste fundo sobe quando…" (§5, A1).
2. Nos dados abertos da CVM (aula 5.7 A2), abra o informe mensal mais recente e anote o **segmento de atuação** declarado de cada um. Ele bate com o que o fundo tem? (A4)
3. No informe trimestral mais recente, anote a parte da receita corrigida por IPCA e por IGP-M (A4). Com o IPCA e o IGP-M de 12 meses do último mês (Banco Central), calcule o reajuste de um aluguel de exemplo de R$ 50.000 por cada índice (A3).

## Frase-resumo

> **O segmento é o tipo de imóvel, e cada segmento tem o seu motor; os juros movem todos ao mesmo tempo, e o índice do aluguel, IPCA ou IGP-M, muda o reajuste de cada um; o segmento de verdade se confere nos imóveis, não no nome.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Segmento | o tipo de imóvel de que o fundo de tijolo vive (logística, lajes, shoppings, renda urbana…) |
| Logística | galpões de armazenagem e distribuição |
| Lajes corporativas | andares de prédios de escritório |
| Shopping center | o fundo tem participação e recebe dos lojistas (aluguel mínimo + % das vendas) |
| Renda urbana / varejo | imóveis de rua: supermercados, agências, escolas, lojas |
| Vacância | a parte do imóvel que está vazia, sem inquilino |
| Indexador do aluguel | o índice de inflação que reajusta o aluguel (IPCA, IGP-M, INPC, INCC) |
| IGP-M | índice de preços da Fundação Getulio Vargas; balança mais que o IPCA |
| Variação positiva | cláusula pela qual o aluguel não cai quando o índice é negativo |
| Segmento de atuação | o campo do informe mensal em que o fundo declara o segmento à CVM |
| Fiagro | fundo de investimento das cadeias do agronegócio, parente do FII |
