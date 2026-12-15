# Aula 2.5 — Liquidez, risco e rentabilidade

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · Risco × retorno e o sistema financeiro |
| Duração-alvo | ~10,2 min de narração (≈ 1781 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno define liquidez (em quanto tempo e a que preço), risco (chance de perda) e rentabilidade (prometida × realizada; bruta × líquida; nominal × real), posiciona um investimento no triângulo lendo a tela da oferta, explica por que nenhum investimento sério tem os três no máximo, usa isso para desconfiar de promessas, e compara a poupança com o CDB pelo triângulo, com números do último ano. |
| Pré-requisito | Aulas 0.4 (a reserva e suas três qualidades, → aula 0.4 §2, A2) e 2.3 (o CDI como régua, → aula 2.3 A4); usa a taxa real (→ aula 1.4 A1) e juros sobem, preço cai (→ aula 2.4 §3) |
| Fontes (internas, não narradas) | **BCB, *Caderno de Educação Financeira – Gestão de Finanças Pessoais*, versão 2026, 2ª ed. revisada**, módulo 5, item 5.3 "Componentes do investimento", pp. 60–61, https://www.bcb.gov.br/content/cidadaniafinanceira/documentos_cidadania/Cuidando_do_seu_dinheiro_Gestao_de_Financas_Pessoais/caderno_cidadania_financeira.pdf (lido 2026-12-15): "as três características dos investimentos: liquidez, risco (oposto de segurança) e rentabilidade"; liquidez = "capacidade de… ser convertido em dinheiro vivo, a um valor justo"; prazos D+1, D+5; imóveis e obras de arte de baixa liquidez; risco = "probabilidade de ocorrência de perdas"; poupança e Tesouro Direto (levado ao vencimento) como menor risco; ações, maior; "o que ganhamos em segurança perdemos em rentabilidade e vice-versa"; "desconfie de rentabilidades milagrosas"; "rentabilidade passada não é garantia de rentabilidade futura"; "Liquidez alta, risco baixo… e alta rentabilidade nunca estão juntas em um investimento de verdade… Se você vir essa promessa, desconfie!"; reserva em "alta liquidez e baixo risco" · Caderno `M3-renda-fixa-e-tesouro.md` §7.4 (liquidez: "em quanto tempo e a que preço"; Tesouro Selic no dia sem perda; prefixado no dia a preço de mercado; CDB de liquidez diária; carência; crença "taxa maior é sempre melhor") e §3 (Tesouro Selic: Selic + 0,11%) · aula 0.4 A2 (poupança: TR + 0,5% ao mês com a Selic acima de 8,5%, aniversário, FGC; CDB de liquidez diária; Tesouro Selic; Lei 8.177/1991 art. 12 com a Lei 12.703/2012) e A3 (CDB 100% do CDI por 1 ano: 11,26% líquido, IR de 17,5%) · aula 2.4 §3 (Prefixado 2031 −10,0% em 26/10/2026) · **poupança, rendimento por data de aniversário**, BCB/SGS série 195, https://api.bcb.gov.br/dados/serie/bcdata.sgs.195/dados?formato=json&dataInicial=01/11/2025&dataFinal=15/12/2026 (lido 2026-12-15): aniversário no dia 1, de 01/12/2025 a 01/11/2026, 12 meses compostos = **8,25%** [conta nossa] · CDI 12 meses dez/2025–nov/2026 = 14,14% (aula 2.3 §3); × (1 − 17,5%) = 11,67% [conta nossa]; taxas reais com IPCA 12m 4,82% [conta nossa] · **isenção de IR da poupança da pessoa física**: Lei 8.981/1995, art. 68, III, https://www.planalto.gov.br/ccivil_03/leis/l8981.htm (lido 2026-12-15). O Planalto anota o art. 68 com "Vide Medida Provisória nº 1.303, de 2025 · Produção de efeitos · Vigência encerrada". Conferido: a MP 1.303/2025 revogaria os arts. 65 a 82 da Lei 8.981 (art. 74, XXXII) com efeito a partir de 1º/01/2026 (art. 75, I) e mantinha a isenção da poupança no seu art. 11, https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/mpv/mpv1303.htm (lido 2026-12-15); mas a MP **perdeu a eficácia em 08/10/2025** sem ser votada (Câmara retirou de pauta, 251 × 193; Agência Brasil, 08/10/2025, https://agenciabrasil.ebc.com.br/politica/noticia/2025-10/camara-aprova-retirada-da-mp-do-iof-da-pauta-texto-caduca; Congresso Nacional, situação "sem eficácia", https://www.congressonacional.leg.br/materias/medidas-provisorias/-/mpv/169059, lidos 2026-12-15). A revogação nunca chegou a produzir efeito: **a isenção do art. 68, III, segue valendo**; a nota "vigência encerrada" refere-se à MP · Res. CVM 175, art. 59 (rentabilidade passada; lido para a aula 2.1) · caso Master (aula 0.4 §3) |
| Caso real | Doze meses de dez/2025 a nov/2026, com números do Banco Central: a poupança (aniversário no dia 1) rendeu 8,25%, isenta; o CDI, 14,14%, que viram ~11,67% num CDB de 100% do CDI depois do IR. Ganho real: 3,27% e 6,53%. As duas com liquidez no dia e risco baixo; a diferença está na rentabilidade. E o Prefixado 2031: liquidez diária, mas −10% num dia (aula 2.4). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, "a escrever (BCB)" na GRADE. Base: Caderno de Educação Financeira do BCB (2026). Traz o §7.4 do caderno M3 (liquidez: tempo e preço) na versão geral; a aplicação a CDB/LCI/LCA fica na 3.9. Crença "a poupança é o porto seguro" (GRADE L1, [análise]) atacada com os números de 12 meses. Os tipos de risco ficam para a 2.6. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um anúncio de rede social: "Resgate quando quiser! Zero risco! 3% ao mês!". Os três selos brilham. Depois, o anúncio racha. Legenda: "o Banco Central diz: desconfie".

**NARRAÇÃO:**
"Resgate quando quiser, risco zero, três por cento ao mês." Parece o investimento perfeito. O Banco Central, no material de educação financeira dele, tem uma frase só para esse tipo de anúncio: essas três coisas juntas nunca existem num investimento de verdade. Esta aula explica por quê, e como usar esse triângulo para avaliar qualquer aplicação.

### 2. O conceito: o triângulo (≈ 1 min 40 s)

**TELA:** um triângulo com três vértices: "LIQUIDEZ · virar dinheiro rápido e a preço justo", "RISCO · chance de perda (o oposto da segurança)", "RENTABILIDADE · quanto rende". Um ponto tenta ir aos três cantos ao mesmo tempo e não consegue. Rodapé: "BCB, Caderno de Educação Financeira, 2026, módulo 5".

**NARRAÇÃO:**
Todo investimento tem três características, e o Banco Central as apresenta assim.
**Liquidez** é a capacidade de virar dinheiro na mão, rápido e a um preço justo. O dinheiro na conta é o mais líquido que existe. Um imóvel pode levar meses para ser vendido: tem pouca liquidez.
**Risco** é a chance de perder dinheiro. O contrário dele é a segurança.
**Rentabilidade** é quanto o investimento rende.
E a regra: essas três coisas brigam entre si. O que se ganha em segurança se perde em rentabilidade, e vice-versa. Quem quer resgatar a qualquer hora, sem perda, paga com rendimento menor. Quem quer rendimento maior, aceita mais risco, ou deixa o dinheiro preso por mais tempo, ou as duas coisas.
Por isso o triângulo é um teste. Todo investimento real fica perto de, no máximo, dois cantos. Se alguém promete os três no máximo, o Banco Central é direto: desconfie.
Você já usou esse triângulo sem o nome, na aula de reserva de emergência: primeiro liquidez, depois baixo risco, e só então rendimento. A reserva escolhe dois cantos e abre mão do terceiro de propósito.

### 3. Exemplo real: poupança e CDB, doze meses (≈ 1 min 25 s)

**TELA:** uma tabela "dez/2025 a nov/2026 (Banco Central)": "Poupança (aniversário dia 1): 8,25% · isenta de IR · ganho real 3,27%"; "CDB 100% do CDI, liquidez diária: CDI 14,14% → ~11,67% depois de 17,5% de IR · ganho real 6,53%". Duas colunas a mais, iguais nas duas linhas: "liquidez: no dia" e "risco: baixo (FGC até o limite)". Depois, uma terceira linha: "Tesouro Prefixado 2031: liquidez diária, mas a preço de mercado: −10% em 26/10/2026 (aula 2.4)".

**NARRAÇÃO:**
Um caso com números oficiais, de dezembro de 2025 a novembro de 2026.
A poupança, para quem tem o aniversário no dia primeiro, rendeu oito vírgula vinte e cinco por cento em doze meses, sem imposto de renda. Tirando a inflação de quatro vírgula oitenta e dois, o ganho real foi de três vírgula vinte e sete.
Um CDB de cem por cento do CDI, de liquidez diária, de um banco sólido, rendeu o CDI: catorze vírgula catorze por cento. Depois do imposto de dezessete e meio por cento, que vale para um ano, sobraram cerca de onze vírgula sessenta e sete. Ganho real de seis vírgula cinquenta e três.
Os dois têm liquidez no dia e risco baixo, com a garantia do FGC até o limite. A diferença está no terceiro canto: o CDB rendeu quase o dobro em ganho real. O preço é pequeno: escolher um banco sólido e pagar o imposto.
E um terceiro investimento, para mostrar que liquidez tem duas metades. O Tesouro Prefixado 2031 pode ser vendido em qualquer dia útil. Mas, no fim de semana da eleição, quem vendeu recebeu dez por cento menos. Liquidez no tempo, sim; no preço, não.

### 4. O que você abre mão (≈ 30 s)

**TELA:** o triângulo com três pontos marcados: "reserva de emergência: liquidez + segurança, abre mão de rentabilidade"; "título longo levado ao vencimento: segurança + rentabilidade, abre mão de liquidez a preço justo"; "ação, cota de fundo imobiliário: busca rentabilidade, aceita risco e oscilação de preço".

**NARRAÇÃO:**
Escolher um investimento é escolher de qual canto abrir mão. A reserva de emergência abre mão de rentabilidade. Um título longo, levado até o fim, abre mão de liquidez a preço justo. Uma ação ou um fundo imobiliário buscam rentabilidade e aceitam risco e balanço de preço.
Não existe escolha errada em si. Existe escolha errada para o objetivo, como pôr a reserva onde o preço balança, ou o dinheiro de daqui a vinte anos onde ele quase não rende.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes da taxa, escreva: de qual canto eu posso abrir mão com este dinheiro?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de olhar a taxa, decida de qual canto do triângulo aquele dinheiro pode abrir mão. A reserva não abre mão de liquidez. O dinheiro de daqui a vinte anos pode abrir mão dela. Decidido isso, metade das ofertas some.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · liquidez: tempo e preço", "A2 · risco: a chance de perder", "A3 · rentabilidade: prometida, líquida e real", "A4 · ler o triângulo na tela da oferta", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: liquidez, risco e rentabilidade brigam entre si, e nenhum investimento sério tem os três no máximo. Agora, cinco partes: as duas metades da liquidez, o que é risco de verdade, as camadas da rentabilidade, como ler o triângulo na tela de uma oferta, e as crenças erradas.

#### A1 — Liquidez: tempo e preço

**TELA:** dois mostradores: "tempo: quando o dinheiro cai na conta?" e "preço: quanto eu recebo?". Exemplos em fila: "conta e poupança: na hora, valor cheio (poupança perde o rendimento do mês se sair antes do aniversário)"; "CDB de liquidez diária: no dia, valor aplicado + rendimento"; "Tesouro Selic: pedido até 13h em dia útil cai no mesmo dia, quase sem perda"; "Tesouro Prefixado: no dia, a preço de mercado"; "fundo com resgate em D+5: 5 dias úteis"; "CDB com carência ou só no vencimento: preso até a data"; "imóvel: meses, e o preço depende de quem compra". Rodapé: "D+N = N dias úteis depois do pedido (BCB)".

**NARRAÇÃO:**
Liquidez tem duas perguntas. Em quanto tempo o dinheiro volta? E a que preço?
Para o tempo, o mercado usa uma notação: **D mais um número**. D mais zero é no mesmo dia; D mais um, no dia útil seguinte; D mais cinco, cinco dias úteis depois do pedido. O Banco Central usa esse exemplo no material dele.
Para o preço, a pergunta é: vou receber o valor justo, ou o que alguém quiser pagar naquele dia?
Com as duas perguntas, os investimentos se separam. A poupança e o CDB de liquidez diária devolvem no dia, pelo valor aplicado mais o rendimento; a poupança tem o detalhe do aniversário, que você viu na aula de reserva. O Tesouro Selic, pedido até a uma da tarde de um dia útil, cai no mesmo dia, praticamente sem perda. O Tesouro Prefixado também cai no dia, mas pelo preço de mercado, que pode estar abaixo do que você pagou. Um CDB com carência, ou que só paga no vencimento, prende o dinheiro até a data. E um imóvel pode levar meses, e o preço depende de quem aparecer.
Então, "tem liquidez diária" é só meia resposta. Complete sempre: a que preço?

#### A2 — Risco: a chance de perder

**TELA:** uma régua de risco, do mais baixo ao mais alto, com a etiqueta "em geral": "Tesouro Direto levado ao vencimento · poupança e CDB de banco sólido, até o limite do FGC" → "títulos longos vendidos antes do vencimento" → "fundos imobiliários, ações". Uma nota: "o risco é de perder; a oscilação é o sobe e desce (aula 2.7)". Rodapé: "ordem geral do BCB, Caderno de Educação Financeira".

**NARRAÇÃO:**
Risco, em investimento, é a probabilidade de perder dinheiro. Quanto maior o risco, maior a chance de você terminar com menos do que aplicou, ou com menos do que esperava.
O Banco Central dá a ordem geral. Entre os de menor risco estão a poupança e os títulos do Tesouro Direto, desde que você fique com o título até o vencimento. Repare no "desde que": vender antes é aceitar o preço do dia. As ações, em geral, têm mais risco.
Risco não é uma coisa só. Há o risco de o devedor não pagar, o de o preço cair quando você precisa vender, o de não achar comprador, o de a inflação comer o rendimento, e o de pôr tudo num lugar só. Cada um tem nome, e a próxima aula dá um exemplo real de cada.

#### A3 — Rentabilidade: prometida, líquida e real

**TELA:** uma escada de três degraus, com o CDB de 100% do CDI dos doze meses: "1 · prometida / bruta: 14,14%"; "2 · líquida de IR: ~11,67%"; "3 · real (descontada a inflação de 4,82%): 6,53%". Ao lado, a poupança: "bruta = líquida (isenta): 8,25% → real 3,27%". Uma etiqueta: "rentabilidade passada não é garantia de rentabilidade futura (BCB; Res. CVM 175)". Rodapé pequeno: "isenção de IR da poupança: Lei 8.981/1995, art. 68, III, em vigor (a MP 1.303/2025, que mexeria no artigo, perdeu a eficácia)".

**NARRAÇÃO:**
Rentabilidade também tem camadas, e você já conhece todas.
A primeira é a **prometida**, ou bruta: o que a oferta diz. Cem por cento do CDI, por exemplo, que em doze meses deu catorze vírgula catorze.
A segunda é a **líquida**: o que sobra depois do imposto. Para o CDB de um ano, cerca de onze vírgula sessenta e sete. A poupança da pessoa física é isenta de imposto de renda, então para ela a bruta e a líquida são iguais: oito vírgula vinte e cinco.
A terceira é a **real**: a líquida descontada da inflação, com a fórmula da aula de taxa real. Seis vírgula cinquenta e três para o CDB, três vírgula vinte e sete para a poupança.
E há uma diferença de tempo. Rentabilidade prometida é sobre o futuro, e pode se cumprir ou não. Rentabilidade passada é o que já aconteceu, e não garante nada sobre o futuro: o Banco Central escreve isso, e a CVM obriga os fundos a escreverem. Investimentos mais seguros prometem menos, e quase sempre cumprem. Quanto maior a promessa, maior a chance de não se cumprir.

#### A4 — Ler o triângulo na tela da oferta

**TELA:** uma tela de oferta de CDB inventada, marcada "[exemplo]", com campos destacados por cor. Liquidez (azul): "liquidez: no vencimento"; "vencimento: 15/12/2029"; "carência: —". Risco (vermelho): "emissor: Banco Gama S.A."; "garantia: FGC". Rentabilidade (verde): "taxa: 118% do CDI"; "IR: tabela regressiva". Ao lado, uma ficha de três linhas preenchida: "liquidez: baixa, preso 3 anos"; "risco: crédito do Banco Gama, FGC até o limite (aula 2.8)"; "rentabilidade: 118% do CDI bruto; comparar com outras ofertas do mesmo prazo (aula 2.3 A4)".

**NARRAÇÃO:**
Como pôr um investimento no triângulo, na prática? Abra a tela da oferta, no aplicativo do banco ou da corretora, e procure três grupos de campos.
Para a **liquidez**: o campo "liquidez" ou "resgate", que diz se é diária ou só no vencimento; a data de vencimento; e a carência, se houver.
Para o **risco**: o nome do emissor, quem deve o dinheiro, e a garantia, como o FGC.
Para a **rentabilidade**: a taxa, em percentual do CDI, prefixada ou inflação mais um número, e a regra do imposto.
Com isso, escreva três linhas, uma para cada canto. Na tela do exemplo, um CDB inventado: liquidez baixa, o dinheiro fica preso três anos; risco de crédito do banco emissor, com o FGC até o limite; rentabilidade de cento e dezoito por cento do CDI. Agora a pergunta do triângulo: se ele paga bem mais que outras ofertas do mesmo prazo, de qual canto veio a diferença? Quase sempre, do risco ou da liquidez.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗: "a poupança é o porto seguro", "liquidez diária = nunca perco", "paga todo mês = tem liquidez", "existe investimento com os três no máximo". Ao lado da primeira, os números: "12 meses: poupança 3,27% real × CDB 100% do CDI 6,53% real".

**NARRAÇÃO:**
Quatro crenças erradas.
"A poupança é o porto seguro." Ela é segura e líquida, sim. Mas porto seguro não é só não perder: é também não ficar para trás. Nos últimos doze meses, a poupança deu metade do ganho real de um CDB igualmente seguro e líquido. Segura, sim; a melhor, não necessariamente. Isso é análise nossa, com os números do Banco Central.
"Liquidez diária quer dizer que nunca perco." O Tesouro Prefixado tem liquidez diária e caiu dez por cento num dia. Liquidez é tempo e preço.
"Se paga todo mês, tem liquidez." Pagar renda todo mês não é devolver o dinheiro aplicado. Você viu isso na aula de objetivos, com o fundo imobiliário: a cota sobe e desce e pode estar em queda no dia em que você precisa.
"Existe investimento com os três no máximo." Só em anúncio. É a marca mais comum dos golpes, que têm um módulo próprio mais adiante.

### 7. Com a IA (≈ 1 min 35 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Explique liquidez, risco e rentabilidade e por que nenhum investimento tem os três no máximo. Depois classifique, sem recomendar nada: poupança, CDB de liquidez diária de banco sólido e Tesouro Prefixado 2031." Um cartão "a IA devolveu" (exemplo): "Poupança: líquida e segura, rende pouco. CDB de liquidez diária: líquido e seguro, com FGC, rende mais. Tesouro Prefixado: liquidez diária e sem risco, porque é do governo." Um cartão "confira": "o triângulo ✓"; "poupança e CDB ✓"; "Prefixado 'sem risco' ✗: liquidez no tempo, não no preço (−10% no dia da eleição)".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Peça que a IA explique liquidez, risco e rentabilidade, por que nenhum investimento tem os três no máximo, e que classifique, sem recomendar nada, a poupança, um CDB de liquidez diária de banco sólido e o Tesouro Prefixado 2031.
Uma resposta típica acerta o triângulo e as duas primeiras: seguras e líquidas, com rendimentos diferentes. Confira com a seção dois: certo.
Mas, no Prefixado, ela escreve "liquidez diária e sem risco, porque é do governo". Ela chamou de líquido algo que só devolve rápido, sem falar do preço. Liquidez é virar dinheiro rápido e a um preço justo, e o Prefixado, vendido no dia da eleição, devolveu dez por cento menos.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Campos da tela de uma oferta (exemplo inventado): emissor Banco Y · CDB · 118% do CDI · vencimento em 3 anos · resgate: só no vencimento · FGC até R$ 250 mil · IR regressivo. Escreva as três linhas do triângulo e compare com um investimento isento de IR que paga 92% do CDI." Resposta de exemplo: "Liquidez: boa. Risco: baixo, tem FGC. Rentabilidade: 118% do CDI contra 92% do isento: o CDB rende mais." Marcas: "liquidez 'boa' ✗: o resgate é só no vencimento, preso 3 anos"; "bruto contra isento ✗: líquido com líquido"; "faltou a pergunta: de qual canto vem a taxa alta?".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A três e A quatro: dê à IA os campos da tela de uma oferta, não o nome do produto, e peça as três linhas do triângulo e a comparação com um investimento isento de imposto. O exemplo é inventado: um CDB do Banco Y, a cento e dezoito por cento do CDI, que só paga no vencimento, em três anos.
Os erros típicos deste nível. Ela diz "liquidez boa", ignorando o campo de resgate escondido no fim da tela: o dinheiro fica preso três anos, como numa carência.
Ela compara a rentabilidade bruta do CDB com a do isento. Compare líquido com líquido, e depois real com real.
E ela não faz a pergunta do triângulo: se ele paga bem mais que as outras ofertas do mesmo prazo, de qual canto veio a diferença? Quase sempre, do risco do emissor ou da liquidez.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: todo investimento tem liquidez, risco e rentabilidade, e os três brigam entre si. Liquidez é tempo e preço; risco é a chance de perder; rentabilidade tem a prometida, a líquida e a real. Quem promete os três no máximo merece desconfiança.
Na próxima aula, o canto do risco, aberto em cinco: mercado, crédito, liquidez, inflação e concentração.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma oferta: "LCI, 95% do CDI, isenta, carência de 1 ano, depois liquidez diária, emissor banco médio, FGC". Escreva as três linhas do triângulo. *(→ A4)*
2. Num ano, a poupança rendeu 7,0% e um CDB de 100% do CDI rendeu 12,0% bruto, com IR de 17,5%; a inflação foi de 4,0%. Qual o ganho real de cada um? *(→ §3, A3)*
3. Você vai precisar de um dinheiro em 2 meses e acha um título com liquidez diária e taxa ótima, mas é um prefixado de 8 anos. O que falta perguntar? *(→ A1, §4)*

<details><summary>Respostas</summary>

1. Liquidez: presa 1 ano (carência), depois diária. Risco: crédito do banco médio, FGC até o limite. Rentabilidade: 95% do CDI isento (comparar com o CDI líquido, aula 2.3 A4). (A4)
2. Poupança: 1,07 ÷ 1,04 − 1 ≈ **2,88%**. CDB: 12% × 0,825 = 9,9% líquido; 1,099 ÷ 1,04 − 1 ≈ **5,67%**. (§3, A3)
3. A que preço: liquidez diária num prefixado longo é a preço de mercado; se os juros subirem, você vende com perda (caso de 26/10/2026: −10%). Para 2 meses, a liquidez precisa ser no tempo e no preço. (A1, §4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Abra no aplicativo do seu banco ou corretora duas ofertas de renda fixa diferentes (sem aplicar e sem anotar valores seus). Para cada uma, escreva as três linhas do triângulo, campo por campo (A4).
2. Para cada uma, diga de qual canto vem a diferença de taxa (A4, §4).
3. Se você tiver uma reserva (aula 0.4), escreva em que canto ela está e se a liquidez é no tempo e no preço (A1).

## Frase-resumo

> **Liquidez (tempo e preço), risco (chance de perder) e rentabilidade (prometida, líquida, real) brigam entre si: nenhum investimento sério tem os três no máximo. Escolher é decidir de qual canto abrir mão.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Liquidez | capacidade de virar dinheiro rápido e a preço justo: tempo e preço |
| D+N | o dinheiro cai N dias úteis depois do pedido de resgate |
| Carência | prazo em que não se pode resgatar |
| Risco | probabilidade de perder dinheiro; o contrário da segurança |
| Rentabilidade | quanto o investimento rende |
| Rentabilidade prometida (bruta) | o que a oferta diz, antes do imposto |
| Rentabilidade líquida | o que sobra depois do imposto |
| Rentabilidade real | a líquida descontada da inflação |
| Emissor | quem deve o dinheiro |
| Triângulo do investimento | liquidez, risco e rentabilidade: nenhum investimento tem os três no máximo |
