# Aula 14.2 — Ancoragem

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Comportamento e vieses |
| Duração-alvo | ~8,6 min de narração (≈ 1.505 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica a **ancoragem** (um número visto antes puxa a estimativa, e o ajuste a partir dele é insuficiente); reconhece a âncora no **preço médio** e no "**só vendo quando voltar ao meu preço**", e também na máxima recente, no preço da emissão, no preço-alvo e no P/VP 1; calcula a **alta necessária para recuperar** uma queda (q ÷ (1 − q)); separa para que o preço médio serve (resultado e imposto) de para que não serve (decidir manter ou vender); e troca a âncora por uma **referência com fundamento** (a tese, o preço justo com o prêmio, a régua). |
| Pré-requisito | Aula 14.1 (heurística e viés → aula 14.1 §2, A1) e aula 4.6 (preço médio com várias compras e na venda → aula 4.6 A3, A4); usa o filme do investidor de Marks (→ aula 9.1 §3), a regra "critério de tese, não de preço" e o "parar aportes" (→ aula 9.4 A3), o preço justo com o prêmio (→ aula 7.8 A1), o P/VP (→ aula 7.6 A1), a régua como custo de oportunidade (→ aula 3.10 A4) e o caso do fundo do curso de outubro a dezembro de 2026 (→ aula 7.14 §3) |
| Fontes (internas, não narradas) | GRADE v1, linha 14.2 ("reconhecer a âncora no preço médio e no 'volta ao preço'"; CFA L1; a escrever) · **CVM, Série CVM Comportamental, vol. 1, *Vieses do Investidor* (2015)**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/cvm-comportamental/volume-1-vieses-do-investidor.pdf (lido 2026-12-16), cap. 1, Ancoragem: "a exposição prévia a uma informação nos leve a considerá-la fortemente… independente de sua relevância"; exemplo da ação X a R$ 50 que faz a ação Y a R$ 20 parecer barata; "se ancorar no preço de compra de um papel ou no valor da cota de entrada de um fundo… manutenção de uma posição perdedora à espera de uma recuperação até o preço original"; a faixa de preço "justa" de um período; dicas (verificar se a referência tem fundamento ou é arbitrária; manter atualizadas as bases de comparação, como CDI e inflação; questionar premissas; não decidir por impulso); cap. 2: "antes de reforçar uma posição perdedora (novas compras destinadas a baixar o custo médio de aquisição), avalie se a decisão não surgiu pura e simplesmente de um desejo de recuperar ou de evitar prejuízos" · **Tversky e Kahneman, "Judgment under Uncertainty: Heuristics and Biases", *Science* 185 (1974), p. 1124–1131**, cópia em https://sites.stat.washington.edu/peter/498.Sp16/Tversky.pdf (lida 2026-12-16), p. 1128: roda da fortuna diante dos participantes; percentual de países africanos na ONU; medianas de 25 e 45 para os grupos que receberam 10 e 65; "Payoffs for accuracy did not reduce the anchoring effect"; estudantes estimando em 5 segundos 8×7×6×5×4×3×2×1 (mediana 2.250) × 1×2×…×8 (mediana 512); resposta correta 40.320 · **Nasdaq Composite**: recorde de fechamento de 5.048,62 em 10/03/2000; mínima de 1.114,11 em out/2002; novo recorde de 5.056,06 em 23/04/2015: AFP, "After 15 years, Nasdaq recoups losses of dot-com crash", 24/04/2015, https://phys.org/news/2015-04-years-nasdaq-recoups-losses-dot-com.amp (lido 2026-12-16); queda (−77,9%) e alta necessária (+353%) calculadas por nós · fundo do curso (MXRF11): R$ 9,44 em 23/10/2026 e R$ 8,55 em 14/12/2026, B3 COTAHIST, como na aula 7.14 (lidos 2026-12-15 por aquela aula) · a fórmula da alta necessária e a tabela: conta nossa · os dois investidores com preços médios diferentes, "esconder a coluna do preço médio" e as âncoras de FII (máxima, emissão, preço-alvo, P/VP 1, DY antigo): **[análise]** e **[exemplo]** · Da prática: **[análise]** |
| Caso real | Dois casos. O experimento da roda da fortuna (Tversky e Kahneman, *Science*, 1974): um número sorteado na frente das pessoas, sem relação nenhuma com a pergunta, puxou as estimativas de 25% para 45%. E o índice Nasdaq: o pico de 5.048,62 pontos em março de 2000 virou 1.114,11 em outubro de 2002, e o índice só voltou ao pico em abril de 2015, mais de quinze anos depois. Quem esperou "voltar ao preço" esperou quinze anos. Ao lado, o fundo do curso, de R$ 9,44 a R$ 8,55 em dois meses de 2026 (aula 7.14), como exemplo de onde a âncora nasce. Casos de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão, escrita do zero (GRADE: "a escrever"). **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]), D8 (nenhum número de corte é escolhido pela aula). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** uma conversa de mensagens. "Comprei a R$ 9,44. Hoje está a R$ 8,55. Só vendo quando voltar ao meu preço." Abaixo, a tela de cotação do fundo, que não mostra o número 9,44 em lugar nenhum. Uma pergunta aparece: "quem, além de você, sabe que você pagou 9,44?".

**NARRAÇÃO:**
"Comprei a nove e quarenta e quatro. Hoje está a oito e cinquenta e cinco. Só vendo quando voltar ao meu preço."
Você já ouviu essa frase, ou já pensou nela. Agora responda: quem, além de você, sabe que você pagou nove e quarenta e quatro? O mercado não sabe. O fundo não sabe. Esse número só existe na sua cabeça, e mesmo assim está decidindo por você.

### 2. O conceito: a âncora (≈ 1 min 5 s)

**TELA:** um barco com uma âncora presa num número: "9,44". O barco tenta ir até "o que o fundo vale hoje", mas a corda curta só deixa chegar perto. Legenda: "**ancoragem**: um número visto antes puxa a estimativa; o ajuste a partir dele fica curto". Depois, as âncoras mais comuns, em cartões: "o seu preço médio" · "a máxima recente" · "o preço da emissão" · "o preço-alvo de um relatório" · "o P/VP 1" · "o rendimento de antes". Embaixo, a pergunta que solta a âncora: "se este fundo fosse dinheiro hoje, eu compraria a este preço?". Rodapé: "CVM, *Vieses do Investidor*, 2015".

**NARRAÇÃO:**
A **ancoragem** é o viés de deixar um número visto antes puxar a sua estimativa, mesmo quando esse número não tem nada a ver com a pergunta. Você parte dele e ajusta, mas o ajuste fica curto, como um barco preso por uma corda.
Na cartilha da CVM sobre vieses, o exemplo mais comum é exatamente o da abertura: o investidor se ancora no preço que pagou, ou na cota de entrada de um fundo, e mantém uma posição perdedora esperando que ela volte ao preço original, mesmo que nada indique isso.
O seu **preço médio**, que você aprendeu a calcular na aula quatro seis, é a âncora mais forte de todas, porque é seu. Mas há outras: a máxima dos últimos meses, o preço da emissão, o preço-alvo de um relatório, o P/VP de um, o rendimento que o fundo pagava antes.
Nenhum desses números responde à pergunta que importa. A pergunta é: o que este fundo vale hoje, e eu compraria a este preço? Se a resposta é sim, o preço que você pagou não muda nada. Se é não, também não.

### 3. Exemplo real: a roda da fortuna e os quinze anos do Nasdaq (≈ 1 min)

**TELA:** à esquerda, o experimento de 1974. Uma roda da fortuna gira na frente das pessoas e para em "10" para um grupo e em "65" para outro. A pergunta: "que % dos países da ONU são africanos?". Resultado: "grupo do 10: mediana 25% · grupo do 65: mediana 45%". Uma nota: "pagar por acerto não reduziu o efeito". Rodapé: "Tversky e Kahneman, *Science*, 1974". À direita, o gráfico do Nasdaq: "10/03/2000: 5.048,62 · out/2002: 1.114,11 (−77,9%) · 23/04/2015: 5.056,06, o primeiro recorde desde 2000". Uma régua de tempo: "15 anos e 1 mês". Rodapé: "AFP, 24/04/2015 · caso de estudo".

**NARRAÇÃO:**
Dois casos. O primeiro é o experimento que deu nome a esse viés, publicado por Tversky e Kahneman em 1974. Eles giravam uma roda da fortuna na frente das pessoas. Para um grupo, ela parava no dez; para outro, no sessenta e cinco. Depois perguntavam: que porcentagem dos países da ONU são africanos?
Um número sorteado, na frente de todo mundo, sem relação nenhuma com a pergunta. E ainda assim: quem viu o dez estimou, em média, vinte e cinco por cento; quem viu o sessenta e cinco, quarenta e cinco. Pagar pelo acerto não reduziu o efeito.
Se um número sorteado faz isso, imagine o número que você pagou, com o seu dinheiro.
O segundo caso é o índice Nasdaq, das empresas de tecnologia americanas. Em março de 2000, no pico da bolha da internet, ele fechou em cinco mil e quarenta e oito pontos. Dois anos e meio depois, estava em mil cento e catorze: menos setenta e oito por cento. Quem comprou no pico e decidiu esperar "voltar ao preço" esperou até abril de 2015. Quinze anos.

### 4. O que você abre mão (≈ 20 s)

**TELA:** uma balança. "Soltar a âncora: aceitar que o prejuízo já aconteceu e decidir pelo que o ativo é hoje" × "segurar a âncora: a sensação de que, enquanto não vende, não perdeu".

**NARRAÇÃO:**
O que você abre mão. Soltar a âncora obriga a aceitar uma coisa desagradável: o prejuízo já aconteceu, vendendo ou não. Em troca, você passa a decidir pelo que o ativo é hoje. Segurar a âncora dá um conforto: a sensação de que, enquanto não vende, não perdeu. Esse conforto pode custar quinze anos.

### 5. Da prática (≈ 10 s)

**TELA:** um cartão "[análise]": uma planilha de carteira com a coluna "preço médio" escondida na aba de decisão e visível só na aba de imposto.

**NARRAÇÃO:**
Um hábito, raciocínio nosso: na hora de decidir se mantém ou vende, esconda a coluna do preço médio. Ele continua na planilha, na aba do imposto, que é onde ele trabalha.

### 6. Aprofundando (≈ 4 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o experimento por dentro", "A2 · a conta da volta", "A3 · o preço médio: para que serve e para que não serve", "A4 · as outras âncoras, e o que pôr no lugar", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a âncora, as âncoras do investidor e a pergunta que solta todas. Agora, cinco partes: o experimento por dentro, a conta da volta, o preço médio, as outras âncoras com o que pôr no lugar delas, e as crenças erradas.

#### A1 — O experimento por dentro

**TELA:** o segundo experimento do mesmo artigo. "Estime em 5 segundos: 8 × 7 × 6 × 5 × 4 × 3 × 2 × 1" → "mediana: 2.250". "Estime em 5 segundos: 1 × 2 × 3 × 4 × 5 × 6 × 7 × 8" → "mediana: 512". "Resposta certa: 40.320". Duas setas: "começar pelo 8 × 7 = 56 puxa para cima" · "começar pelo 1 × 2 = 2 puxa para baixo" · "os dois ficam muito abaixo: o ajuste é curto". Embaixo: "a âncora pode ser dada por alguém, ou pode ser a primeira conta que você faz".

**NARRAÇÃO:**
O mesmo artigo de 1974 tem um segundo experimento, que mostra a âncora que você mesmo cria. Estudantes tinham cinco segundos para estimar uma multiplicação. Um grupo viu oito vezes sete vezes seis, e assim até um. O outro viu a mesma conta ao contrário, de um até oito.
Em cinco segundos, ninguém termina; a pessoa faz as primeiras contas e chuta a partir delas. Quem começou por oito vezes sete, cinquenta e seis, estimou dois mil duzentos e cinquenta, em média. Quem começou por um vezes dois estimou quinhentos e doze. A resposta certa é quarenta mil trezentos e vinte.
Duas lições. A âncora pode ser a primeira conta que você mesmo fez, não só um número que alguém te deu. E o ajuste fica curto nos dois grupos. É por isso que "ajustar um pouco a partir do preço que paguei" não resolve.

#### A2 — A conta da volta

**TELA:** a fórmula: "alta necessária para recuperar = queda ÷ (1 − queda)". Uma tabela: "−10% → +11,1%" · "−20% → +25%" · "−30% → +42,9%" · "−50% → +100%" · "−77,9% → +353%". O exemplo: "R$ 10,00 → cai 20% → R$ 8,00 → para voltar a 10: 10 ÷ 8 − 1 = +25%". Embaixo, o tempo: "o Nasdaq precisou de +353% e levou 15 anos e 1 mês". E a pergunta certa ao lado: "não 'quando volta?', e sim 'o que este dinheiro faria em outro lugar enquanto espera?' (a régua, aula 3.10)".

**NARRAÇÃO:**
A volta tem uma conta, e ela é mais dura do que parece. Se um ativo cai vinte por cento, ele não precisa subir vinte para voltar. Precisa subir vinte e cinco. De dez reais, caiu para oito; para voltar a dez, dez dividido por oito, menos um: vinte e cinco por cento.
A fórmula geral é a queda dividida por um menos a queda. Dez por cento de queda pede onze vírgula um de alta. Trinta pede quarenta e três. Cinquenta pede cem: dobrar. E os setenta e oito do Nasdaq pediram trezentos e cinquenta e três por cento, que levaram quinze anos.
Por isso a pergunta "quando volta?" é a pergunta errada. A certa é a da aula três dez: o que esse dinheiro faria em outro lugar, enquanto você espera? A régua continua rendendo todo mês.

#### A3 — O preço médio: para que serve e para que não serve

**TELA:** dois investidores, o mesmo fundo, o mesmo dia, marcados "[exemplo]". "Ana: preço médio R$ 10,20 · cota hoje R$ 8,55 · 'estou perdendo, vou esperar voltar'". "Bruno: preço médio R$ 8,00 · cota hoje R$ 8,55 · 'estou ganhando, vou vender e garantir'". Uma seta: "o mesmo fundo, decisões opostas: quem decidiu foi a âncora, não o fundo". Embaixo, duas colunas. "**Serve para:** calcular o resultado da venda e o imposto (aula 4.6)". "**Não serve para:** decidir se mantém ou vende". E um terceiro cartão: "baixar o preço médio: comprar mais na queda só se a tese pede (aula 9.4: 'reconfirmar a tese antes')".

**NARRAÇÃO:**
Veja dois investidores, no mesmo dia, com o mesmo fundo a oito e cinquenta e cinco. A Ana pagou dez e vinte em média e pensa: estou perdendo, vou esperar voltar. O Bruno pagou oito e pensa: estou ganhando, vou vender e garantir.
O fundo é o mesmo. A renda, o crédito, os riscos, tudo igual. As decisões são opostas, e a única diferença entre os dois é um número que o fundo não conhece. Quem decidiu foi a âncora.
O preço médio tem um trabalho, e é importante: calcular o resultado da venda e o imposto, como você viu na aula quatro seis. O que ele não faz é dizer se o fundo merece ficar.
E um caso especial, que a cartilha da CVM menciona: comprar mais na queda para baixar o preço médio. Às vezes faz sentido, se a tese continua de pé e o preço está abaixo do justo. Mas, se o motivo é só baixar o número para a volta parecer mais perto, é a âncora comprando por você. É o que o investidor de Marks sentiu a setenta e cinco: antes de baixar o preço médio, reconfirme a tese.

#### A4 — As outras âncoras, e o que pôr no lugar

**TELA:** uma tabela de duas colunas, marcada "[análise]". "**Âncora** → **referência com fundamento**". "Máxima recente ('já esteve a 10') → o preço justo com o prêmio que você exige (aula 7.8)". "Preço da emissão ('a emissão foi a 9,80') → o mesmo preço justo; a emissão foi o preço de um dia". "Preço-alvo de relatório → as premissas do relatório, conferidas (aula 9.6)". "P/VP 1 ('abaixo de 1 é barato') → de onde vem o VP e o que explica o desconto (aula 7.6)". "Rendimento de antes ('pagava 0,10') → o resultado recorrente de hoje (aula 8.2)". Embaixo, a regra da CVM: "verificar se a referência tem fundamento ou é arbitrária; manter atualizadas as bases de comparação (CDI, inflação)".

**NARRAÇÃO:**
Todas as outras âncoras têm o mesmo remédio: trocar o número arbitrário por uma referência com fundamento.
"Já esteve a dez." A máxima é o preço de um dia que passou. A referência é o preço justo com o prêmio que você exige, da aula sete oito.
"A emissão foi a nove e oitenta." Também foi o preço de um dia. Mesma referência.
"O relatório diz que vale doze." O preço-alvo é a conclusão de alguém; a referência são as premissas dele, conferidas, como na aula nove seis.
"Abaixo de um de P/VP é barato." Você viu na aula sete seis que o desconto pode ser aviso: a referência é de onde vem o VP e o que explica o desconto.
"Pagava dez centavos." A referência é o resultado recorrente de hoje, da aula oito dois.
A cartilha da CVM resume em duas perguntas: essa referência tem fundamento, ou é arbitrária? E ela está atualizada? Um CDI de dois anos atrás também é âncora.

#### A5 — As crenças erradas

**TELA:** quatro frases com ✗. "'Se eu não vendi, não perdi'". "'Sempre volta; é só esperar'". "'Caiu muito, então está barato'". "'Meu preço médio é o preço justo do fundo'".

**NARRAÇÃO:**
Quatro crenças erradas.
"Se eu não vendi, não perdi." O seu patrimônio já é o preço de hoje vezes as cotas. Vender só registra o que já aconteceu, inclusive para o imposto.
"Sempre volta; é só esperar." O Nasdaq levou quinze anos. E há ativos que não voltam nunca: fundos que encerram e empresas que quebram.
"Caiu muito, então está barato." Barato contra o quê? Contra o preço antigo, isso é âncora. Contra o preço justo de hoje, aí é análise.
"Meu preço médio é o preço justo." O preço médio mede quanto você pagou, não quanto o fundo vale.

### 7. Com a IA (≈ 50 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, para não passar a âncora para ela. Depois, para fazer as contas.

#### IA1 — o básico com a IA

**TELA:** dois pedidos lado a lado. ✗ "Comprei este fundo a R$ 9,44 e ele está a R$ 8,55. Vendo ou espero voltar?". ✓ "[anexo: a minha tese e os números de hoje] Sem considerar quanto eu paguei, o que mudou na tese desde a última revisão? Quais critérios foram tocados?". Confira na resposta do pedido ✗: "fala em 'esperar recuperar o preço' ✗"; "responde com 'vende' ou 'segura' ✗ (decisão é sua)".

**NARRAÇÃO:**
Primeiro, um erro de quem pergunta. Se você conta à IA o preço que pagou, ela pode se ancorar nele também, e responder com "espere recuperar". Pergunte sem o seu preço: o que mudou na tese, e que critérios foram tocados? E, se ela responder "vende" ou "segura", lembre: a decisão é sua, pela tese.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Monte uma tabela com a alta necessária para recuperar quedas de 15%, 25%, 40% e 60%, com a fórmula. Depois, para a queda de 40%, quantos anos levaria para voltar se o ativo subisse 8% ao ano?". Confira: "fórmula q ÷ (1 − q): 17,6% · 33,3% · 66,7% · 150% ✓"; "diz que para recuperar 40% basta subir 40% ✗"; "esquece que o dinheiro parado tem custo de oportunidade (a régua) ✗".

**NARRAÇÃO:**
No aprofundamento, peça à IA a tabela da volta para algumas quedas, com a fórmula, e o tempo de espera com uma alta anual. Confira a conta: quarenta por cento de queda pedem sessenta e seis vírgula sete de alta. Dois erros típicos: dizer que a alta necessária é igual à queda; e esquecer que, enquanto espera, o dinheiro deixa de render a régua.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: aversão à perda e efeito disposição".

**NARRAÇÃO:**
Resumindo: o preço que você pagou só existe para você; ele calcula o imposto, mas não decide. Pergunte o que o ativo vale hoje e se você compraria a este preço, e use uma referência com fundamento no lugar da âncora.
Na próxima aula: por que a perda dói mais que o ganho, e o que isso faz você vender, e segurar.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um fundo caiu 35%. Quanto ele precisa subir para voltar ao preço de antes? *(→ A2)*
2. Você tem um fundo com preço médio de R$ 112. A cota está a R$ 96. A tese está intacta e o preço justo com o seu prêmio é R$ 101. Que número decide se você compra mais, e qual não decide? *(→ A3, A4)*
3. Um amigo diz: "esse FII já esteve a R$ 120 e hoje está a R$ 85, está barato". Responda. *(→ §2, A4, A5)*

<details><summary>Respostas</summary>

1. 0,35 ÷ 0,65 ≈ **53,8%**. (A2)
2. Decide: o preço justo com o prêmio (R$ 101) contra a cota de hoje (R$ 96), com a tese intacta. Não decide: o preço médio (R$ 112), que serve para o imposto. Comprar "para baixar o preço médio" seria a âncora comprando. (A3, A4)
3. R$ 120 é a máxima, uma âncora: o preço de um dia que passou. "Barato" precisa de uma referência com fundamento: o preço justo de hoje, o que explica a queda (renda, crédito, juros). (§2, A4, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo) — o exercício do módulo, dia 1

1. Pegue a tese de 1 página que você escreveu no módulo 9 (ou o fundo que você estudou no módulo 8).
2. Liste todos os números que vêm à sua cabeça quando pensa nesse fundo (preço que pagou ou pagaria, máxima, preço da emissão, preço-alvo que leu, P/VP, rendimento antigo). Para cada um, escreva: âncora ou referência com fundamento? (A4)
3. Para cada âncora, escreva a referência que a substitui e onde você a encontra (A4).
4. Responda por escrito: "se este fundo fosse dinheiro hoje, eu compraria a este preço? Por quê?" (§2). No diário de 30 dias, registre a linha do dia 1 com a âncora mais forte que você encontrou.

## Frase-resumo

> **O preço que você pagou só existe para você: ele calcula o imposto, mas não decide. Pergunte o que o ativo vale hoje e se você compraria a este preço.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Ancoragem | um número visto antes puxa a estimativa, e o ajuste a partir dele fica curto |
| Âncora | o número que puxa (preço médio, máxima, emissão, preço-alvo, P/VP 1, rendimento antigo) |
| Ajuste insuficiente | partir da âncora e corrigir pouco demais |
| Alta necessária para recuperar | queda ÷ (1 − queda); −20% pede +25% |
| Referência com fundamento | um número que responde à pergunta de hoje: preço justo com prêmio, resultado recorrente, régua |
| Baixar o preço médio | comprar mais na queda; só faz sentido se a tese e o preço justo pedem, não para "a volta ficar mais perto" |
