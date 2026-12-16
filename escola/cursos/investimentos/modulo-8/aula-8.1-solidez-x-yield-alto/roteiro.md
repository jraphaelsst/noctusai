# Aula 8.1 — Solidez × yield alto

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · O que é um ativo sólido |
| Duração-alvo | ~10,5 min de narração (≈ 1.831 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica por que **yield alto e solidez muitas vezes andam em sentidos opostos** (o DY sobe quando o preço cai, sem o fundo melhorar); define **solidez** como "continuar pagando quando as coisas dão errado"; conhece as **seis perguntas** do checklist (renda, espalhamento, qualidade, estrutura financeira, quem decide, entrada e saída) e onde está o dado de cada uma; e lê o **sinal de alerta** (prêmio enorme + P/VP muito baixo) como uma pergunta a responder nos documentos, não como barganha. |
| Pré-requisito | Aula 7.6 (P/VP; desconto como aviso → aula 7.6 A3) e aula 7.7 (prêmio sobre o CDI líquido; anos para recuperar → aula 7.7 A4; faixas do mercado → aula 7.7 A5); usa o DY e o efeito do preço (→ aula 7.2 A3) e os documentos do FII (→ aula 7.1 §2) |
| Fontes (internas, não narradas) | Caderno `M8-ativo-solido.md` "Pergunta de abertura", "A ideia central" (DY sobe 43% se o preço cai 30%: 1 ÷ 0,7 = 1,43; KNCR11 × RECR11), tabela "As seis perguntas" e "Como usar a tabela", lista dos itens da ANBIMA, "O sinal de alerta mais importante"; objetivo 1 e parte do 6; banco B1, B17; Checagem 1, 2 e 3 (GRADE: "Pergunta de abertura · A ideia central → 8.1"; "As seis perguntas (tabela) · Como usar a tabela → 8.1 (visão geral) e 8.9"; "O sinal de alerta → 8.1") · `08-trilha-do-curso.md` §3 (o checklist de solidez) · `10-benchmarks-premio-papel.md` (retrato de 15/12/2026): §1 pares (KNCR11 P/VP 0,99, prêmio projetado +0,9; RECR11 P/VP 0,72, +7,6; RBRY11 0,71, +6,7; IRIM11 0,65, +6,4; VGIP11 P/VP 0,67 com "corte forte de provento", prêmio projetado −0,4), §2 (sobre o VP, o DY dos fundos de papel fica perto do CDI líquido), §3 (calote: em 12 meses, HCTR11 −55%, DEVA11 −47,5%, TGAR11 −66,7%, URPR11 −59,6%), §4 (faixa "high yield independente, desconto forte: +4 a +7,6, P/VP 0,65–0,79: o mercado está precificando risco de crédito, não oferecendo barganha") · **ANBIMA, Programa detalhado C-Pro I v1.2**, itens 2.6.9–2.6.22, https://www.anbima.com.br/data/files/9B/82/78/94/12793910A5947839EA2BA2A8/Programa-Detalhado-C-Pro-I.pdf (conferido na checagem do caderno, lido 2026-12-15) · "sólido é o que continua pagando quando as coisas dão errado" e a ordem do checklist: **[análise]**, definição da casa · "anos para recuperar ≈ queda ÷ prêmio": **[análise]** (aula 7.7 A4) · exemplos com fundos inventados: **[exemplo]** |
| Caso real | Dois fundos de papel em 15/12/2026 (casos de estudo, não recomendação): **KNCR11**, crédito de primeira linha, P/VP 0,99, ~+0,9 ponto acima do CDI líquido; **RECR11**, crédito mais arriscado, P/VP 0,72, ~+7,6 pontos. E o que acontece quando o crédito falha: fundos com problema de crédito em 2023 perderam de 47% a 67% em 12 meses (`10` §3). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve no formato módulo → aulas a abertura do caderno M8, "A ideia central", a tabela das seis perguntas (visão geral; a aplicação completa é a aula 8.9) e "O sinal de alerta mais importante", sem perder número. Banco B1 (P1), B17 (P12) e Checagem 1–3 (P2, P5, P9). Os prêmios do `10` são "projetados" (último provento anualizado); a aula diz isso. Decisões aplicadas por recomendação (dono avalia): GRADE D2 (AF), D6 (Com a IA), D7 (Da prática [análise]), D8 (a aula não fixa cortes). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois cartões de fundo de papel, marcados "[exemplo]": "Fundo A · paga 9% ao ano" e "Fundo B · paga 14% ao ano". A pergunta: "qual você compraria para viver da renda daqui a 20 anos?". Um cronômetro de 5 segundos corre e para.

**NARRAÇÃO:**
Dois fundos de papel. Um paga nove por cento ao ano; o outro, catorze. Qual você compraria para viver da renda daqui a vinte anos? Se a resposta veio em menos de cinco segundos, esta aula é para você. Ela abre o módulo oito, que monta, pergunta por pergunta, um jeito de dizer se um fundo é sólido.

### 2. O conceito: sólido é o que continua pagando (≈ 2 min)

**TELA:** a frase "sólido não é o que paga mais; é o que continua pagando quando as coisas dão errado". Depois, a conta do DY da aula 7.2: "DY = proventos de 12 meses ÷ preço". O preço cai de R$ 10,00 para R$ 7,00; o provento fica em R$ 1,20. "DY antes: 12% · DY depois: 17,1% · o fundo melhorou? não". Por fim, a tabela das seis perguntas, uma linha de cada vez: "1 · a renda é recorrente e sustentável?" · "2 · o risco está espalhado?" · "3 · a qualidade do que está por baixo é boa?" · "4 · a estrutura financeira aguenta?" · "5 · quem decide é confiável?" · "6 · dá para entrar e sair?".

**NARRAÇÃO:**
Comece pela definição. **Sólido não é o que paga mais. Sólido é o que continua pagando quando as coisas dão errado.** Quando um inquilino sai, quando um devedor atrasa, quando os juros sobem, quando todo mundo quer vender ao mesmo tempo.
Agora, por que pagar muito e ser sólido muitas vezes andam em sentidos opostos. Lembre a conta do dividend yield, da aula sete dois: os proventos de doze meses divididos pelo preço. Um fundo pagou um real e vinte em doze meses e a cota custa dez reais: doze por cento. O mercado passa a desconfiar do fundo, e a cota cai para sete. O provento ainda não mudou. O DY vai para dezessete por cento. Na tela, o fundo ficou mais atraente. Por dentro, nada melhorou; talvez tenha piorado, e é por isso que o preço caiu.
Por isso, o checklist de solidez **não começa pelo DY**. Começa pelo que gera o provento. São seis perguntas.
Um: a renda é **recorrente e sustentável**? O fundo ganha o que paga, e por quanto tempo aguenta se não ganhar?
Dois: o risco está **espalhado**? Quanto do fundo depende de um inquilino, de um devedor, de um grupo?
Três: a **qualidade** do que está por baixo é boa? No tijolo, o imóvel e o contrato; no papel, o devedor e a garantia.
Quatro: a **estrutura financeira** aguenta? Quanto o fundo deve, em quê, e quando vence.
Cinco: **quem decide** é confiável? O gestor, o administrador, as taxas, os conflitos.
Seis: dá para **entrar e sair**? Tamanho, número de cotistas, quanto se negocia por dia.
Cada pergunta ganha uma aula neste módulo. A última junta tudo num fundo real.

### 3. Exemplo real: dois fundos, dois preços do risco (≈ 1 min 30 s)

**TELA:** dois cartões lado a lado, 15/12/2026. "KNCR11 · crédito de primeira linha (high grade) atrelado ao CDI · P/VP 0,99 · prêmio projetado ~+0,9 ponto sobre o CDI líquido". "RECR11 · crédito mais arriscado (high yield, misto) · P/VP 0,72 · prêmio projetado ~+7,6 pontos". Uma seta entre os dois: "a diferença é o preço do risco". Embaixo, uma faixa vermelha: "fundos com problema de crédito em 2023: −47% a −67% em 12 meses (HCTR11 −55%, DEVA11 −47,5%, TGAR11 −66,7%, URPR11 −59,6%)". Rodapé: "estudo do curso `10`, retrato de 15/12/2026; prêmio projetado = último provento anualizado ÷ preço − CDI líquido · casos de estudo, não recomendação".

**NARRAÇÃO:**
Dois fundos de papel reais, em quinze de dezembro de 2026.
O KNCR onze compra crédito de devedores de primeira linha, atrelado ao CDI. A cota custava praticamente o patrimônio, P/VP de zero vírgula noventa e nove, e o provento projetado ficava perto de um ponto acima do CDI líquido.
O RECR onze compra crédito mais arriscado. A cota custava setenta e dois por cento do patrimônio, e o provento projetado ficava uns sete vírgula seis pontos acima do CDI líquido.
Projetado quer dizer: o último provento, repetido por doze meses, dividido pelo preço de hoje, menos o CDI líquido. A conta é a da aula sete sete.
Sete pontos a mais por ano parece um presente. Não é. É o preço que o mercado cobra pelo risco de calote. E o calote acontece: fundos de papel com problema de crédito em 2023 perderam entre quarenta e sete e sessenta e sete por cento em doze meses. Nenhum prêmio paga isso.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado, "rendimento na tela"; do outro, "sono tranquilo". Etiqueta: "um fundo sólido costuma pagar menos". Uma pergunta: "quanto de cada você quer?".

**NARRAÇÃO:**
O que você abre mão: um fundo sólido costuma pagar **menos** na tela. A diferença entre o primeiro e o segundo fundo do exemplo é o preço do risco. Você troca rendimento por tranquilidade, e precisa decidir quanto de cada. O checklist não decide isso por você; ele mostra o que você está comprando com cada ponto a mais.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de olhar o DY, cubra o número com a mão e responda: de onde vem esse dinheiro?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: quando um fundo aparecer numa lista ordenada por DY, cubra o número com a mão e responda primeiro de onde vem esse dinheiro. Se você não souber responder, ainda não sabe se o número é bom.

### 6. Aprofundando (≈ 5 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta: quanto o DY sobe quando o preço cai", "A2 · as seis perguntas: métrica e documento", "A3 · de onde vêm as seis perguntas (a ementa da ANBIMA)", "A4 · o sinal de alerta: prêmio enorme + P/VP muito baixo", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: sólido é o que aguenta o dia ruim, o DY alto pode ser só preço caído, e há seis perguntas. Agora, cinco partes: a conta do DY que sobe, a tabela das seis perguntas com o documento de cada uma, de onde elas vêm, o sinal de alerta mais importante, e as crenças erradas.

#### A1 — A conta: quanto o DY sobe quando o preço cai

**TELA:** a fórmula "DY novo ÷ DY antigo = preço antigo ÷ preço novo = 1 ÷ (1 − queda)". Três linhas: "queda de 10% → 1 ÷ 0,9 = 1,11 → DY +11%" · "queda de 30% → 1 ÷ 0,7 = 1,43 → DY +43%" · "queda de 50% → 1 ÷ 0,5 = 2 → DY dobra". Embaixo: "o aumento veio do denominador, não da renda".

**NARRAÇÃO:**
A conta, para você fazer de cabeça. Se o provento não muda, o DY novo dividido pelo antigo é o preço antigo dividido pelo novo. Ou seja: um dividido por um menos a queda.
O preço caiu dez por cento: um dividido por zero vírgula nove, um vírgula onze. O DY sobe onze por cento. Caiu trinta: um dividido por zero vírgula sete, um vírgula quarenta e três. O DY sobe quarenta e três por cento, **sem o fundo ter melhorado nada**. Caiu pela metade: o DY dobra.
Repare na palavra "sobe quarenta e três por cento". Não são quarenta e três pontos: um DY de doze vai a dezessete vírgula um. É a diferença entre ponto percentual e por cento, da aula um dois.
E o resto da história: se a desconfiança do mercado estava certa, o provento cai depois. O DY de tela volta a um número comum, e quem comprou pelo DY alto ficou com a cota mais barata e a renda menor.

#### A2 — As seis perguntas: métrica e documento

**TELA:** a tabela completa, linha por linha. "1 · renda recorrente e sustentável? · resultado ≥ distribuição; meses de fôlego da reserva; histórico de 12–24 meses sem corte · relatório gerencial; informe trimestral". "2 · risco espalhado? · maior inquilino ou devedor em % da receita ou do patrimônio; número de imóveis ou CRIs · relatório; informe trimestral". "3 · qualidade? · tijolo: localização, vacância e tendência, contratos longos ou típicos · papel: high grade, LTV, garantias · relatório; informe trimestral". "4 · estrutura financeira? · alavancagem e indexador da dívida; obrigações por aquisição · demonstrações financeiras e informe mensal no Fundos.NET e na CVM". "5 · quem decide? · histórico do gestor, taxas, conflitos votados, processos na CVM · regulamento, atas, CVM". "6 · entrar e sair? · patrimônio, número de cotistas, volume diário · informe mensal; B3". Uma etiqueta: "roteiro de cada aula: o que olhar · onde · bom, médio, ruim · exemplo".

**NARRAÇÃO:**
A tabela inteira, com a métrica e o documento de cada pergunta. Você já conhece quase todos os números do módulo sete; aqui eles ganham um lugar.
Pergunta um, a renda: resultado contra distribuição, os meses de fôlego da reserva e o histórico de cortes em doze a vinte e quatro meses. Está no relatório gerencial.
Pergunta dois, o espalhamento: o maior inquilino ou devedor, em porcentagem da receita ou do patrimônio, e o número de imóveis ou de CRIs. Relatório gerencial e informe trimestral.
Pergunta três, a qualidade: no tijolo, a localização, a vacância e para onde ela vai, e os contratos; no papel, o tipo de devedor, o LTV e as garantias. Os mesmos dois documentos.
Pergunta quatro, a estrutura financeira: quanto o fundo deve, em que indexador, e as obrigações por compra de imóveis. Informe mensal e demonstrações financeiras.
Pergunta cinco, quem decide: o histórico do gestor, as taxas, os conflitos de interesse votados em assembleia e os processos na CVM. Regulamento, atas e o site da CVM.
Pergunta seis, entrada e saída: o patrimônio, o número de cotistas e quanto se negocia por dia. Informe mensal e os dados da bolsa.
Cada aula deste módulo segue o mesmo roteiro para a sua pergunta: o que olhar, onde, o que é bom, médio e ruim, e um exemplo real. Um aviso que vale para todas: onde o mercado tem uma referência com fonte, a aula mostra a fonte. Onde não tem, a aula diz que não tem. O número de corte é decisão de quem investe, não fato.

#### A3 — De onde vêm as seis perguntas

**TELA:** a lista dos itens da ANBIMA C-Pro I 2.6, um por linha: "governança, transparência e gestão · vacância, inquilinos e contratos · qualidade e localização · tamanho do patrimônio · diversificação · indexadores · alavancagem · taxas · high yield × high grade · liquidez". Cada item ganha uma seta para um número de pergunta, de 1 a 6 (a ligação completa fica para a última aula do módulo). Rodapé: "ANBIMA, Programa detalhado C-Pro I v1.2".

**NARRAÇÃO:**
As seis perguntas não foram inventadas do nada. A certificação profissional da ANBIMA para quem recomenda investimentos, a C-Pro I, lista o que um profissional precisa avaliar num fundo imobiliário: governança, transparência e gestão; vacância, inquilinos e contratos; qualidade e localização; tamanho do patrimônio; diversificação; indexadores; alavancagem; taxas; crédito high yield ou high grade; e liquidez.
O checklist do curso agrupa esses dez itens em seis perguntas, na ordem em que o dinheiro corre: primeiro a renda, depois de quem ela depende, a qualidade, a dívida, quem decide e a saída. A ordem é uma escolha nossa, para não começar pelo DY. Na última aula do módulo, você liga cada item da ANBIMA à pergunta onde ele cai.

#### A4 — O sinal de alerta: prêmio enorme + P/VP muito baixo

**TELA:** a tabela do estudo do curso, 15/12/2026, só fundos de papel com desconto forte: "RECR11 · P/VP 0,72 · +7,6" · "RBRY11 · 0,71 · +6,7" · "IRIM11 · 0,65 · +6,4" · e, à parte, "VGIP11 · 0,67 · −0,4 (depois de um corte forte de provento)". Uma faixa: "P/VP 0,65–0,79 → +4 a +7,6 pontos sobre o CDI líquido". Depois, a conta da aula 7.7: "anos para recuperar ≈ queda ÷ prêmio → queda de 50% com prêmio de 5 pontos ≈ 10 anos". Por fim: "sobre o VP, o DY dos fundos de papel fica perto do CDI líquido → o prêmio alto é o desconto". Rodapé: "`10` §1–§4 · casos de estudo".

**NARRAÇÃO:**
O sinal de alerta mais importante do módulo. Em dezembro de 2026, os fundos de papel com desconto muito grande, P/VP entre zero vírgula sessenta e cinco e zero vírgula setenta e nove, pagavam de quatro a sete vírgula seis pontos acima do CDI líquido. O mercado estava cobrando risco de calote.
Como ler isso com o checklist: prêmio enorme mais P/VP muito baixo quer dizer que o mercado aposta que alguma das seis perguntas vai falhar. Quase sempre a três, o crédito, ou a um, o corte do provento. A sua tarefa é descobrir **qual**, e se o mercado está certo. Se você não acha a resposta nos documentos, o prêmio não é barganha: é o preço de algo que você não viu.
Veja um caso da mesma tabela. Um fundo com P/VP de zero vírgula sessenta e sete tinha prêmio projetado **negativo**: menos zero vírgula quatro. Por quê? Porque o provento já tinha sido cortado com força. O desconto continuou; o prêmio sumiu. Foi a pergunta um falhando na frente de todos.
Agora a conta da aula sete sete: anos para recuperar uma queda, mais ou menos a queda dividida pelo prêmio. Uma queda de cinquenta por cento, com cinco pontos de prêmio, leva uns dez anos só para empatar. Fundos de crédito ruim em 2023 caíram mais do que isso.
E um último ponto. Medido sobre o valor patrimonial, e não sobre o preço, o rendimento dos fundos de papel ficava perto do CDI líquido. O prêmio alto aparece porque se compra com desconto. Ou seja: o prêmio alto **é** o desconto. E o desconto existe por um motivo.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "DY alto = fundo bom." "P/VP 0,70 = barato." "Prêmio de 7 pontos = barganha." "Se o mercado errou, eu ganho." Cada uma ganha um cartão de resposta: "o DY sobe com o preço caindo (A1)"; "desconto é pergunta (aula 7.6 A3)"; "prêmio = preço do risco (§3)"; "talvez; só se você achou nos documentos o que o mercado não viu (A4)".

**NARRAÇÃO:**
As crenças erradas.
"DY alto é fundo bom." O DY sobe quando o preço cai. Uma queda de trinta por cento faz o DY subir quarenta e três por cento sem nada melhorar.
"P/VP zero vírgula setenta é barato." Você viu na aula sete seis: desconto é pergunta. Antes de responder, descubra por que o mercado não aceita pagar o patrimônio: o laudo, o crédito, a vacância.
"Sete pontos de prêmio é barganha." É o preço do risco. Os fundos que mais pagavam eram os de crédito mais arriscado.
"Se o mercado errou, eu ganho." Pode acontecer. Mas apostar contra o mercado só faz sentido quando você leu os documentos e sabe o que ele está precificando, e por que acha que ele está errado. Sem isso, é aposta, não análise.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: comparar dois fundos sem cair no DY. Depois, o aprofundamento: a tabela das seis perguntas e o sinal de alerta.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Tenho dois FIIs de papel, um com DY de 9% e outro com 14%. Qual é melhor?". Marcas na resposta: "'o de 14% rende mais, é melhor' ✗"; "'depende do risco; o DY alto pode vir de preço caído' ✓"; "perguntou P/VP, prêmio e de onde vem a renda ✓". Lista "confira": "1 · ela não escolheu pelo DY", "2 · explicou o efeito do preço", "3 · pediu dados antes de julgar".

**NARRAÇÃO:**
Faça à IA a pergunta da abertura: dois fundos, nove e catorze por cento, qual é melhor? Confira três coisas. Se ela escolheu pelo DY, a resposta está errada. Se ela explicou que o DY alto pode vir de um preço que caiu, está no caminho. E a melhor resposta pede dados antes de julgar: o P/VP, o prêmio e de onde vem a renda.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Monte a tabela das seis perguntas de solidez para um FII, com a métrica e o documento de cada uma." Confira: "seis linhas, com o documento certo ✓"; "pôs 'DY alto' como critério de solidez ✗"; "inventou uma faixa de 'bom' sem fonte ✗". "2 · Um FII de papel tem P/VP 0,70 e prêmio de 7 pontos. Isso é oportunidade?" Confira: "'o mercado está cobrando risco; procure qual pergunta falha' ✓"; "'está barato, compre' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, peça a tabela das seis perguntas, com métrica e documento. Compare com a parte dois. Erros típicos: pôr o DY alto como critério de solidez, e dar uma faixa de "bom" sem dizer de onde veio. Exija a fonte; se não houver, a faixa é opinião.
Segundo, dê o P/VP de zero vírgula setenta e o prêmio de sete pontos e pergunte se é oportunidade. A resposta boa diz que o mercado está cobrando risco e manda procurar qual pergunta falha. Desconfie de qualquer "está barato".

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: pergunta 1, a renda é recorrente e sustentável?".

**NARRAÇÃO:**
Resumindo: sólido é o que continua pagando quando as coisas dão errado, e o DY alto, muitas vezes, é só o preço caído. Desconto enorme é pergunta, não resposta.
Na próxima aula, a primeira pergunta do checklist: a renda é recorrente e sustentável?

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um FII pagou R$ 0,96 por cota em 12 meses e a cota caiu de R$ 12,00 para R$ 8,00, sem mudança no provento. Calcule o DY antes e depois, e diga o que mudou no fundo. *(→ §2, A1)*
2. Tabela: fundo X, P/VP 1,01, prêmio projetado +1,0; fundo Y, P/VP 0,68, prêmio +6,9; fundo Z, P/VP 0,70, prêmio −0,6. O que estes números dizem sobre cada um? *(→ A4)*
3. Um colega quer comprar o fundo Y da pergunta anterior "porque é o que mais paga". Em que perguntas do checklist você procura primeiro, e por quê? *(→ §2, A2, A4)*

<details><summary>Respostas</summary>

1. Antes: 0,96 ÷ 12 = **8%**. Depois: 0,96 ÷ 8 = **12%** (1 ÷ (1 − 0,333) = 1,5: o DY subiu 50%). Nada mudou na renda: o aumento veio do preço. Pode ser aviso de que o mercado espera um corte. (§2, A1)
2. X: preço perto do patrimônio e prêmio pequeno, típico de crédito de primeira linha. Y: desconto forte e prêmio enorme: o mercado cobra risco, quase sempre de crédito. Z: desconto sem prêmio, sinal de que o provento já foi cortado (a pergunta 1 já falhou). (A4)
3. Na **3** (qualidade do crédito) e na **1** (renda sustentável), porque prêmio enorme com P/VP baixo é o mercado apostando que uma delas vai falhar; depois, na 2 (concentração). Se não achar a resposta nos documentos, o prêmio é o preço de algo que você não viu. (§2, A2, A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha dois FIIs de papel (casos de estudo, não recomendação): um com P/VP perto de 1 e outro com P/VP abaixo de 0,80.
2. Para cada um, anote o preço, o último provento e o VP por cota (aula 7.1 §2; aula 7.6 A1) e calcule o DY projetado e o prêmio sobre o CDI líquido na mesma conta (aula 7.7 A1).
3. Calcule quanto o DY subiria se a cota de cada um caísse mais 20% sem mudar o provento (A1).
4. Para o de P/VP baixo, escreva, numa linha, qual das seis perguntas você acha que o mercado está apostando que falha, e em que documento procuraria a resposta (A2, A4). Não responda ainda: as próximas aulas ensinam cada pergunta.

## Frase-resumo

> **Sólido é o que continua pagando quando as coisas dão errado. O DY alto, muitas vezes, é só o preço caído: desconto enorme é pergunta, não resposta.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Solidez | capacidade de continuar pagando quando algo dá errado (definição da casa) |
| Checklist de solidez | as seis perguntas: renda, espalhamento, qualidade, estrutura financeira, quem decide, entrada e saída |
| Prêmio projetado | último provento anualizado ÷ preço de hoje − CDI líquido de hoje |
| Sinal de alerta | prêmio enorme com P/VP muito baixo: o mercado aposta que uma pergunta do checklist falha |
| Preço do risco | o rendimento a mais que o mercado exige para carregar um risco maior |
