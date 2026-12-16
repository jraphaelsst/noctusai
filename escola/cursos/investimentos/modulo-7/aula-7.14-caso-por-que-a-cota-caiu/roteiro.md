# Aula 7.14 — Caso: por que a cota caiu

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~10,5 min de narração (≈ 1.832 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno interpreta uma queda de cota com as **três conferências** (os parecidos caíram junto e os juros subiram? era ex-data? saiu documento na véspera?) e classifica cada trecho como mercado (macro), provento (mecânico) ou fundamento; monta uma cesta de comparação com fundos do mesmo tipo e de outro tipo e com a taxa do Tesouro IPCA+ longo; lê o caso do MXRF11 de outubro a dezembro de 2026 trecho a trecho; desconfia da notícia achada depois do gráfico; e fecha o módulo com a ficha completa de um FII (exercício do módulo, parte 2), usando cada aula do módulo 7. |
| Pré-requisito | Aulas 7.5 (resultado × distribuição e a régua de fôlego, → aula 7.5 A1, A3), 7.6 (P/VP, → aula 7.6 A1) e 7.9 (marcação e duration da carteira de CRIs, → aula 7.9 A4); 7.13 (juro longo real move as cotas, → aula 7.13 A4); usa a conta da ex-data (→ aula 6.6 A3), o corte do provento (→ aula 6.11 §3), o IFIX para separar fundo e mercado (→ aula 6.11 A4), juros sobem, preço cai (→ aula 2.4 A4), a marcação a mercado (→ aula 3.6 A5), o dia de 26/10/2026 (→ aula 4.5 §3), a planilha do Tesouro (→ aula 3.8 A2, A3) e o Fundos.NET com data e versão (→ aula 5.7 A4) |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §7 inteiro (GRADE: "§7 Caso da queda → 7.14"): método da skill `investimentos-cotacao-x-eventos`; tabela de seis trechos (MXRF11 × mediana de papel × o que os dados mostram × classificação); por que cai na ex-data; por que juros mexem no preço (no 26/10, Prefixado 2031 −10% e IPCA+ 2035 −9,4%); as três conferências; "O que o caso ensina" (4 itens); O11; banco B19, B26; Checagem 8; e o exercício do caderno (7 passos), que vira a parte 2 do exercício do módulo · **Skill `.claude/skills/investimentos-cotacao-x-eventos/SKILL.md`** (v0.1.0, 2026-12-15): cesta como grupo de controle; Tesouro do mesmo dia; excesso = alvo − pares; ruído = desvio-padrão do excesso, "|excesso| < 2× ruído = ruído"; comunicados com hora de entrega (depois das 18h ⇒ pregão seguinte); ex-data = primeiro pregão após a data-base, queda esperada ≈ provento ÷ preço; notícias por último, aceitas só se baterem com o dado; classes macro · provento · fundamento · indefinido · **B3, COTAHIST 2026** (uso pessoal; só números arredondados), cesta de 7 fundos de papel (CPTS11, HGCR11, KNCR11, KNIP11, RBRR11, RECR11, VGIR11) e 3 de tijolo (HGLG11, KNRI11, XPML11), dados reprocessados em 2026-12-15: MXRF11 R$ 9,44 (23/10) → R$ 8,88 (30/10) → R$ 8,39 (04/11) → R$ 8,92 (09/11) → R$ 8,32 (23/11) → R$ 8,96 (30/11) → R$ 8,55 (14/12); medianas encadeadas por trecho, papel × tijolo: −7,8 × −7,3 · −2,3 × −2,9 · +0,5 × +0,4 · −5,2 × −3,8 · +7,6 × +7,6 · −5,4 × −5,1; período inteiro: MXRF11 −9,4% (preço), papel ≈ −12,7%, tijolo ≈ −11,2%; volume do MXRF11 em 26/10 ≈ 3,7× o normal · **Tesouro Transparente, PrecoTaxaTesouroDireto**: IPCA+ 2035 6,76% → 8,02% (26/10), 7,70% → 7,97% (10–23/11), 7,73% → 7,22% (27/11), ~7,45% no começo de dezembro · **Fundos.NET**: avisos de rendimento do MXRF11 ids 1365016 (data-base 30/10/2026, R$ 0,095) e 1397211 (data-base 30/11/2026, R$ 0,095), https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id=1365016 e ?id=1397211; relatório gerencial de setembro entregue na noite de 03/11/2026, id 1367646 (lidos 2026-12-15 pelo caderno) · **Notícias (T4, só para confirmar o que o dado mostra, lidas 2026-12-15 pelo caderno):** Melhor Investimento, queda do IFIX de 26/10, https://melhorinvestimento.net/noticias/fundos-imobiliarios-ifix-queda-eleicao · CNN Brasil, juros de 27/11, https://www.cnnbrasil.com.br/economia/money/mercado/juros-futuros-hoje-27-novembro-2026/ · O Petróleo, MXRF11 em 04/11, https://opetroleo.com.br/mxrf11-despenca-para-r-847-dividendos-elevados-compensam-os-riscos-do-fundo-imobiliario/ · causa de mercado de 01–14/12: **indefinida**; hipótese "tributação de LCI/LCA dentro de FIIs no PL 6.155" **[não verificado]** · os preços do COTAHIST não são ajustados por proventos: as duas ex-datas estão dentro das quedas (aula 6.6 A3) |
| Caso real | A queda do MXRF11 de 23/10 a 14/12/2026: de R$ 9,44 para R$ 8,55 (−9,4%), contra ≈ −12,7% da mediana de 7 fundos de papel e ≈ −11,2% de 3 de tijolo no mesmo período, em seis trechos com eleição, duas ex-datas de R$ 0,095, um provento cortado, um relatório com resultado abaixo da distribuição e o alívio dos juros de 27/11. Só num trecho (03–04/11) o fundo caiu mais que os pares por razão própria. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §7 no formato módulo → aulas e traz B19 (como P9), B26 (como P11) e a Checagem 8 (como P1). **Correção de fato em relação ao caderno** (a mesma da aula 6.11): o caderno chamava o período de "26/10–14/12, −9,5%"; os trechos são medidos a partir do fechamento anterior, então o período começa no fechamento de 23/10 (R$ 9,44) e vai a 14/12 (R$ 8,55): −9,4%; de 26/10 (R$ 9,11) a 14/12, −6,1%. Novo em relação ao caderno: a mediana dos 3 fundos de tijolo por trecho (mesma base de dados), mostrando que tijolo e papel caíram juntos. O exercício do caderno (7 passos) vira a **parte 2 do exercício do módulo**, aqui, com cada passo apontando a aula 7.x que o ensina (a parte 1, DY recorrente × de tela, está na aula 7.3). Decisões aplicadas por recomendação (dono avalia): D2 (aula AF7 dentro do módulo), D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um gráfico de cotação descendo: "MXRF11 · 23/10: R$ 9,44 → 14/12: R$ 8,55 · −9,4%". Uma manchete de exemplo, marcada "[exemplo]": "FII despenca!". Um balão: "o fundo piorou?".

**NARRAÇÃO:**
A cota do seu fundo caiu quase dez por cento em sete semanas. A primeira vontade é achar uma notícia que explique e vender. Esta aula, a última do módulo, ensina a fazer o contrário: medir primeiro, ler a notícia depois, e separar o que foi do mercado, o que foi do provento e o que foi do fundo.

### 2. O conceito: três causas, três conferências (≈ 2 min)

**TELA:** um funil com três peneiras. "1 · Os parecidos caíram junto? Os juros do Tesouro subiram? → **mercado (macro)**". "2 · Era ex-data? A queda tem o tamanho do provento? → **provento (mecânico)**". "3 · Saiu comunicado ou relatório na véspera, e o fundo caiu **mais** que os parecidos? → **fundamento**: leia o documento". O que sobra embaixo: "nenhuma das três → **indefinido**: não invente causa".

**NARRAÇÃO:**
Uma cota cai por três tipos de causa, e cada uma tem a sua conferência.
A primeira é o **mercado**, ou causa macro. Algo que atinge todos: juros, eleição, medo fiscal. A conferência: os fundos parecidos caíram junto? E a taxa do Tesouro longo subiu no mesmo dia? Se sim, não é o seu fundo, é todo mundo. Você viu na aula anterior por que juros longos em alta derrubam as cotas.
A segunda é o **provento**, uma causa mecânica. No primeiro dia depois da data-com, a ex-data, a cota abre mais barata, mais ou menos no valor do provento, como você viu na aula de como o dinheiro chega. A conferência: era ex-data? A queda tem mais ou menos o tamanho do provento? Se sim, não é perda: o dinheiro vai cair na sua conta.
A terceira é o **fundamento**: algo que mudou no próprio fundo. A conferência: saiu comunicado ou relatório na véspera, e o fundo caiu **mais** que os parecidos logo depois? Aí sim, leia o documento, com tudo o que o módulo ensinou.
E se nenhuma das três explicar? Escreva "indefinido". É melhor do que inventar uma causa.

### 3. Exemplo real: o MXRF11, de outubro a dezembro de 2026 (≈ 1 min 50 s)

**TELA:** uma tabela de seis trechos, linha a linha. Colunas: "trecho", "MXRF11", "papel (mediana de 7)", "tijolo (mediana de 3)", "o que os dados mostram", "classificação". "23/10 → 30/10 · −5,9% · −7,8% · −7,3% · 26/10: IPCA+ 2035 de 6,76% para 8,02% num dia; volume do MXRF11 3,7× o normal · macro". "30/10 → 04/11 · −5,5% · −2,3% · −2,9% · 03/11 ex-data de R$ 0,095 (~1,1% da cota), provento cortado de R$ 0,10; noite de 03/11, relatório de setembro com resultado abaixo da distribuição; 04/11 MXRF11 cai e os pares sobem · provento + fundamento". "04/11 → 09/11 · +6,3% · +0,5% · +0,4% · recuperação · exagero corrigido". "09/11 → 23/11 · −6,7% · −5,2% · −3,8% · IPCA+ 2035 de 7,70% para 7,97%; 23/11 juros sobem com dólar e votação fiscal · macro, MXRF11 um pouco pior". "23/11 → 30/11 · +7,7% · +7,6% · +7,6% · 27/11: IPCA+ 2035 de 7,73% para 7,22% num dia · macro (alívio)". "30/11 → 14/12 · −4,6% · −5,4% · −5,1% · 01/12 ex-data de R$ 0,095; juros estáveis (~7,45%), fundos caem juntos · provento + mercado, causa indefinida". Total: "23/10 → 14/12 · −9,4% · ≈ −12,7% · ≈ −11,2%". Rodapé: "fechamento sobre o fechamento do trecho anterior; preços não ajustados por proventos · B3 (COTAHIST), Tesouro Transparente, Fundos.NET · caso de estudo, não recomendação".

**NARRAÇÃO:**
O caso que atravessou o módulo seis, agora inteiro. O MXRF onze saiu de nove e quarenta e quatro, na sexta antes do segundo turno, para oito e cinquenta e cinco em catorze de dezembro. Menos nove vírgula quatro por cento.
Ao lado dele, uma cesta: a mediana de sete fundos de papel e a de três fundos de tijolo, e a taxa do Tesouro IPCA+ 2035 em cada dia.
No primeiro trecho, a semana da eleição, o fundo caiu quase seis por cento. Os fundos de papel caíram quase oito; os de tijolo, mais de sete. O juro longo saltou mais de um ponto num dia. Mercado. E o fundo caiu menos que os pares.
No segundo trecho, a coisa muda. Dia três de novembro foi ex-data de um provento de nove centavos e meio, um provento já cortado. Na noite desse dia, saiu o relatório de setembro, mostrando o terceiro mês de resultado abaixo da distribuição. No dia quatro, o fundo caiu enquanto os pares subiam. No trecho, menos cinco e meio, contra pouco mais de dois dos pares. É o **único** trecho em que o fundo caiu mais que os parecidos por razão própria. Provento e fundamento.
Depois, uma recuperação de seis por cento, um trecho de juros em alta com o fundo um pouco pior que os pares, uma alta de quase oito por cento junto com todos quando os juros caíram meio ponto num dia, e, em dezembro, uma nova ex-data com uma queda de todos que os juros não explicam: causa ainda indefinida.
No período inteiro: o fundo, menos nove vírgula quatro; o papel, perto de menos treze; o tijolo, perto de menos onze. Quem só olhava o gráfico viu um fundo "despencando". Quem olhou a cesta viu um fundo que caiu **menos** que os pares.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "decisão com método", "não vender no pânico", "achar o único dia que importa". Do outro: "precisa de uma cesta e de dados de vários fundos", "dá trabalho", "às vezes a resposta é 'indefinido'".

**NARRAÇÃO:**
O método cobra trabalho: montar uma cesta, juntar preços de vários fundos, abrir a planilha do Tesouro e os comunicados. E às vezes a resposta honesta é "não sei". Em troca, você deixa de vender no pânico um fundo que só acompanhou o mercado, e acha o único dia em que o problema era dele.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "primeiro o número, depois a notícia. Uma notícia achada depois explica qualquer gráfico; ela só vale se bater com o dado".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: primeiro o número, depois a notícia. Uma notícia achada depois do gráfico explica qualquer gráfico. Ela só vale se bater com o dado do mesmo dia.

### 6. Aprofundando (≈ 5 min 40 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · montar a cesta de comparação", "A2 · a queda, trecho a trecho", "A3 · as três conferências, com as contas", "A4 · o que o caso ensina", "A5 · as crenças erradas, e a ficha completa de um FII".

**NARRAÇÃO:**
Até aqui, o básico: três causas, três conferências, e um caso real. Agora, cinco partes: como montar a cesta, a leitura trecho a trecho, as contas de cada conferência, as lições do caso e, para fechar o módulo, a ficha completa de um fundo.

#### A1 — Montar a cesta de comparação

**TELA:** uma lista em quatro passos. "1 · Janela: comece ~1 mês antes do movimento". "2 · Alvo + parecidos (mesmo tipo: papel com papel) + outro tipo (tijolo), com o fechamento de cada dia (aula 4.3 A1) → a cesta é o grupo de controle". "3 · Juros do mesmo dia: Tesouro IPCA+ longo e Prefixado, na planilha oficial do Tesouro (aula 3.8)". "4 · Comunicados do fundo no Fundos.NET, com data e hora de entrega (aula 5.7)". Ao lado, a cesta do caso: "papel: CPTS11, HGCR11, KNCR11, KNIP11, RBRR11, RECR11, VGIR11 · tijolo: HGLG11, KNRI11, XPML11". Um cartão: "use a mediana, não a média: um fundo com problema próprio não puxa a cesta".

**NARRAÇÃO:**
A cesta é o seu grupo de controle. Sem ela, não dá para saber se o problema é do fundo ou de todos.
Primeiro, a janela: comece cerca de um mês antes do movimento, para ver o normal.
Segundo, os fundos. Junte o alvo, alguns parecidos do mesmo tipo e alguns de outro tipo. De cada um, o preço de fechamento de cada dia, que a tela de cotação do home broker mostra, como no módulo quatro. No caso, sete fundos de papel e três de tijolo. Para cada trecho, use a **mediana** da cesta, o valor do meio, e não a média: assim um fundo com problema próprio não puxa a cesta inteira.
Terceiro, os juros do mesmo dia. A planilha oficial do Tesouro, que você aprendeu a ler no módulo três, traz a taxa de cada título em cada dia. O IPCA+ longo e o Prefixado longo são o termômetro.
Quarto, os comunicados do fundo no Fundos.NET, com a data e, se possível, a hora de entrega. Um documento entregue à noite só move a cota no pregão seguinte.

#### A2 — A queda, trecho a trecho

**TELA:** a tabela do §3 de novo, agora com uma coluna "excesso = MXRF11 − papel". "−5,9 − (−7,8) = +1,9" · "−5,5 − (−2,3) = −3,2" · "+6,3 − 0,5 = +5,8" · "−6,7 − (−5,2) = −1,5" · "+7,7 − 7,6 = +0,1" · "−4,6 − (−5,4) = +0,8". O −3,2 acende em vermelho. Uma nota: "no 26/10, o Prefixado 2031 caiu 10% e o IPCA+ 2035, 9,4%: o Tesouro também caiu".

**NARRAÇÃO:**
A leitura trecho a trecho usa uma conta simples: o **excesso**, a variação do fundo menos a da mediana dos parecidos.
No primeiro trecho, excesso positivo de quase dois pontos: o fundo caiu menos. No segundo, menos três vírgula dois: o fundo caiu mais. No terceiro, mais cinco vírgula oito: a recuperação devolveu parte do exagero. Nos três últimos, excessos pequenos: o fundo andou com o mercado.
Um detalhe do primeiro trecho: no mesmo vinte e seis de outubro, os títulos do Tesouro também caíram forte. O Prefixado 2031 perdeu dez por cento e o IPCA+ 2035, nove vírgula quatro. Quando até o Tesouro cai assim, a causa é a régua, não o fundo.
Um excesso pequeno é ruído. O método da skill que fez esta análise mede quanto o excesso costuma oscilar num dia comum e só chama de evento o que passa de duas vezes essa oscilação. Na prática: um ponto de diferença num dia agitado não prova nada; três pontos num trecho curto, como em quatro de novembro, merecem investigação.

#### A3 — As três conferências, com as contas

**TELA:** três cartões com a conta do caso. "Mercado · 26/10: pares −5,2% no dia, IPCA+ 2035 +1,26 ponto, volume 3,7× → macro". "Provento · 03/11: R$ 0,095 ÷ R$ 8,88 ≈ 1,1% → explica ~1 ponto da queda; o resto, o mercado do dia (aula 6.6)". "Fundamento · 04/11: relatório entregue na noite de 03/11 · MXRF11 −0,9% × papel +1,3% → excesso −2,2 pontos no dia seguinte ao documento". Embaixo: "um corte de provento e a ex-data vêm juntos: separe o valor do provento (mecânico) da reação ao corte (fundamento)".

**NARRAÇÃO:**
Agora as três conferências, com as contas do caso.
**Mercado:** em vinte e seis de outubro, a mediana de papel caiu mais de cinco por cento no dia, o juro longo subiu mais de um ponto e o volume do fundo foi quase quatro vezes o normal. Todo mundo vendendo junto. Macro.
**Provento:** em três de novembro, ex-data. O provento de nove centavos e meio, sobre a cota de oito e oitenta e oito, é cerca de um vírgula um por cento. Isso explica um pedaço da queda do dia; o resto foi o mercado, que também caiu, como você viu na aula da ex-data.
**Fundamento:** o relatório de setembro foi entregue na noite de três de novembro. No dia quatro, o fundo caiu quase um por cento enquanto a mediana de papel subia um vírgula três. Um excesso negativo de mais de dois pontos, no pregão logo depois do documento. E o documento dizia exatamente o que as aulas de resultado e distribuição ensinam a temer: o terceiro mês pagando mais do que o resultado.
Um cuidado. O corte do provento e a ex-data vieram juntos. O valor do provento é mecânico. A reação ao **corte**, a notícia de que a renda caiu, é fundamento. Separe as duas coisas.

#### A4 — O que o caso ensina

**TELA:** quatro lições numeradas. "1 · A pergunta certa: quanto foi de todo mundo, quanto foi o provento, quanto foi só deste fundo". "2 · Juros longos mandam no preço no curto prazo, no papel e no tijolo; mexem no preço, não no que os CRIs pagam". "3 · O fundamento apareceu num dia só: o dia seguinte ao relatório". "4 · Notícia depois do gráfico explica qualquer gráfico: só vale se bater com o dado". Um cartão: "dezembro: causa indefinida · hipótese [não verificado]: tributação de LCI/LCA dentro de FIIs no PL 6.155".

**NARRAÇÃO:**
O caso deixa quatro lições.
Primeira: a pergunta certa não é "o que aconteceu?". É "quanto foi de todo mundo, quanto foi o provento e quanto foi só deste fundo?". Sem a cesta, "o fundo despencou" vira pânico.
Segunda: no curto prazo, os juros longos mandam no preço, no papel e no tijolo, como a aula anterior mostrou. Eles mexem no preço, não no que os créditos pagam.
Terceira: o fundamento apareceu num único dia, o dia seguinte ao relatório. É o que as aulas de resultado e distribuição ensinam a procurar.
Quarta: uma notícia achada depois explica qualquer gráfico. Em dezembro, os fundos caíram juntos com os juros estáveis, e nenhuma notícia bateu com o dado. Há uma hipótese, a tributação de investimentos isentos dentro dos fundos num projeto de lei, mas ela não foi confirmada. Então a resposta certa é: indefinido.

#### A5 — As crenças erradas, e a ficha completa de um FII

**TELA:** três frases que ganham ✗: "'a cota caiu, o fundo piorou'", "'a notícia explica o gráfico'", "'caiu no dia do provento, perdi dinheiro'". Depois, a ficha do módulo, como um checklist, cada linha com a aula que a ensina: "DY de tela (7.2) · resultado × distribuição, payout e fôlego (7.4, 7.5) · DY recorrente (7.3) · prêmio na mesma conta (7.7) · P/VP (7.6) · papel: maior devedor, LTV, aquisição × marcação (7.9) e preço justo (7.8) · tijolo: vacâncias (7.10), cap rate (7.11) · dívida (7.12) · como o fundo reage aos juros (7.13) · a última queda forte, com as três conferências (7.14)".

**NARRAÇÃO:**
Três crenças erradas.
"A cota caiu, então o fundo piorou." No caso, o fundo caiu menos que os parecidos no período. Só um trecho falava dele.
"A notícia explica o gráfico." Só se bater com o dado do mesmo dia. Em dezembro, nenhuma bateu.
"Caiu no dia do provento, perdi dinheiro." A parte da queda que tem o tamanho do provento volta para a sua conta no dia do pagamento.
E, para fechar o módulo, a ficha completa de um fundo. Cada linha é uma aula deste módulo: o rendimento de tela, o resultado contra a distribuição com o payout e o fôlego, o rendimento recorrente, o prêmio na mesma conta, o preço sobre o patrimônio. No papel, o maior devedor, a garantia, as taxas de compra e de marcação, e o preço justo. No tijolo, as vacâncias e o cap rate. A dívida. Como o fundo reage aos juros. E, por último, a última queda forte da cota, passada pelas três conferências. O exercício do módulo é preencher essa ficha para um fundo de verdade.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: pedir a classificação de uma queda. Depois, o aprofundamento: a cesta e a notícia.

#### IA1 — o básico com a IA

**TELA:** o pedido: "A cota de um FII caiu 4,2% num dia. Os fundos parecidos caíram 3,9%, o Tesouro IPCA+ longo subiu 0,5 ponto, não era ex-data e não saiu comunicado. Classifique a queda como mercado, provento ou fundamento, usando três conferências." A resposta aparece. Marcas: "mercado ✓"; "usou as três conferências ✓"; "'o fundo deve ter problemas, venda' ✗"; "inventou uma notícia para explicar ✗". Lista "confira": "1 · as três conferências, uma a uma", "2 · não inventou causa", "3 · não mandou comprar nem vender".

**NARRAÇÃO:**
Dê os números e peça a classificação com as três conferências. Confira três pontos. A IA tem de passar pelas três, uma a uma. Não pode inventar uma notícia para explicar; um erro comum é "lembrar" de um fato que ninguém confirmou. E não pode mandar vender: a pergunta é o que causou a queda, não o que fazer.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · [cole uma tabela de 5 trechos com o fundo e a mediana dos pares] Calcule o excesso de cada trecho e diga qual fala do fundo." Confira: "excesso = fundo − pares ✓; escolheu o trecho de excesso negativo grande perto de um documento ✓; escolheu o trecho de maior queda absoluta ✗". "2 · Por que a cota caiu em [data]? Cite a fonte." Confira: "a notícia é da data certa e bate com o dado (juros, pares) ✓; notícia sem data, ou de outro dia ✗; 'causa indefinida' quando nada bate ✓".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, cole uma tabela de trechos com o fundo e a mediana dos parecidos, e peça o excesso de cada um. Refaça uma conta. O erro típico é escolher o trecho de maior queda, e não o de maior excesso: a maior queda costuma ser do mercado.
Segundo, pergunte por que a cota caiu num dia e peça a fonte. Confira se a notícia é daquela data e se bate com o dado: os juros e os parecidos se mexeram como ela diz? Se a IA trouxer uma notícia de outro dia, descarte. E uma resposta "não há causa confirmada" vale mais que uma causa inventada.

### 8. Fechamento (≈ 30 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próximo módulo: o que é um ativo sólido".

**NARRAÇÃO:**
Resumindo: antes de concluir que o fundo piorou, pergunte se os parecidos caíram junto, se era ex-data e se saiu um documento na véspera. Primeiro o número, depois a notícia.
Com isso, o módulo sete termina: você sabe de onde vem a renda, se ela vai continuar e se o preço paga o risco. No próximo módulo, essas métricas viram um checklist de seis perguntas para dizer se um fundo é sólido.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia o fim do módulo. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. A cota do seu fundo de papel caiu 6% num dia. Os pares caíram 5,5%, a taxa do Tesouro IPCA+ longo subiu 0,8 ponto, não era ex-data e não saiu comunicado. O fundo piorou? *(→ §2, A3)*
2. Num trecho de três dias, seu fundo caiu 4,8% e os pares 1,2%. No primeiro dia era ex-data de um provento de 0,9% da cota, e na noite do primeiro dia saiu um fato relevante. Como você classifica o trecho e o que faz em seguida? *(→ A2, A3)*
3. Depois de uma queda, você acha uma matéria dizendo "fundos caíram por causa do projeto de lei X". Os juros do dia ficaram parados e só os fundos de um gestor caíram. A matéria explica a queda? *(→ §5, A4)*

<details><summary>Respostas</summary>

1. Não há sinal disso: os pares caíram junto, os juros longos subiram, não houve ex-data nem documento. A queda é de mercado (macro). (§2, A3)
2. O excesso é −3,6 pontos; o provento explica ~0,9 ponto. Sobra uma queda própria logo depois de um documento: provento + fundamento. O próximo passo é ler o fato relevante. (A2, A3)
3. Não, pelo que se vê: um projeto de lei geral atingiria os fundos parecidos de outros gestores também. A notícia não bate com o dado; a causa fica indefinida até achar outra explicação que bata (por exemplo, um documento desse gestor). (§5, A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício do módulo, parte 2: a ficha completa de um FII (≈ 60 min, fora do vídeo)

> A parte 1 (DY recorrente × DY de tela) está na aula 7.3. Esta parte reúne o módulo inteiro num fundo só, escolhido por você (caso de estudo, não recomendação). Pegue o último relatório gerencial, o informe mensal e os avisos de rendimento no Fundos.NET (aula 6.12 A1; aula 7.1 A1, A2).

1. **DY de tela** de 12 meses, na soma simples (aula 7.2 A1, A2).
2. **Resultado × distribuição** no mês e em 12 meses; **payout de 12 meses** e **meses de fôlego** (aula 7.4 A3; aula 7.5 A1, A2).
3. No comentário do gestor e nas notas de rodapé, procure venda de imóvel, de CRI ou de cotas, multa e RMG. Calcule o **DY recorrente** (aula 7.3 A2, A3).
4. Compare os dois DYs com o CDI líquido de hoje, **na mesma conta**, e calcule o prêmio de cada um (aula 7.7 A1).
5. **P/VP** (aula 7.6 A1).
6. Se for papel: maior devedor em % do PL, LTV e taxa de aquisição × marcação (aula 7.9 A3, A4). Se for tijolo: vacância física e financeira e cap rate implícito (aula 7.10 A1; aula 7.11 A2).
7. Se for papel: o **preço justo** com dois prêmios à sua escolha (aula 7.8 A1, A2).
8. **Dívida:** quanto, em que indexador, e quanto ela pesa sobre o patrimônio (aula 7.12 A2, A3).
9. Em uma linha, como o fundo reage a uma alta de 1 ponto nos juros longos e a um corte de 2 pontos na Selic (aula 7.13 A4).
10. Ache a maior queda de cota num dia dos últimos 3 meses e passe pelas três conferências: pares, ex-data, documento na véspera (A1, A3).

## Frase-resumo

> **Antes de concluir que o fundo piorou, confira: os parecidos caíram junto? era ex-data? saiu documento na véspera? Primeiro o número, depois a notícia.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Cesta de comparação | fundos parecidos (e de outro tipo) usados como grupo de controle para separar mercado de fundo |
| Mediana | o valor do meio de uma lista ordenada; não é puxada por um fundo fora da curva |
| Excesso | variação do fundo menos a variação da mediana dos parecidos |
| Ruído | o quanto o excesso oscila num dia comum; excesso abaixo de ~2× isso não é evento |
| Macro (mercado) | causa que atinge todos: juros, eleição, medo fiscal |
| Provento (mecânico) | queda da ex-data, do tamanho do provento; o dinheiro volta no pagamento |
| Fundamento | algo que mudou no próprio fundo, visto num documento, com o fundo caindo mais que os parecidos |
| Indefinido | quando nenhuma conferência explica e nenhuma notícia bate com o dado |
| Três conferências | pares e juros · ex-data · documento na véspera |
