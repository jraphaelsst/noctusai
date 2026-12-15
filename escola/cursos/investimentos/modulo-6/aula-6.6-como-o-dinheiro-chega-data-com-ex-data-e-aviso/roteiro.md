# Aula 6.6 — Como o dinheiro chega: data-com, ex-data e aviso

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · FII I: o que é |
| Duração-alvo | ~9,4 min de narração (≈ 1.646 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica de onde vem a obrigação de distribuir (no mínimo 95% do lucro em caixa, apurado por semestre; pagar todo mês é costume; o fundo não pode adiantar renda futura), lê um aviso de rendimentos (data-com, valor por cota, data de pagamento, período de referência, isenção), diz quem recebe e quando, calcula o preço esperado da cota na ex-data e o quanto recebe, acha o aviso no Fundos.NET e refuta "comprar na véspera da data-com dá lucro fácil". |
| Pré-requisito | Aula 6.3 (a renda vem de aluguel, juros ou outros fundos); usa a conta "provento por cota × suas cotas" (→ aula 5.1 A3), a corretora e a liquidação em D+2 (→ aula 4.2 §2, §3), o Fundos.NET e a versão dos documentos (→ aula 5.7 A3, A4) e os informes do fundo (→ aula 5.5 A3) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §3 (GRADE: "§3 Como o dinheiro chega → 6.6"): regra dos 95% por semestre (Lei 8.668 art. 10), "A maioria paga todo mês, por costume", proibição de adiantar renda (art. 12, I), data-com, ex-data ("não é perda"), a conta da ex-data (R$ 50,00 − 0,40 ≈ R$ 49,60), data de pagamento, caso MXRF11 (data-com 30/10/2026, R$ 0,095, pago 16/11, ex-data 03/11), crença "comprar na véspera"; banco Q11, Q12 · `02-metodo-de-analise-fii.md` §8 (mecânica: data-com, "ex", pagamento de dias a ~2 semanas; escalonar [análise]; suavização com reserva: "distribuição acima do resultado de forma persistente avisa corte") e §2 · `03-fontes-de-dados.md` §2 (aviso estruturado "Rendimentos e Amortizações" em XML desde 30/11/2016; campos `DataBase`, `ValorProvento`, `DataPagamento`, `PeriodoReferencia`, `RendimentoIsentoIR`; "DataBase = data-com (data-ex = próximo pregão, derivar)"; reapresentações: ficar com a última versão) · **Lei 8.668/1993**, https://www.planalto.gov.br/ccivil_03/leis/l8668.htm (lida 2026-12-15): art. 10, parágrafo único ("O fundo deverá distribuir a seus quotistas, no mínimo, noventa e cinco por cento dos lucros auferidos, apurados segundo o regime de caixa, com base em balanço ou balancete semestral encerrado em 30 de junho e 31 de dezembro de cada ano"); art. 12, I ("conceder empréstimos, adiantar rendas futuras aos quotistas…", vedado) · **Fundos.NET, aviso estruturado do MXRF11, out/2026**, id 1365016, https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id=1365016 (lido 2026-12-15): categoria "Aviso aos Cotistas - Estruturado", tipo "Rendimentos e Amortizações", entregue 30/10/2026 16:31, v1; `DataBase` 2026-10-30, `ValorProvento` 0.095, `DataPagamento` 2026-11-16, `PeriodoReferencia` Outubro-2026, `RendimentoIsentoIR` Sim · **idem, nov/2026**, id 1397211, https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id=1397211 (lido 2026-12-15): `DataBase` 2026-11-30, `ValorProvento` 0.095, `DataPagamento` 2026-12-14, `PeriodoReferencia` Novembro-2026 · **B3, COTAHIST 2026**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lido 2026-12-15): MXRF11 fechou 30/10/2026 a R$ 8,88; em 03/11/2026 abriu a R$ 8,85, mínima R$ 8,43, fechou a R$ 8,47 (−4,62%); no mesmo pregão, outros dez FIIs de papel e tijolo acompanhados na mesma base fecharam entre −2,0% e −5,4% sobre 30/10 (CPTS11 −2,0%, KNIP11 −2,4%, XPML11 −2,7%, KNCR11 −3,2%, KNRI11 −3,2%, HGLG11 −3,3%, VGIR11 −3,9%, RECR11 −4,5%, RBRR11 −4,6%, HGCR11 −5,4%; conta nossa) · 30/10/2026 é sexta; 02/11/2026 (Finados) sem pregão; 03/11/2026 é terça (calendário calculado) · "quem compra até o fechamento da data-com tem direito, mesmo com a liquidação em D+2": **[não verificado]**: a regra operacional da B3 não foi localizada num documento oficial nesta revisão; é o que o caderno afirma ("quem tem a cota no fechamento desse dia") e o que o próprio aviso indica (a cota passa a negociar "ex" no pregão seguinte); conferir no manual de procedimentos da B3 antes de gravar · "a queda geral de 03/11 foi movimento de mercado, não só o provento": **[análise]** |
| Caso real | O provento de outubro de 2026 do MXRF11, do aviso ao extrato: data-com sexta, 30/10; R$ 0,095 por cota (cerca de 1,07% do preço de R$ 8,88); ex-data terça, 03/11 (segunda foi feriado); pagamento em 16/11 (aviso no Fundos.NET). E o que a ex-data mostrou: a conta dizia abrir perto de R$ 8,785; a cota abriu a R$ 8,85 e fechou a R$ 8,47, num dia em que todos os fundos grandes acompanhados caíram (B3, COTAHIST). Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 o §3 inteiro (95% semestral, art. 12, data-com, ex-data com a conta, pagamento, caso MXRF11, crença da véspera) e as perguntas Q11 e Q12 (P5 e P10 deste banco; na Q12, o imposto da venda fica como menção à aula 6.9, sem cobrança). Novos: o aviso estruturado lido campo por campo, a ex-data real do MXRF11 em 03/11/2026 e o efeito do feriado. A amortização no aviso é só apresentada (aula 6.7); a sustentabilidade da distribuição (resultado × distribuição) é só mencionada (módulo 7); escalonar datas de pagamento entre fundos é composição de carteira (módulo 17), só mencionada. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um extrato de corretora: "16/11 · rendimento MXRF11 · + R$ 95,00". Uma pergunta por cima: "de onde veio, por que nesse dia, e por que eu e não quem comprou ontem?".

**NARRAÇÃO:**
Um dia aparece no extrato: "rendimento, noventa e cinco reais". De onde veio esse dinheiro? Por que caiu nesse dia, e não em outro? E por que quem comprou a mesma cota na semana passada não recebeu? Esta aula mostra o caminho do dinheiro: da regra da lei até o seu extrato.

### 2. O conceito: a regra, as três datas e o aviso (≈ 2 min)

**TELA:** um funil. No topo: "Lei 8.668: distribuir no mínimo 95% do lucro em caixa, apurado por semestre (30/06 e 31/12)". No meio: "costume: pagar todo mês". Embaixo, uma linha do tempo com três marcos: "data-com: quem tem a cota no fechamento recebe" → "ex-data: primeiro pregão seguinte; quem compra a partir daí não recebe" → "data de pagamento: o dinheiro cai na conta da corretora". Ao lado, um documento: "aviso de rendimentos: valor por cota + as datas".

**NARRAÇÃO:**
Tudo começa numa regra da lei dos fundos imobiliários: o fundo tem de distribuir aos cotistas **no mínimo noventa e cinco por cento do lucro em caixa**, ou seja, do dinheiro que de fato entrou, apurado por **semestre**. A lei fala em semestre; pagar **todo mês** é um costume da maioria dos fundos, não uma obrigação. A lei também proíbe o fundo de **adiantar** renda futura aos cotistas.
O dinheiro distribuído se chama **provento**, ou rendimento, e é anunciado em reais **por cota**. Você recebe o valor por cota vezes o número das suas cotas, como viu no módulo de fundos.
Quem recebe é decidido por três datas.
A **data-com**, também chamada data-base: quem tem a cota no fechamento desse dia recebe o provento.
A **ex-data**: o primeiro pregão depois da data-com. Quem compra a partir daí **não** recebe aquele provento. Por isso a cota costuma abrir mais barata, mais ou menos no valor do provento. Isso **não é perda**: o dinheiro foi para quem tinha a cota na data-com.
E a **data de pagamento**: o dia em que o dinheiro cai na sua conta na corretora, em geral de alguns dias a duas semanas depois.
Tudo isso vem num documento: o **aviso de rendimentos**, que o fundo publica no Fundos.NET.

### 3. Exemplo real: um provento, do aviso ao extrato (≈ 1 min 25 s)

**TELA:** o aviso estruturado do MXRF11 no Fundos.NET, out/2026, com quatro campos destacados: "data-base: 30/10/2026 · valor do provento: R$ 0,095 · data de pagamento: 16/11/2026 · rendimento isento de IR: sim". Um calendário: "sex 30/10: data-com · sáb, dom · seg 02/11: feriado, sem pregão · ter 03/11: ex-data · seg 16/11: pagamento". Uma conta: "1.000 cotas × R$ 0,095 = R$ 95,00". Rodapé: "Fundos.NET, aviso id 1365016 · caso de estudo, não recomendação".

**NARRAÇÃO:**
Um caso real, de um fundo grande, o MXRF onze.
No dia trinta de outubro de 2026, o fundo publicou o aviso de rendimentos: nove centavos e meio por cota, data-base trinta de outubro, pagamento em dezesseis de novembro, rendimento isento.
Trinta de outubro era sexta-feira. Quem terminou a sexta com cotas recebe. A segunda-feira, dois de novembro, foi feriado, sem pregão. Então a ex-data foi a terça, três de novembro: quem comprou na terça já não tinha direito.
E, no dia dezesseis, quem tinha mil cotas recebeu mil vezes nove centavos e meio: noventa e cinco reais. É o extrato da abertura.
No mês seguinte, o mesmo caminho: data-base trinta de novembro, pagamento em catorze de dezembro.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "renda mensal, em dinheiro, sem vender nada". Do outro: "a cota 'perde' o provento na ex-data", "o valor pode mudar todo mês", "pagar todo mês é costume, não obrigação".

**NARRAÇÃO:**
O provento mensal é dinheiro na conta sem vender nada. Em troca, o valor não é fixo: o fundo distribui o que ganhou, e isso muda. Na ex-data, a cota deixa de carregar o provento. E o compromisso da lei é semestral: um fundo pode, em tese, mudar o ritmo dos pagamentos dentro do semestre.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "olhe o aviso, não o extrato: o aviso diz o valor, as datas e o que é rendimento".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: quando quiser saber quanto um fundo pagou, olhe o aviso, não o extrato. O extrato mostra o total que caiu; o aviso diz o valor por cota, as datas e o que é rendimento.

### 6. Aprofundando (≈ 5 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a regra dos 95% e o semestre", "A2 · o calendário, com feriado e liquidação", "A3 · a conta da ex-data, e o que aconteceu de verdade", "A4 · ler o aviso, campo por campo", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a lei manda distribuir, o costume é mensal, três datas decidem quem recebe e quando, e o aviso traz tudo. Agora, cinco partes: a regra da lei em detalhe, o calendário com feriados e liquidação, a conta da ex-data com o caso real, a leitura do aviso campo por campo, e as crenças erradas.

#### A1 — A regra dos 95% e o semestre

**TELA:** o art. 10, parágrafo único, da Lei 8.668: "no mínimo 95% dos lucros, apurados segundo o regime de caixa, com base em balanço ou balancete semestral encerrado em 30 de junho e 31 de dezembro". Um semestre "[exemplo]": "lucro em caixa no semestre: R$ 12 milhões → mínimo a distribuir: 95% = R$ 11,4 milhões". Seis barras mensais de provento, quase iguais, e uma caixa ao lado: "reserva: o que o fundo guardou para suavizar". Um aviso "art. 12, I: proibido adiantar renda futura".

**NARRAÇÃO:**
A regra completa: o fundo distribui no mínimo noventa e cinco por cento dos lucros apurados **pelo regime de caixa**, ou seja, contando o dinheiro que de fato entrou e saiu, num balanço de **semestre**, fechado em trinta de junho e trinta e um de dezembro.
Com números de exemplo: se o fundo teve doze milhões de lucro em caixa no semestre, precisa distribuir pelo menos onze milhões e quatrocentos mil, referentes àquele semestre.
Como a regra é semestral, o gestor pode **suavizar**: guarda um pouco nos meses bons, numa reserva, e usa nos meses fracos, para o provento mensal ficar parecido. Isso é legítimo. O sinal de alerta é outro: um fundo que distribui **mais** do que ganha, mês após mês, está gastando a reserva, e um corte tende a vir. Medir isso é assunto do módulo sete.
E a lei proíbe adiantar renda futura: o fundo não pode pagar hoje um aluguel que ainda não recebeu.

#### A2 — O calendário, com feriado e liquidação

**TELA:** três calendários. "Data-com quinta → ex-data sexta". "Data-com sexta → ex-data segunda (ou terça, se segunda for feriado: o caso de 02/11/2026)". "Compra na data-com: a ordem fecha no pregão da data-com; a liquidação é em D+2, mas o direito segue o dia do negócio [não verificado: conferir regra da B3]". Uma faixa: "data de pagamento: alguns dias a ~2 semanas depois; cai na conta da corretora (aula 4.2)".

**NARRAÇÃO:**
Três detalhes de calendário.
Primeiro: a ex-data é o primeiro **pregão** depois da data-com, não o dia seguinte no calendário. Data-com na sexta, ex-data na segunda; se a segunda for feriado, como no caso real, na terça.
Segundo: a liquidação. Você aprendeu que uma compra na bolsa só liquida dois dias úteis depois. Mesmo assim, o entendimento usado no mercado é que quem **compra até o fechamento da data-com** tem direito ao provento, porque o direito segue o dia do negócio, e a cota passa a negociar "ex" no pregão seguinte. Essa regra operacional da B3 não foi localizada num documento oficial nesta versão da aula; confira no seu caso pelo aviso e pela corretora antes de contar com isso.
Terceiro: o pagamento cai na sua conta da corretora, a conta financeira que você viu no módulo quatro, e de lá você transfere para o banco se quiser.

#### A3 — A conta da ex-data, e o que aconteceu de verdade

**TELA:** a conta do caderno: "fechou na data-com a R$ 50,00 · provento R$ 0,40 → abertura esperada na ex-data ≈ R$ 49,60". Depois, o caso real, B3: "MXRF11 · fechamento 30/10: R$ 8,88 · provento R$ 0,095 → esperado ≈ R$ 8,785 · abertura 03/11: R$ 8,85 · fechamento 03/11: R$ 8,47 (−4,62%)". Uma tabela ao lado, "03/11/2026, fechamento sobre 30/10": "dez fundos grandes de papel e tijolo: entre −2,0% e −5,4%". Etiqueta "[análise]": "a conta é o ponto de partida; o mercado se mexe junto".

**NARRAÇÃO:**
A conta: o preço esperado na abertura da ex-data é, mais ou menos, o fechamento da data-com menos o provento por cota. Um fundo que fechou a cinquenta reais, com provento de quarenta centavos, deve abrir perto de quarenta e nove e sessenta.
Agora o caso real. O MXRF onze fechou a sexta, trinta de outubro, a oito e oitenta e oito. Menos o provento de nove centavos e meio: a conta diz oito vírgula setenta e oito e meio. Na terça, ex-data, a cota **abriu** a oito e oitenta e cinco, e **fechou** a oito e quarenta e sete: quatro vírgula seis por cento abaixo da sexta.
O provento explica só um pedaço disso, cerca de um por cento. O resto foi o mercado: nesse pregão, dez outros fundos grandes, de papel e de tijolo, fecharam entre dois e cinco vírgula quatro por cento abaixo da sexta. Raciocínio nosso: quando todos caem juntos, a causa é algo que afeta todos, não o provento de um fundo.
A lição: a conta da ex-data diz onde a cota **partiria** se nada mais acontecesse. No mundo real, o preço também se move com o dia. E, para quem tinha a cota, o provento continua garantido: ele foi anunciado e vai cair na conta.

#### A4 — Ler o aviso, campo por campo

**TELA:** o Fundos.NET, filtro "Categoria: Aviso aos Cotistas - Estruturado · Tipo: Rendimentos e Amortizações". O aviso do MXRF11 aberto, com os campos numerados: "1 · código de negociação: MXRF11"; "2 · data-base (= data-com): 2026-10-30"; "3 · valor do provento por cota: 0,095"; "4 · data de pagamento: 2026-11-16"; "5 · período de referência: Outubro-2026"; "6 · rendimento isento de IR: Sim". Um bloco apagado embaixo: "amortização (quando houver): aula 6.7". Uma etiqueta: "ex-data não vem no aviso: é o pregão seguinte à data-base".

**NARRAÇÃO:**
No Fundos.NET, os avisos de provento ficam na categoria "Aviso aos Cotistas, Estruturado", tipo "Rendimentos e Amortizações". Estruturado quer dizer que todo fundo preenche os mesmos campos. Leia seis.
O **código de negociação**, para conferir que é o fundo certo.
A **data-base**: é a data-com.
O **valor do provento**, em reais por cota.
A **data de pagamento**.
O **período de referência**: o mês de resultado a que o provento se refere, que não é o mês em que você recebe.
E se o rendimento é **isento** de imposto de renda para a pessoa física; as condições dessa isenção têm aula própria.
Dois cuidados. A ex-data não vem escrita no aviso: você a deriva, é o pregão seguinte à data-base. E o aviso pode ter um segundo bloco, de **amortização**, que não é renda; é a próxima aula. Se houver duas versões do mesmo aviso, vale a mais nova, como você viu ao aprender a usar o Fundos.NET.

#### A5 — As crenças erradas

**TELA:** três frases que ganham ✗. "Compro na véspera da data-com, recebo o provento e vendo no dia seguinte com lucro." "Na ex-data eu perdi dinheiro." "O fundo é obrigado a pagar todo mês." Ao lado, uma menção: "escalonar datas de pagamento entre fundos = assunto de carteira, módulo 17".

**NARRAÇÃO:**
Três crenças erradas.
"Compro na véspera da data-com, recebo o provento e vendo no dia seguinte com lucro." Na ex-data, a cota tende a cair mais ou menos o valor do provento: o que entra de um lado sai do outro. E o preço do dia pode ir para qualquer lado, como no caso real. Não há dinheiro de graça. E, se houver lucro na venda, há imposto, assunto de uma aula deste módulo.
"Na ex-data eu perdi dinheiro." Se você tinha a cota na data-com, a queda da ex-data é o provento saindo da cota e indo para a sua conta. O seu patrimônio, cota mais provento a receber, ficou parecido.
"O fundo é obrigado a pagar todo mês." A lei manda distribuir por semestre. Pagar todo mês é costume. Por isso, o valor de cada mês pode mudar.
Uma última nota: há quem combine fundos que pagam em semanas diferentes, para receber ao longo do mês. Isso é uma decisão de carteira, assunto do último módulo do curso.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: ler um aviso. Depois, o aprofundamento: o calendário e a conta da ex-data.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Leia este aviso de rendimentos [cole o texto do aviso] e me diga: data-com, valor por cota, data de pagamento e se é isento. Quanto recebo com 640 cotas? Cite o campo de cada dado." A resposta aparece. Marcas: "data-base = data-com ✓"; "640 × valor por cota ✓"; "chamou a data de pagamento de data-com ✗"; "somou um campo de amortização ao rendimento ✗". Lista "confira": "1 · cada dado com o campo"; "2 · a conta"; "3 · rendimento e amortização separados".

**NARRAÇÃO:**
Cole o texto do aviso e peça os quatro dados, com o campo de cada um, e quanto você recebe.
Confira três pontos. Cada dado tem de vir com o campo de onde saiu: a IA às vezes troca a data-base pela data de pagamento. A conta é o valor por cota vezes as suas cotas; refaça. E, se o aviso tiver amortização, ela não pode ser somada ao rendimento.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Data-com: sexta-feira, 20/11/2026 (Consciência Negra, sem pregão na B3?). Qual é a ex-data?" Confira: "a IA checou se 20/11 tem pregão e qual é o próximo pregão ✓; respondeu 'sábado' ou 'dia seguinte' sem olhar pregão ✗; afirmou o feriado sem fonte ✗ → confira no calendário de pregões da B3". "2 · A cota fechou a R$ 112,40 na data-com, provento de R$ 0,98. Qual o preço esperado na ex-data? Se ela fechar a R$ 109,00, o fundo 'perdeu' quanto por causa do provento?" Confira: "≈ R$ 111,42 ✓; do recuo total de R$ 3,40, só ≈ R$ 0,98 é provento, o resto é mercado ✓".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, o calendário: dê uma data-com numa sexta perto de um feriado e peça a ex-data. Confira se a IA procurou o próximo **pregão**, e não o próximo dia; e, se ela afirmar que um dia é feriado, confira no calendário de pregões da B3. IA erra feriado com frequência.
Segundo, a conta da ex-data e a separação do que foi provento e do que foi mercado. Refaça: fechamento menos provento. Se a cota caiu mais que o provento, a diferença é o mercado do dia, não o provento.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "6.7 · rendimento × amortização".

**NARRAÇÃO:**
Resumindo: a lei manda o fundo distribuir no mínimo noventa e cinco por cento do lucro em caixa por semestre, e o costume é pagar todo mês; quem tem a cota no fechamento da data-com recebe, a cota abre "ex" no pregão seguinte, mais barata mais ou menos no valor do provento, e o dinheiro cai na data de pagamento; tudo está no aviso de rendimentos.
Na próxima aula, o segundo bloco do aviso: a amortização, que cai na conta junto, mas não é renda.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. O aviso diz: data-base quinta-feira, 14/01; provento de R$ 0,72; pagamento em 25/01. Você compra na sexta, 15/01. Recebe? E se tivesse comprado na quinta, 14/01, até o fechamento? *(→ §2, A2)*
2. Uma cota fechou a R$ 64,30 na data-com, com provento de R$ 0,55. No dia seguinte, abriu a R$ 63,80 e fechou a R$ 62,10. Quanto da queda o provento explica? *(→ A3)*
3. Um fundo pagou R$ 1,00 por cota em janeiro e R$ 0,80 em fevereiro. Um amigo diz que o fundo descumpriu a lei. Está certo? *(→ A1, A5)*

<details><summary>Respostas</summary>

1. Comprando na sexta (ex-data), não recebe. Comprando até o fechamento da quinta (data-com), recebe em 25/01 (o direito segue o dia do negócio; regra a conferir com a B3, A2). (§2, A2)
2. Esperado ≈ 64,30 − 0,55 = R$ 63,75. A queda até o fechamento foi de R$ 2,20; o provento explica ≈ R$ 0,55; ≈ R$ 1,65 foi o mercado do dia. (A3)
3. Não necessariamente: a lei exige distribuir no mínimo 95% do lucro em caixa por semestre; o valor mensal pode variar. (A1, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha um fundo imobiliário do IFIX (caso de estudo, não recomendação). No Fundos.NET (aula 5.7 A3), filtre a categoria "Aviso aos Cotistas - Estruturado" e abra o aviso de rendimentos mais recente (A4).
2. Anote os seis campos: código, data-base, valor, pagamento, período de referência, isenção (A4). Tem bloco de amortização? Só anote; a próxima aula ensina a ler.
3. Derive a ex-data: o pregão seguinte à data-base (A2).
4. Pegue o fechamento da cota na data-com (aula 4.3) e calcule o preço esperado na ex-data (A3). Depois, compare com o preço de abertura e de fechamento da ex-data. Quanto foi provento e quanto foi mercado?
5. Calcule quanto receberia com 250 cotas (§2).

## Frase-resumo

> **A lei manda o fundo distribuir no mínimo 95% do lucro em caixa por semestre, e o costume é pagar todo mês; quem tem a cota no fechamento da data-com recebe, a cota abre "ex" no pregão seguinte, mais barata mais ou menos no valor do provento, e o dinheiro cai na data de pagamento; tudo está no aviso de rendimentos.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Provento (rendimento) | o dinheiro que o fundo distribui aos cotistas, em reais por cota |
| Regra dos 95% | distribuir no mínimo 95% do lucro em caixa, apurado por semestre (Lei 8.668, art. 10) |
| Regime de caixa | contar o dinheiro que de fato entrou e saiu, não o que foi só contratado |
| Suavizar | guardar parte nos meses bons para manter o provento parecido nos meses fracos |
| Data-com (data-base) | quem tem a cota no fechamento desse dia recebe o provento |
| Ex-data | o primeiro pregão depois da data-com; quem compra a partir dele não recebe |
| Data de pagamento | o dia em que o provento cai na conta da corretora |
| Período de referência | o mês de resultado a que o provento se refere |
| Aviso de rendimentos | o documento do Fundos.NET com o valor e as datas do provento ("Aviso aos Cotistas - Estruturado", tipo "Rendimentos e Amortizações") |
