# Aula 10.5 — DVA, DMPL, notas e o parecer do auditor

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Contabilidade para investidor |
| Duração-alvo | ~9,0 min de narração (≈ 1574 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diz o que cada peça restante do pacote de demonstrações traz: a DVA (quanto de riqueza a empresa criou e como a dividiu entre funcionários, governo, credores e acionistas), a DMPL (o filme do patrimônio líquido: lucro, dividendos, aumentos de capital, outros resultados abrangentes), as notas explicativas (políticas, estimativas, dívidas, processos, partes relacionadas) e o relatório do auditor independente; lê a opinião do auditor e a classifica (sem ressalva, com ressalva, adversa, abstenção), entende a base de uma ressalva e os principais assuntos de auditoria, e sabe o que a auditoria não garante. |
| Pré-requisito | Aula 10.4 (o pacote de demonstrações até a DFC); usa o PL (→ aula 10.2 A4), a DRE (→ aula 10.3 §3) e a dívida do balanço (→ aula 10.2 A3) |
| Fontes (internas, não narradas) | `09-analise-fundamentalista.md` AF2 ("DVA, DMPL, notas, parecer") e §3 ("DVA, peculiaridade brasileira"; "parecer de auditoria e relatório da administração", ementas USP) · **Lei 6.404/1976, art. 176** (demonstrações obrigatórias, com a DVA "se companhia aberta"), https://www.planalto.gov.br/ccivil_03/leis/l6404consol.htm (lido 2026-12-15) · **NBC TA 705** (CFC, 2016), itens 7–10 (opinião com ressalva: distorções "relevantes, mas não generalizadas"; adversa: "relevantes e generalizadas"; abstenção: sem evidência suficiente e possíveis efeitos "relevantes e generalizados"), https://portalrestore.cfc.org.br/wp-content/uploads/2016/01/NBCTA705_aud.docx (lido 2026-12-15) · **CVM Dados Abertos, DFP 2025**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (lido 2026-12-15): `..._DVA_con_2025.csv` da WEG (R$ mil: receitas 44.630.263; insumos adquiridos de terceiros 23.715.606; valor adicionado bruto 20.914.657; depreciação 1.001.296; recebido em transferência 2.310.698; total a distribuir 22.224.059; pessoal 8.705.902; impostos, taxas e contribuições 4.553.026; remuneração de capitais de terceiros 2.189.173; remuneração de capitais próprios 6.775.958, sendo JCP 1.662.728, dividendos 2.153.023, lucros retidos 2.560.468, não controladores 399.739); `..._DMPL_con_2025.csv` da WEG (PL de 23.125.217 para 18.553.364; aumento de capital de 5.000.000 com reservas de lucro; dividendos 2.153.023; JCP 1.662.728; "dividendos com reservas" 5.196.349; lucro 6.775.958; outros resultados abrangentes −882.577, dos quais ajustes de conversão −886.390); `..._parecer_2025.csv`: relatório da KPMG sobre a WEG (Joinville, 24/02/2026, sem ressalva; principais assuntos: recuperabilidade do ágio e receita de contratos com clientes, "Notas 2.21, 2.22, 21 e 22"); relatório da Ernst & Young sobre a **Brava Energia** (Rio de Janeiro, 11/03/2026, **opinião com ressalva**: índice "Dívida Financeira Líquida/EBITDA Ajustado… não foi atendido em 31 de dezembro de 2024"; pelo CPC 26, itens 73–74, as dívidas deveriam ir para o passivo circulante; "passivo circulante estava subavaliado e o passivo não circulante estava superavaliado em… R$ 7.559.364 mil no consolidado"; o auditor anterior já havia ressalvado o tema; a opinião não abrange o relatório da administração); contagem nossa no mesmo arquivo: 674 companhias com relatório do auditor na DFP 2025, das quais 643 sem ressalva, 20 com ressalva, 2 adversas e 9 com abstenção ("negativa de opinião") · **CVM Dados Abertos, DFP 2021 e DFP 2022** (https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2021.zip e …_2022.zip, lidos 2026-12-15): Americanas, relatório da PwC de 24/02/2022 sobre 2021, **sem ressalva**; relatório da BDO de 14/11/2023 sobre 2022, **abstenção de opinião**, que cita o fato relevante de 11/01/2023 ("inconsistências em lançamentos contábeis… na dimensão de R$ 20 bilhões") e "incerteza relevante de continuidade operacional" |
| Caso real | Três relatórios de auditor tirados do arquivo oficial da CVM: a WEG (2025, sem ressalva, com dois principais assuntos), a Brava Energia (2025, com ressalva: R$ 7,56 bilhões de dívida que deveria estar no curto prazo em 2024, por quebra de cláusula) e a Americanas (2021 sem ressalva; 2022 com abstenção, depois do anúncio de inconsistências de R$ 20 bilhões). E a DVA e a DMPL da WEG de 2025. Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). O caso Americanas aparece aqui só pelo lado do auditor; o mecanismo da fraude e os números reapresentados são da aula 10.9. Dividendos e JCP aparecem como movimentos do PL; o imposto de cada um é da aula 11.3 (só menção). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um pacote de demonstrações aberto sobre a mesa: "balanço · DRE · DFC" em destaque, e, mais atrás, "DVA · DMPL · notas explicativas · relatório do auditor". Uma lupa sobre a última folha. Legenda: "a folha que quase ninguém lê".

**NARRAÇÃO:**
Você já sabe ler balanço, resultado e caixa. Mas o pacote que a empresa entrega tem mais folhas. E a mais curta delas, o relatório do auditor, às vezes é a mais importante: é onde um profissional de fora diz se pode confiar no resto. Esta aula fecha o pacote.

### 2. O conceito: as quatro peças que faltam (≈ 1 min 45 s)

**TELA:** quatro cartões. "DVA: quanta riqueza a empresa criou e para quem foi (obrigatória para companhia aberta)". "DMPL: o filme do patrimônio líquido no ano". "Notas explicativas: o que está por trás de cada número". "Relatório do auditor: a opinião de um profissional independente sobre se as demonstrações são confiáveis". Rodapé: "Lei 6.404/1976, art. 176".

**NARRAÇÃO:**
Faltam quatro peças.
A **demonstração do valor adicionado**, a DVA, mostra quanta riqueza a empresa criou no ano, além do que comprou de outras empresas, e como dividiu essa riqueza: funcionários, governo, credores e acionistas. Pela lei, só companhia aberta é obrigada a publicá-la. É uma peculiaridade brasileira.
A **demonstração das mutações do patrimônio líquido**, a DMPL, é o filme do patrimônio líquido: começa no saldo do ano anterior, soma o lucro, tira os dividendos, mostra aumentos de capital, e chega ao saldo final.
As **notas explicativas** são o texto que acompanha os números: as regras contábeis usadas, as estimativas, os prazos das dívidas, os processos, as transações com partes ligadas aos donos. Todo número importante tem uma nota.
E o **relatório do auditor independente**: uma empresa de auditoria, de fora, examina as demonstrações e dá uma opinião. Sem problemas relevantes, a opinião é **sem ressalva**. Com problemas, a opinião é modificada, em três graus que você vai ver no aprofundamento.

### 3. Exemplo real: três relatórios de auditor (≈ 1 min 35 s)

**TELA:** três cartões com o cabeçalho de cada relatório, tirados do arquivo de pareceres da CVM. "WEG, 2025 · KPMG · 24/02/2026 · Opinião: sem ressalva · principais assuntos: ágio, receita". "Brava Energia, 2025 · Ernst & Young · 11/03/2026 · Opinião com ressalva: dívida de R$ 7,56 bi que deveria estar no curto prazo em 2024". "Americanas, 2022 · BDO · 14/11/2023 · Abstenção de opinião". Rodapé: "CVM, Dados Abertos, DFP 2025 e 2022. Casos de estudo".

**NARRAÇÃO:**
Três relatórios reais, do arquivo oficial da CVM.
O da WEG sobre 2025, da KPMG: sem ressalva. O auditor diz que as demonstrações representam adequadamente a empresa, e lista os assuntos a que deu mais atenção: o valor do ágio de aquisições e a receita de contratos com clientes.
O da Brava Energia, petroleira, sobre 2025, da Ernst e Young: **com ressalva**. No fim de 2024, a empresa não cumpriu um índice de dívida previsto nos contratos dos credores. Pela norma, essas dívidas deveriam ter passado para o curto prazo, e a empresa não fez isso. O auditor quantificou: sete bilhões e meio de reais no lugar errado. O resto das demonstrações está adequado, exceto por isso.
E o da Americanas sobre 2022, da BDO: **abstenção de opinião**. O auditor diz, literalmente, que não expressa opinião, porque não conseguiu evidência suficiente. Foi depois de a empresa anunciar inconsistências contábeis da ordem de vinte bilhões de reais.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Ler tudo: dezenas de páginas de notas". "Ler só os números: perder dívidas, processos e estimativas". No meio, um roteiro curto: "relatório do auditor → notas dos números que importam".

**NARRAÇÃO:**
Um pacote completo tem dezenas, às vezes centenas, de páginas de notas. Ler tudo, toda vez, é impossível. Ler só os números é arriscado: as cláusulas da dívida e os processos moram nas notas. A troca é ter um roteiro: primeiro o auditor, depois as notas dos números que pesam na sua análise.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "abra o relatório do auditor antes de qualquer número".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: abra o relatório do auditor antes de qualquer número. Leva dois minutos, e diz se vale a pena gastar as próximas duas horas com aquela empresa.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a DVA da WEG", "A2 · a DMPL da WEG", "A3 · as notas: o que procurar", "A4 · o relatório do auditor, parte por parte", "A5 · o que a auditoria não garante, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: as quatro peças, e três relatórios de auditor reais. Agora, cinco partes: a DVA e a DMPL da WEG em números, como navegar nas notas, o relatório do auditor parte por parte, e o que a auditoria não garante, com as crenças erradas.

#### A1 — A DVA da WEG

**TELA:** a DVA consolidada da WEG em 2025, R$ bilhões, como um funil. "Receitas 44,63 − insumos comprados de terceiros 23,72 = valor adicionado bruto 20,91 − depreciação 1,00 = líquido 19,91 + recebido em transferência (receitas financeiras) 2,31 = a distribuir 22,22". Uma pizza: "pessoal 8,71 (39%) · impostos 4,55 (20%) · credores (juros e aluguéis) 2,19 (10%) · acionistas 6,78 (30%): JCP 1,66, dividendos 2,15, retido 2,56, não controladores 0,40".

**NARRAÇÃO:**
A DVA começa nas receitas, com os impostos sobre a venda incluídos, e tira o que a empresa comprou de outras: materiais, energia, serviços. O que sobra é o que ela acrescentou. Na WEG, vinte bilhões e novecentos milhões. Tira a depreciação e soma o que recebeu de fora, como juros sobre o caixa: vinte e dois bilhões e duzentos milhões para distribuir.
E para quem foram? Trinta e nove por cento para os funcionários, em salários e benefícios. Vinte por cento para o governo, em impostos de todo tipo, não só sobre o lucro. Dez por cento para credores, em juros e aluguéis. E trinta por cento para os acionistas, entre dividendos, juros sobre capital próprio, lucro retido e a parte dos sócios das filiais.
Para que serve? Para ver quem fica com a riqueza que a empresa cria. Uma empresa em que o governo ou os credores levam uma fatia cada vez maior está, aos poucos, trabalhando para outros. E a linha de impostos da DVA mostra o peso total dos tributos, que a DRE espalha.

#### A2 — A DMPL da WEG

**TELA:** a DMPL consolidada da WEG em 2025, R$ bilhões, como uma ponte. "PL inicial 23,13 + lucro 6,78 − outros resultados abrangentes 0,88 (câmbio das filiais) − dividendos 2,15 − JCP 1,66 − dividendos com reservas de anos anteriores 5,20 − outros movimentos 1,46 = PL final 18,55". Ao lado, um movimento que não muda o total: "capital +5,00 / reservas −5,00".

**NARRAÇÃO:**
A DMPL explica uma surpresa que você viu no balanço. O patrimônio líquido da WEG caiu de vinte e três vírgula um para dezoito vírgula seis, num ano de lucro. Como?
A ponte: começa em vinte e três vírgula um. Soma seis vírgula oito de lucro. Tira quase nove décimos de outros resultados abrangentes, quase tudo o efeito do câmbio sobre as filiais. Tira dividendos e juros sobre capital próprio do ano, três vírgula oito. E tira cinco vírgula dois de dividendos pagos com **reservas**: lucros de anos anteriores, que estavam guardados, distribuídos agora. Com outros movimentos menores, chega a dezoito vírgula seis.
Repare também numa linha que não muda o total: cinco bilhões saíram das reservas e foram para o capital social. É só uma troca de gaveta dentro do PL.
Para o investidor, a DMPL responde: quanto do lucro a empresa devolveu e quanto guardou, e se mexeu no capital.

#### A3 — As notas: o que procurar

**TELA:** um índice típico de notas, com seis itens marcados. "1 · Contexto operacional". "2 · Políticas contábeis e estimativas (ex.: WEG, notas 2.21 e 2.22, receita)". "Empréstimos e financiamentos: prazos, taxas, moedas e cláusulas (covenants)". "Provisões e passivos contingentes: processos". "Partes relacionadas: negócios com controladores, diretores e empresas ligadas". "Eventos subsequentes: o que aconteceu depois da data do balanço". Ao lado, "Brava: nota 2.1.1, a quebra de cláusula".

**NARRAÇÃO:**
As notas seguem uma ordem parecida em todas as empresas. Seis delas valem a leitura quase sempre.
A primeira, **contexto operacional**: o que a empresa faz e se aconteceu algo grande no ano.
**Políticas contábeis e estimativas**: as regras escolhidas, como quando a receita é reconhecida. É lá que a WEG explica a receita de contratos, nas notas que o auditor citou.
**Empréstimos e financiamentos**: prazos, taxas, moeda e as **cláusulas**, as condições que os credores exigem, como um índice máximo de dívida. Foi uma nota assim, na Brava, que mostrou a quebra.
**Provisões e passivos contingentes**: processos que a empresa espera perder, provisionados, e os que talvez perca, só descritos.
**Partes relacionadas**: negócios com o controlador, diretores e empresas ligadas a eles. Um preço camarada aqui tira dinheiro do minoritário.
E **eventos subsequentes**: o que aconteceu entre a data do balanço e a publicação.
O caminho prático: ache o número que importa na sua análise e vá à nota que ele cita.

#### A4 — O relatório do auditor, parte por parte

**TELA:** o relatório em blocos. "Opinião (o veredito)". "Base para a opinião (por quê; numa ressalva, qual o problema e quanto)". "Incerteza relevante sobre continuidade (se houver)". "Principais assuntos de auditoria (onde o auditor olhou mais)". "Outras informações (o relatório da administração: lido, não auditado)". "Responsabilidades". Depois, a tabela da NBC TA 705: "relevante, não generalizado → com ressalva · relevante e generalizado → adversa · sem evidência, efeitos possivelmente generalizados → abstenção". E a contagem: "DFP 2025: 674 companhias · 643 sem ressalva · 20 com ressalva · 2 adversas · 9 abstenções".

**NARRAÇÃO:**
O relatório tem uma ordem fixa. Primeiro, a **opinião**, o veredito. Depois, a **base** da opinião; quando há ressalva, é ali que o auditor diz qual é o problema e, se puder, quanto vale. Se houver dúvida séria de que a empresa consiga continuar operando, aparece um parágrafo de **incerteza relevante sobre a continuidade**. Depois, os **principais assuntos de auditoria**: onde o auditor gastou mais atenção, o que não é um problema, mas mostra onde o julgamento é difícil.
A norma brasileira de auditoria define três graus de opinião modificada. **Com ressalva**: há um problema relevante, mas limitado; o resto vale. **Adversa**: o problema é relevante e espalhado; as demonstrações, no conjunto, não representam a empresa. **Abstenção**: o auditor não conseguiu evidência suficiente, e os efeitos possíveis são grandes demais para opinar.
Quanto isso é raro? No arquivo da CVM das demonstrações de 2025, de seiscentas e setenta e quatro companhias, seiscentas e quarenta e três tiveram opinião sem ressalva. Vinte, com ressalva. Duas, adversa. Nove, abstenção. Uma opinião modificada é exceção, e merece atenção.

#### A5 — O que a auditoria não garante, e as crenças erradas

**TELA:** uma régua "segurança razoável, não garantia". Um cartão: "Americanas, 2021: relatório sem ressalva (PwC, 24/02/2022) → 11/01/2023: anúncio de inconsistências de R$ 20 bi". Outro: "Brava: a ressalva é sobre classificação da dívida, não sobre fraude". Depois, três frases que ganham ✗: "auditado quer dizer sem fraude", "ressalva quer dizer fraude", "o relatório da administração também é auditado".

**NARRAÇÃO:**
O próprio relatório diz o limite: o auditor busca **segurança razoável**, um nível alto, mas não uma garantia.
E as crenças erradas.
"Auditado quer dizer sem fraude." As demonstrações da Americanas de 2021 tiveram opinião sem ressalva, em fevereiro de 2022. Em janeiro de 2023, a empresa anunciou inconsistências da ordem de vinte bilhões de reais. A última aula do módulo conta essa história.
"Ressalva quer dizer fraude." Não: a ressalva da Brava é sobre onde a dívida foi classificada. O valor da dívida estava lá; a ressalva diz que parte dela vencia antes do que o balanço mostrava. É grave para quem lê a liquidez, mas não é desvio.
"O relatório da administração é auditado." Não é. O texto bonito no começo do pacote é da diretoria; o auditor só lê, procura contradições com os números, e diz expressamente que não opina sobre ele.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: classificar a opinião de um relatório. Depois, o aprofundamento: a DVA, a DMPL e as notas.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Leia este relatório do auditor [cole o texto, de um arquivo oficial] e responda: qual o tipo de opinião, qual a base, e quais os principais assuntos de auditoria. Cite as frases." A resposta. Marcas: "tipo e frase da opinião ✓"; "confundiu principal assunto de auditoria com ressalva ✗"; "chamou 'ênfase' de ressalva ✗". Lista "confira": "1 · o título da seção de opinião"; "2 · a base tem valor?"; "3 · principal assunto ≠ problema".

**NARRAÇÃO:**
Cole o relatório do auditor de uma empresa e peça: o tipo de opinião, a base, e os principais assuntos, com as frases do texto.
Confira três pontos. O tipo está no título da seção de opinião: "opinião", "opinião com ressalva", "opinião adversa", "abstenção". Se houver ressalva, a base diz o valor? E o erro mais comum da IA: tratar um principal assunto de auditoria como se fosse um problema. Não é: é onde o auditor olhou com mais cuidado.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Com esta DVA [cole], diga em % para quem foi o valor adicionado." Confira: "pessoal, impostos, terceiros, próprio somam 100% ✓; usou a receita como base ✗". "2 · Com esta DMPL [cole], explique por que o PL caiu num ano de lucro." Confira: "dividendos com reservas e câmbio ✓; tratou o aumento de capital com reservas como dinheiro novo ✗". "3 · Nas notas [cole a de empréstimos], há cláusulas de dívida? Foram cumpridas?" Confira: "cita o índice e o limite ✓; 'não encontrei' sem dizer onde procurou ✗".

**NARRAÇÃO:**
Três pedidos.
Primeiro, a DVA: para quem foi a riqueza, em percentual. Confira se a base é o valor adicionado a distribuir, não a receita, e se as fatias somam cem.
Segundo, a DMPL: por que o patrimônio líquido caiu num ano de lucro. A IA costuma errar num ponto: tratar o aumento de capital feito com reservas como se fosse dinheiro novo dos sócios. Não entrou um real; foi troca de gaveta.
Terceiro, a nota de empréstimos: há cláusulas, e foram cumpridas? Só aceite a resposta com o índice, o limite e a frase da nota.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a DVA mostra quem fica com a riqueza criada; a DMPL, o filme do patrimônio líquido; as notas, o que está por trás de cada número; e o auditor, se dá para confiar, com quatro graus de opinião. Auditoria dá segurança razoável, não garantia.
Na próxima aula, onde achar tudo isso: a DFP, o ITR e os dados abertos da CVM.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. O relatório do auditor de uma empresa diz: "exceto pelos efeitos do assunto descrito na seção Base para opinião com ressalva…". O que isso significa, e o que você faz a seguir? *(→ A4, §3)*
2. Uma DVA mostra R$ 10 bi a distribuir: pessoal 3,5; impostos 2,5; juros e aluguéis 3,0; acionistas 1,0. O que chama a atenção? *(→ A1)*
3. Um amigo diz: "As contas dessa empresa são auditadas por uma grande firma, então não tem fraude." O que você responde? *(→ A5)*

<details><summary>Respostas</summary>

1. Opinião **com ressalva**: há um problema relevante, mas limitado; o resto vale. Ler a base (qual o problema e quanto), ir à nota citada e refazer a análise com o efeito (ex.: dívida no curto prazo). (A4, §3)
2. Os credores levam **30%**, três vezes os acionistas (**10%**): empresa muito endividada, trabalhando em boa parte para pagar juros. (A1)
3. A auditoria dá segurança razoável, não garantia; a Americanas teve opinião sem ressalva sobre 2021 e anunciou inconsistências de R$ 20 bi em janeiro de 2023. (A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Com a DVA da WEG da parte A1, calcule as quatro fatias em % e escreva em uma frase quem fica com a maior parte (A1).
2. Refaça a ponte da DMPL da parte A2 e confira se chega a R$ 18,55 bi (A2).
3. Leia o trecho do relatório da Brava citado na seção 3 e diga: tipo de opinião, qual o problema, quanto vale e em que nota a empresa trata o tema (§3, A3, A4).

## Frase-resumo

> **A DVA mostra quem fica com a riqueza criada; a DMPL, o filme do patrimônio líquido; as notas, o que está por trás de cada número; e o auditor, se dá para confiar. Auditoria dá segurança razoável, não garantia.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| DVA | demonstração do valor adicionado: a riqueza criada e como foi dividida; obrigatória para companhia aberta |
| Valor adicionado | receitas menos o que foi comprado de outras empresas |
| DMPL | demonstração das mutações do patrimônio líquido: do saldo inicial ao final do PL |
| Reservas de lucros | lucros guardados de anos anteriores; podem ser distribuídos ou virar capital |
| Notas explicativas | o texto que explica regras, estimativas e detalhes de cada número |
| Covenant (cláusula restritiva) | condição exigida pelos credores, como um índice máximo de dívida |
| Partes relacionadas | controlador, diretores e empresas ligadas a eles |
| Passivo contingente | obrigação possível, ainda incerta, descrita nas notas |
| Eventos subsequentes | fatos entre a data do balanço e a publicação |
| Relatório do auditor independente | a opinião de um auditor de fora sobre as demonstrações |
| Opinião sem ressalva | as demonstrações representam a empresa adequadamente |
| Opinião com ressalva | adequadas, exceto por um problema relevante e limitado |
| Opinião adversa | o problema é relevante e espalhado; o conjunto não representa a empresa |
| Abstenção de opinião | o auditor não conseguiu evidência suficiente para opinar |
| Principais assuntos de auditoria | os temas em que o auditor gastou mais atenção; não são ressalvas |
| Incerteza relevante sobre continuidade | dúvida séria de que a empresa consiga continuar operando |
| Segurança razoável | nível alto de confiança, que não é garantia |
| Relatório da administração | texto da diretoria; o auditor lê, mas não opina sobre ele |
