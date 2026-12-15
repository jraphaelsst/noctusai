# Aula 11.1 — O que é uma ação

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Ações |
| Duração-alvo | ~8,7 min de narração (≈ 1.529 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica a ação como fração do capital de uma sociedade anônima, com responsabilidade limitada ao que pagou; diz os direitos que nenhum estatuto tira do acionista; explica o caminho do IPO (mercado primário, o dinheiro vai para a empresa) ao secundário (o dinheiro vai para outro investidor); calcula a fatia que um lote representa, o valor de mercado (preço × número de ações) e a parte do lucro que cabe a um lote; lê o código de negociação e sabe o que é lote-padrão e fracionário; e refuta "ação barata é a de preço baixo" e "comprar ação dá dinheiro para a empresa". |
| Pré-requisito | Aula 4.1 (mercado primário × secundário, → aula 4.1 A2, A3); aula 10.2 (patrimônio líquido, → aula 10.2 A4) e aula 10.3 (lucro por ação, → aula 10.3 A4); usa o risco de mercado (→ aula 2.6 A1) e a liquidez na bolsa (→ aula 4.5 §2) |
| Fontes (internas, não narradas) | GRADE: "a escrever" (C-Pro I 1.8 · CFA IF) · **Lei 6.404/1976**, https://www.planalto.gov.br/ccivil_03/leis/l6404consol.htm (lido 2026-12-15): art. 1º ("o capital dividido em ações, e a responsabilidade dos sócios ou acionistas será limitada ao preço de emissão"); art. 4º (aberta ou fechada "conforme os valores mobiliários de sua emissão estejam ou não admitidos" à negociação); art. 11 (o estatuto fixa o número de ações); art. 30 e § 1º, b (a companhia não negocia com as próprias ações, salvo "aquisição, para permanência em tesouraria ou cancelamento"); art. 109 (direitos essenciais: participar dos lucros, do acervo na liquidação, fiscalizar, preferência na subscrição, retirada); art. 110 (um voto por ação ordinária) · **B3, dados da companhia WEG (código WEGE, CVM 5410)**, API pública de empresas listadas, https://sistemaswebb3-listados.b3.com.br/listedCompaniesProxy/CompanyCall/GetListedSupplementCompany/ (parâmetro `{"issuingCompany":"WEGE","language":"pt-br"}` em base64; lido 2026-12-15): 4.197.317.998 ações ordinárias, 0 preferenciais, capital social R$ 12.504.516.508,00, segmento "NM", lote-padrão ("roundLot") 100 · **B3, COTAHIST** (arquivo anual 2026, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP, e diário 14/12/2026; lido 2026-12-15): WEGE3, especificação "ON NM", fechamento em 14/12/2026 R$ 47,40; existência do mercado fracionário (código com "F", tipo de mercado 020) · **CVM Dados Abertos, FRE 2026 da WEG** (versão 4, entregue 28/10/2026), https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/FRE/DADOS/fre_cia_aberta_2026.zip (lido 2026-12-15): controlador WPA Participações e Serviços S.A. com 50,088%; ações em circulação 34,796%; 359.032 acionistas pessoas físicas, 2.900 jurídicas, 1.130 institucionais · lucro por ação 2025 de R$ 1,52 e PL de R$ 18,6 bi: aulas 10.3 e 10.5 (DFP 2025 da WEG, CVM) · valor de mercado ≈ R$ 199 bi e fatia de 100 ações: **[análise]**, contas nossas · exemplo da Padaria S.A.: **[exemplo]** |
| Caso real | A WEG em 14/12/2026: 4.197.317.998 ações, todas ordinárias, a R$ 47,40 cada na bolsa; valor de mercado de cerca de R$ 199 bilhões. Um lote de 100 ações (R$ 4.740) é 0,0000024% da empresa e "carrega" R$ 152 do lucro de 2025, mas só recebe o que a empresa distribui. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). Não há seção do caderno destinada a esta aula. ON e PN ficam para a 11.2; dividendos para a 11.3; valor × preço (por que a bolsa paga R$ 199 bi por um PL de R$ 18,6 bi) é do módulo 12, só mencionado. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a tela de um home broker com "WEGE3 · R$ 47,40". Um botão "comprar 100". Um balão: "comprei o quê, exatamente?".

**NARRAÇÃO:**
Você aperta "comprar" e, dois dias depois, tem cem ações da WEG. Mas cem ações de quê? De uma fábrica? De um pedaço do lucro? De um papel que sobe e desce? A resposta muda o jeito de olhar a bolsa inteira. Esta aula começa por ela.

### 2. O conceito: um pedaço da empresa (≈ 1 min 50 s)

**TELA:** um bolo dividido em fatias iguais, rotulado "capital social da empresa". Cada fatia: "uma ação". Três cartões em volta: "você é sócio (acionista)"; "o seu risco tem teto: o que você pagou"; "direitos que nenhum estatuto tira: lucro, acervo, fiscalizar, preferência, retirada". Embaixo, duas setas: "IPO: o dinheiro vai para a empresa (mercado primário)" e "bolsa no dia a dia: o dinheiro vai para outro investidor (mercado secundário)". Rodapé: "Lei 6.404/1976, arts. 1º e 109".

**NARRAÇÃO:**
Uma **sociedade anônima**, a S.A., tem o capital dividido em partes iguais. Cada parte é uma **ação**. Quem tem ações é **acionista**: sócio da empresa, na proporção das ações que tem.
Dois pontos da lei fazem disso um investimento possível para qualquer pessoa. Primeiro, a responsabilidade do acionista fica limitada ao preço da ação. Se a empresa quebrar, você pode perder o que pagou, mas não responde pelas dívidas dela.
Segundo, há direitos que nem o estatuto nem a assembleia podem tirar: participar dos lucros, participar do que sobrar se a empresa for liquidada, fiscalizar a gestão, ter preferência quando a empresa emite ações novas, e sair da sociedade nos casos que a lei prevê.
E de onde vêm as ações que você compra? Elas nascem numa oferta pública. A primeira oferta de uma empresa é o **IPO**: ali, o dinheiro dos investidores vai para o caixa da empresa. É o **mercado primário**, da aula quatro ponto um. Depois, as ações passam a ser negociadas na bolsa, entre investidores. É o **mercado secundário**: quando você compra cem ações da WEG hoje, o dinheiro vai para quem vendeu, não para a WEG.
Uma empresa cujas ações podem ser negociadas no mercado é uma **companhia aberta**, registrada na CVM. As outras são fechadas.

### 3. Exemplo real: a WEG em números (≈ 1 min 30 s)

**TELA:** uma ficha da WEG, marcada "caso de estudo": "ações: 4.197.317.998, todas ordinárias · preço em 14/12/2026: R$ 47,40 · valor de mercado ≈ 47,40 × 4,197 bi ≈ R$ 199 bi". Uma lupa sobre um lote: "100 ações = 100 ÷ 4.197.317.998 ≈ 0,0000024% da empresa · custo ≈ R$ 4.740". Ao lado: "lucro por ação em 2025: R$ 1,52 (aula 10.3) → 100 ações 'carregam' R$ 152 do lucro". Um gráfico de pizza: "controlador 50,1% · em circulação 34,8% · outros ligados ao controle e tesouraria ≈ 15%". Rodapé: "B3, dados da companhia e COTAHIST; CVM, FRE 2026 (v4)".

**NARRAÇÃO:**
A WEG, a mesma empresa do módulo dez. O capital dela é dividido em quatro bilhões, cento e noventa e sete milhões de ações, todas do mesmo tipo.
No dia catorze de dezembro de dois mil e vinte e seis, cada ação fechou a quarenta e sete reais e quarenta. Multiplique pelo número de ações: a bolsa pôs na empresa inteira um preço de cerca de cento e noventa e nove bilhões de reais. Isso se chama **valor de mercado**.
Um lote de cem ações custa uns quatro mil setecentos e quarenta reais e é zero vírgula zero zero zero zero zero dois quatro por cento da empresa. Pequeno, mas é uma fatia de verdade.
Na aula dez ponto três, você calculou o lucro por ação da WEG em dois mil e vinte e cinco: um real e cinquenta e dois. Cem ações carregam cento e cinquenta e dois reais desse lucro. Carregam, não recebem: você só recebe a parte que a empresa decidir distribuir. O resto fica na empresa, para crescer.
E quem manda? Um acionista controlador tem cinquenta vírgula um por cento das ações. Trinta e quatro vírgula oito por cento estão em circulação, nas mãos de mais de trezentas e cinquenta mil pessoas físicas, entre outros. Você é sócio, mas sócio minoritário.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "parte do lucro e do crescimento, sem teto". Do outro, três cadeados: "nenhuma renda combinada", "nenhum prazo nem FGC", "na falência, o acionista recebe por último". Uma seta para a aula 2.6: "risco de mercado".

**NARRAÇÃO:**
Ser sócio tem um preço. Ninguém combina com você uma taxa, nem um prazo. Não há FGC. O preço da ação oscila todo dia, o risco de mercado da aula dois ponto seis. E, se a empresa for liquidada, primeiro se pagam os credores; o acionista fica com o que sobrar, se sobrar.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "pense como dono de uma fatia: quanto a empresa lucra por ação, e quanto você paga por ação".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: nunca olhe o preço da ação sozinho. Pergunte sempre quanto de lucro, de patrimônio e de dividendo vem junto com cada ação que você paga.

### 6. Aprofundando (≈ 5 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · os direitos do acionista", "A2 · do IPO ao secundário, e de volta", "A3 · preço × número de ações", "A4 · o código, o lote e o fracionário", "A5 · riscos e crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a ação é uma fatia da empresa, e você compra essa fatia de outro investidor. Agora, cinco partes: os direitos do acionista, o caminho das ações entre a empresa e a bolsa, a conta do preço com o número de ações, como ler o código e o lote, e as crenças erradas.

#### A1 — Os direitos do acionista

**TELA:** os cinco direitos essenciais em cartões, com um exemplo cada: "lucros: dividendos e juros sobre capital (aula 11.3)"; "acervo: o que sobra numa liquidação, depois dos credores"; "fiscalizar: demonstrações, assembleia, conselho fiscal"; "preferência: comprar ações novas antes de terceiros (aula 11.6)"; "retirada: sair recebendo o reembolso, nos casos da lei". Ao lado: "voto: um por ação ordinária (art. 110) · nem toda ação vota (aula 11.2)". Rodapé: "Lei 6.404, art. 109".

**NARRAÇÃO:**
Os cinco direitos que a lei garante a todo acionista são a sua proteção mínima.
O direito de **participar dos lucros** vira dinheiro na conta como dividendos e juros sobre capital próprio, assunto da aula onze ponto três.
O de **participar do acervo** diz que, se a empresa for liquidada, o que sobrar depois de pagar os credores é dividido entre os acionistas.
O de **fiscalizar** é o que obriga a empresa a publicar as demonstrações que você aprendeu a ler no módulo dez.
O de **preferência** garante que, quando a empresa vende ações novas, você pode comprar a sua parte antes dos outros, para não ser diluído. A aula onze ponto seis volta a isso.
E o de **retirada** permite sair da sociedade, recebendo um reembolso, em certas decisões da assembleia.
Votar não está nessa lista. Cada ação ordinária dá um voto, mas há ações que não votam. É o assunto da próxima aula.

#### A2 — Do IPO ao secundário, e de volta

**TELA:** um circuito. "Empresa emite ações novas (IPO ou oferta seguinte) → dinheiro entra no caixa · número de ações aumenta" → "investidores negociam entre si na bolsa → dinheiro troca de mão; a empresa não recebe nada" → "empresa recompra ações na bolsa → dinheiro sai do caixa · ações vão para a tesouraria ou são canceladas (art. 30)". Um contador de ações sobe com a emissão e desce com o cancelamento. Uma nota: "a empresa não pode negociar livremente as próprias ações: a recompra tem regras".

**NARRAÇÃO:**
As ações circulam num circuito.
A empresa só recebe dinheiro quando **emite** ações novas: no IPO, ou numa oferta seguinte, anos depois. Cada emissão aumenta o número de ações. Se você não acompanhar, sua fatia diminui. Isso tem nome, **diluição**, e volta na aula onze ponto seis.
Entre uma emissão e outra, as ações trocam de mão na bolsa, e o preço é o que comprador e vendedor combinarem. A empresa não ganha nem perde dinheiro com isso.
E há o caminho de volta. A lei proíbe a empresa de negociar com as próprias ações, com exceções. A principal é a **recompra**: a empresa compra ações na bolsa para guardar em tesouraria ou cancelar. Quando cancela, o número de ações cai, e a fatia de cada acionista que ficou aumenta. A recompra aparece no caixa de financiamento, que você viu na aula dez ponto quatro.

#### A3 — Preço × número de ações

**TELA:** duas empresas inventadas, marcadas "[exemplo]". "Padaria S.A.: ação a R$ 5,00 · 2 bilhões de ações · valor de mercado R$ 10 bi · lucro R$ 500 mi → lucro por ação R$ 0,25". "Oficina S.A.: ação a R$ 50,00 · 100 milhões de ações · valor de mercado R$ 5 bi · lucro R$ 500 mi → lucro por ação R$ 5,00". A pergunta "qual é mais barata?" e a resposta: "por real de lucro: Padaria paga R$ 20 por R$ 1 de lucro; Oficina, R$ 10". Depois, a WEG: "PL ≈ R$ 18,6 bi (aula 10.5) × valor de mercado ≈ R$ 199 bi → por que a diferença? (módulo 12)".

**NARRAÇÃO:**
O preço de uma ação, sozinho, não diz nada. Veja duas empresas inventadas. A Padaria tem ação de cinco reais, mas dois bilhões de ações: vale dez bilhões na bolsa. A Oficina tem ação de cinquenta reais e cem milhões de ações: vale cinco bilhões.
As duas lucram quinhentos milhões por ano. Qual é a mais barata? Divida o preço pelo lucro por ação. Na Padaria, você paga vinte reais por real de lucro. Na Oficina, dez. A ação de cinquenta reais é a mais barata das duas, por esse critério.
Por isso, para comparar, multiplique o preço pelo número de ações. O **valor de mercado** é o preço da empresa inteira.
Na WEG, o balanço mostra um patrimônio líquido de uns dezoito vírgula seis bilhões, e a bolsa cobra cento e noventa e nove. Essa diferença entre o que a contabilidade registra e o que o mercado paga é o assunto do módulo doze, valuation.

#### A4 — O código, o lote e o fracionário

**TELA:** o código "WEGE3" desmontado: "WEGE = a empresa · 3 = ação ordinária (ON)". Ao lado, "4 = preferencial (PN) · 11 = unit (aula 11.2), mas ETFs e FIIs também terminam em 11". Um quadro de lotes: "lote-padrão: 100 ações (dado da B3 para a WEG)" e "mercado fracionário: de 1 a 99 ações, código com F (WEGE3F)". Rodapé: "B3, COTAHIST e dados da companhia".

**NARRAÇÃO:**
Na bolsa, cada ação tem um **código de negociação**. Quatro letras para a empresa, um número para o tipo. WEGE é a WEG; o três indica ação ordinária. O quatro indica preferencial, e o onze, em geral, uma unit, que você vai ver na próxima aula. Cuidado: fundos imobiliários e ETFs também usam o onze.
As ações são negociadas em **lotes**. Para a WEG, a B3 informa um lote-padrão de cem ações. Quer comprar menos? Existe o **mercado fracionário**, de uma a noventa e nove ações, com o mesmo código e um F no fim: WEGE3F. O preço é parecido, mas o livro de ofertas é outro, em geral com menos gente, e o spread, que você viu na aula quatro ponto três, pode ser maior.

#### A5 — Riscos e crenças erradas

**TELA:** três frases que ganham ✗. "Ação barata é a de preço baixo" → "compare preço com lucro por ação (A3)". "Comprar ação dá dinheiro para a empresa" → "só na emissão; na bolsa, vai para o vendedor (A2)". "Ação é cassino" → "é sócio de um negócio; o preço oscila, o lucro é o que sustenta (§3)". Embaixo: "riscos: preço (aula 2.6), liquidez (aula 4.5), diluição (A2), empresa mal gerida (aulas 11.4 e 11.5)".

**NARRAÇÃO:**
Três crenças erradas.
"Ação barata é a de preço baixo." Não: a Padaria de cinco reais era a mais cara por real de lucro.
"Comprar ação dá dinheiro para a empresa." Só na emissão. Na bolsa, o dinheiro vai para quem vendeu.
"Ação é cassino." O preço oscila, e às vezes muito. Mas o que você tem é uma fatia de um negócio que lucra, ou não. No longo prazo, é o lucro que sustenta o preço.
E os riscos que você leva: o preço, a liquidez, a diluição, e o risco de o controlador ou os gestores decidirem mal. As aulas onze ponto quatro e onze ponto cinco ensinam a olhar essa última parte.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: o que é uma ação. Depois, o aprofundamento: as contas de fatia e de valor de mercado.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique o que é uma ação para quem nunca investiu, e diga se, quando compro uma ação na bolsa, a empresa recebe o meu dinheiro." Marcas: "fração do capital ✓; sócio com responsabilidade limitada ✓"; "a empresa recebe o seu dinheiro ✗ (só na emissão)". Lista "confira": "1 · primário × secundário"; "2 · direitos essenciais"; "3 · fala em 'garantia'? ✗".

**NARRAÇÃO:**
Peça a explicação e faça a pergunta da armadilha: quando compro na bolsa, a empresa recebe o meu dinheiro?
Confira três pontos. Ela separa o mercado primário do secundário? Lista os direitos que a lei garante? E não usa palavras como "garantido" ou "seguro", que não combinam com ação.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Uma empresa tem 800 milhões de ações a R$ 12,50 e lucro de R$ 400 milhões. Qual o valor de mercado, o lucro por ação e quantos reais pago por real de lucro?" Confira: "R$ 10 bi ✓; R$ 0,50 ✓; 25 ✓; dividiu o preço pelo lucro total ✗". "2 · Tenho 300 ações. A empresa tinha 1 bilhão de ações e emitiu mais 250 milhões; não comprei nenhuma. Qual era e qual é a minha fatia?" Confira: "0,00003% → 0,000024% ✓; 'continua igual' ✗".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, as contas da parte A3. O erro típico da IA é misturar o lucro total com o lucro por ação, ou esquecer de multiplicar pelo número de ações.
O segundo, a diluição. Trezentas ações em um bilhão eram zero vírgula zero zero zero zero três por cento. Depois da emissão, são trezentas em um bilhão e duzentos e cinquenta milhões: zero vírgula zero zero zero zero dois quatro. Se a IA disser que nada mudou, ela esqueceu que o bolo ganhou fatias.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a ação é uma fatia do capital de uma empresa, com risco limitado ao que você pagou e direitos que a lei garante. Na bolsa, você compra essa fatia de outro investidor, e o preço só faz sentido junto com o número de ações e com o lucro.
Na próxima aula, os tipos de ação: ordinária, preferencial e unit.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. A empresa A tem ação de R$ 8,00 e 3 bilhões de ações; a B, ação de R$ 40,00 e 200 milhões de ações. As duas lucram R$ 600 milhões. Qual vale mais na bolsa e qual é mais barata por real de lucro? *(→ A3)*
2. Você comprou 200 ações de uma empresa hoje, na bolsa. Quanto desse dinheiro foi para o caixa da empresa? E se fosse num IPO? *(→ §2, A2)*
3. Uma empresa quebra com dívidas maiores que tudo o que tem. Você tinha R$ 3.000 em ações dela. Quanto pode perder, no máximo, e por quê? *(→ §2, §4)*

<details><summary>Respostas</summary>

1. A vale 8 × 3 bi = **R$ 24 bi**; B vale 40 × 0,2 bi = **R$ 8 bi**. Por real de lucro: A paga 24 ÷ 0,6 = **R$ 40**; B, 8 ÷ 0,6 ≈ **R$ 13,3**. B é a mais barata por esse critério, apesar do preço maior por ação. (A3)
2. **Nada**: na bolsa, o dinheiro vai para quem vendeu (secundário). Num IPO, iria para a empresa (primário). (§2, A2)
3. **R$ 3.000**, o que pagou: a responsabilidade do acionista é limitada ao preço das ações (Lei 6.404, art. 1º), e na liquidação os credores recebem antes. (§2, §4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha uma companhia aberta (como caso de estudo). Ache o número de ações (no balanço da DFP, → aula 10.6 A3, ou na página da empresa na B3) e o preço de fechamento de um dia. Calcule o valor de mercado (A3).
2. Com o lucro por ação do último ano (→ aula 10.3 A4), calcule quantos reais o mercado paga por real de lucro (A3).
3. Calcule a fatia da empresa que um lote-padrão representa e diga se, para comprar menos que um lote, você usaria o fracionário (A4).

## Frase-resumo

> **A ação é uma fatia do capital de uma empresa, com risco limitado ao que você pagou. Na bolsa, você compra a fatia de outro investidor; e o preço só faz sentido junto com o número de ações e o lucro.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Sociedade anônima (S.A.) | empresa com capital dividido em ações; o acionista responde só até o preço das ações |
| Ação | uma fração do capital social de uma S.A. |
| Acionista | quem tem ações; sócio na proporção delas |
| Companhia aberta | S.A. cujas ações podem ser negociadas no mercado, registrada na CVM |
| Direitos essenciais | lucros, acervo, fiscalizar, preferência e retirada; o estatuto não pode tirar (Lei 6.404, art. 109) |
| IPO | a primeira oferta pública de ações de uma empresa; o dinheiro vai para ela |
| Mercado primário × secundário | emissão (dinheiro para a empresa) × negociação entre investidores |
| Diluição | a sua fatia diminui porque a empresa emitiu ações novas e você não comprou |
| Recompra | a empresa compra as próprias ações para tesouraria ou cancelamento |
| Valor de mercado | preço da ação × número de ações: o preço da empresa inteira na bolsa |
| Código de negociação | quatro letras da empresa e um número do tipo (3 ON, 4 PN, 11 unit) |
| Lote-padrão | a quantidade mínima do mercado principal (100 ações, no caso da WEG) |
| Mercado fracionário | negociação de 1 a 99 ações, com o código terminado em F |
| Controlador | o acionista ou grupo que tem a maioria dos votos e decide |
