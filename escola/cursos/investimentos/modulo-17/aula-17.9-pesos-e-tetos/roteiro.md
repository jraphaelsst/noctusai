# Aula 17.9 — Pesos e tetos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~10,1 min de narração (≈ 1.773 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno define o **peso-alvo** de cada classe e de cada ativo e o converte em reais; escreve **tetos** por ativo, gestor, segmento, devedor e para high yield, conhecendo as opções de cada corte sem que a aula escolha por ele; calcula o que o teto protege (**perda máxima da carteira = teto × queda do ativo**) e deriva o teto da perda que aceita; preenche o **tamanho** da posição que a tese de um ativo deixou "a definir na política"; registra uma concentração acima do teto como **exceção consciente**, com os campos de `07` §7 e a trajetória de diluição; e chega ao peso por aporte antes de venda, conferindo a liquidez da posição. |
| Pré-requisito | Aula 17.8 (a matriz e as fatias → aula 17.8 A1, A2); aula 8.8 (posição × volume → aula 8.8 A1); aula 8.5 (aceitar high yield: as opções → aula 8.5 A5); aula 8.3 (concentração dentro do fundo → aula 8.3 A4); aula 9.3 (campos 2 e 12 "a definir na política" → aula 9.3 §2); aula 9.4 (critérios de saída → aula 9.4 A3); aula 6.9 (imposto ao vender → aula 6.9 A2); aula 14.4 (excesso de confiança → aula 14.4 A2) |
| Fontes (internas, não narradas) | GRADE, linha 17.9 ("definir o peso de cada ativo e de cada classe e um teto por ativo, gestor e segmento, e dizer o que o teto protege"; C-Pro I 4.4; "a escrever (novo) · C-M8 'Em aberto' 3–4 (teto de peso)"; Lacuna L14: aula sem fonte própria) · **caderno C-M8 "Em aberto"**, trazidos por inteiro: item 3 ("Concentração máxima: teto para maior devedor/inquilino e para grupo econômico; aceitar monoativo como exceção registrada (`07` §7) ou nunca") e item 4 ("Aceitar high yield: (a) não; (b) sim, com teto de peso na carteira; (c) só de gestora grande. Prêmio exigido por perfil: referência de mercado em `10` §4 (~+1,5–2 high grade; +3 ou mais high yield)") · `07` §7 ("Concentração deliberada (acima do limite que o bom senso daria) se registra como exceção consciente, com cinco campos: decisão e data · racional · risco aceito, nomeado · gatilho e trajetória de diluição · gatilho de quebra da exceção · revisão semestral da trajetória" — o texto diz "cinco campos" e lista seis itens; a aula usa os seis) · `07` §9, campo 12 ("Tamanho e horizonte — peso máximo, regra de aporte/diluição, horizonte mínimo. Acima do limite da política = exceção registrada") e campo 2 ("papel na carteira… Peso-alvo e atual") · **CFA Institute, *Elements of an Investment Policy Statement for Individual Investors*, mai/2010**, https://rpc.cfainstitute.org/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf (lido 2026-12-16), seção 3b (pesos-alvo por classe "with allowable ranges around the targets") e 3d (restrições, inclusive limites de concentração) · `10` §3 (TGAR11 −66,7% e URPR11 −59,6% em 12 meses após o calote de 2023; regra D/p) · aula 8.8 A1 (régua de bolso [análise]: vender até ~10% do volume médio do dia) · aula 6.9 A2 (20% sobre o ganho na venda de cota de FII) · carteira, tetos e números da Bia e do Seu Jorge: **[exemplo]** · Da prática: **[análise]** |
| Caso real | O que um teto teria feito em 2023 (caso de estudo, não recomendação): fundos de papel high yield perderam até 66,7% em 12 meses depois do calote ligado à Gramado Parks. Com 25% da carteira num deles, a carteira perderia 16,7%; com um teto de 10%, 6,7%; com um teto de high yield de 15% espalhado por três fundos que caíssem 60%, 9%. O teto não evita o erro: limita o tamanho dele. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão, aula nova da v1 (GRADE: "a escrever (novo)"; Lacuna L14 — sem fonte de mercado para os tetos; a aula ensina a forma, as opções e a conta, e os números são do investidor). Traz o caderno C-M8 "Em aberto" itens 3 e 4 e `07` §7 (exceção consciente). **Promessas cumpridas:** aula 8.5 e README do módulo 8 ("o teto de peso entre fundos", "o limite de peso de high yield entre fundos é assunto do módulo de estratégias" → A2, com as opções (a)/(b)/(c)); aula 9.3 (campos 2 "papel na carteira" e 12 "tamanho" "a definir na política" → §2, A1 (peso) e A5; o papel de cada ativo volta na tese da carteira); aula 9.4 (diluição de posição grande → A4, A5); README do módulo 9 ("a diluição de posição grande e a 'exceção consciente' de concentração (`07` §7) ficam para o módulo de estratégias" → A4); aula 8.8 (tamanho da posição × liquidez → A5); aula 14.4 (concentração por excesso de confiança → A5). **Decisões aplicadas por recomendação (dono avalia):** GRADE D6, D7; **GRADE D8** (concentração máxima, aceitar high yield, monoativo: a aula mostra as opções e não escolhe; os números da Bia são [exemplo]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a matriz da Bia, da aula anterior, com as fatias vermelhas. Uma régua horizontal desce sobre cada fatia, marcando um limite. A pergunta: "quanto em cada coisa, e até onde?".

**NARRAÇÃO:**
Na aula passada, a matriz mostrou onde a carteira estava concentrada. Agora a pergunta é: quanto pôr em cada coisa? E até onde deixar uma fatia crescer?
Nesta aula, os pesos e os tetos, e a conta que mostra o que um teto protege.

### 2. O conceito: o peso diz quanto, o teto diz até onde (≈ 2 min)

**TELA:** dois cartões. "**Peso-alvo:** a fatia que você quer de cada coisa · por classe (ex.: FII 80%, renda fixa 20%) · por ativo (ex.: 10% em cada fundo) · vem da alocação estratégica (aula 17.7 A4) e vira reais". "**Teto:** o máximo que uma fatia pode ter, mesmo que você goste muito dela · por ativo · por gestor · por segmento · por devedor · por perfil de risco (ex.: high yield)". Embaixo, a frase: "o teto não evita o erro; limita o tamanho dele". E uma etiqueta: "o campo 12 da tese, 'tamanho', se escreve aqui (aula 9.3 §2)".

**NARRAÇÃO:**
Dois números diferentes.
O **peso-alvo** é a fatia que você quer de cada coisa. Por classe: por exemplo, oitenta por cento em fundos imobiliários e vinte em renda fixa. Por ativo: por exemplo, dez por cento em cada fundo. Ele vem da alocação estratégica da aula dezessete sete, e vira reais quando você multiplica pelo tamanho da carteira.
O **teto** é outra coisa: o máximo que uma fatia pode ter, mesmo que você goste muito dela. Um teto por ativo, por gestor, por segmento, por devedor, e para os investimentos de maior risco, como os fundos de crédito high yield.
Por que precisar dos dois? Porque o peso é o seu plano, e o teto é a sua proteção contra você mesmo. Quando um fundo sobe muito, ou quando você se apaixona por uma análise, a fatia cresce. O teto diz: daqui não passa.
E uma frase para guardar: o teto não evita o erro. Ele limita o tamanho do erro.
Lembra do modelo de tese de uma página da aula nove três? Dois campos ficaram "a definir na política": o papel do ativo na carteira e o tamanho da posição. O tamanho, com o peso e o teto, se escreve aqui.

### 3. Exemplo real: o que um teto teria feito em 2023 (≈ 1 min 30 s)

**TELA:** a linha do tempo do calote de 2023 (aula 17.8 §3) e os 12 meses seguintes: "TGAR11 −66,7% · URPR11 −59,6%". Três carteiras [exemplo]: "25% num desses fundos → 0,25 × 66,7% = **−16,7%** na carteira" · "teto de 10% por fundo → 0,10 × 66,7% = **−6,7%**" · "teto de high yield de 15%, em três fundos de 5%, todos caindo 60% → 0,15 × 60% = **−9,0%**". Um gráfico de barras: as três perdas lado a lado. Rodapé: "quedas de 12 meses: pesquisa `10` §3; carteiras e tetos: [exemplo] · casos de estudo, não recomendação".

**NARRAÇÃO:**
Volte a dois mil e vinte e três. Depois do calote ligado à Gramado Parks, fundos de papel de alto risco perderam, em doze meses, sessenta e seis vírgula sete por cento, cinquenta e nove vírgula seis.
Agora três carteiras inventadas.
Na primeira, vinte e cinco por cento num desses fundos. Zero vírgula vinte e cinco vezes sessenta e seis vírgula sete: a carteira perde dezesseis vírgula sete por cento só por causa dele.
Na segunda, um teto de dez por cento por fundo. A mesma queda custa seis vírgula sete por cento da carteira.
Na terceira, um teto para todo o high yield, de quinze por cento, espalhado em três fundos. Mesmo se os três caíssem sessenta por cento, a carteira perderia nove.
Ninguém dessas carteiras evitou o erro. Mas, na segunda e na terceira, o erro coube.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "teto: nenhum erro sozinho derruba a carteira". Do outro: "se você estiver certo, o acerto também pesa menos · às vezes, vender ou parar de comprar o que vai bem · mais fundos para acompanhar".

**NARRAÇÃO:**
O que você abre mão. O teto corta o tamanho do erro e também o do acerto: se aquele fundo dobrar, ele é só dez por cento da carteira. Às vezes, o teto manda parar de comprar justamente o que vai bem. E um teto baixo por ativo obriga a ter mais ativos para acompanhar.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "escreva os tetos antes de comprar, num dia calmo. Teto decidido no dia da euforia é o teto que você vai furar".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: escreva os tetos antes de comprar, num dia calmo. O teto decidido no dia da euforia é exatamente o que você vai furar.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · do peso-alvo ao valor em reais", "A2 · os tetos: por ativo, gestor, segmento, emissor e high yield", "A3 · o que o teto protege: a conta da perda máxima", "A4 · a exceção consciente", "A5 · chegar ao peso: aporte, liquidez e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: peso é quanto, teto é até onde, e o teto limita o erro. Agora, cinco partes: transformar pesos em reais, as opções de cada teto, a conta que deriva o teto da perda que você aceita, a exceção registrada, e como chegar ao peso na prática.

#### A1 — Do peso-alvo ao valor em reais

**TELA:** a carteira da Bia, R$ 150.000 [exemplo]. Nível 1, classe: "FII 80% = R$ 120.000 · renda fixa pós-fixada 20% = R$ 30.000". Nível 2, dentro do FII: "8 fundos, peso-alvo de 10% da carteira cada = R$ 15.000 cada" (8 × 10% = 80%). Uma tabela "alvo × atual" depois de um ano [exemplo]: "fundo F2: alvo 10% · atual R$ 19.800 de R$ 165.000 = 12,0%" · "fundo F6: alvo 10% · atual R$ 13.200 = 8,0%". Um cartão: "peso atual = valor do ativo ÷ valor total da carteira (sempre a carteira inteira, não só a classe)". Outro: "o campo 2 da tese de cada fundo ganha o papel (ex.: 'núcleo de renda CDI+') e o peso-alvo; o 12, o teto (aula 9.3 §2)".

**NARRAÇÃO:**
Do peso para os reais, com a carteira inventada da Bia: cento e cinquenta mil reais.
Primeiro nível, a classe: oitenta por cento em fundos imobiliários, cento e vinte mil; vinte por cento em renda fixa pós-fixada, trinta mil.
Segundo nível, os ativos: oito fundos, cada um com peso-alvo de dez por cento da carteira, quinze mil reais cada.
Um ano depois, os pesos andaram, como você viu na aula dezessete quatro. A carteira vale cento e sessenta e cinco mil. Um fundo que subiu vale dezenove mil e oitocentos: doze por cento. Outro, que caiu, treze mil e duzentos: oito por cento.
Um detalhe que engana muita gente: o peso atual é sempre sobre a carteira **inteira**. Dez por cento "dos fundos imobiliários" não é dez por cento da carteira.
E aqui se fecham os dois campos da tese que estavam em aberto: o papel do fundo na carteira, com o peso-alvo, e o tamanho, com o teto.

#### A2 — Os tetos: por ativo, gestor, segmento, emissor e high yield

**TELA:** uma tabela "tipo de teto → o que protege → as opções (o investidor escolhe; a aula não escolhe, GRADE D8)". "**Por ativo** → o erro de um fundo → ex. [exemplo]: 8%, 10%, 12% da carteira". "**Por gestor** → um erro de gestão em vários fundos → ex.: 20%, 25%, 30%". "**Por segmento** → um choque num setor (shopping, escritório, papel CDI) → ex.: papel até 50% ou até 70%". "**Por devedor ou grupo, somado na carteira** → um calote espalhado (aula 17.8 A3) → ex.: 3%, 5%". "**High yield** (caderno C-M8, 'Em aberto' 4; aula 8.5 A5) → (a) não aceitar · (b) aceitar, com teto de peso na carteira (ex.: 10% ou 15%) · (c) aceitar só de gestora grande". "**Fundo monoativo** (caderno C-M8, 'Em aberto' 3) → nunca · ou só como exceção registrada (A4)". Rodapé: "nenhuma norma nem fonte de mercado dá esses números: são escolhas do investidor · faixas de prêmio para comparar: aula 7.7 A5".

**NARRAÇÃO:**
Os tetos mais usados, e as opções de cada um. A aula mostra as opções; quem escolhe o número é você.
**Por ativo**: protege do erro de um fundo só. Oito, dez, doze por cento da carteira são escolhas comuns de exemplo.
**Por gestor**: protege de um erro de gestão que contamina vários fundos. Vinte, vinte e cinco, trinta.
**Por segmento**: protege de um choque num setor, como os shoppings numa crise ou o papel no CDI numa queda forte da Selic.
**Por devedor ou grupo, somado na carteira**: protege do calote espalhado em vários fundos, aquele que a aula dezessete oito ensinou a achar.
**High yield**: aqui o caderno do curso deixou três opções em aberto. Não aceitar. Aceitar, com um teto de peso na carteira. Ou aceitar só de gestoras grandes. Era o limite de peso que a aula oito cinco prometeu para este módulo.
E o **fundo monoativo**, com um imóvel só: nunca, ou só como exceção registrada, que é a parte quatro.
Uma honestidade: nenhuma norma e nenhuma fonte de mercado que o curso leu dá esses números. São escolhas suas. O que a aula dá é a conta para escolher com razão.

#### A3 — O que o teto protege: a conta da perda máxima

**TELA:** a fórmula: "perda da carteira ≈ peso do ativo × queda do ativo". E o caminho de volta: "teto = perda máxima que eu aceito na carteira ÷ queda que eu acho possível no ativo". Três contas [exemplo]: "aceito perder até 5% da carteira por um fundo; um fundo de papel high yield pode cair 60% → teto = 5 ÷ 60 ≈ **8,3%**" · "um fundo high grade, queda possível de 25% → 5 ÷ 25 = **20%**" · "a renda: o fundo F para de pagar; ele dava 12% da renda da carteira → a renda cai 12%". Um cartão: "o teto não precisa ser igual para todos: ativo mais arriscado, teto menor". Outro: "a queda 'possível' vem do passado (2023: −47,5% a −66,7% em 12 meses) e da sua análise (aula 9.4 A3) · cuidado com a série curta: a pior queda mensal do MXRF11 em fev/2025–nov/2026 foi −3,2% [análise, COTAHIST] e não diz nada sobre um calote".

**NARRAÇÃO:**
Como escolher o número com razão? Pela conta da perda máxima.
A perda que um ativo causa na carteira é, aproximadamente, o peso dele vezes a queda dele. Vinte e cinco por cento vezes sessenta e seis vírgula sete deu dezesseis vírgula sete, no exemplo de dois mil e vinte e três.
Agora inverta a conta. Comece pela perda que **você** aceita na carteira por causa de um ativo só, e divida pela queda que você acha possível nele. Se você aceita perder até cinco por cento da carteira por um fundo, e um fundo de papel high yield pode cair sessenta por cento, o teto é cinco dividido por sessenta: uns oito por cento. Para um fundo de crédito de alta qualidade, em que você imagina uma queda possível de vinte e cinco, o teto seria vinte por cento.
Repare: o teto não precisa ser igual para todos. Ativo mais arriscado, teto menor.
A mesma conta vale para a renda. Se um fundo dá doze por cento da renda da carteira e para de pagar, a renda cai doze por cento. Para quem vive da renda, esse é o número que dói.
E de onde vem a "queda possível"? Do passado, como dois mil e vinte e três. Cuidado com a série curta: nos vinte e dois meses que o curso mediu, o pior mês do fundo do curso caiu só três por cento, e isso não diz nada sobre um calote. E da sua própria análise, os critérios de saída que você escreveu na aula nove quatro.

#### A4 — A exceção consciente

**TELA:** um formulário "Exceção consciente" com os seis itens de `07` §7, preenchido com um caso inventado [exemplo]: "**Decisão e data:** manter o fundo F1 em 20% (teto 12%), 16/12/2026". "**Racional:** primeiro fundo da carteira; posição construída antes da política". "**Risco aceito, nomeado:** se F1 cair 50%, a carteira perde 10%; se cortar a renda pela metade, a renda cai ~10%". "**Gatilho e trajetória de diluição:** não comprar mais F1; aportes de R$ 2.000/mês nos outros; F1 = R$ 30.000 → chega a 12% quando a carteira somar R$ 250.000 → ~50 meses (sem contar valorização)". "**Gatilho de quebra da exceção:** se a tese de F1 ficar 'enfraquecida' (aula 9.5), vender até o teto". "**Revisão semestral da trajetória:** o peso caiu como previsto?". Uma nota: "`07` §7 chama de 'cinco campos' e lista seis itens; o curso usa os seis".

**NARRAÇÃO:**
E quando uma fatia passa do teto e você decide manter? Pode acontecer: o primeiro fundo da carteira, comprado antes de existir a política, ou uma convicção forte. A pesquisa do curso sobre a tese da carteira dá um nome para isso: **exceção consciente**. Ela se registra por escrito, com seis itens.
A decisão e a data. O racional: por que manter. O risco aceito, com nome e número: se esse fundo cair cinquenta por cento, a carteira perde dez. O gatilho e a trajetória de diluição: como e quando o peso volta ao teto. O gatilho que quebra a exceção. E a revisão, a cada semestre, da trajetória.
Um exemplo inventado. A Bia tem vinte por cento no primeiro fundo, com teto de doze. Ela decide não vender, mas também não compra mais dele: os aportes de dois mil por mês vão para os outros. O fundo vale trinta mil; ele vira doze por cento quando a carteira somar duzentos e cinquenta mil. Uns cinquenta meses, sem contar valorização. E, se a tese dele ficar enfraquecida, ela vende até o teto, sem nova discussão.
A diferença entre exceção consciente e descuido é o papel. A concentração é a mesma; a decisão, não.

#### A5 — Chegar ao peso: aporte, liquidez e as crenças erradas

**TELA:** três caminhos para chegar ao peso. "1 · **aporte** novo no que está abaixo do alvo (sem custo de venda, sem imposto)". "2 · **proventos** direcionados ao que está abaixo". "3 · **venda** do que está acima (custo, e 20% sobre o ganho na venda de cota de FII, aula 6.9 A2)". Um cartão de liquidez (aula 8.8 A1): "Seu Jorge, R$ 900.000, teto de 10% = R$ 90.000 num fundo que negocia R$ 500 mil por dia → 18% de um dia; com a régua de bolso de ~10% do volume, ~2 pregões para sair". Depois, quatro frases com ✗: "'peso igual em tudo é sempre o certo'", "'teto é para quem não confia na própria análise'" (excesso de confiança, aula 14.4 A2), "'o fundo é ótimo, posso pôr 40%'", "'furei o teto, tenho de vender tudo amanhã'".

**NARRAÇÃO:**
Como chegar ao peso na prática? Em ordem.
Primeiro, o **aporte**: o dinheiro novo vai para o que está abaixo do alvo. Não tem custo de venda nem imposto.
Segundo, os **proventos**: em vez de reinvestir no mesmo fundo, direcione para o que está abaixo.
Terceiro, a **venda** do que está acima, que tem custo e, num fundo imobiliário, vinte por cento de imposto sobre o ganho, como na aula seis nove. A venda é o último recurso, não o primeiro.
E confira a liquidez, como na aula oito oito. Com cento e cinquenta mil, a Bia sai de qualquer fundo grande numa tarde. O Seu Jorge, com novecentos mil e teto de dez por cento, tem noventa mil num fundo. Se esse fundo negocia quinhentos mil por dia, a posição é dezoito por cento de um dia: com a régua de bolso de não passar de um décimo do volume, dois pregões para sair. O teto também tem de caber na porta de saída.
Quatro crenças erradas.
"Peso igual em tudo é sempre o certo." É um ponto de partida simples, mas ativos de risco diferente pedem tetos diferentes.
"Teto é para quem não confia na própria análise." Teto é para quem sabe que pode estar errado, o excesso de confiança da aula catorze quatro.
"O fundo é ótimo, posso pôr quarenta por cento." Bom fundo também tem calote, troca de gestor e ano ruim.
"Furei o teto, tenho de vender tudo amanhã." Não: aporte e proventos primeiro, ou uma exceção registrada com trajetória.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, a tabela de pesos. Depois, os tetos com a conta.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: meus ativos com valor atual e peso-alvo] Calcule o peso atual de cada um sobre a carteira inteira, a diferença para o alvo em % e em reais, e quanto de aporte em cada um leva tudo ao alvo sem vender. Não recomende ativos". Confira: "pesos somando 100% da carteira inteira ✓"; "calculou o peso dentro da classe e chamou de peso da carteira ✗"; "sugeriu vender primeiro ✗".

**NARRAÇÃO:**
Dê à IA os valores atuais e os pesos-alvo e peça os pesos atuais, a diferença em reais e o aporte que leva tudo ao alvo sem vender. Dois erros típicos: calcular o peso dentro da classe e chamá-lo de peso da carteira, e sugerir vender antes de usar os aportes.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Para cada ativo, com a queda possível que eu informo, calcule o teto pela regra 'perda máxima que aceito ÷ queda possível' (aceito 4% por ativo). Some a exposição por gestor e por devedor e marque o que passar dos meus tetos. Para o que passar, monte a exceção consciente com os seis itens". Confira: "teto = 4 ÷ queda, ativo por ativo ✓"; "inventou a 'queda possível' em vez de usar a minha ✗"; "escreveu a exceção sem trajetória de diluição nem gatilho de quebra ✗".

**NARRAÇÃO:**
No aprofundamento, peça os tetos pela conta da perda máxima, com as quedas que **você** informou, a soma por gestor e por devedor, e a exceção consciente para o que passar. Dois erros para pegar: inventar a queda possível em vez de usar a sua, e escrever uma exceção sem trajetória e sem gatilho de quebra, o que é só um desejo.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: benchmark, com o que comparar a carteira".

**NARRAÇÃO:**
Resumindo: o peso diz quanto, o teto diz até onde; o teto vem da perda que você aceita dividida pela queda possível, e o que passar dele é exceção registrada, com trajetória.
Na próxima aula: com o que comparar a carteira, para saber se ela está fazendo o que você pediu.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Carteira de R$ 240.000; um fundo vale R$ 33.600. Qual o peso atual? Se o alvo é 10%, quanto falta ou sobra em reais? *(→ A1)*
2. Você aceita perder até 3% da carteira por causa de um ativo, e acha que ele pode cair 40%. Qual o teto? *(→ A3)*
3. Um fundo está em 18% com teto de 12%. Cite quatro dos seis itens que a exceção consciente precisa ter para você mantê-lo. *(→ A4)*

<details><summary>Respostas</summary>

1. 33.600 ÷ 240.000 = **14%**; o alvo é R$ 24.000 → **sobram R$ 9.600** acima do alvo (antes de vender, parar de aportar nele e direcionar aportes e proventos aos outros, A5). (A1)
2. 3 ÷ 40 = **7,5%** da carteira. (A3)
3. Quaisquer quatro de: decisão e data; racional; risco aceito, nomeado (com número); gatilho e trajetória de diluição; gatilho de quebra da exceção; revisão semestral da trajetória. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 50 min, fora do vídeo)

1. Pegue a matriz da aula 17.8 (sua carteira ou a da Bia; dados pessoais fora do repositório).
2. Escreva o peso-alvo de cada classe e de cada ativo e converta em reais (A1).
3. Escreva os seus tetos: por ativo, gestor, segmento, devedor e high yield, escolhendo entre as opções (A2). Para cada teto de ativo, mostre a conta "perda que aceito ÷ queda possível" (A3).
4. Marque o que passa de cada teto. Para cada caso, decida: ajustar por aporte e proventos, vender, ou registrar uma exceção consciente com os seis itens (A4, A5).
5. Confira a liquidez da maior posição contra o volume médio do fundo (A5; aula 8.8 A1).

## Frase-resumo

> **O peso diz quanto, o teto diz até onde: o teto vem da perda que você aceita dividida pela queda possível, e o que passar dele é exceção registrada, com trajetória de volta.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Peso-alvo | a fatia planejada de cada classe ou ativo, sempre sobre a carteira inteira |
| Peso atual | valor do ativo ÷ valor da carteira inteira, hoje |
| Teto | o máximo que uma fatia pode ter (por ativo, gestor, segmento, devedor, high yield) |
| Perda máxima da carteira | peso do ativo × queda do ativo; o teto = perda aceita ÷ queda possível |
| Exceção consciente | concentração acima do teto, registrada com decisão, racional, risco nomeado, trajetória, gatilho de quebra e revisão |
| Diluição por aporte | baixar o peso de um ativo pondo o dinheiro novo nos outros, sem vender |
