# Aula 6.7 — Rendimento × amortização

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · FII I: o que é |
| Duração-alvo | ~9,2 min de narração (≈ 1.610 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno separa, no aviso "Rendimentos e Amortizações", a renda (rendimento) da devolução de capital (amortização); calcula quanto do que caiu na conta é renda e quanto é capital; explica por que a amortização deixa cada cota com menos patrimônio (o valor patrimonial por cota cai); diz de onde costuma vir uma amortização (venda de imóvel, crédito pago antes do prazo, fundo em liquidação); sabe que o tratamento da amortização no imposto não tem norma clara e o que fazer (informe do administrador e contador); e refuta "este mês o fundo pagou mais, então rendeu mais". |
| Pré-requisito | Aula 6.6 (o aviso de rendimento, a data-com e o pagamento); usa a amortização como conceito de fundo fechado (→ aula 5.4 A4), a conta da cota (→ aula 5.1 A2, A3) e o caminho no Fundos.NET (→ aula 5.7 A3, A4) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §3.1 (GRADE: "§3.1 Rendimento × amortização → 6.7"): rendimento = renda; amortização = "o fundo devolvendo parte do dinheiro investido, por exemplo depois de vender um imóvel ou de um CRI ser pago antes do prazo… é o seu capital voltando: o fundo fica menor e cada cota passa a valer menos patrimônio [análise]"; "o aviso 'Rendimentos e Amortizações' no Fundos.NET separa os dois campos"; conta (rendimento R$ 0,08 × amortização R$ 0,30); imposto "não há norma clara; use o informe do administrador e confirme com contador (`06` §4, em aberto)"; crença "esse mês o fundo pagou muito mais"; erro da IA "somar amortização ao rendimento" (§8.3); banco Q13 · `03-fontes-de-dados.md` §2 (formato XML do aviso: `Provento{…, Rendimento{DataBase, ValorProvento, DataPagamento, PeriodoReferencia, RendimentoIsentoIR}, Amortizacao{…}}`) · `06-tributacao-pf.md` §4 (amortização: "guias tratam como devolução de capital (reduz o custo) — aberto — nenhuma norma/Solução de Consulta; usar o informe do administrador e validar com contador") · **Fundos.NET, aviso estruturado "Rendimentos e Amortizações" do ARCH VANGUARDA FII**, id 1408738, https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id=1408738 (entregue 11/12/2026, lido 2026-12-15): código AVUR17, bloco `Rendimento` R$ 0,96 por cota (data-base 16/12/2026, pagamento 23/12/2026, "RendimentoIsentoIR: Sim"), bloco `Amortizacao tipo="Parcial"` R$ 2,44 por cota (mesmas datas; o bloco não tem o campo de isenção); no mesmo aviso, outra classe, AVUR18, só com rendimento de R$ 2,56 · **Fundos.NET, aviso estruturado do MXRF11**, id 1365016, https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id=1365016 (lido 2026-12-15): só bloco `Rendimento`, R$ 0,095, sem bloco de amortização · Lei 8.668/1993, art. 10, parágrafo único (distribuição de lucros) e art. 13, II (cotista responde só pelo valor das cotas), https://www.planalto.gov.br/ccivil_03/leis/l8668.htm (lido 2026-12-15) · "a amortização reduz o valor patrimonial por cota": **[análise]**, conta nossa a partir de cota = PL ÷ cotas · de onde vem a amortização (venda de imóvel, CRI pago antes, liquidação): **[análise]** a partir do caderno · tratamento fiscal da amortização: **[não verificado: aberto]**, nenhuma norma ou Solução de Consulta encontrada (`06` §4) · exemplos com fundos inventados: **[exemplo]** |
| Caso real | O aviso do ARCH VANGUARDA FII (código AVUR17), entregue ao Fundos.NET em 11/12/2026: R$ 0,96 por cota de rendimento e R$ 2,44 por cota de amortização parcial, com data-base 16/12/2026 e pagamento em 23/12/2026. Na conta da corretora, cai R$ 3,40 por cota; renda, só R$ 0,96. Ao lado, o aviso do MXRF11 de outubro, só com rendimento. Casos de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M6 §3.1 no formato módulo → aulas, com o caso real de amortização (ARCH VANGUARDA, dez/2026) no lugar do exemplo só inventado; banco Q13 (como P3). A Q23 do caderno (achar rendimento × amortização no Fundos.NET) fica para a 6.12, como o README do módulo 5 registrou; aqui, a P5 pergunta o campo no aviso. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o extrato de uma corretora, marcado "[exemplo]". Mês após mês, "provento FII: R$ 96", "R$ 95", "R$ 97". De repente, "R$ 340". Um balão: "o fundo rendeu três vezes mais?".

**NARRAÇÃO:**
Todo mês cai mais ou menos o mesmo valor. Um dia, cai três vezes mais. A primeira reação é comemorar: o fundo rendeu muito. Talvez. Ou talvez ele só tenha devolvido uma parte do seu próprio dinheiro. Esta aula ensina a separar as duas coisas, num documento que você já conhece.

### 2. O conceito: renda e capital de volta (≈ 1 min 40 s)

**TELA:** duas torneiras saindo do mesmo fundo. A primeira, "rendimento: aluguel ou juros recebidos e repassados → renda". A segunda, "amortização: parte do capital investido devolvida → o seu dinheiro voltando". As duas desembocam no mesmo copo, "conta da corretora". Embaixo: "no extrato, um número só; no aviso, dois campos".

**NARRAÇÃO:**
Quando um fundo imobiliário paga alguma coisa, o dinheiro pode ter duas naturezas.
O **rendimento** é a renda: o aluguel ou os juros que o fundo recebeu e repassou aos cotistas. É o que a regra dos noventa e cinco por cento, da aula anterior, manda distribuir.
A **amortização** é outra coisa. É o fundo **devolvendo parte do capital** que os cotistas investiram. Você viu a ideia na aula de fundo aberto e fechado: num fundo fechado, que não tem resgate, a amortização é um dos jeitos de o dinheiro voltar ao cotista, sem cancelar as cotas.
No extrato da corretora, as duas chegam juntas, às vezes como um número só. Mas não são a mesma coisa. O rendimento é o fruto da árvore. A amortização é um pedaço da própria árvore.
Por isso, para medir quanto um fundo rende, conte **só o rendimento**. A amortização é capital voltando: se você gastar esse dinheiro achando que é renda, está consumindo o próprio patrimônio.
Onde separar? No aviso aos cotistas de **rendimentos e amortizações**, que você viu na aula anterior. Ele tem um bloco para cada um.

### 3. Exemplo real: um aviso com os dois blocos (≈ 1 min 25 s)

**TELA:** o aviso estruturado do ARCH VANGUARDA FII, entregue ao Fundos.NET em 11/12/2026, com os campos em destaque. "Código: AVUR17". Bloco "Rendimento: R$ 0,96 por cota · data-base 16/12/2026 · pagamento 23/12/2026 · isento de IR: Sim". Bloco "Amortização (parcial): R$ 2,44 por cota · data-base 16/12/2026 · pagamento 23/12/2026". A conta: "na conta: 0,96 + 2,44 = R$ 3,40 por cota · renda: R$ 0,96 (28%) · capital devolvido: R$ 2,44 (72%)". Ao lado, menor, o aviso do MXRF11 de outubro: "Rendimento R$ 0,095 · sem bloco de amortização". Rodapé: "Fundos.NET, avisos ids 1408738 e 1365016, lidos em 15/12/2026 · casos de estudo, não recomendação".

**NARRAÇÃO:**
Um caso real, de dezembro de 2026. Um fundo imobiliário chamado Arch Vanguarda entregou ao Fundos.NET um aviso para uma das classes de cotas, a de código AVUR dezessete.
O aviso tem dois blocos. No de **rendimento**: noventa e seis centavos por cota, isento de imposto. No de **amortização**, marcada como parcial: dois reais e quarenta e quatro centavos por cota. As duas com a mesma data-base e o mesmo dia de pagamento.
Quem tinha a cota na data-base viu cair três reais e quarenta por cota. Desses, só noventa e seis centavos são renda, menos de um terço. O resto é capital voltando.
Compare com o aviso do fundo que acompanha o curso, em outubro: só um bloco, o de rendimento, de nove centavos e meio. Sem amortização. A diferença salta aos olhos quando você abre o documento, e some quando você olha só o extrato.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "dinheiro na mão agora", "pode reinvestir onde quiser". Do outro: "fundo menor", "menos patrimônio por cota", "menos renda daqui para a frente". Etiqueta: "amortização não é bônus: é troca de cota por dinheiro".

**NARRAÇÃO:**
A amortização não é um presente. Você recebe dinheiro agora e decide o que fazer com ele. Em troca, o fundo fica menor, cada cota passa a carregar menos patrimônio, e, em geral, a renda dos meses seguintes também diminui, porque saiu o ativo que a gerava. O dinheiro já era seu; só mudou de lugar.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "anote o rendimento e a amortização em colunas separadas, todo mês; a sua 'renda' é só a primeira".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: na sua planilha de proventos, use duas colunas, rendimento e amortização. A renda que você acompanha mês a mês é só a primeira. A segunda é capital, e merece outro destino.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · ler o aviso, campo por campo", "A2 · a conta: renda, capital e a cota", "A3 · de onde vem uma amortização", "A4 · e o imposto?", "A5 · medir a renda certo, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o rendimento é renda, a amortização é capital de volta, e o aviso separa os dois. Agora, cinco partes: ler o aviso campo por campo, fazer a conta inteira, entender de onde vem uma amortização, o que se sabe sobre o imposto, e como medir a renda sem se enganar.

#### A1 — Ler o aviso, campo por campo

**TELA:** o caminho no Fundos.NET: "tipo de fundo: Fundo Imobiliário · CNPJ · categoria: Aviso aos Cotistas - Estruturado · tipo: Rendimentos e Amortizações". O documento aberto, como uma ficha. Bloco "Rendimento": "data-base (a data-com) · valor por cota · data de pagamento · período de referência · isento de IR: sim/não". Bloco "Amortização": "tipo (parcial ou total) · data-base · valor por cota · data de pagamento". Uma etiqueta: "o bloco de amortização não traz o campo 'isento de IR'". Outra: "um aviso pode ter várias classes, cada uma com seu código e seus valores".

**NARRAÇÃO:**
O aviso fica no Fundos.NET, com a busca que você aprendeu na aula de onde achar um fundo: tipo fundo imobiliário, o CNPJ, e a categoria de avisos aos cotistas, no tipo rendimentos e amortizações. É um documento estruturado: os campos têm sempre o mesmo nome.
No bloco de **rendimento**: a data-base, que é a data-com da aula anterior; o valor por cota; a data de pagamento; o mês a que se refere; e se o rendimento é isento de imposto de renda.
No bloco de **amortização**: o tipo, parcial ou total; a data-base; o valor por cota; e a data de pagamento. Repare que esse bloco não tem o campo de isenção. Ele não é tratado como rendimento.
Dois cuidados. Um aviso pode trazer várias classes de cotas, cada uma com seu código e seus valores, como no caso real, em que outra classe do mesmo fundo recebeu só rendimento. Confira o código da sua cota. E, se houver duas versões do mesmo aviso, vale a de número maior, a reapresentação.

#### A2 — A conta: renda, capital e a cota

**TELA:** a conta do caderno, marcada "[exemplo]": "aviso: rendimento R$ 0,08 · amortização R$ 0,30 por cota · você tem 1.000 cotas". "Cai na conta: 1.000 × 0,38 = R$ 380". "Renda: 1.000 × 0,08 = R$ 80". "Capital devolvido: 1.000 × 0,30 = R$ 300". Depois, o fundo por dentro: "antes: patrimônio R$ 100 milhões ÷ 10 milhões de cotas = R$ 10,00 por cota" → "sai a amortização: 10 milhões × R$ 0,30 = R$ 3 milhões" → "depois: R$ 97 milhões ÷ 10 milhões = R$ 9,70 por cota". Etiqueta: "as cotas são as mesmas; o patrimônio por cota encolheu".

**NARRAÇÃO:**
A conta tem três linhas. Um aviso de exemplo: oito centavos de rendimento e trinta de amortização por cota, e você tem mil cotas.
Cai na conta: mil vezes trinta e oito centavos, trezentos e oitenta reais. Renda: mil vezes oito centavos, oitenta reais. Capital devolvido: mil vezes trinta centavos, trezentos reais.
Agora, olhe o fundo por dentro, com a conta da cota da primeira aula do módulo cinco: patrimônio dividido pelo número de cotas. Um fundo com cem milhões de patrimônio e dez milhões de cotas vale dez reais por cota. Ele amortiza trinta centavos por cota: saem três milhões do caixa. Ficam noventa e sete milhões para as mesmas dez milhões de cotas. Nove reais e setenta por cota.
As cotas não foram canceladas, como você viu na aula de fundo fechado. Mas cada uma carrega menos patrimônio. Raciocínio nosso: por isso a cota na bolsa tende a cair perto do valor amortizado quando passa a data-base, como acontece com o rendimento na ex-data. A diferença é que, aqui, o patrimônio por cota também diminuiu de forma permanente.

#### A3 — De onde vem uma amortização

**TELA:** três cartões, marcados "[análise]". "1 · venda de um imóvel: o fundo vende um prédio e devolve parte do dinheiro, em vez de comprar outro". "2 · um crédito pago antes do prazo: o devedor de um CRI quita antes, e o fundo devolve o principal". "3 · fim do fundo: em liquidação, o fundo vende tudo e devolve aos poucos, até a amortização total". Embaixo: "por que amortizar? Quando o gestor não tem onde aplicar bem o dinheiro, ou quando o fundo está acabando (o motivo vem no fato relevante ou no comunicado)".

**NARRAÇÃO:**
Raciocínio nosso, a partir de como os fundos funcionam: a amortização costuma aparecer em três situações.
A primeira é a **venda de um imóvel**. O fundo vende um prédio e, em vez de comprar outro, devolve parte do dinheiro aos cotistas.
A segunda é um **crédito pago antes do prazo**. Num fundo que compra dívidas imobiliárias, o devedor quita antes, e o fundo devolve o principal.
A terceira é o **fim do fundo**. Em liquidação, o fundo vende o que tem e devolve aos poucos, até a amortização total.
Por que devolver, em vez de reinvestir? Às vezes o gestor não acha onde aplicar o dinheiro com o retorno que o fundo precisa. Às vezes o fundo está acabando. O motivo aparece num fato relevante ou num comunicado, que você acha na mesma busca do Fundos.NET. Leia antes de concluir qualquer coisa.
E uma consequência: com menos imóveis ou menos crédito, a renda dos meses seguintes tende a cair. Quem olha só o rendimento do mês seguinte e acha que o fundo "piorou" esquece que o fundo ficou menor.

#### A4 — E o imposto?

**TELA:** um cartão amarelo, "em aberto". "Rendimento: isento para a pessoa física, nas condições da aula 6.9". "Amortização: guias de mercado tratam como devolução de capital, que reduz o custo das suas cotas". "Mas: nenhuma norma nem Solução de Consulta da Receita encontrada (pesquisa de 15/12/2026)". Três passos: "1 · guarde o aviso", "2 · use o informe de rendimentos do administrador ou da corretora", "3 · confirme com um contador antes de vender ou declarar".

**NARRAÇÃO:**
O rendimento tem regra clara: para a pessoa física, é isento, nas condições que a aula de imposto do FII detalha.
A amortização, não. Os guias de mercado tratam a amortização como devolução de capital, que reduz o custo das suas cotas. Isso mexeria no preço médio e, portanto, no lucro quando você vender. Mas a pesquisa do curso não achou norma nem resposta oficial da Receita sobre isso. É um ponto **em aberto**.
O que fazer: guarde o aviso, use o informe de rendimentos que o administrador ou a corretora mandam todo ano, e confirme com um contador antes de vender ou declarar. Aqui, a aula ensina a dúvida certa, não uma regra que não existe.

#### A5 — Medir a renda certo, e as crenças erradas

**TELA:** uma tabela de doze meses, "[exemplo]": dez meses com "rendimento R$ 0,08, amortização —", um mês com "rendimento R$ 0,08, amortização R$ 0,30", outro com "rendimento R$ 0,07, amortização —". Duas somas: "tudo o que caiu: R$ 1,25 ✗" e "só rendimento: R$ 0,95 ✓". Depois, três frases que ganham ✗: "pagou mais, então rendeu mais", "amortização é bônus", "amortização é renda isenta, como o rendimento".

**NARRAÇÃO:**
Quando você somar o que um fundo pagou em doze meses, para comparar com a régua do módulo três ou, mais adiante, para calcular o rendimento sobre o preço, some **só** o rendimento. Na tabela de exemplo, somar tudo dá um real e vinte e cinco; somar só a renda dá noventa e cinco centavos. A primeira conta infla a renda em mais de trinta por cento.
Agora, as crenças erradas.
"Este mês o fundo pagou mais, então rendeu mais." Pode ser amortização. Abra o aviso antes de comemorar.
"Amortização é um bônus." É o seu capital voltando, e o fundo fica menor.
"Amortização é renda isenta, como o rendimento." O aviso nem traz o campo de isenção para ela, e o tratamento no imposto está em aberto.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: separar o que é renda num aviso. Depois, o aprofundamento: a conta da cota e a pergunta do imposto.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Este é o aviso de rendimentos e amortizações de um FII [cole o texto do aviso]. Separe, por cota, o rendimento e a amortização, e diga quanto é renda." A resposta aparece. Marcas: "leu os dois blocos ✓"; "renda = só o rendimento ✓"; "'o fundo pagou R$ 3,40 de renda' ✗"; "trocou a classe (outro código) ✗". Lista "confira": "1 · os dois valores batem com o aviso", "2 · renda = só rendimento", "3 · o código é o da sua cota".

**NARRAÇÃO:**
Cole o texto do aviso e peça à IA para separar rendimento e amortização. Confira três pontos. Os dois valores têm de bater com o documento. A renda tem de ser só o rendimento; o erro mais comum de um assistente é somar tudo e dizer que o fundo pagou mais. E, se o aviso tiver mais de uma classe, confira se ela leu o código da sua cota.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Um fundo tem patrimônio de R$ 240 milhões e 20 milhões de cotas. Amortiza R$ 0,60 por cota. Qual o patrimônio por cota antes e depois?" Confira: "12,00 → 11,40 ✓; refaça a conta (A2) ✓; 'a cota não muda porque o número de cotas não muda' ✗". "2 · A amortização de FII paga imposto? Cite a norma." Confira: "diz que o tema está em aberto e manda confirmar com contador ✓; cita uma 'regra da Receita' sem número nem link ✗; diz 'é isenta como o rendimento' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, a conta da cota. Dê à IA o patrimônio, o número de cotas e a amortização, e peça o patrimônio por cota antes e depois. Refaça a conta você mesmo. Um erro típico é dizer que a cota não muda porque o número de cotas é o mesmo.
Segundo, o imposto. Pergunte se a amortização paga imposto e peça a norma. A resposta certa diz que o tema está em aberto e manda confirmar com um contador. Desconfie de uma "regra da Receita" sem número, e de quem diz que amortização é isenta como o rendimento.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: quando o fundo cria cotas novas".

**NARRAÇÃO:**
Resumindo: rendimento é renda; amortização é o seu capital voltando, e deixa cada cota com menos patrimônio. O aviso separa os dois, e a sua conta de renda usa só o rendimento.
Até aqui, o dinheiro saiu do fundo para você. Na próxima aula, o caminho contrário: quando o fundo cria cotas novas para levantar dinheiro, e o que isso faz com a sua fatia.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. O aviso de um FII diz: rendimento R$ 0,11 e amortização R$ 0,90 por cota. Você tem 400 cotas. Quanto cai na conta, quanto é renda e quanto é capital? *(→ §2, A2)*
2. Um amigo diz que o fundo dele "rendeu 15% em um mês", porque recebeu R$ 1.500 sobre R$ 10.000 investidos. O que você pergunta antes de acreditar? *(→ §3, A5)*
3. Você vai somar os proventos de 12 meses de um fundo para comparar com o CDI. Um dos meses teve amortização. O que entra na soma? *(→ A5)*

<details><summary>Respostas</summary>

1. Na conta: 400 × 1,01 = R$ 404. Renda: 400 × 0,11 = R$ 44. Capital: 400 × 0,90 = R$ 360. (§2, A2)
2. Se houve amortização: abrir o aviso "Rendimentos e Amortizações" e ver quanto foi rendimento e quanto foi capital devolvido. (§3, A5)
3. Só o rendimento de cada mês; a amortização fica de fora, porque é capital voltando. (A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha um fundo imobiliário do IFIX (caso de estudo, não recomendação) e ache o CNPJ (aula 5.7 A1).
2. No Fundos.NET, busque os avisos "Rendimentos e Amortizações" dos últimos 12 meses (A1; aula 5.7 A3).
3. Monte uma tabela com duas colunas, rendimento e amortização, por mês (§5, A5).
4. Some só o rendimento. Se algum mês teve amortização, procure o fato relevante ou comunicado do mesmo período e anote o motivo (A3).
5. Se houve amortização, calcule o que ela fez com o patrimônio por cota, usando o patrimônio e as cotas do informe mensal do mês anterior (A2; aula 5.1 A2).

## Frase-resumo

> **Rendimento é renda; amortização é o seu capital voltando, e deixa cada cota com menos patrimônio. O aviso separa os dois, e a sua conta de renda usa só o rendimento.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Rendimento | a renda distribuída: aluguel ou juros recebidos pelo fundo e repassados |
| Amortização | devolução de parte do capital investido, sem cancelar cotas; não é renda |
| Amortização parcial / total | devolve parte do capital / devolve tudo, em geral no fim do fundo |
| Aviso "Rendimentos e Amortizações" | documento estruturado do Fundos.NET com um bloco para cada tipo de pagamento |
| Data-base | a data-com do pagamento: quem tem a cota no fim do dia recebe |
| Patrimônio por cota (valor patrimonial da cota) | patrimônio líquido ÷ número de cotas; cai quando há amortização |
| Liquidação do fundo | encerramento: o fundo vende o que tem e devolve o dinheiro aos cotistas |
