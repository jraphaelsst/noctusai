# Aula 17.24 — A tese da carteira

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~9,8 min de narração (≈ 1.718 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno aplica o raciocínio da tese de um ativo (módulo 9) à **carteira inteira**: escreve **por que esta composição** em três frases; dá a cada parte o seu **papel** (quem gera renda nominal, quem protege da inflação, quem ganha com a queda dos juros, quem diversifica, o satélite), preenchendo o campo "papel na carteira" que a tese de um ativo deixou "a definir"; **conta fatores**, não ativos (fundos de papel do mesmo gestor e indexador são um fator só); monta a **matriz de cenários** (Selic cai, inflação sobe ou cai, recessão, mudança no imposto) e escreve a **lacuna declarada** quando nenhum ativo ganha; registra as **exceções conscientes**; e **revisa** a tese da carteira com gatilhos, vereditos e a pergunta "para onde vai o dinheiro". |
| Pré-requisito | Aula 17.23 (escolha escrita e cenários → aula 17.23 A3, A4); aula 9.5 (revisar a tese → aula 9.5 A1, A3, A5); usa os campos da tese de 1 página (→ aula 9.3 A1), o registro imutável e os vereditos (→ aula 9.5 A3, A4), a carteira-modelo da Bia (→ aula 17.16 A1, A2), contar fatores (→ aula 17.8 A2), a exceção consciente (→ aula 17.9 A4), o quadro dos ciclos (→ aula 17.14 A1; aula 7.13 A4), a renda-alvo e o corte (→ aula 17.12 A1, A3), as leis que mudam o imposto do FII (→ aula 6.9 A4), o prêmio sobre a régua (→ aula 7.7 A1) e a correlação (→ aula 17.5 A1) |
| Fontes (internas, não narradas) | GRADE v1, linha 17.24 ("aplicar o raciocínio da tese à carteira inteira: por que esta composição, qual o risco, o que faz mudar"; AF8 · C-Pro I 4.7; vem de `07` §7, a parte "tese da carteira" da v0 10.7) · **`07-tese-de-investimento.md` §7, inteiro**: "Quem gera renda nominal, quem protege da inflação, quem ganha com queda de juros" · "Correlação: FIIs de papel do mesmo gestor e indexador são **um** fator, não vários" · "Cobertura de cenários: para cada cenário (Selic cai · inflação cai/sobe · recessão · mudança tributária), quem sofre e quem ganha. Cenário sem nenhum ativo ganhador = **lacuna declarada**, não esquecimento" · "Implementa a política: objetivo de renda, limites, regra de rebalanceamento" · "Concentração deliberada… se registra como **exceção consciente**" (os campos estão na aula 17.9 A4) · `07` §2 (política × estratégia × tese × recomendação), §5 (documento imutável; revisão = registro novo), §6 (calendário e eventos; Marks: "every sale results in proceeds. What will you do with them?", *Selling Out*, Oaktree, jan/2022, https://www.oaktreecapital.com/docs/default-source/memos/selling-out.pdf, via aula 9.5) · `07` §9, campo 2 ("Papel na carteira — núcleo de renda / inflação / diversificação / satélite") · `10` §3 ("a cada 1 pp de queda do CDI, o DY isento cai ~1 pp"; PL 6.155/2026: ~−0,6 a −0,7 pp no papel quando a carteira estiver renovada, se sancionado como descrito na imprensa, T4) · MP 1.303/2025 (5% no rendimento de FII, caducou) e PL 6.155/2026 (aguardando sanção): via aula 6.9 A4 · carteira-modelo de Bia (aula 17.16: papel 55% — high grade CDI+ 25%, IPCA+ 20%, high yield 10%; tijolo 45%; yield suposto 11,48%; R$ 1.434/mês sobre R$ 150.000) · correlações mensais de fev/2025 a nov/2026 (KNIP11 × XFIX11 +0,77; KNCR11 × KNIP11 +0,50; KNCR11 × HGLG11 −0,21): dados compartilhados do M17, B3 COTAHIST 2025–2026 (https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP, lido 2026-12-16), conta nossa [análise], retorno de preço · **o modelo de tese da carteira em oito campos, o encaixe dos vereditos na carteira, a contagem de fatores e a matriz de Bia: [análise]** · Da prática: **[análise]** |
| Caso real | A tese da carteira-modelo de Bia (aula 17.16, inventada de propósito, sem nomes), escrita com números públicos: a renda cai uns 9% se o CDI cair 3 pontos (só a parte CDI+ reage, `10` §3); os fundos de papel de índices diferentes andaram juntos em 2025–2026 (correlação de até +0,77 com o índice de fundos); e o cenário "o rendimento do FII deixa de ser isento", que já esteve num texto de lei (MP 1.303/2025, que caducou), não tem nenhum ativo ganhador na carteira dela: vira lacuna declarada. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a parte "tese da carteira" da v0 10.7; GRADE: `07` §7). Traz `07` §7 inteiro. **Promessas cumpridas:** aula 9.5 A5 e banco (a tese da carteira, o mesmo raciocínio para o conjunto; vender: para onde vai o dinheiro) → §2, A4; aula 9.3 A1 (campo 2, "papel na carteira", a definir na política) → A1; README do M9 (`07` §7 fica para o módulo de estratégias) → aula inteira; README do M12 (tese da carteira) → aula inteira. **Decisões aplicadas por recomendação (dono avalia):** GRADE D2 (AF8), D6, D7, D8 (os critérios de revisão da carteira e os números são do aluno; a aula usa [exemplo]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dez teses de uma página, uma por fundo, espalhadas na mesa, todas com o selo "intacta". Por cima, uma pergunta: "e a carteira, está intacta?". Uma seta mostra quatro teses com a mesma frase destacada: "renda indexada ao CDI".

**NARRAÇÃO:**
No módulo nove, você aprendeu a escrever a tese de um ativo: por que ele está na carteira, e o que faria você sair. Agora imagine dez teses, todas boas, todas intactas. A carteira está bem?
Não necessariamente. Quatro delas podem depender da mesma coisa. Nesta aula, a tese da carteira: o mesmo raciocínio, aplicado ao conjunto.

### 2. O conceito: o porquê do conjunto (≈ 1 min 50 s)

**TELA:** um documento "Tese da carteira — v1 · data" com oito campos, marcado "[análise] · a partir de `07` §7": "1 · a finalidade e a política que ela implementa". "2 · a tese em 3 frases: por que esta composição". "3 · o papel de cada parte: renda nominal · proteção da inflação · ganha com juros caindo · diversificação · satélite". "4 · os fatores, contados". "5 · a matriz de cenários e as lacunas declaradas". "6 · as exceções conscientes (campos: aula 17.9 A4)". "7 · o que faz mudar (critérios de revisão da carteira)". "8 · revisão e registro". Ao lado, as diferenças: "tese de um ativo: por que **este**" × "tese da carteira: por que **este conjunto**" × "política: as regras que a carteira obedece (próxima aula)".

**NARRAÇÃO:**
A tese de um ativo responde: por que este ativo? A tese da carteira responde outra pergunta: por que este conjunto, com estes pesos?
Ela tem oito partes, numa proposta nossa a partir do material de pesquisa do curso. Qual finalidade e qual política ela implementa. A tese em três frases. O papel de cada parte: quem gera a renda, quem protege da inflação, quem ganha se os juros caírem, quem só diversifica, e o que é aposta pequena, o satélite. Os fatores de risco, contados. A matriz de cenários, com as lacunas declaradas. As exceções conscientes. O que faria você mudar a composição. E como revisar e registrar.
Repare na diferença com a política, que é a próxima aula. A política são as regras: pesos, tetos, rebalanceamento. A tese da carteira é o porquê dessas regras para esta composição. Uma diz o que fazer; a outra, por que faz sentido.
Por isso a pesquisa do curso diz que a tese da carteira **implementa a política**: ela mostra como esta composição entrega o objetivo de renda, respeita os limites e segue a regra de rebalanceamento.
E o campo das exceções conscientes. Às vezes você decide, de propósito, passar de um limite, por exemplo deixar um fundo com mais peso do que o teto. Isso não se esconde: na aula dezessete nove, você viu os campos dessa exceção, com a decisão e a data, o motivo, o risco aceito com nome, o gatilho e o caminho para diluir, o que quebraria a exceção, e a revisão semestral. Na tese da carteira, cada exceção aparece listada, para que nenhuma concentração fique por acaso.

### 3. Exemplo: a tese da carteira de Bia (≈ 1 min 45 s)

**TELA:** a tese da carteira-modelo de Bia (aula 17.16), marcada "[exemplo] · caso didático, não recomendação". "Finalidade: renda mensal isenta · marco R$ 1.000/mês · 10+ anos". "Tese em 3 frases: 1 · renda isenta de 10 a 13 fundos, papel 55% e tijolo 45%. 2 · o papel paga a renda de hoje e acompanha os juros e a inflação; o tijolo paga menos hoje e protege a renda real no longo prazo. 3 · o preço me paga um prêmio sobre a régua, e o risco que aceito é o de crédito e o de juro real". A cobertura: "yield suposto 11,48% → R$ 1.434/mês". A primeira conta da matriz, [análise]: "CDI cai 3 pontos → a parte CDI+ (high grade 25% + high yield 10% = 35%) perde ~3 pontos de DY (`10` §3) → 35% × 3 = −1,05 ponto → 11,48% → 10,43% → **R$ 1.304/mês (−9%)**". E a lacuna: "rendimento de FII deixa de ser isento (já proposto na MP 1.303/2025, que caducou) → nenhum ativo da carteira ganha → **lacuna declarada**".

**NARRAÇÃO:**
A carteira-modelo de Bia, da aula dezessete dezesseis, ganha a sua tese.
A finalidade: renda mensal isenta, com o marco de mil reais. A tese em três frases: renda isenta, de dez a treze fundos, cinquenta e cinco por cento em papel e quarenta e cinco em tijolo. O papel paga a renda de hoje e acompanha os juros e a inflação; o tijolo paga menos hoje e protege a renda real no longo prazo. E o preço paga um prêmio sobre a régua, em troca de risco de crédito e de juro real.
Agora, a primeira linha da matriz de cenários. Se o CDI cair três pontos, a parte atrelada ao CDI, trinta e cinco por cento da carteira, perde uns três pontos de rendimento. Na carteira inteira, um ponto a menos. A renda de mil quatrocentos e trinta e quatro reais cai para uns mil trezentos e quatro: nove por cento a menos, e ainda acima do marco.
E um cenário em que nada ganha: o rendimento do fundo imobiliário deixar de ser isento. Não é fantasia: uma medida provisória de 2025 propôs isso e caducou. Na carteira de Bia, todos os ativos sofrem. Isso não é esquecido: é escrito como **lacuna declarada**.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Escrever a tese da carteira: uma tarde, e descobrir riscos repetidos que você achava espalhados" × "só as teses de cada ativo: menos trabalho, e o risco do conjunto sem dono".

**NARRAÇÃO:**
O que você abre mão. Escrever a tese da carteira custa uma tarde e, às vezes, a descoberta desagradável de que o risco que você achava espalhado está repetido. Ficar só com as teses de cada ativo dá menos trabalho, e deixa o risco do conjunto sem ninguém olhando.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "para cada cenário, pergunte 'quem paga a conta?'. Se a resposta for 'todos', é uma lacuna; se for 'ninguém', você não pensou direito".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: em cada cenário, pergunte "quem paga a conta?". Se a resposta for "todos os ativos", você achou uma lacuna. Se for "ninguém", desconfie: você ainda não pensou direito no cenário.

### 6. Aprofundando (≈ 5 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o papel de cada ativo na carteira", "A2 · contar fatores: a correlação na tese", "A3 · a matriz de cenários e a lacuna declarada", "A4 · revisar a tese da carteira", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a tese da carteira é o porquê do conjunto, com papéis, fatores, cenários e lacunas. Agora, cada parte em detalhe, e como revisá-la.

#### A1 — O papel de cada ativo na carteira

**TELA:** a carteira de Bia em fatias, cada uma com uma etiqueta de papel, "[exemplo]": "papel high grade CDI+ 25% → **renda nominal** (acompanha o CDI)". "papel IPCA+ 20% → **renda + proteção da inflação**". "papel high yield 10% → **renda extra, satélite** (no teto)". "tijolo 45% (logística, renda urbana, shopping, lajes) → **renda real de longo prazo**; parte **ganha com juros caindo** (cota)". Uma pergunta por fatia, de `07` §9 campo 2: "por que ESTE e não outro que cumpra o mesmo papel?". Embaixo: "campo 2 da tese de um ativo (aula 9.3 A1), que ficou 'a definir na política' → agora se preenche: o papel vem da tese da carteira; o peso, da política".

**NARRAÇÃO:**
Primeiro, os papéis. A pesquisa do curso propõe cinco: núcleo de renda, proteção da inflação, quem ganha com juros caindo, diversificação, e satélite, a aposta pequena.
Na carteira de Bia: o papel atrelado ao CDI é renda nominal, que acompanha os juros. O papel atrelado à inflação é renda mais proteção. O high yield é renda extra, e por isso é satélite, preso no teto. E o tijolo é a renda real de longo prazo, e uma parte dele é quem ganha se os juros caírem, pela valorização das cotas.
Lembra do campo dois da tese de um ativo, na aula nove três, que ficou "a definir na política"? Ele se preenche agora: o papel de cada fundo vem da tese da carteira. E a pergunta que acompanha cada papel é dura: por que este fundo, e não outro que cumpra o mesmo papel?

#### A2 — Contar fatores: a correlação na tese

**TELA:** a carteira de Bia redesenhada por **fatores**, não por fundos, "[análise]": "fator 1 · crédito privado imobiliário (todo o papel, 55%)" · "fator 2 · juro real / preço das cotas de FII (papel IPCA+ e tijolo, 65%)" · "fator 3 · CDI (papel CDI+, 35%)" · "fator 4 · vacância e aluguel (tijolo, 45%)" · "fator 5 · imposto do FII (100%)". A evidência, de fev/2025 a nov/2026: "KNIP11 × índice de fundos (XFIX11): +0,77 · KNCR11 × KNIP11: +0,50 · KNCR11 × HGLG11: −0,21 (dados B3, conta nossa, retorno de preço)". A regra de `07` §7: "fundos de papel do mesmo gestor e do mesmo indexador = **um** fator". O placar: "10 a 13 fundos · 4 a 5 fatores · 1 fator presente em 100% da carteira".

**NARRAÇÃO:**
Segundo, os fatores. Na aula dezessete oito, você aprendeu a contar fatores, e não ativos. Na tese da carteira, isso vira um campo.
Bia tem de dez a treze fundos, mas uns cinco fatores. O crédito privado imobiliário, em todo o papel. O juro real, que mexe no preço das cotas do papel atrelado à inflação e do tijolo. O CDI. A vacância e o aluguel, no tijolo. E um fator que está em cem por cento da carteira: o imposto do fundo imobiliário.
A evidência dos últimos vinte e dois meses: um fundo de papel atrelado à inflação andou com o índice de fundos com correlação de zero vírgula setenta e sete. Um de papel atrelado ao CDI e um de galpões andaram quase sem relação. A regra da pesquisa do curso resume: fundos de papel do mesmo gestor e do mesmo indexador são um fator só.
Escreva o placar na tese: tantos ativos, tantos fatores, e qual fator está em tudo. Um placar com um fator em cem por cento da carteira não é proibido. É uma decisão, e a matriz de cenários é onde ela mostra o preço.

#### A3 — A matriz de cenários e a lacuna declarada

**TELA:** a matriz da carteira de Bia, "[análise]", com quem sofre (↓), quem ganha (↑) e o efeito na renda. "**Selic cai 3 pontos** → CDI+ ↓ renda (−1,05 ponto na carteira, R$ 1.434 → R$ 1.304) · tijolo e IPCA+ ↑ cota (aula 17.14 A1)". "**Inflação sobe** → IPCA+ ↑ renda · tijolo ↑ com atraso (reajuste dos contratos) · CDI+ ~". "**Inflação cai** → IPCA+ ↓ renda · CDI+ ~". "**Recessão** → tijolo ↓ (vacância) · high yield ↓ (calote) · high grade ~". "**Mudança no imposto** → PL 6.155: papel novo com até ~5% → −0,6 a −0,7 ponto no papel renovado (`10` §3; aula 6.9 A4) · fim da isenção do rendimento: **todos ↓, ninguém ↑**". A caixa da lacuna: "**Lacuna declarada** · cenário: o rendimento de FII deixa de ser isento para a PF · efeito: toda a renda perde a vantagem sobre a régua · por que aceito: a finalidade é renda isenta e a carteira é só de FII (decisão de composição) · o que faria: reavaliar a composição contra a régua líquida (aula 7.7 A1) quando houver texto de lei aprovado · data". E a segunda: "câmbio: nenhuma proteção · aceito porque Bia gasta em reais".

**NARRAÇÃO:**
Terceiro, a matriz completa. A pesquisa do curso pede pelo menos estes cenários: Selic cai, inflação sobe ou cai, recessão e mudança no imposto.
Selic caindo: o papel atrelado ao CDI perde renda, como você calculou, e o tijolo e o papel atrelado à inflação tendem a ganhar na cota. Inflação subindo: o papel atrelado à inflação ganha renda, e o tijolo acompanha com atraso, no reajuste dos contratos. Inflação caindo: o contrário. Recessão: o tijolo sofre com a vacância, e o high yield com o calote.
E a mudança no imposto. Um projeto aprovado pode cobrar até cinco por cento sobre títulos novos dentro dos fundos de papel: menos uns seis décimos de ponto, quando a carteira do fundo estiver renovada. E o cenário maior, o fim da isenção do rendimento para a pessoa física, derruba tudo ao mesmo tempo.
Esse vira **lacuna declarada**, com quatro linhas: o cenário; o efeito; por que você aceita, que aqui é a própria finalidade, renda isenta só com fundos; e o que faria se ele chegasse: refazer a comparação contra a régua líquida quando houver texto de lei aprovado. Com data. E a segunda lacuna de Bia: o câmbio. Ela aceita porque gasta em reais.

#### A4 — Revisar a tese da carteira

**TELA:** o raciocínio da aula 9.5, levado ao conjunto, "[análise]". "**Gatilhos:** calendário (semestral, com o fechamento dos fundos; anual, a tese inteira) · fato novo da carteira (mudou a finalidade, o prazo ou o perfil; lei nova; um teto estourado; o prêmio sobre a régua sumiu, aula 7.7 A1) · um critério da carteira tocado (ex.: 'renda abaixo do marco por 6 meses' [exemplo])". "**Vereditos:** intacta → manter a composição e só rebalancear · enfraquecida → mudar pesos (sem trocar a finalidade) · quebrada → refazer a comparação de composições (aula 17.23)". "**Registro:** revisão nova e datada; a v1 não se edita; se a finalidade mudou, é uma tese nova (`07` §5)". "**Vender para mudar de composição:** a pergunta de Marks — 'toda venda gera dinheiro; o que você vai fazer com ele?' — agora para o conjunto: o destino, na mesma régua, depois de custos e imposto (aula 9.5 A5)". Embaixo: "teses intactas de cada fundo + tese da carteira enfraquecida é possível: o problema é o conjunto".

**NARRAÇÃO:**
Quarto, a revisão. É o raciocínio da aula nove cinco, levado ao conjunto.
Os gatilhos: o calendário, com uma revisão semestral junto com o fechamento dos fundos e uma anual da tese inteira; um fato novo da carteira, como mudar a finalidade, o prazo ou o perfil, uma lei nova, um teto estourado ou o prêmio sobre a régua desaparecer; e um critério da carteira tocado, como a renda ficar abaixo do marco por seis meses.
Os vereditos se encaixam assim, numa proposta nossa. Intacta: a composição fica, e só se rebalanceia. Enfraquecida: mudam os pesos, sem mudar a finalidade. Quebrada: volta-se à comparação de composições da aula anterior.
O registro é o mesmo: cada revisão é um documento novo, com data, e a primeira versão não se edita. Se a finalidade mudou, é uma tese nova.
E antes de vender para mudar de composição, a pergunta de Howard Marks, agora para o conjunto: toda venda gera dinheiro; o que você vai fazer com ele? Compare o destino na mesma régua, depois de custos e imposto.
Repare numa coisa: dá para ter todas as teses dos fundos intactas e a tese da carteira enfraquecida. O problema, às vezes, está só no conjunto.
E o contrário também acontece: a tese de um fundo quebra, você vende, e a tese da carteira continua intacta. Nesse caso, o dinheiro volta para o mesmo papel na carteira, num fundo que cumpra a mesma função, respeitando os tetos. O papel fica; só muda quem o cumpre.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗: "se cada ativo tem uma boa tese, a carteira está boa", "dez fundos = dez riscos", "cenário improvável não precisa estar na matriz", "tese da carteira e política são a mesma coisa". As respostas: "quatro teses podem depender do mesmo fator (A2)" · "conte fatores (A2)" · "lacuna declarada (A3)" · "a política diz o que fazer; a tese, por quê (§2)".

**NARRAÇÃO:**
E as crenças erradas.
"Se cada ativo tem uma boa tese, a carteira está boa." Várias boas teses podem depender do mesmo fator.
"Dez fundos são dez riscos." Na carteira de Bia, são uns cinco fatores, e um deles está em tudo.
"Cenário improvável não precisa estar na matriz." O improvável que derruba tudo é exatamente o que precisa estar escrito.
"Tese da carteira e política são a mesma coisa." A política diz o que fazer. A tese diz por que isso faz sentido.
E uma última, sobre o tamanho: a tese da carteira não precisa ser longa. Uma página, como a de um ativo, com as três frases, os papéis, o placar de fatores, a matriz e as lacunas, já é muito mais do que a maioria dos investidores tem.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, papéis e fatores. Depois, a matriz e as lacunas.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[lista: tipos de ativo e pesos, sem nomes] Dê a cada parte um papel (renda nominal, proteção da inflação, ganha com juros caindo, diversificação, satélite) e conte os fatores de risco, dizendo quais partes compartilham o mesmo fator". Confira: "juntou papel CDI+ de dois gestores num fator de crédito ✓"; "contou cada fundo como um fator ✗"; "deu papel 'diversificação' a tudo ✗".

**NARRAÇÃO:**
Dê à IA a lista de tipos de ativo e pesos, sem nomes, e peça papéis e fatores. Confira dois erros: contar cada fundo como um fator, e chamar tudo de "diversificação", que é o papel que não diz nada.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Monte a matriz de cenários (Selic cai 3 pontos, inflação sobe e cai, recessão, mudança no imposto do FII) com quem sofre, quem ganha e o efeito na renda em pontos. Liste os cenários sem ganhador como lacunas declaradas, com as quatro linhas". Confira: "efeito da Selic só na parte CDI+ ✓"; "aplicou a queda de 3 pontos à carteira inteira ✗"; "tirou o cenário do imposto 'por ser improvável' ✗"; "citou uma lei como aprovada sem fonte ✗".

**NARRAÇÃO:**
No aprofundamento, peça a matriz e as lacunas. Três erros para pegar: aplicar a queda do CDI à carteira inteira, e não só à parte atrelada a ele; apagar o cenário do imposto por ser improvável; e citar uma lei como aprovada sem a fonte.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "última aula: a política de investimento".

**NARRAÇÃO:**
Resumindo: a tese da carteira diz por que este conjunto, com um papel para cada parte, os fatores contados, a matriz de cenários e as lacunas declaradas, e se revisa como a tese de um ativo.
Na última aula do curso, tudo isso vira o documento que registra a estratégia: a política de investimento.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma carteira de FII tem 50% em papel atrelado ao CDI, yield médio de 12%. Se o CDI cair 2 pontos, qual o novo yield da carteira, pela regra da aula? *(→ §3, A3)*
2. Seis fundos de papel atrelados ao IPCA, de dois gestores. Quantos fatores, pela regra de `07` §7? *(→ A2)*
3. Todas as teses dos fundos estão intactas, mas a renda da carteira ficou abaixo do marco por 6 meses (critério da carteira). Que veredito e que ação? *(→ A4)*

<details><summary>Respostas</summary>

1. Só a parte CDI+ reage: 50% × 2 = −1 ponto → **11%**. (§3, A3)
2. Fundos de papel do mesmo gestor e do mesmo indexador são um fator: **dois** fatores de crédito (um por gestor), e todos compartilham o fator juro real. (A2)
3. A tese da carteira foi tocada: **enfraquecida** → mudar pesos sem mudar a finalidade (ou, se a finalidade não se sustenta, quebrada → refazer a comparação, aula 17.23); registrar revisão nova e datada. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 60 min, fora do vídeo) — o exercício do módulo, parte "tese da carteira"

1. Pegue a sua carteira (ou a composição que você escolheu na aula 17.23) e escreva a tese em três frases (§2).
2. Dê a cada parte um papel e responda "por que este e não outro" (A1).
3. Conte os fatores e escreva o placar: ativos, fatores, e o fator presente em tudo (A2).
4. Monte a matriz com os cinco cenários e escreva cada lacuna declarada com as quatro linhas (A3).
5. Escreva os gatilhos e um critério da carteira, e marque a data da primeira revisão (A4).
Os valores são seus: fique com eles; nada disso entra no repositório nem precisa ser mostrado a ninguém.

## Frase-resumo

> **A tese da carteira diz por que este conjunto: um papel para cada parte, os fatores contados, a matriz de cenários com as lacunas declaradas, e uma revisão com gatilhos e vereditos, como a de um ativo.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Tese da carteira | o porquê escrito e datado de um conjunto de ativos com estes pesos |
| Papel na carteira | a função de cada parte: renda nominal, proteção da inflação, ganha com juros caindo, diversificação, satélite |
| Satélite | parte pequena, de aposta ou renda extra, presa num teto |
| Fator | a causa comum de risco que vários ativos compartilham (crédito, juro real, CDI, imposto) |
| Matriz de cenários | quadro de quem sofre e quem ganha em cada cenário, com o efeito na renda |
| Lacuna declarada | cenário sem ativo ganhador, escrito com efeito, motivo para aceitar e o que fazer |
| Critério da carteira | número escrito antes que abre a revisão do conjunto (ex.: renda abaixo do marco por 6 meses) |
