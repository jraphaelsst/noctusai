# Aula 11.2 — ON, PN e units

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Ações |
| Duração-alvo | ~8,1 min de narração (≈ 1.414 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diferencia a ação ordinária (ON, com voto) da preferencial (PN, sem voto ou com voto restrito, com alguma vantagem) e diz quais vantagens a lei admite para a PN negociada em bolsa; calcula quanto do capital é preciso para controlar uma empresa com ON e PN; explica a unit como um pacote de ações, confere a composição pelo preço e pelo provento; compara as classes de uma mesma empresa por preço, liquidez e provento; e refuta "PN sempre paga mais", "a diferença de preço entre ON e PN é fixa" e "final 11 é sempre unit". |
| Pré-requisito | Aula 11.1 (direitos do acionista e código de negociação, → aula 11.1 A1, A4); usa a liquidez na bolsa (→ aula 4.5 §2) |
| Fontes (internas, não narradas) | GRADE: "a escrever" (C-Pro I 1.8) · **Lei 6.404/1976**, https://www.planalto.gov.br/ccivil_03/leis/l6404consol.htm (lido 2026-12-15): art. 15 (ordinárias, preferenciais ou de fruição; § 2º: PN sem voto ou com restrição "não pode ultrapassar 50% (cinqüenta por cento) do total das ações emitidas"); art. 17, I a III (prioridade em dividendo fixo ou mínimo; prioridade no reembolso; acumulação) e § 1º (PN sem voto só é admitida à negociação com pelo menos uma vantagem, entre elas dividendo "pelo menos 10% (dez por cento) maior" que o da ON, ou o direito de ser incluída na oferta do art. 254-A); art. 110 (um voto por ON); art. 111, § 1º (PN sem voto adquire o voto se não receber os dividendos fixos ou mínimos por prazo do estatuto, não superior a três exercícios) · **B3, dados das companhias**, API pública de empresas listadas (lido 2026-12-15): Itaú Unibanco (ITUB, CVM 19348): 5.617.742.977 ON e 5.409.126.215 PN, segmento N1, mesmos valores de JCP por ação para ON e PN; Taesa (TAEE, CVM 20257): 590.714.069 ON e 442.782.652 PN, segmento N2, dividendo de R$ 0,35203605232 por ação e R$ 1,05610815696 por unit (3º tri/2026) · **CVM Dados Abertos, FCA 2026**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/FCA/DADOS/fca_cia_aberta_2026.zip (`fca_cia_aberta_valor_mobiliario_2026.csv`; lido 2026-12-15): Taesa, valor mobiliário "Units", código TAEE11, composição "1 ON / 2 PN" · **B3, COTAHIST 2025 e 2026** (https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP; lido 2026-12-15): fechamentos de 14/12/2026 ITUB3 R$ 42,27, ITUB4 R$ 38,34, TAEE3 R$ 12,77, TAEE4 R$ 12,90, TAEE11 R$ 38,62; de 02/01/2025 ITUB3 R$ 26,86 e ITUB4 R$ 30,57; volume médio diário em 2026 (até 14/12): ITUB3 ≈ R$ 104 mi, ITUB4 ≈ R$ 1,26 bi, TAEE3 ≈ R$ 1,5 mi, TAEE4 ≈ R$ 3,0 mi, TAEE11 ≈ R$ 86 mi; especificações "ON", "PN", "UNT", "CI" · percentuais de diferença e conta do controle: **[análise]**, contas nossas · o motivo de a diferença ITUB3/ITUB4 ter mudado de sinal **não foi pesquisado**: a aula só mostra o fato · exemplo da Padaria S.A.: **[exemplo]** |
| Caso real | Duas empresas, três tipos de ação. O Itaú Unibanco tem 5,6 bilhões de ON e 5,4 bilhões de PN, que recebem o mesmo JCP por ação; em 14/12/2026 a ON (ITUB3) fechou a R$ 42,27 e a PN (ITUB4) a R$ 38,34, mas a PN negociou em média R$ 1,26 bilhão por dia em 2026, doze vezes a ON; em 02/01/2025, a ON estava 12% abaixo da PN. A Taesa tem units TAEE11 com 1 ON e 2 PN (CVM): R$ 12,77 + 2 × R$ 12,90 = R$ 38,57, quase o preço da unit (R$ 38,62), e o provento da unit é exatamente três vezes o de uma ação. Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). O tag along e os segmentos de listagem ficam para a 11.4, só mencionados; dividendos e JCP para a 11.3. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois códigos lado a lado: "ITUB3 · R$ 42,27" e "ITUB4 · R$ 38,34", 14/12/2026. Um balão: "mesma empresa, mesmo lucro, preços diferentes?".

**NARRAÇÃO:**
Mesma empresa, mesmo banco, mesmo lucro. Dois códigos na bolsa, com preços diferentes. Qual é o certo? Os dois. São tipos diferentes de ação, com direitos diferentes. Esta aula mostra quais, e o que isso muda para você.

### 2. O conceito: quem vota, quem tem preferência (≈ 1 min 50 s)

**TELA:** dois cartões. "ON · ordinária · código 3: um voto por ação na assembleia". "PN · preferencial · código 4: sem voto (ou com voto restrito) · em troca, uma vantagem: prioridade no dividendo, no reembolso, ou outra prevista em lei". Uma regra embaixo: "PN sem voto: no máximo 50% das ações (art. 15, § 2º)". Um terceiro cartão: "UNIT · código 11: um pacote de ações, negociado como uma coisa só". Rodapé: "Lei 6.404/1976, arts. 15, 17 e 110".

**NARRAÇÃO:**
A lei das S.A. tem dois tipos principais de ação.
A **ordinária**, a ON, dá direito a voto: uma ação, um voto na assembleia. É ela que escolhe o conselho, aprova as contas e decide quem manda. Na bolsa, o código costuma terminar em três.
A **preferencial**, a PN, em geral não vota, ou vota com restrições. Em troca, tem alguma **preferência**: prioridade para receber dividendo, prioridade no reembolso do capital se a empresa for liquidada, ou outra vantagem que a lei admite. O código costuma terminar em quatro.
A lei põe um limite: as preferenciais sem voto não podem passar de metade das ações emitidas.
E existe um terceiro formato, que não é um tipo de ação, mas um **pacote**: a **unit**. Ela junta, por exemplo, uma ON e duas PN da mesma empresa num único código, negociado como se fosse uma ação só. O código costuma terminar em onze.
Nem toda empresa tem os três. A WEG, da aula passada, só tem ordinárias.

### 3. Exemplo real: Itaú e Taesa (≈ 1 min 35 s)

**TELA:** dois painéis, marcados "caso de estudo", dados de 14/12/2026. "Itaú Unibanco: 5,62 bi ON + 5,41 bi PN · ITUB3 R$ 42,27 · ITUB4 R$ 38,34 · JCP por ação igual para as duas · volume médio diário em 2026: ON ≈ R$ 104 mi · PN ≈ R$ 1,26 bi". "Taesa: unit TAEE11 = 1 ON + 2 PN (CVM, FCA) · TAEE3 R$ 12,77 + 2 × TAEE4 R$ 12,90 = R$ 38,57 · TAEE11 R$ 38,62 · volume médio: TAEE11 ≈ R$ 86 mi · TAEE3 ≈ R$ 1,5 mi · TAEE4 ≈ R$ 3,0 mi". Rodapé: "B3, dados da companhia e COTAHIST; CVM, Dados Abertos".

**NARRAÇÃO:**
O Itaú Unibanco tem as duas: cinco vírgula seis bilhões de ordinárias e cinco vírgula quatro bilhões de preferenciais. Pelos dados da B3, as duas recebem o mesmo juro sobre capital por ação.
Em catorze de dezembro, a ordinária fechou a quarenta e dois e vinte e sete; a preferencial, a trinta e oito e trinta e quatro. Mas olhe o volume: a preferencial negociou, em média, um vírgula vinte e seis bilhão de reais por dia em dois mil e vinte e seis. A ordinária, cento e quatro milhões. Doze vezes menos.
A Taesa tem units. Pelo cadastro da CVM, cada unit TAEE11 contém uma ordinária e duas preferenciais. Confira pela soma: doze e setenta e sete, mais duas vezes doze e noventa, dá trinta e oito e cinquenta e sete. A unit fechou a trinta e oito e sessenta e dois. Quase igual, como deveria ser.
E repare onde está a liquidez: a unit negociou oitenta e seis milhões por dia; a ordinária solta, um e meio.

### 4. O que você abre mão (≈ 30 s)

**TELA:** três trocas. "PN: abre mão do voto, em troca de uma vantagem". "ON pouco negociada: tem o voto, mas pode ser difícil vender rápido (aula 4.5)". "Unit: leva o pacote inteiro; para ter só a ON ou só a PN, é outro código, em geral menos líquido".

**NARRAÇÃO:**
Cada tipo cobra alguma coisa. Com a preferencial, você abre mão do voto. Com a ordinária pouco negociada, você tem o voto, mas pode ter dificuldade de vender, o risco de liquidez da aula quatro ponto cinco. E com a unit você leva o pacote inteiro, do jeito que a empresa montou.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de escolher o código, compare três coisas: direitos, liquidez e provento por ação".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: quando uma empresa tem mais de um código, compare os três, na mesma data, por três critérios: o que cada um dá de direito, quanto negocia por dia e quanto paga por ação.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o voto e o controle", "A2 · as vantagens da PN, pela lei", "A3 · a unit por dentro", "A4 · a diferença de preço não é fixa", "A5 · ler o código, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a ordinária vota, a preferencial tem uma vantagem, a unit é um pacote. Agora, cinco partes: o que o voto decide e quanto custa controlar, as vantagens que a lei dá à preferencial, a unit por dentro, a diferença de preço entre as classes, e as crenças erradas.

#### A1 — O voto e o controle

**TELA:** uma assembleia com urnas: "aprova as contas e o destino do lucro · elege o conselho de administração · muda o estatuto · aprova fusões". Depois, a conta do controle, marcada "[exemplo]": "empresa com 100 milhões de ações: 50 mi ON + 50 mi PN sem voto · maioria dos votos = metade das ON + 1 ≈ 25 mi ações · 25 mi ÷ 100 mi = 25% do capital controla a empresa". Ao lado: "só ON (como a WEG): controlar exige mais da metade de todas as ações".

**NARRAÇÃO:**
O voto decide as coisas grandes: aprovar as contas e o destino do lucro, eleger o conselho, mudar o estatuto, aprovar uma fusão.
Quem tem a maioria dos votos é o **controlador**. E aqui está o motivo de as preferenciais existirem. Imagine uma empresa com cem milhões de ações: metade ordinárias, metade preferenciais sem voto. Para ter a maioria dos votos, basta ter metade das ordinárias, mais uma. São vinte e cinco milhões de ações. Com vinte e cinco por cento do capital, alguém controla a empresa inteira.
Numa empresa só com ordinárias, como a WEG, controlar exige mais da metade de todas as ações. Por isso a regra de ter só ordinárias aparece no segmento de governança mais exigente da bolsa, o Novo Mercado, assunto da aula onze ponto quatro.

#### A2 — As vantagens da PN, pela lei

**TELA:** a lista do art. 17. "I · prioridade no dividendo, fixo ou mínimo · II · prioridade no reembolso do capital · III · as duas juntas". Um quadro: "para negociar em bolsa, a PN sem voto precisa de pelo menos uma destas: participar do dividendo pelo critério do inciso I do § 1º [não detalhado aqui]; ou dividendo pelo menos 10% maior que o da ON; ou entrar na oferta de venda do controle (tag along, aula 11.4)". Um alarme: "PN sem dividendo fixo ou mínimo por até 3 exercícios → ganha o voto (art. 111, § 1º)". Ao lado, a Padaria, "[exemplo]": "dividendo da ON R$ 1,00 → PN com a vantagem dos 10% recebe pelo menos R$ 1,10".

**NARRAÇÃO:**
A lei diz que tipo de vantagem a preferencial pode ter: prioridade no dividendo, que pode ser fixo ou mínimo; prioridade no reembolso do capital; ou as duas.
E, para uma preferencial sem voto ser negociada em bolsa, ela precisa ter pelo menos uma de três vantagens. Uma delas é receber dividendo pelo menos dez por cento maior que o da ordinária: se a ordinária recebe um real, a preferencial recebe no mínimo um e dez. Outra é entrar na oferta quando o controle da empresa é vendido, o tag along da aula onze ponto quatro. A terceira envolve um dividendo mínimo, com regras próprias da lei.
Há também uma proteção: se a empresa deixar de pagar os dividendos fixos ou mínimos da preferencial pelo prazo do estatuto, que não pode passar de três anos, a preferencial ganha o direito de voto até voltar a receber.
Na prática, cada empresa escolhe as vantagens no estatuto. No Itaú, os dados da B3 mostram o mesmo juro sobre capital por ação para as duas classes. A vantagem tem de ser lida, empresa por empresa.

#### A3 — A unit por dentro

**TELA:** uma caixa aberta "TAEE11" com três ações dentro: "1 × TAEE3 (ON) + 2 × TAEE4 (PN)". Três conferências: "composição: CVM, FCA, campo 'Composicao_BDR_Unit' = '1 ON / 2 PN'"; "preço: 12,77 + 2 × 12,90 = 38,57 ≈ 38,62 (diferença ≈ 0,1%)"; "provento do 3º tri/2026: R$ 0,35203605232 por ação × 3 = R$ 1,05610815696 por unit (B3)". Um aviso: "a composição muda de empresa para empresa: sempre confira".

**NARRAÇÃO:**
A unit é um certificado que representa um pacote de ações. Por que existe? Para juntar, num código só, ações que sozinhas teriam pouca negociação. A liquidez fica concentrada no pacote.
Três jeitos de conferir a composição. Primeiro, a fonte oficial: o cadastro da empresa na CVM traz a composição de cada unit. Na Taesa, uma ordinária e duas preferenciais.
Segundo, o preço. A unit tem de valer perto da soma das ações dentro dela; se a diferença ficasse grande, alguém compraria o mais barato e venderia o mais caro. Na Taesa, a diferença foi de um décimo de por cento.
Terceiro, o provento. No terceiro trimestre de dois mil e vinte e seis, cada ação da Taesa recebeu trinta e cinco centavos de dividendo. A unit recebeu exatamente três vezes isso: uma ação ordinária e duas preferenciais.
Cada empresa monta a unit do seu jeito. Outras usam outras proporções. Nunca suponha: confira.

#### A4 — A diferença de preço não é fixa

**TELA:** uma linha do tempo do Itaú, de 2025 a 2026: "02/01/2025: ON R$ 26,86 · PN R$ 30,57 → ON 12% abaixo" · "07/05/2026: ON R$ 40,78 · PN R$ 40,79 → empate" · "14/12/2026: ON R$ 42,27 · PN R$ 38,34 → ON 10% acima". A fórmula: "diferença = preço ON ÷ preço PN − 1". Uma etiqueta: "por que mudou? não está na tela: exige pesquisar a empresa e o mercado".

**NARRAÇÃO:**
Há quem diga que a preferencial sempre vale mais, porque é mais negociada, ou que a ordinária sempre vale mais, porque vota. Os dados do Itaú mostram que nenhuma das duas frases é regra.
No começo de dois mil e vinte e cinco, a ordinária custava doze por cento menos que a preferencial. Em maio de dois mil e vinte e seis, as duas empataram. Em dezembro, a ordinária custava dez por cento mais.
A conta é simples: preço da ordinária dividido pelo da preferencial, menos um. O motivo da mudança não está nesses números, e não vamos inventar um. O que a aula ensina é o método: compare as classes na mesma data, pelos direitos, pela liquidez e pelo provento, e não suponha que a diferença de hoje é a de amanhã.

#### A5 — Ler o código, e as crenças erradas

**TELA:** uma tabela de códigos com a especificação da B3: "ITUB3 · ON · ITUB4 · PN · TAEE11 · UNT · BOVA11 · CI (fundo de índice, aula 11.7)". Depois, três frases que ganham ✗: "PN sempre paga mais dividendo" → "no Itaú, o JCP por ação é igual (A2)"; "a diferença de preço entre ON e PN é fixa" → "Itaú, de −12% a +10% (A4)"; "final 11 é sempre unit" → "BOVA11 é ETF; FIIs também terminam em 11".

**NARRAÇÃO:**
Para saber o que um código é, não adivinhe pelo número. A B3 publica, para cada código, uma especificação: ON, PN, UNT para unit, e CI para cotas de fundos, como os ETFs, da aula onze ponto sete.
E três crenças erradas.
"A preferencial sempre paga mais." Depende do estatuto; no Itaú, o juro sobre capital por ação é o mesmo.
"A diferença de preço é fixa." O Itaú foi de doze por cento abaixo a dez por cento acima em dois anos.
"Final onze é sempre unit." Fundos imobiliários e ETFs também terminam em onze.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: os tipos de ação de uma empresa. Depois, o aprofundamento: o controle e a unit.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique a diferença entre ação ON, PN e unit, e diga qual delas dá direito a voto." Marcas: "ON vota ✓; PN em geral não vota, com vantagem ✓; unit é pacote ✓"; "PN sempre recebe 10% a mais ✗ (é uma das opções da lei)". Lista "confira": "1 · cita a vantagem como opção, não como regra?"; "2 · diz que a unit muda de empresa para empresa?"; "3 · fala em 'unit = ação nova'? ✗".

**NARRAÇÃO:**
Peça a explicação dos três tipos. Confira se ela trata a vantagem da preferencial como uma opção do estatuto, e não como regra fixa; e se diz que a composição da unit muda de empresa para empresa.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Uma empresa tem 240 milhões de ações: 120 mi ON e 120 mi PN sem voto. Quantas ações, no mínimo, garantem a maioria dos votos, e que % do capital isso é?" Confira: "60 mi + 1 ✓; ≈ 25% ✓; 120 mi + 1 (metade de tudo) ✗". "2 · Uma unit tem 1 ON e 4 PN; a ON vale R$ 9,00 e a PN R$ 8,50. Qual o preço esperado da unit? E o dividendo, se cada ação paga R$ 0,20?" Confira: "R$ 43,00 ✓; R$ 1,00 ✓; somou só uma PN ✗".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, a conta do controle. O erro típico da IA é calcular a maioria sobre todas as ações, esquecendo que as preferenciais sem voto não contam. Com cento e vinte milhões de ordinárias, sessenta milhões e uma ação bastam: vinte e cinco por cento do capital.
O segundo, a unit. Nove reais da ordinária, mais quatro vezes oito e cinquenta, dá quarenta e três reais. E o provento, cinco vezes vinte centavos, um real. Confira se ela multiplicou pela quantidade de cada tipo.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a ordinária vota; a preferencial troca o voto por uma vantagem que o estatuto define; e a unit é um pacote, cuja composição você confere na CVM, no preço e no provento. Entre as classes, compare direitos, liquidez e provento, na mesma data.
Na próxima aula, como a empresa paga o acionista: dividendos e juros sobre capital próprio.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma empresa tem 300 milhões de ações: 150 milhões ON e 150 milhões PN sem voto. Quantas ações, no mínimo, dão o controle, e que % do capital isso é? *(→ A1)*
2. Uma unit é formada por 2 ON e 1 PN. ON a R$ 15,00, PN a R$ 16,20, unit a R$ 46,20. O preço da unit faz sentido? Quanto ela recebe se cada ação pagar R$ 0,30? *(→ A3)*
3. A ON de uma empresa negocia R$ 2 milhões por dia e a PN R$ 300 milhões, com o mesmo provento por ação. Você quer investir sem precisar de voto e pode precisar vender rápido. Qual escolhe e por quê? *(→ §3, §4, §5)*

<details><summary>Respostas</summary>

1. Metade das ON mais uma: **75 milhões + 1**, que são **25%** do capital. As PN sem voto não contam. (A1)
2. 2 × 15,00 + 16,20 = **R$ 46,20**: igual ao preço da unit, faz sentido. Provento: 3 × 0,30 = **R$ 0,90**. (A3)
3. A **PN**: mesmo provento, sem precisar de voto, e muito mais liquidez para vender sem derrubar o preço. Conferir antes as vantagens de cada classe no estatuto. (§3, §4, §5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha uma empresa (como caso de estudo) que tenha ON e PN ou units. Na página dela na B3, anote quantas ações de cada tipo existem (A5).
2. Na mesma data, anote o preço de fechamento e o volume de cada código, e calcule a diferença de preço entre as classes (A4).
3. Se houver unit, ache a composição no cadastro da empresa na CVM e confira pelo preço e pelo último provento (A3).

## Frase-resumo

> **A ordinária vota; a preferencial troca o voto por uma vantagem do estatuto; a unit é um pacote. Entre as classes, compare direitos, liquidez e provento, na mesma data.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Ação ordinária (ON) | dá direito a voto, um por ação; código em geral terminado em 3 |
| Ação preferencial (PN) | sem voto ou com voto restrito, com alguma vantagem; código em geral terminado em 4 |
| Vantagem da PN | prioridade no dividendo (fixo ou mínimo), no reembolso, ou outra admitida em lei (Lei 6.404, art. 17) |
| Unit | certificado que representa um pacote de ações da mesma empresa; código em geral terminado em 11 |
| Controlador | quem tem a maioria dos votos; com PN sem voto, pode controlar com cerca de 25% do capital |
| Assembleia geral | reunião dos acionistas que aprova contas, lucro, conselho e mudanças no estatuto |
| Especificação (B3) | o tipo de cada código na B3: ON, PN, UNT, CI |
| Diferença ON/PN | preço da ON ÷ preço da PN − 1; muda com o tempo |
| Liquidez | quanto um código negocia por dia; afeta o quanto é fácil vender sem mexer no preço |
