# Aula 17.16 — A carteira-modelo didática de renda com FII

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~9,9 min de narração (≈ 1.741 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno monta uma **carteira-modelo didática** de renda mensal com FII **sem nomes de fundos**: escolhe as **fatias** (papel high grade CDI+, papel IPCA+, papel high yield com teto, tijolo por segmento), dá a cada fatia um **peso** e um **número de fundos**, aplica os **tetos** (por fundo, gestor, segmento e high yield), calcula a **renda esperada** com um yield suposto e o patrimônio para um marco de renda, escreve as **regras** (aporte, reinvestimento, rebalanceamento, revisão), **testa** a carteira em três cenários (Selic cai, calote, juro real longo sobe) separando o efeito na **renda** do efeito no **patrimônio**, e a **defende por uma rubrica** de sete critérios; e diz o que uma carteira-modelo **não é** (recomendação, carteira certa para alguém). |
| Pré-requisito | Pesos e tetos (→ aula 17.9 A1, A2), benchmark (→ aula 17.10 A1), renda-alvo e o yield a supor (→ aula 17.12 A1, A2), o calendário (→ aula 17.13 A1), papel e tijolo na carteira (→ aula 17.14 A1, A2), reinvestir (→ aula 17.15 A1, A3), o checklist inteiro num fundo (→ aula 8.9 §2, A4); usa o quadro dos ciclos (→ aula 7.13 A4), as faixas de prêmio (→ aula 7.7 A5), o caso de 2023 (→ aula 7.7 §3), fatores × ativos (→ aula 17.8 A2) e tese × recomendação (→ aula 9.1 A2) |
| Fontes (internas, não narradas) | GRADE linha 17.16 ("montar pesos e regras de uma carteira-modelo sem nomes e defendê-la por rubrica"; C-Pro I 2.6, 4.4; vem de `08` §2, M9 de `08`; v0 9.8) · `08-trilha-do-curso.md` §2, linha do antigo M9 ("Exercício: carteira-modelo didática com pesos e regra de reinvestimento"; "Checagem: rubrica (sem nomes recomendados)") e §6 ("carteira-modelo do M9 sem nomes recomendados") · `02-metodo-de-analise-fii.md` §9 (o "esqueleto" [análise]: papel high grade dividido entre indexadores; tijolo em logística, renda urbana e shopping; teto por fundo e por gestor; reavaliar após o PL 6.155 — aqui usado como **estrutura genérica**, sem nada do dono) e §1 ("bom em relação ao objetivo e às restrições de quem investe") · `10-benchmarks-premio-papel.md` §1 (DY projetado de 15/12/2026: high grade CDI ~12,5%, IPCA ~14,8–15,2%, high yield ~15–19%), §3 (−1 pp de CDI → ~−1 pp de DY isento; calote de 29/03/2023: DEVA11 −18,0% no dia; TGAR11 −66,7% em 12 meses) · caderno C-M6 "Decisões do dono" (primeira carteira só de FIIs, renda mensal: **decisão de composição**, aqui ensinada como exemplo, sem dado do dono) · Ofício-Circular CVM/SIN 13/2020 via `01` e `08` §6 (método, nunca "compre X") · todos os pesos, yields supostos, tetos, regras, cenários e a rubrica: **[exemplo]/[análise]**, premissas didáticas, não recomendação · Da prática: **[análise]** |
| Caso real | A carteira-modelo é inventada, de propósito sem nomes. O real entra nas premissas e nos testes: os yields de 15/12/2026 por tipo de fundo (`10` §1), a regra "−1 ponto de CDI ≈ −1 ponto de DY" (`10` §3), o calote de março de 2023 que derrubou vários fundos de papel no mesmo dia, e o 26/10/2026, quando o juro longo saltou e os fundos caíram juntos (aula 7.13 A4). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 9.8; GRADE: `08` §2 + "a escrever"). **Promessas cumpridas:** caderno C-M6 "Decisões" ("primeira carteira só de FIIs, renda mensal" é composição → aqui, como exemplo genérico, §2–§3, A1); `02` §9 (esqueleto de papel + tijolo + tetos → A1, A2, como estrutura genérica). **Decisões aplicadas por recomendação (dono avalia):** D6 (Com a IA), D7 (Da prática [análise]), D8 (os números dos tetos e da rubrica são [exemplo]: a aula ensina a forma, não escolhe por você), D11 (a carteira de FII só no fim do curso); do plano do módulo: a investidora Bia [exemplo] como fio condutor. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma folha em branco com o título "Carteira de renda — Bia [exemplo]". Em volta, as peças das aulas anteriores voando para dentro dela: "renda-alvo (17.12)", "calendário (17.13)", "papel × tijolo (17.14)", "reinvestir (17.15)", "pesos e tetos (17.9)", "benchmark (17.10)". No canto, um carimbo vermelho: "sem nomes de fundos".

**NARRAÇÃO:**
Nas últimas aulas, você juntou as peças: quanto de renda quer, quando ela chega, como misturar papel e tijolo, o que fazer com os proventos, os pesos e os tetos.
Agora, tudo numa folha só: uma carteira-modelo de renda com fundos imobiliários. Sem nenhum nome de fundo. E você vai aprender a defendê-la, ou a reprová-la, por uma régua de critérios.

### 2. O conceito: fatias, pesos, regras e uma rubrica (≈ 2 min)

**TELA:** quatro camadas empilhadas. "1 · **Fatias**: tipos de fundo, não fundos (ex.: 'papel high grade CDI+', 'tijolo logístico')". "2 · **Pesos** de cada fatia e **número de fundos** por fatia, dentro dos **tetos**". "3 · **Regras escritas**: aporte, reinvestimento, rebalanceamento, revisão". "4 · **Teste e rubrica**: cenários e sete critérios". Embaixo, a diferença: "carteira-modelo **didática** = o método aplicado a um caso inventado · **não** é 'a carteira certa' nem recomendação".

**NARRAÇÃO:**
Uma carteira-modelo didática tem quatro camadas.
A primeira são as **fatias**: tipos de fundo, não fundos. "Papel de crédito de boa qualidade, que paga CDI mais alguma coisa." "Tijolo de galpões logísticos." Quem escolhe o fundo de cada fatia é a análise de um ativo, que você aprendeu nos módulos sete a nove.
A segunda são os **pesos**: quanto de cada fatia, e em quantos fundos ela se divide, sempre dentro dos tetos da aula dezessete nove.
A terceira são as **regras escritas**: como entra o dinheiro novo, o que se faz com os proventos, quando se rebalanceia, quando se revisa.
E a quarta é o **teste**: a carteira passa por cenários ruins, e depois por uma rubrica, uma lista de critérios com nota. Se não passa, volta para a prancheta.
Por que "didática"? Porque é o método aplicado a uma pessoa inventada. Não é a carteira certa para você, e não é recomendação. A sua sai da sua finalidade, do seu perfil e da sua política.

### 3. Exemplo: a carteira-modelo da Bia (≈ 2 min)

**TELA:** a ficha da Bia: "34 anos · reserva pronta (aula 17.3) · R$ 150.000 · finalidade: renda mensal isenta · marco: R$ 1.000/mês · prazo: 10+ anos [exemplo]". Depois, a tabela da carteira-modelo, "[exemplo]": "Papel high grade CDI+ · 25% · 2 fundos · DY suposto 12,5%". "Papel IPCA+ · 20% · 2 fundos · 14,0%". "Papel high yield · 10% (teto) · 1–2 fundos · 15,0%". "Tijolo logístico · 15% · 2 fundos · 9,0%". "Tijolo renda urbana · 10% · 1–2 fundos · 9,0%". "Tijolo shopping · 10% · 1–2 fundos · 9,0%". "Tijolo lajes/híbrido · 10% · 1 fundo · 9,0%". Totais: "papel 55% · tijolo 45% · 10 a 13 fundos". A conta: "yield médio ponderado = 0,25×12,5 + 0,20×14,0 + 0,10×15,0 + 0,45×9,0 = 3,13 + 2,80 + 1,50 + 4,05 = **11,48% ao ano**" → "R$ 150.000 × 11,48% ÷ 12 ≈ **R$ 1.434 por mês**" → "para o marco de R$ 1.000: 1.000 × 12 ÷ 11,48% ≈ **R$ 104.600**". Rodapé: "yields de papel na faixa de 15/12/2026 (`10` §1); tijolo [exemplo] · tudo [análise], não recomendação".

**NARRAÇÃO:**
A Bia, a investidora inventada do módulo: trinta e quatro anos, reserva de emergência pronta, cento e cinquenta mil reais, e uma finalidade, renda mensal isenta, com o primeiro marco em mil reais por mês.
A carteira-modelo dela tem sete fatias. No papel, cinquenta e cinco por cento: vinte e cinco em crédito de boa qualidade atrelado ao CDI, vinte em crédito atrelado à inflação, e dez em high yield, o crédito mais arriscado, que já está no teto. No tijolo, quarenta e cinco: quinze em galpões logísticos, e dez em cada uma das outras três, renda urbana, shoppings e escritórios ou híbridos. Ao todo, de dez a treze fundos.
Para cada fatia, um yield suposto. No papel, valores na faixa do que o mercado pagava em dezembro de dois mil e vinte e seis; no tijolo, um número de exemplo, nove por cento.
A conta é a média ponderada da aula dezessete quatro: vinte e cinco por cento vezes doze e meio, mais vinte por cento vezes catorze, mais dez vezes quinze, mais quarenta e cinco vezes nove. Onze vírgula quarenta e oito por cento ao ano.
Sobre cento e cinquenta mil, isso dá uns mil quatrocentos e trinta e quatro reais por mês. E o marco de mil reais, pela conta da aula dezessete doze, pede uns cento e quatro mil e seiscentos.
Repare: nenhum nome de fundo. O que está aqui é a forma.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Carteira-modelo com fatias e regras: dá trabalho montar e seguir; às vezes uma fatia vai mal por anos" × "carteira de nomes soltos: mais rápida de montar; ninguém sabe dizer por que cada fundo está ali". Embaixo: "mais papel → mais renda hoje, renda que cai com a Selic · mais tijolo → menos renda hoje, renda que tende a acompanhar os aluguéis".

**NARRAÇÃO:**
O que você abre mão. Montar por fatias e regras dá trabalho, e obriga você a manter fatias que vão mal por um tempo. A carteira de nomes soltos é rápida, mas ninguém sabe dizer por que cada fundo está ali.
E dentro da própria carteira há uma troca: mais papel dá mais renda hoje, que cai quando a Selic cai; mais tijolo dá menos renda hoje, que tende a acompanhar os aluguéis.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "monte a carteira-modelo ANTES de procurar fundos. Se você escolher os fundos primeiro, as fatias viram desculpa para os nomes que você já queria".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: monte as fatias e os pesos antes de olhar qualquer fundo. Se você escolhe os fundos primeiro, as fatias viram uma justificativa para os nomes que você já queria.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · montar a carteira-modelo, passo a passo", "A2 · as regras escritas da carteira-modelo", "A3 · a rubrica", "A4 · testar a carteira-modelo nos cenários", "A5 · o que a carteira-modelo não é, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: fatias, pesos, regras e rubrica. Agora, cinco partes: a montagem passo a passo, as regras, a rubrica, o teste nos cenários, e o que a carteira-modelo não é.

#### A1 — Montar a carteira-modelo, passo a passo

**TELA:** seis passos numerados. "1 · Finalidade e marco (aula 17.1; aula 17.12 A1): renda mensal, R$ 1.000". "2 · Papel × tijolo pela finalidade (aula 17.14 A3): renda alta hoje → mais papel; renda que cresce com a inflação → mais IPCA+ e tijolo". "3 · Dentro do papel, dividir por indexador (CDI+ e IPCA+) e separar o high yield, com teto (aula 17.9 A2)". "4 · Dentro do tijolo, dividir por segmento (aula 6.4)". "5 · Número de fundos por fatia = peso ÷ teto por fundo, arredondado para cima: 25% ÷ 12% → 2,1 → 2 ou 3 fundos". "6 · Conferir os tetos: fundo ≤ 12% · gestor ≤ 25% · segmento ≤ 25% · high yield ≤ 10% [exemplo]". Ao lado, a conferência por fatores (aula 17.8 A2): "dois fundos de papel CDI+ do mesmo gestor = quase um fator só → gestores diferentes". Em reais: "R$ 150.000 × 25% = R$ 37.500 na fatia → 2 fundos de ~R$ 18.750 (12,5%) → acima do teto de 12% → 3 fundos de R$ 12.500 (8,3%)".

**NARRAÇÃO:**
Seis passos.
Primeiro, a finalidade e o marco: renda mensal, mil reais.
Segundo, a divisão entre papel e tijolo, pela finalidade, como na aula dezessete catorze: quem quer renda alta agora pende para o papel; quem quer uma renda que cresça com a inflação pende para o papel atrelado ao IPCA e para o tijolo.
Terceiro, dentro do papel, dividir pelo indexador, CDI e IPCA, e separar o high yield, já com o teto.
Quarto, dentro do tijolo, dividir por segmento.
Quinto, o número de fundos de cada fatia: o peso dividido pelo teto por fundo, arredondado para cima. Vinte e cinco por cento, com teto de doze por fundo, pede pelo menos três fundos. Faça em reais: trinta e sete mil e quinhentos na fatia; dois fundos dariam doze vírgula cinco por cento cada, acima do teto; três dão oito vírgula três.
Sexto, conferir os outros tetos: por gestor, por segmento, e o do high yield.
E uma conferência que a aula dezessete oito ensinou: dois fundos de crédito do mesmo gestor e do mesmo indexador são quase um risco só. Gestores diferentes, de preferência.

#### A2 — As regras escritas da carteira-modelo

**TELA:** um cartão com quatro regras, "[exemplo]". "**Aporte:** o dinheiro novo vai para a fatia mais abaixo do peso-alvo (aula 17.15 A3)". "**Reinvestimento:** até o marco de R$ 1.000, reinvestir 100% dos proventos; depois do marco, reinvestir a parte da inflação (aula 17.15 A1)". "**Rebalanceamento:** só com aportes e proventos, enquanto nenhuma fatia sair da faixa de ±5 pontos; fora da faixa, rever (a venda e o imposto: módulo 17, bloco D)". "**Revisão:** mensal leve, semestral completa, anual com a carteira inteira; e cada fundo tem a sua tese (aula 9.5 A1)". E uma regra de saída de fatia: "uma fatia inteira só muda por mudança da finalidade ou da política, nunca pelo preço do mês".

**NARRAÇÃO:**
A carteira-modelo não vive sem regras. Quatro, de exemplo.
O **aporte**: o dinheiro novo vai para a fatia que está mais abaixo do peso. Assim, você corrige o desvio sem vender nada.
O **reinvestimento**: até o marco, reinvestir todos os proventos; depois dele, reinvestir pelo menos a parte que repõe a inflação, para a renda não encolher em poder de compra.
O **rebalanceamento**: enquanto nenhuma fatia sair de uma faixa de cinco pontos para cima ou para baixo, só com aportes e proventos. Se sair, aí sim se pensa em vender, com o custo e o imposto que o último bloco do módulo vai mostrar.
E a **revisão**: a mesma cadência da tese, mensal, semestral e anual. Cada fundo tem a sua tese; a carteira inteira também terá a dela.
E uma regra de ouro: uma fatia inteira só muda se mudar a finalidade ou a política. Nunca pelo preço do mês.

#### A3 — A rubrica

**TELA:** uma tabela com sete critérios, cada um com nota 0, 1 ou 2, "[análise]". "1 · **Finalidade** escrita e medida (marco, prazo, benchmark da aula 17.10 A1)". "2 · **Diversificação por fatores**: indexador, segmento, gestor, devedor (aula 17.8 A1)". "3 · **Tetos** respeitados e conferidos em reais". "4 · **Renda sustentável**: yield suposto ≤ o recorrente dos fundos da fatia e dentro das faixas de mercado (aula 17.12 A2; aula 7.7 A5)". "5 · **Regras escritas**: aporte, reinvestimento, rebalanceamento, revisão". "6 · **Testada em cenários**, com o resultado registrado na renda e no patrimônio (A4)". "7 · **Linha regulatória**: sem nomes recomendados; tipos de fundo, não fundos". Embaixo: "total máximo 14 · aprovada com ≥ 10 e **nenhum zero** nos critérios 4, 6 e 7 [exemplo]". Depois, a nota da carteira da Bia: "2 · 2 · 2 · 1 (yield do tijolo é suposição a conferir) · 2 · 2 · 2 = **13**".

**NARRAÇÃO:**
Agora a régua para defender, ou reprovar, uma carteira-modelo. Sete critérios, cada um com nota zero, um ou dois.
Um: a finalidade está escrita e tem medida, o marco, o prazo e o benchmark?
Dois: está diversificada por fatores, e não só por número de fundos?
Três: os tetos foram respeitados, conferidos em reais?
Quatro: a renda suposta é sustentável, ou seja, o yield de cada fatia não passa do que os fundos ganham de forma recorrente e cabe nas faixas do mercado?
Cinco: as regras estão escritas?
Seis: foi testada em cenários, com o resultado anotado?
Sete: respeita a linha regulatória, sem nomes recomendados?
O máximo é catorze. Uma proposta de corte: aprovada com dez ou mais, e sem nenhum zero nos critérios quatro, seis e sete, porque uma renda inventada, uma carteira nunca testada ou uma lista de nomes recomendados derrubam tudo.
A carteira da Bia tira treze. Perde um ponto no critério quatro: o yield do tijolo foi suposto, e tem de ser conferido quando os fundos forem escolhidos.

#### A4 — Testar a carteira-modelo nos cenários

**TELA:** três colunas, todas "[análise] com premissas [exemplo]", carteira de R$ 150.000 e renda de R$ 1.434. "**Selic cai 3 pontos** (`10` §3: −1 pp de CDI ≈ −1 pp de DY): CDI+ 12,5% → 9,5% · high yield (metade CDI) 15% → 13,5% · IPCA+ e tijolo: renda igual · renda: 0,25×9,5 + 0,20×14 + 0,10×13,5 + 0,45×9 = 10,58% → **R$ 1.322 (−7,8%)** · patrimônio: tijolo e IPCA+ tendem a subir (aula 7.13 A4)". "**Calote como o de 2023** na fatia high yield: cota −50%, renda da fatia −40% (TGAR11: −66,7% em 12 meses, `10` §3) · renda: 15% → 9% na fatia → 10,88% → **R$ 1.359 (−5,2%)** · patrimônio: 10% × −50% = **−5%** · com teto de 25% no high yield: −12,5%". "**Juro real longo sobe forte** (como em 26/10/2026, aula 7.13 A4): renda **igual** · patrimônio: tijolo −10% e IPCA+ −6% [exemplo] → 0,45×10 + 0,20×6 = **−5,7%**". Embaixo: "renda e patrimônio são duas medidas: um cenário pode derrubar uma e poupar a outra".

**NARRAÇÃO:**
Agora o teste. Três cenários, com premissas de exemplo, sobre a carteira da Bia.
No primeiro, a Selic cai três pontos. Pela regra que o mercado observa, cada ponto a menos de CDI tira mais ou menos um ponto do yield do papel atrelado ao CDI. A fatia de doze e meio vai a nove e meio; o high yield, que supusemos metade no CDI, perde um e meio. O resto fica igual. A renda vai de mil quatrocentos e trinta e quatro para uns mil trezentos e vinte e dois: menos sete vírgula oito por cento. Mas o patrimônio, no tijolo e no papel de inflação, tende a subir.
No segundo, um calote como o de março de dois mil e vinte e três atinge a fatia de high yield: a cota cai pela metade e a renda dela cai quarenta por cento. A renda da carteira cai cinco por cento, e o patrimônio também cai cinco. Por que só cinco? Por causa do teto de dez por cento. Com vinte e cinco por cento em high yield, a queda do patrimônio seria de doze e meio.
No terceiro, o juro real longo salta, como em vinte e seis de outubro de dois mil e vinte e seis. A renda não muda nada. Mas o preço do tijolo e do papel de inflação cai: com quedas de exemplo de dez e seis por cento, o patrimônio cai quase seis.
A lição: renda e patrimônio são duas medidas diferentes. Um cenário pode derrubar uma e poupar a outra. A carteira de renda é julgada primeiro pela renda; mas quem precisa vender no cenário três sente o patrimônio.

#### A5 — O que a carteira-modelo não é, e as crenças erradas

**TELA:** três cartões com ✗. "**Não é recomendação:** recomendar um fundo a alguém é atividade regulada (aula 9.1 A2); por isso a carteira-modelo não tem nomes". "**Não é a carteira certa para você:** o certo depende da sua finalidade, do seu perfil (aula 17.2) e da sua política (aula própria no fim do módulo)". "**Não é para sempre:** muda quando a finalidade ou a política mudam, e é revista no calendário". Depois, quatro frases que ganham ✗: "'carteira-modelo boa é a que tem os fundos que mais pagam'" → "critério 4: renda sustentável"; "'mais fundos = mais segura'" → "fatores, não fundos (aula 17.8 A2)"; "'passou no teste, então não perde'" → "o teste mede o tamanho do estrago, não o evita"; "'copiar a carteira-modelo de alguém resolve'" → "sem a finalidade dele, a carteira dele não é a sua".

**NARRAÇÃO:**
Três coisas que a carteira-modelo não é.
Não é recomendação. Indicar um fundo para alguém comprar é atividade regulada, como você viu na aula nove um. Por isso ela não tem nomes.
Não é a carteira certa para você. O certo depende da sua finalidade, do seu perfil e da sua política, o documento que fecha este módulo.
E não é para sempre: ela muda quando a finalidade muda, e é revista no calendário.
E quatro crenças erradas.
"Carteira-modelo boa é a que tem os fundos que mais pagam." É o critério quatro: renda alta e insustentável reprova a carteira.
"Mais fundos, mais segura." Segurança vem de fatores diferentes, não de quantidade.
"Passou no teste, então não perde." O teste mede o tamanho do estrago; não o evita.
"Copiar a carteira-modelo de alguém resolve." Sem a finalidade dessa pessoa, a carteira dela não é a sua.

### 7. Com a IA (≈ 1 min 40 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, montar as fatias. Depois, testar a carteira e dar a nota.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Monte uma carteira-modelo didática de renda mensal com FII, SEM nomes de fundos: fatias (tipo de fundo), peso de cada fatia, número de fundos por fatia, com teto de 12% por fundo e 10% em high yield. Mostre a conta do yield médio com os yields que eu dou: [tabela]". Confira: "só tipos de fundo ✓"; "listou 'os 10 melhores FIIs' com códigos ✗ (recomendação)"; "pesos somam 100% e fundos por fatia respeitam o teto ✓/✗"; "yield médio = soma de peso × yield ✓; média simples dos yields ✗".

**NARRAÇÃO:**
Peça a carteira-modelo sem nomes, com os tetos e os yields que você der. Confira três coisas. Se ela listou códigos de fundos, recusou a regra: é recomendação, e você pede de novo. Se os pesos somam cem e o número de fundos respeita o teto. E se o yield médio é ponderado pelos pesos, e não a média simples dos yields.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Teste esta carteira-modelo em três cenários (Selic −3 pp; calote na fatia de high yield com cota −50% e renda −40%; juro real longo sobe com tijolo −10% e IPCA+ −6%). Separe o efeito na RENDA mensal do efeito no PATRIMÔNIO. Depois, dê a nota pela rubrica de 7 critérios [cole a rubrica] e diga o critério mais fraco". Confira: "renda e patrimônio separados ✓"; "no cenário de juro longo, disse que a renda caiu ✗ (a renda não muda; o preço muda)"; "aplicou o −1 pp de DY também ao papel IPCA+ ✗"; "deu 14/14 sem apontar nenhuma suposição a conferir ✗".

**NARRAÇÃO:**
No aprofundamento, peça os três cenários, com renda e patrimônio separados, e depois a nota pela rubrica. Três erros típicos. No juro longo, a IA diz que a renda caiu: não caiu, foi o preço. No corte da Selic, ela aplica a queda também ao papel de inflação, que não segue o CDI. E ela dá nota máxima sem apontar nenhuma suposição a conferir. Uma carteira-modelo honesta sempre tem pelo menos uma.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: renda com ações, dividendos na carteira".

**NARRAÇÃO:**
Resumindo: a carteira-modelo didática é feita de fatias, não de nomes, com pesos dentro dos tetos, regras escritas, teste em cenários e uma rubrica. Ela ensina o método; a sua carteira sai da sua finalidade.
Na próxima aula, a outra grande fonte de renda: ações que pagam dividendos, comparadas com os fundos imobiliários.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma fatia de papel CDI+ tem peso de 30% numa carteira de R$ 200.000, com teto de 10% por fundo. Quantos fundos ela precisa, no mínimo, e quanto vai em cada um? *(→ A1)*
2. Uma carteira-modelo tem 40% em papel CDI+ com DY suposto de 13%, 60% em tijolo com 8%. A Selic cai 2 pontos. O que acontece com a renda? E com o patrimônio do tijolo? *(→ A4; aula 7.13 A4)*
3. Um colega mostra uma "carteira-modelo" com os 12 fundos de maior DY do mês, sem regras escritas. Dê a nota nos critérios 4, 5 e 7 da rubrica e diga se passa. *(→ A3, A5)*

<details><summary>Respostas</summary>

1. 30% ÷ 10% = 3 fundos no mínimo; R$ 200.000 × 30% = R$ 60.000 → R$ 20.000 em cada (10%, no teto; 4 fundos dariam folga: R$ 15.000, 7,5%). (A1)
2. Renda: 0,40 × 13% + 0,60 × 8% = 10,0% → com o CDI+ a 11%: 0,40 × 11% + 0,60 × 8% = 9,2% (−8%). O patrimônio do tijolo tende a subir com juros em queda (se o juro longo real cair junto). (A4; aula 7.13 A4)
3. Critério 4: 0 (yield do mês, sem conferir recorrente); critério 5: 0 (sem regras); critério 7: 0 se tem nomes recomendados. Reprovada: zeros nos critérios obrigatórios. (A3, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 60 min, fora do vídeo)

1. Escreva a finalidade e um marco de renda **de exemplo** (não precisa ser o seu; seus dados não vão para lugar nenhum) (→ aula 17.12 A1).
2. Monte a carteira-modelo em fatias, com pesos, número de fundos por fatia e os tetos conferidos em reais (A1). Nenhum nome de fundo.
3. Calcule o yield médio ponderado e a renda mensal com yields supostos, anotando de onde vem cada yield (§3; aula 17.12 A2).
4. Escreva as quatro regras: aporte, reinvestimento, rebalanceamento e revisão (A2).
5. Teste nos três cenários da aula, separando renda e patrimônio (A4).
6. Dê a nota pela rubrica e escreva o critério mais fraco e o que faria para subir a nota (A3).

## Frase-resumo

> **Carteira-modelo é método, não lista de nomes: fatias com pesos dentro dos tetos, regras escritas, teste em cenários separando renda de patrimônio, e uma rubrica que pode reprová-la.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Carteira-modelo didática | o método de composição aplicado a um caso inventado, sem nomes de ativos; não é recomendação |
| Fatia | um tipo de fundo na carteira (ex.: papel high grade CDI+, tijolo logístico), não um fundo |
| Yield médio ponderado | soma de (peso da fatia × yield suposto da fatia) |
| Número mínimo de fundos | peso da fatia ÷ teto por fundo, arredondado para cima |
| Regras da carteira | aporte, reinvestimento, rebalanceamento e revisão, escritas antes |
| Rubrica | lista de critérios com nota (aqui 7, de 0 a 2) para aprovar ou reprovar uma carteira |
| Teste em cenários | conta do efeito de um cenário ruim na renda e no patrimônio, separadamente |
