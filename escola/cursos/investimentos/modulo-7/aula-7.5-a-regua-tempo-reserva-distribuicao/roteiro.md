# Aula 7.5 — A régua tempo × reserva × distribuição

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~10,8 min de narração (≈ 1.887 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula os **meses de fôlego** (reserva por cota ÷ diferença mensal entre distribuição e resultado) e o **payout de 12 meses** sobre o resultado recorrente; decide se um buraco entre resultado e distribuição é **cíclico** (inflação baixa num mês, carência de um título) ou **estrutural** (renda recorrente menor que o provento, coberta por venda de ativos ou emissão); aplica a leitura em três camadas (payout, fôlego, origem); e conhece as opções de régua sem tratar nenhuma como regra de mercado. |
| Pré-requisito | Aula 7.4 (resultado, distribuição, reserva; onde ler); usa a renda recorrente e a leitura conservadora (→ aula 7.3 A2, A4), a amortização (→ aula 6.7 §2), a emissão que dilui (→ aula 6.8 A3) e a correção pela inflação no papel (→ aula 6.3 A1) |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §2.2 (GRADE: "§2.2 Régua tempo × reserva × distribuição → 7.5"): "Contar meses sozinho engana"; "meses de fôlego = reserva por cota ÷ (distribuição − resultado) por mês"; fundo hipotético (reserva R$ 0,01, diferença R$ 0,02 → meio mês); "a diferença está diminuindo… ou crescendo"; buraco cíclico (KNIP11) × estrutural (XPML11); "Emissão de cotas dilui a reserva"; as três camadas (payout de 12 meses sobre o recorrente; meses de fôlego; origem); "os números de corte… ainda não foram decididos"; O3, O4; banco B5, B18, B22, B24 · `11-distribuicao-x-resultado.md` inteiro: §2 (o mercado mede a reserva em R$ por cota, sem régua em meses; "meses de reserva" de fundos grandes: VISC11 e VRTA11 ~1,5, KNIP11 ~0,65, XPML11 ~0,4), §3 (KNIP11 apura por competência; IPCA com ~2 meses de defasagem: Kinea, Carta do Gestor 05/2025, https://www.kinea.com.br/wp-content/uploads/2025/06/KNIP_Carta-do-Gestor_05-2025.pdf), §4 (casos KNIP11 e XPML11 verificados; TRXF11, VGHF11, HCTR11 "não verificado", não usados), §5 (opções (a)–(e) e a proposta da casa) · **Itaú BBA, Carteira Recomendada FIIs jan/2025** (reserva por cota KNIP11 R$ 0,71; XPML11 R$ 0,32), https://mindassets.cloud.itau.com.br/attachments/00eb05c9-2440-4db4-8aa4-23b922499240/Carteira_Recomendada_FIIs_Jan25.pdf (via `11`, lido 15/12/2026) · **Seu Dinheiro**, "Fim do dividendo turbinado: FII reduz pagamento após 29 meses…", Igor Grecco, 23/11/2026, https://www.seudinheiro.com/2026/bolsa-dolar/fim-do-dividendo-turbinado-fii-reduz-pagamento-apos-29-meses-veja-novo-valor-e-o-que-levou-ao-corte-igdl/ (lido 2026-12-15): XPML11 pagou R$ 0,92 por cota de maio/2024 a outubro/2026; novo valor R$ 0,80 (data-com 17/11, pago 25/11); gestor: "manter esse dividendo bem acima do resultado recorrente por quase 29 meses"; reserva reposta com vendas (Shops Jardins, mai/2026; Shopping Cidade Jardim, R$ 456,3 mi, set/2026: "aumentou ainda mais o resultado acumulado não distribuído"); motivos do corte: juros altos, varejo, vacância, inadimplência e descontos a lojistas · XPML11 relatório citado em `11` §4, Fundos.NET id 1083563 (payout ≈ 121% em nov/2025; reserva de R$ 1,18 para R$ 0,24 em 2025; ~2,4 meses de cobertura) · **Relatório gerencial MXRF11, out/2026**, Fundos.NET id 1399950, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true (lido 2026-12-15): 2S/2026 resultado R$ 207.262.563 × distribuído R$ 213.804.745; distribuição média por cota no 2S R$ 0,0990; 12 meses resultado R$ 574.400.931 × distribuído R$ 578.865.040; reserva de correção R$ 0,0183/cota; ganho de capital de R$ 3,7 mi em out/2026 · **Correção de conta do caderno:** o caderno dava ao MXRF11 "diferença ~R$ 0,001 a 0,002 por mês → 9 a 18 meses de fôlego", sem mostrar a conta; refeita com as colunas do relatório, a diferença média de jul–out é ≈ R$ 0,003 por cota por mês (R$ 6,54 mi em 4 meses; ≈ 0,0121 por cota no período, pela distribuição média de 0,0990) → **≈ 6 meses**; pela leitura recorrente de outubro (R$ 0,095 − 0,091), ≈ 4,5 meses: **[análise]**, contas nossas · leitura "atenção, não fragilidade" para o MXRF11: **[análise]** · opções de régua e limiares (gatilho 100%, freio ~3 meses): "proposta da casa, sem base de mercado" (`11` §5) · exemplos com fundos inventados: **[exemplo]** |
| Caso real | Dois fundos, duas histórias (casos de estudo, não recomendação). **KNIP11** pagou acima do resultado em 4 de 6 meses (set/2024–fev/2025), porque a inflação baixa entra no resultado com uns 2 meses de atraso; tinha reserva de ~R$ 0,71 por cota, cerca de 10 vezes o buraco médio, e se recuperou sem corte (reserva de R$ 0,81 em abr/2025). **XPML11** pagou R$ 0,92 de maio/2024 a outubro/2026, "bem acima do resultado recorrente por quase 29 meses", repondo a reserva com a venda de shoppings; em novembro de 2026 cortou para R$ 0,80 (Seu Dinheiro, 23/11/2026; `11` §4). E o MXRF11 em outubro de 2026: reserva de R$ 0,0183 por cota, cerca de 6 meses de fôlego pela média de julho a outubro. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §2.2 no formato módulo → aulas, com o caso XPML11 conferido na matéria de 23/11/2026; banco B5, B18 (teste), B22, B24 (teste) e a pausa 3 da checagem. **Corrigida a conta do fôlego do MXRF11** (de "9 a 18 meses" para ≈ 6 meses pela média de jul–out, ≈ 4,5 pela leitura recorrente de outubro; ver Fontes). Os casos TRXF11, VGHF11 e HCTR11 de `11` §4 ficam fora (não verificados). **Decisão aplicada por recomendação (dono avalia), GRADE D8:** os números da régua (payout máximo, fôlego mínimo) não são escolhidos; a aula ensina as opções (a)–(e) de `11` §5 e mostra a "proposta da casa, sem base de mercado" como proposta, não regra. **Decisão aplicada por recomendação (dono avalia), GRADE D8:** ganho de capital conta como recorrente? A aula faz as duas contas e não escolhe (como na aula 7.3 A4). Também D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois fundos, marcados "[exemplo]". Fundo A: "pagou acima do resultado em 2 meses". Fundo B: "pagou acima do resultado em 6 meses". Uma pergunta: "qual está pior?". O A ganha um detalhe: "reserva: quase zero; buraco grande". O B: "reserva grande; buraco pequeno".

**NARRAÇÃO:**
Dois fundos pagaram mais do que ganharam. Um, por dois meses. O outro, por seis. Qual está pior? Se você respondeu o de seis meses, talvez tenha errado. O primeiro está com a reserva quase zerada e um buraco grande; o segundo tem reserva de sobra e um buraco pequeno. Contar meses sozinho engana. Esta aula monta uma régua que junta o tempo, a reserva e a distribuição.

### 2. O conceito: quanto tempo a reserva aguenta (≈ 1 min 50 s)

**TELA:** a caixa d'água da aula anterior. O nível da reserva marcado "R$ 0,06 por cota". A torneira de saída "paga R$ 0,10", a de entrada "ganha R$ 0,08". Uma conta grande: "meses de fôlego = reserva por cota ÷ (distribuição − resultado) por mês = 0,06 ÷ 0,02 = 3 meses". Embaixo, três camadas empilhadas: "1 · payout de 12 meses (distribuído ÷ resultado recorrente)", "2 · meses de fôlego", "3 · origem do buraco".

**NARRAÇÃO:**
Na aula anterior, você viu que o fundo pode pagar mais do que ganha usando a reserva. A pergunta seguinte é: por quanto tempo?
A conta tem nome nesta aula: **meses de fôlego**. Pegue a reserva por cota e divida pela diferença de cada mês entre o que o fundo paga e o que ganha.
Um exemplo: a reserva é de seis centavos por cota. O fundo paga dez e ganha oito. Faltam dois centavos por mês. Seis divididos por dois: três meses de fôlego. Depois disso, se nada mudar, o provento cai para oito.
Mas o fôlego, sozinho, também engana. Um buraco pequeno que vai sumir é diferente de um buraco pequeno que só cresce. Por isso a leitura completa tem três camadas.
A primeira é o **payout de doze meses**: quanto o fundo distribuiu dividido pelo quanto ganhou, só com a renda recorrente, aquela que se repete, da aula sete três. Acima de cem por cento, acende o alerta.
A segunda é o **fôlego**: quanto tempo a reserva aguenta.
A terceira é a **origem**: de onde vem o buraco, e o que enche a reserva de volta. Um buraco que passa sozinho é tolerável. Um buraco porque a renda de verdade ficou menor que o provento não passa: acaba em corte.

### 3. Exemplo real: dois fundos, duas histórias (≈ 1 min 40 s)

**TELA:** duas colunas. "KNIP11 (papel, IPCA+)": "set/2024–fev/2025: pagou acima do resultado em 4 de 6 meses" · "motivo: IPCA baixo, que entra no resultado ~2 meses depois" · "reserva ~R$ 0,71 por cota, ~10× o buraco médio" · "abr/2025: reserva de volta a R$ 0,81 · sem corte ✓". "XPML11 (tijolo, shoppings)": "R$ 0,92 por cota de mai/2024 a out/2026" · "'bem acima do resultado recorrente por quase 29 meses' (o gestor)" · "reserva reposta com venda de shoppings" · "~2,4 meses de cobertura" · "nov/2026: corte para R$ 0,80 ✗". Rodapé: "Kinea, Carta do Gestor 05/2025; Itaú BBA jan/2025; Seu Dinheiro, 23/11/2026; relatório XPML11 (Fundos.NET id 1083563) · casos de estudo, não recomendação".

**NARRAÇÃO:**
Dois casos reais.
O primeiro é um fundo de papel, o KNIP onze. Entre setembro de dois mil e vinte e quatro e fevereiro de dois mil e vinte e cinco, ele pagou acima do resultado em quatro de seis meses. O motivo era a inflação: a carteira é corrigida pelo IPCA, que entra no resultado com uns dois meses de atraso. Inflação baixa num mês, resultado menor dois meses depois. E a reserva era grande: uns setenta e um centavos por cota, cerca de dez vezes o buraco médio. A inflação voltou, a reserva voltou a oitenta e um centavos em abril, e o provento não foi cortado.
O segundo é um fundo de shoppings, o XPML onze. Ele pagou noventa e dois centavos por cota de maio de dois mil e vinte e quatro a outubro de dois mil e vinte e seis. O próprio gestor contou que manteve o provento bem acima do resultado recorrente por quase vinte e nove meses. Como? Vendendo shoppings, e usando o ganho para encher a reserva. Em novembro de dois mil e vinte e seis, o provento caiu para oitenta centavos. O gestor citou juros altos, varejo mais fraco, vacância e inadimplência.
A diferença entre os dois não estava no número de meses. Estava na origem do buraco e no que enchia a reserva: inflação que volta, num caso; venda de imóvel, que não se repete, no outro.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado, "régua simples: um número, fácil de acompanhar". Do outro, "régua completa: três camadas, exige ler o comentário do gestor todo mês". Etiqueta: "simples demais engana; completa dá trabalho".

**NARRAÇÃO:**
A régua completa dá trabalho: todo mês, você recalcula o payout, o fôlego e lê o comentário do gestor para achar a origem. Uma régua de um número só é mais fácil, e erra mais: aprovaria o fundo que cortou e reprovaria o que se recuperou. O trabalho é o preço de não ser enganado pelo provento.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "anote todo mês: resultado, distribuição, reserva por cota e a frase do gestor sobre o porquê".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: guarde, mês a mês, quatro coisas do relatório: resultado, distribuição, reserva por cota e a frase em que o gestor explica o porquê. Em seis meses, a tendência aparece sozinha.

### 6. Aprofundando (≈ 5 min 50 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · meses de fôlego: a conta", "A2 · o payout de 12 meses sobre o recorrente", "A3 · cíclico × estrutural: o que repõe a reserva", "A4 · as três camadas e as opções de régua", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o fôlego mede o tempo da reserva, o payout mede o tamanho do buraco, e a origem diz se ele passa. Agora, cinco partes: a conta do fôlego com o caso real, o payout de doze meses, como separar cíclico de estrutural, as opções de régua que existem, e as crenças erradas.

#### A1 — Meses de fôlego: a conta

**TELA:** a conta em três passos, com o MXRF11 (relatório de out/2026). "1 · reserva por cota: R$ 0,0183 (comentário do gestor)". "2 · diferença por mês, jul–out: (213,80 − 207,26) = R$ 6,54 mi em 4 meses ≈ R$ 0,003 por cota por mês". "3 · fôlego ≈ 0,0183 ÷ 0,003 ≈ 6 meses". Ao lado, a leitura recorrente de outubro: "pagou 0,095; recorrente ≈ 0,091 (aula 7.3) → diferença 0,004 → fôlego ≈ 4,5 meses". Depois, um fundo "[exemplo]": "reserva R$ 0,01; diferença R$ 0,02 → meio mês". Uma etiqueta: "e a diferença está diminuindo ou crescendo?". Rodapé: "contas nossas [análise] sobre o relatório gerencial MXRF11 out/2026, Fundos.NET id 1399950".

**NARRAÇÃO:**
A conta, passo a passo, com o fundo que acompanha o curso.
Primeiro, a reserva por cota: o relatório de outubro do MXRF onze informa um centavo e oitenta e três milésimos.
Segundo, a diferença por mês. Você viu na aula anterior que, de julho a outubro, o fundo distribuiu seis milhões e meio a mais do que ganhou. Em quatro meses, por cota, isso dá uns três milésimos de real por mês.
Terceiro, divida: um vírgula oito três por zero vírgula três. Uns seis meses de fôlego.
Agora, com a leitura conservadora da aula sete três, só com a renda que se repete. Em outubro, o fundo pagou nove centavos e meio e teve resultado recorrente de uns nove vírgula um. A diferença sobe para uns quatro milésimos. O fôlego cai para uns quatro meses e meio. A conta muda conforme a leitura, por isso faça as duas.
Compare com um fundo de exemplo: reserva de um centavo, diferença de dois centavos por mês. Meio mês. O corte é questão de semanas.
E um último passo, que vale mais do que o número: repita a conta todo mês. A diferença está **diminuindo**, sinal de que o gestor está ajustando? Ou **crescendo**, sinal de que a renda está piorando?

#### A2 — O payout de 12 meses sobre o recorrente

**TELA:** a conta, com um fundo "[exemplo]". "Distribuído em 12 meses: R$ 1,26 por cota". "Resultado em 12 meses: R$ 1,24, dos quais R$ 0,12 de venda de imóvel". "Payout sobre o resultado total: 1,26 ÷ 1,24 ≈ 102%". "Payout sobre o recorrente: 1,26 ÷ (1,24 − 0,12) = 1,26 ÷ 1,12 ≈ 112%". Uma faixa: "acima de 100% → alerta". Embaixo: "por que 12 meses: casa com a lei (semestral e acumulada), dilui um mês ruim de inflação; por que recorrente: venda não se repete".

**NARRAÇÃO:**
A segunda camada é o **payout**. A conta: tudo o que o fundo distribuiu em doze meses, dividido pelo que ele ganhou nos mesmos doze meses.
Um fundo de exemplo distribuiu um real e vinte e seis por cota em doze meses. O resultado foi de um e vinte e quatro, mas doze centavos vieram da venda de um imóvel. Sobre o resultado total, o payout é de uns cento e dois por cento: parece quase equilibrado. Sobre o recorrente, tirando a venda, um e vinte e seis dividido por um e doze: cento e doze por cento. O fundo está pagando doze por cento a mais do que a renda que se repete.
Por que doze meses? Porque um mês só sofre com a inflação daquele mês, e a lei olha o semestre e o acumulado. Doze meses dilui o ruído.
Por que sobre o recorrente? Porque a venda de um imóvel ou de um título não volta no mês seguinte. Se o ganho de capital conta ou não como recorrente num fundo que vende títulos como estratégia, é a discussão da aula sete três: faça as duas contas e veja quanto muda.

#### A3 — Cíclico × estrutural: o que repõe a reserva

**TELA:** duas colunas. "Cíclico (passa)": "inflação baixa num mês (papel IPCA+: entra no resultado ~2 meses depois)" · "carência: um título que ainda não começou a pagar juros" · "a reserva é reposta pela própria renda quando o ciclo volta". "Estrutural (acaba em corte)": "vacância: o imóvel esvaziou" · "inadimplência: o inquilino ou o devedor parou de pagar" · "a renda recorrente ficou menor que o provento" · "a reserva é reposta com venda de ativos (não se repete)". Um terceiro cartão, à parte: "emissão de cotas: mais cotas dividem a mesma reserva → o fôlego por cota cai (aula 6.8)".

**NARRAÇÃO:**
A terceira camada é a origem, e ela separa os dois casos da aula.
O buraco **cíclico** passa. Num fundo de papel corrigido pela inflação, um mês de IPCA baixo derruba o resultado uns dois meses depois, e um mês de IPCA alto o recompõe. Outro exemplo é a carência: um título que o fundo comprou e que ainda não começou a pagar juros. Nos dois casos, a própria renda enche a reserva de volta quando o ciclo vira.
O buraco **estrutural** não passa. O imóvel esvaziou, o inquilino parou de pagar, o devedor atrasou: a renda que se repete ficou menor que o provento. E a reserva é enchida com algo que não se repete, como a venda de um imóvel. Foi o caso do fundo de shoppings: a régua do fôlego ainda mostrava uns dois meses e meio quando o corte veio.
Um detalhe que engana a conta: a **emissão de cotas**. Você viu na aula seis oito que a emissão cria cotas novas. A reserva não aumenta na mesma hora; as cotas sim. A mesma reserva, dividida por mais cotas, dá menos fôlego por cota.
Onde ler a origem? No comentário do gestor, procurando palavras como inflação, IPCA, carência, vacância, inadimplência e venda.

#### A4 — As três camadas e as opções de régua

**TELA:** a tabela das cinco opções de régua de `11` §5, simplificada. "(a) zero meses acima: simples · reprova quem usa a reserva bem". "(b) até N meses: fácil · não há N defensável (4 meses foi benigno, 29 terminou em corte)". "(c) fôlego ≥ X meses: mede o tempo · esconde a origem e a diluição". "(d) payout de 6 ou 12 meses sobre o recorrente ≤ 100%: casa com a lei · atrasa o alerta". "(e) combinação: (d) como gatilho, (c) como freio, mais a origem: separa cíclico de estrutural · dá mais trabalho". Um cartão amarelo: "proposta da casa, sem base de mercado: gatilho = payout de 12 meses sobre o recorrente > 100% · freio = reserva < ~3 meses do buraco · qualificadores: origem, emissão recente, método declarado". Etiqueta: "os números de corte ainda não foram decididos".

**NARRAÇÃO:**
Existe uma régua pronta no mercado? A pesquisa do curso não achou. Gestores e casas de análise publicam a reserva em reais por cota e comparam resultado com distribuição, mas sem um limite em meses ou em payout.
O que existe são opções, cada uma com um defeito.
Zero meses acima do resultado: simples, mas reprovaria o fundo de papel que usou bem a reserva.
Até um número de meses: fácil de contar, mas não há número que se defenda; quatro meses foi tranquilo, vinte e nove terminou em corte.
Fôlego mínimo: mede o tempo, mas esconde a origem e a diluição.
Payout de seis ou doze meses sobre o recorrente até cem por cento: casa com a lei, mas avisa mais tarde.
E a combinação: o payout como gatilho, o fôlego como freio, e a origem como juiz. É a que separa os dois casos da aula, e é a que dá mais trabalho.
A pesquisa do curso propõe números para a combinação: alerta quando o payout de doze meses sobre o recorrente passa de cem por cento; freio quando a reserva cobre menos de uns três meses do buraco. Atenção: é uma proposta, sem base de mercado. A aula ensina as opções; o número de corte é uma escolha sua, que o módulo oito retoma no checklist.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "Contar meses acima do resultado basta." "Muito fôlego = fundo seguro." "Se o fundo tem pouca reserva, está mal." "O mercado tem uma régua pronta." Ao lado da terceira, um quadro: "meses de distribuição em reserva, fundos grandes: VISC11 e VRTA11 ~1,5 · KNIP11 ~0,65 · XPML11 ~0,4 (`11` §2) → fundos sólidos vivem com pouca reserva; o que importa é a diferença".

**NARRAÇÃO:**
Agora, as crenças erradas.
"Contar meses acima do resultado basta." O fundo de papel ficou quatro meses acima e se recuperou; o de shoppings ficou vinte e nove e cortou. Sem a origem, o número de meses não decide.
"Muito fôlego é fundo seguro." O fôlego pode estar sendo enchido com venda de imóveis. Pergunte de onde vem a reserva.
"Pouca reserva é fundo mal." Não confunda duas contas. Reserva dividida pelo provento inteiro mede quantos meses de distribuição o fundo guarda, e fundos grandes vivem com menos de dois. O fôlego divide a reserva pela **diferença**, não pelo provento todo. Um fundo que ganha o que paga não precisa de reserva grande.
"O mercado tem uma régua pronta." Não tem. Por isso você precisa entender a conta, e não decorar um número.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: o fôlego. Depois, o aprofundamento: o payout sobre o recorrente e a origem do buraco.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Um FII tem reserva de R$ [x] por cota, distribui R$ [y] e tem resultado de R$ [z] por mês. Quantos meses de fôlego?" A resposta aparece. Marcas: "dividiu a reserva pela diferença ✓"; "dividiu a reserva pelo provento inteiro ✗"; "'o fundo é seguro porque tem 8 meses de fôlego' ✗". Lista "confira": "1 · a conta usa a diferença (distribuição − resultado)", "2 · nada de 'seguro' sem a origem", "3 · peça a conta com o resultado recorrente também".

**NARRAÇÃO:**
Dê à IA a reserva por cota, a distribuição e o resultado do mês, e peça os meses de fôlego. Confira três pontos. A conta tem de dividir a reserva pela **diferença**, não pelo provento inteiro; esse é o erro mais comum. Desconfie de um veredito como "o fundo é seguro" só com esse número: falta a origem. E peça a conta de novo com o resultado recorrente.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Em 12 meses, um FII distribuiu R$ 0,96 por cota; o resultado foi R$ 0,98, com R$ 0,10 de ganho na venda de CRIs. Qual o payout sobre o resultado total e sobre o recorrente?" Confira: "98% e 109% ✓; refaça a conta (A2) ✓; 'payout 98%, tudo certo' ✗". "2 · [cole o comentário do gestor] O buraco entre resultado e distribuição é cíclico ou estrutural? Cite a frase." Confira: "classifica pela origem e cita a frase do relatório ✓; 'é cíclico, o mercado vai melhorar' sem frase ✗; ignora uma venda de imóvel citada ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, o payout. Dê à IA o distribuído e o resultado de doze meses, com a parte que veio de venda, e peça o payout sobre o total e sobre o recorrente. Refaça você mesmo. O erro típico é parar no total e dizer que está tudo certo, quando o recorrente passa de cem por cento.
Segundo, a origem. Cole o comentário do gestor e pergunte se o buraco é cíclico ou estrutural, exigindo a frase do relatório que sustenta a resposta. Desconfie de uma previsão sem citação, e confira se ela não pulou uma venda de imóvel escrita no texto.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: o preço da cota contra o patrimônio".

**NARRAÇÃO:**
Resumindo: o fôlego diz quanto tempo a reserva aguenta, o payout de doze meses sobre o recorrente diz o tamanho do buraco, e a origem diz se ele passa ou acaba em corte. Nenhum dos três decide sozinho.
Até aqui, você olhou a renda. Na próxima aula, o preço: quanto a cota custa na bolsa contra o patrimônio que ela representa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Os fundos X e Y pagaram acima do resultado nos últimos 5 meses e têm ~4 meses de fôlego cada. No X, o buraco veio de um IPCA baixo; no Y, a renda de aluguel caiu porque um inquilino saiu, e a reserva vem sendo reposta com a venda de um imóvel. Qual dos dois preocupa mais, e o que você acompanha nos próximos relatórios? *(→ §3, A3; aula 7.3 A1)*
2. Tabela do relatório do MXRF11, em R$ milhões: resultado de 55,40 em out/26 e 574,40 em 12 meses; distribuído 53,88 em out/26 e 578,87 em 12 meses. Em outubro houve ganho de capital de R$ 3,7 milhões com venda de CRIs. Calcule o payout de 12 meses e diga se, em outubro, o fundo pagou acima ou abaixo do resultado **recorrente**. *(→ A2; aula 7.3 A2; aula 7.4 A3)*
3. Reserva de R$ 0,05 por cota. O fundo distribui R$ 0,11 por mês e tem resultado recorrente de R$ 0,10 por mês, há 12 meses. Calcule os meses de fôlego e o payout de 12 meses sobre o recorrente. *(→ A1, A2)*

<details><summary>Respostas</summary>

1. O **Y**: o buraco é estrutural (vacância) e a reserva é enchida com renda que não se repete (venda), o padrão do XPML11. O X é cíclico, como o KNIP11, e tende a se recompor quando o IPCA volta. No Y, acompanhe a vacância, se o espaço foi realugado e quantas vendas ainda restam; no X, se o IPCA dos próximos meses repõe a reserva. Os dois têm o mesmo fôlego: a régua sozinha engana. (§3, A3)
2. 578,87 ÷ 574,40 ≈ **100,8%**, um pouco acima de 100% mesmo com os ganhos incluídos. Em outubro, pagou abaixo do resultado total (53,88 < 55,40), mas, sem o ganho, o resultado é ~51,7: **acima do recorrente**. (A2; aulas 7.3 e 7.4)
3. Fôlego = 0,05 ÷ (0,11 − 0,10) = **5 meses**. Payout = 1,32 ÷ 1,20 = **110%**: o alerta acende; o próximo passo é a origem. (A1, A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Use o mesmo FII do exercício da aula 7.4 (caso de estudo, não recomendação) e o último relatório gerencial (aula 7.1 A1).
2. Calcule os meses de fôlego: reserva por cota ÷ diferença média por mês entre distribuição e resultado no semestre (A1). Se a reserva não estiver no relatório, anote "não informada" e pule.
3. Calcule o payout de 12 meses sobre o resultado total e, se o relatório mostrar ganhos com venda, sobre o recorrente (A2; aula 7.3 A2, A3).
4. Leia o comentário do gestor e classifique o buraco (se houver) em cíclico ou estrutural, copiando a frase que sustenta a classificação (A3).
5. Repita os passos 2 e 3 com o relatório de três meses antes. A diferença está diminuindo ou crescendo? (A1)
6. Escreva as três camadas numa linha: "payout [x]% · fôlego [y] meses · origem: [cíclica/estrutural], porque…" (A4).

## Frase-resumo

> **O fôlego diz quanto tempo a reserva aguenta, o payout de 12 meses sobre o recorrente diz o tamanho do buraco, e a origem diz se ele passa ou acaba em corte. Nenhum dos três decide sozinho.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Meses de fôlego | reserva por cota ÷ (distribuição − resultado) por mês: quanto tempo a reserva aguenta |
| Payout | distribuído ÷ resultado no mesmo período; aqui, em 12 meses e sobre o resultado recorrente |
| Buraco cíclico | diferença que passa sozinha: inflação baixa num mês, carência de um título |
| Buraco estrutural | renda recorrente menor que o provento: vacância, inadimplência, dependência de vendas |
| Carência | período em que um título ainda não começou a pagar juros |
| Defasagem do IPCA | atraso de ~2 meses entre a inflação e o efeito dela no resultado de um fundo de papel IPCA+ |
| Diluição da reserva | mais cotas (por emissão) dividindo a mesma reserva: menos fôlego por cota |
| Régua (de distribuição) | critério para julgar se o provento se sustenta; o mercado não tem uma régua pronta |
