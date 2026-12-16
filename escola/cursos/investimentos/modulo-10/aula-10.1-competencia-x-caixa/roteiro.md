# Aula 10.1 — Competência × caixa

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Contabilidade para investidor |
| Duração-alvo | ~8,8 min de narração (≈ 1547 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica por que lucro e dinheiro no caixa são coisas diferentes (regime de competência × regime de caixa), aponta os quatro descompassos que separam os dois (venda a prazo, compra a prazo e estoque, investimento e depreciação, adiantamento de clientes), monta à mão o lucro e o caixa de um mês de uma empresa pequena, diz quando uma receita é reconhecida (entrega ou controle; ao longo do tempo em contratos longos) e lê, numa empresa real, a distância entre lucro e caixa operacional. |
| Pré-requisito | Aula 1.5 (um real hoje vale mais que um real amanhã; → aula 1.5 §2). A aula 7.4 (resultado contábil × caixa do FII) é a mesma ideia num fundo imobiliário; quem já a viu reconhece a analogia, mas ela não é necessária |
| Fontes (internas, não narradas) | `09-analise-fundamentalista.md` AF2 ("competência × caixa") e §3 ("lucro × caixa" no núcleo comum de ≥ 3 ementas) · **Lei 6.404/1976, art. 177** (a escrituração deve "registrar as mutações patrimoniais segundo o regime de competência"), https://www.planalto.gov.br/ccivil_03/leis/l6404consol.htm (lido 2026-12-15) · **CVM Dados Abertos, DFP 2025**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (arquivos `dfp_cia_aberta_DRE_con_2025.csv`, `..._DFC_MI_con_2025.csv`, `..._BPP_con_2025.csv`; WEG S.A., CD_CVM 005410, consolidado, exercício 2025, valores em R$ mil; lido 2026-12-15): lucro consolidado 6.775.958; caixa líquido das atividades operacionais 6.451.033; caixa e equivalentes de 7.347.599 para 6.296.498; adiantamento de clientes 4.693.390 (2024: 4.040.292); aumento de clientes 767.226; aumento de estoques 355.541; depreciação e amortização 1.001.296 · **mesmo arquivo, `dfp_cia_aberta_parecer_2025.csv`**: relatório da KPMG sobre a WEG, de 24/02/2026, sem ressalva, com o principal assunto de auditoria "Receita de contratos com clientes" (receita reconhecida "ao longo do tempo… ou em um momento específico no tempo, quando o controle dos bens ou serviços é transferido para o cliente") · **CVM Dados Abertos, DFP 2021**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2021.zip (Americanas S.A., CD_CVM 020990, consolidado 2021, como entregue em 24/02/2022: lucro 543.795; caixa operacional −825.649; lido 2026-12-15) · exemplo da Oficina: **[exemplo]**, números inventados, contas nossas |
| Caso real | WEG S.A., DFP 2025 (entregue à CVM em 25/02/2026): lucro de R$ 6,78 bilhões, caixa das operações de R$ 6,45 bilhões, e o caixa no balanço **caiu** R$ 1,05 bilhão no ano. No passivo, R$ 4,69 bilhões de adiantamentos de clientes: dinheiro que já entrou e ainda não é receita. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (a GRADE marca "a escrever"; não há seção do caderno destinada a esta aula). Abre o módulo e a empresa que o atravessa (WEG, DFP 2025, como caso de estudo). Decisões aplicadas por recomendação (dono avalia): D2 (AF2 dentro do módulo), D6 ("Com a IA"), D7 ("Da prática" marcado [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um marceneiro entrega um armário em janeiro e anota "vendi R$ 30.000". Ao lado, o extrato do banco de janeiro: saldo menor que em dezembro. Legenda: "lucrou e ficou sem dinheiro?".

**NARRAÇÃO:**
Um marceneiro entrega um armário em janeiro, por trinta mil reais, para receber em março. No papel, janeiro foi o melhor mês do ano. No banco, foi o pior: ele pagou a madeira e os salários, e o dinheiro do cliente ainda não chegou. As duas coisas são verdade ao mesmo tempo. Esta aula explica como.

### 2. O conceito: competência e caixa (≈ 1 min 45 s)

**TELA:** duas réguas do tempo, uma em cima da outra. Na de cima, "competência: quando aconteceu", com a venda em janeiro. Na de baixo, "caixa: quando o dinheiro mexeu", com o recebimento em março. Uma seta liga as duas: "a mesma venda, dois meses diferentes". Rodapé: "Lei 6.404/1976, art. 177: as empresas registram pelo regime de competência".

**NARRAÇÃO:**
Existem dois jeitos de contar o resultado de uma empresa.
No **regime de caixa**, você anota quando o dinheiro entra ou sai da conta. É como o extrato do banco.
No **regime de competência**, você anota quando o fato econômico acontece. A venda conta no mês em que a mercadoria foi entregue, mesmo que o cliente pague depois. A despesa conta no mês em que foi usada, mesmo que a conta seja paga depois.
A lei das sociedades anônimas manda as empresas registrarem pelo regime de competência. Por isso, o **lucro** que aparece nas demonstrações de uma empresa é um lucro por competência: mostra quanto ela ganhou no período, não quanto dinheiro entrou.
O **caixa** é outra conta, que a empresa também publica, numa demonstração própria que você vai ver nesta trilha.
A diferença entre os dois vem de quatro situações: vender a prazo, comprar a prazo ou manter estoque, investir em máquinas, e receber adiantado. Em todas elas, o fato e o dinheiro acontecem em datas diferentes.
Por isso, lucro e caixa quase nunca batem num ano. Um investidor precisa olhar os dois.

### 3. Exemplo real: a WEG em 2025 (≈ 1 min 25 s)

**TELA:** três barras da WEG, exercício de 2025, "R$ bilhões, consolidado". "Lucro: 6,78". "Caixa das operações: 6,45". "Variação do caixa no ano: −1,05". Abaixo, um cartão do passivo: "Adiantamento de clientes: 4,69 (era 4,04 em 2024)". Rodapé: "CVM, Dados Abertos, DFP 2025, lida em 15/12/2026. Caso de estudo, não recomendação".

**NARRAÇÃO:**
Vamos a uma empresa real, que vai acompanhar você neste módulo: a WEG, fabricante de motores e equipamentos elétricos. Ela é só um caso de estudo, não uma recomendação.
Em 2025, a WEG teve lucro de seis bilhões e setecentos e oitenta milhões de reais. O caixa gerado pelas operações foi de seis bilhões e quatrocentos e cinquenta milhões: perto, mas diferente. E o saldo de caixa no fim do ano foi um bilhão menor que no começo, porque a empresa pagou muito dividendo e investiu em fábricas.
Repare numa linha do passivo: adiantamento de clientes, quatro bilhões e setecentos milhões. É dinheiro que clientes já pagaram por equipamentos que ainda não foram entregues. Entrou no caixa, mas ainda não é receita. Vai virar receita quando a WEG entregar.
O auditor da WEG destacou exatamente esse tema no relatório de 2025: quando reconhecer a receita de contratos com clientes. É uma das contas que mais exigem julgamento numa empresa.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Competência: mostra o ganho econômico do período / depende de estimativas (vida útil, provisões, quando reconhecer receita)". "Caixa: objetivo, difícil de inventar / oscila com o momento dos pagamentos". No meio: "use os dois".

**NARRAÇÃO:**
A competência mostra melhor quanto a empresa ganhou de verdade no período, mas depende de estimativas: por quantos anos a máquina dura, quanto dos clientes não vai pagar, quando a receita conta. Estimativa pode errar, e pode ser forçada. O caixa é mais difícil de inventar, mas pula de um ano para outro conforme a data dos pagamentos. Nenhum dos dois sozinho conta a história.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "olhe lucro e caixa das operações lado a lado, por vários anos, nunca um ano só".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: coloque o lucro e o caixa das operações lado a lado por cinco anos. Um ano de diferença é normal. Uma diferença que se repete todo ano pede explicação.

### 6. Aprofundando (≈ 4 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · um mês da Oficina, nos dois regimes", "A2 · a máquina e a depreciação", "A3 · as contas que guardam a diferença", "A4 · quando a receita conta", "A5 · no longo prazo, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: competência registra quando acontece, caixa registra quando o dinheiro mexe, e quatro situações separam os dois. Agora, cinco partes: um mês inteiro feito à mão, a depreciação, as contas onde a diferença fica guardada, a regra de quando a receita conta, e o que acontece no longo prazo, com as crenças erradas.

#### A1 — Um mês da Oficina, nos dois regimes

**TELA:** uma tabela "[exemplo] Oficina, janeiro", com duas colunas, "Competência (lucro)" e "Caixa". Linhas: "Venda do armário, entregue em janeiro, recebe em março: +30.000 | 0". "Madeira usada no armário, comprada em dezembro a prazo e paga em janeiro: −18.000 | −18.000". "Salários de janeiro, pagos em janeiro: −5.000 | −5.000". "Depreciação da máquina (A2): −1.000 | 0". "Cliente B paga adiantado por um armário de fevereiro: 0 | +10.000". Totais: "Lucro: +6.000 | Caixa: −13.000".

**NARRAÇÃO:**
Vamos fazer um mês inteiro, com números redondos, de uma oficina inventada.
Em janeiro, a Oficina entrega um armário de trinta mil reais, que o cliente paga em março. Na competência, são trinta mil de receita em janeiro. No caixa, zero.
A madeira usada no armário custou dezoito mil. Foi comprada em dezembro, a prazo, e paga em janeiro. Na competência, o custo vai para janeiro, junto com a venda que ele ajudou a fazer. No caixa, também sai em janeiro.
Os salários, cinco mil, foram usados e pagos em janeiro: aparecem igual nos dois.
A máquina perde um pouco de valor todo mês: mil reais de depreciação, que você vai entender na próxima parte. Na competência, é custo. No caixa, nada sai.
Por fim, outro cliente paga dez mil adiantados por um armário de fevereiro. No caixa, entram dez mil. Na competência, zero, porque nada foi entregue.
Resultado: lucro de seis mil reais. Caixa: treze mil a menos. O mesmo mês.

#### A2 — A máquina e a depreciação

**TELA:** uma máquina de R$ 60.000 comprada à vista em dezembro, "vida útil estimada: 5 anos". Duas linhas do tempo. "Caixa: −60.000 em dezembro, depois zero". "Competência: −1.000 por mês, durante 60 meses (60.000 ÷ 60)". Uma etiqueta: "vida útil é estimativa".

**NARRAÇÃO:**
Quando a Oficina comprou a máquina, em dezembro, pagou sessenta mil reais à vista. O caixa caiu sessenta mil de uma vez.
Mas a máquina vai trabalhar por uns cinco anos. Pela competência, seria errado jogar o custo inteiro em dezembro, porque ela vai ajudar a produzir em todos os meses seguintes. Então o custo é espalhado: sessenta mil divididos por sessenta meses, mil reais por mês. Isso se chama **depreciação**. Em bens que não são físicos, como um software ou uma marca comprada, o mesmo espalhamento se chama **amortização**.
Repare em duas coisas. A depreciação reduz o lucro sem tirar dinheiro do caixa naquele mês: o dinheiro saiu lá atrás. E os cinco anos são uma estimativa da empresa. Se ela disser dez anos, o lucro de cada mês sobe, sem nada ter mudado no caixa.

#### A3 — As contas que guardam a diferença

**TELA:** quatro caixinhas, cada uma ligada a uma situação da seção 2. "Contas a receber (clientes): vendi, não recebi". "Estoques: comprei, ainda não usei nem vendi". "Fornecedores: usei, ainda não paguei". "Adiantamento de clientes: recebi, ainda não entreguei". Ao lado, a WEG 2025, em R$ bilhões: "clientes 7,84 (subiu 0,77 no ano no caixa) · estoques 9,91 (subiu 0,36) · fornecedores 2,79 · adiantamentos 4,69".

**NARRAÇÃO:**
Se o lucro e o caixa são diferentes, a diferença fica guardada em algum lugar. Fica em contas com nomes que você vai ver em todo balanço.
**Contas a receber**, ou clientes: o que a empresa vendeu e ainda não recebeu. Quando sobe, a empresa lucrou mais do que recebeu.
**Estoques**: o que comprou e ainda não vendeu. Quando sobe, saiu dinheiro que ainda não virou custo.
**Fornecedores**: o que usou e ainda não pagou. Quando sobe, o caixa fica melhor que o lucro.
**Adiantamento de clientes**: o que recebeu e ainda não entregou. Também deixa o caixa melhor que o lucro.
Na WEG de 2025, clientes e estoques subiram e consumiram caixa; os adiantamentos subiram e trouxeram caixa. O balanço, na próxima aula, é onde essas contas moram.

#### A4 — Quando a receita conta

**TELA:** duas formas, lado a lado. "Num momento: quando o controle do bem passa ao cliente (em geral, a entrega). Ex.: um motor vendido no balcão". "Ao longo do tempo: conforme a obra avança. Ex.: um equipamento sob encomenda que leva 18 meses". Embaixo, o trecho do relatório do auditor da WEG de 2025, resumido: "receita reconhecida ao longo do tempo ou em um momento específico, quando o controle é transferido".

**NARRAÇÃO:**
A pergunta "quando a receita conta?" tem uma regra geral: quando a empresa cumpre o que prometeu, ou seja, quando o controle do bem ou serviço passa para o cliente. Numa venda comum, isso é a entrega.
Em contratos longos, como um equipamento feito sob encomenda durante um ano e meio, a receita pode ser reconhecida **ao longo do tempo**, conforme o trabalho avança. Aí a empresa precisa estimar quanto da obra já foi feito.
É por isso que o auditor da WEG tratou a receita como um assunto principal: há julgamento em decidir o momento e a proporção. E é por isso que receita é a conta preferida de quem quer enfeitar um resultado, como você vai ver na última aula do módulo.

#### A5 — No longo prazo, e as crenças erradas

**TELA:** a Oficina ao longo de cinco anos: "soma dos lucros ≈ soma do caixa operacional, menos o que ficou preso em clientes e estoques". Depois, três frases que ganham ✗: "lucro é dinheiro no bolso", "empresa que dá lucro não fica sem dinheiro", "prejuízo quer dizer que o dinheiro acabou". Um cartão: "Americanas, 2021, como publicado em 24/02/2022: lucro +R$ 0,54 bi; caixa das operações −R$ 0,83 bi".

**NARRAÇÃO:**
Num prazo longo, lucro e caixa operacional tendem a se aproximar: a venda a prazo um dia é recebida, o fornecedor um dia é pago. O que sobra de diferença é o dinheiro que fica preso em clientes e estoques quando a empresa cresce. E lembre da aula sobre valor presente: dinheiro que chega depois vale menos hoje. Receber em março é pior que receber em janeiro.
Agora, as crenças erradas.
"Lucro é dinheiro no bolso." Não: a WEG lucrou seis bilhões e oitocentos milhões em 2025, e o caixa caiu.
"Empresa que dá lucro não fica sem dinheiro." Fica, se vende a prazo e paga à vista. Um caso real: a Americanas publicou, para 2021, lucro de meio bilhão de reais e caixa das operações negativo em oitocentos milhões. Esse sinal, e o que veio depois, é assunto da última aula do módulo.
"Prejuízo quer dizer que o dinheiro acabou." Não necessariamente: uma depreciação grande gera prejuízo sem tirar um real do caixa naquele ano.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: separar competência e caixa num exemplo. Depois, o aprofundamento: montar o mês inteiro e conferir os números de uma empresa real.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique a diferença entre regime de competência e regime de caixa com um exemplo de venda a prazo, em números." A resposta aparece. Marcas: "venda conta na entrega ✓"; "caixa conta no recebimento ✓"; "'empresas pequenas podem escolher, então tanto faz' ✗ (para S.A., a lei manda competência)". Lista "confira": "1 · o exemplo separa as datas?"; "2 · diz qual regime vai para o lucro publicado?"; "3 · refaça a conta".

**NARRAÇÃO:**
Peça à IA a diferença entre os dois regimes, com um exemplo de venda a prazo em números.
Confira três pontos. Se o exemplo separa a data da entrega e a data do recebimento. Se ela diz que o lucro publicado por uma sociedade anônima é por competência, que é o que a lei manda. E refaça a conta do exemplo: se a sua e a dela baterem, ela entendeu.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Monte o lucro e o caixa de um mês com: venda de R$ 40.000 a receber em 60 dias, insumo de R$ 22.000 pago no mês, aluguel de R$ 3.000 pago, depreciação de R$ 1.500, adiantamento recebido de R$ 8.000." Confira: "lucro 13.500 ✓; caixa −17.000 ✓; pôs o adiantamento como receita ✗; tirou a depreciação do caixa ✗". "2 · Uma máquina de R$ 90.000 com vida útil de 6 anos: qual a depreciação mensal? E com 9 anos?" Confira: "1.250 e 833,33 ✓; diz que a vida útil é estimativa ✓". "3 · Na DFP 2025 da WEG, quanto foi o lucro e o caixa das operações?" Confira: "6,78 e 6,45 bi, consolidado, com a fonte ✓; números de outro ano ou sem fonte ✗".

**NARRAÇÃO:**
Três pedidos do aprofundamento.
Primeiro, dê à IA um mês inteiro, com venda a prazo, insumo pago, aluguel, depreciação e um adiantamento recebido, e peça o lucro e o caixa. Os dois erros mais comuns: tratar o adiantamento como receita, e tirar a depreciação do caixa. Nenhum dos dois está certo.
Segundo, peça a depreciação de uma máquina com duas vidas úteis diferentes. A resposta certa vem acompanhada de um aviso: vida útil é estimativa, e muda o lucro.
Terceiro, peça o lucro e o caixa das operações de uma empresa real. A IA costuma trazer número de outro ano, ou misturar o consolidado com outro recorte. Exija a fonte e confira no arquivo oficial, como você vai aprender a fazer neste módulo.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o lucro registra quando o fato acontece; o caixa, quando o dinheiro mexe. Venda a prazo, estoque, investimento e adiantamento separam os dois, e a diferença fica guardada no balanço.
Na próxima aula, esse lugar: o balanço patrimonial, onde você vai achar o caixa e a dívida de uma empresa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Em março, uma loja vende R$ 12.000 a prazo (recebe em maio), paga R$ 7.000 de mercadoria que comprou em fevereiro e vendeu agora, paga R$ 2.000 de aluguel de março e recebe R$ 3.000 de um cliente que pagou adiantado por uma entrega de abril. Qual o lucro e qual o caixa de março? *(→ A1)*
2. Uma empresa troca a vida útil estimada das suas máquinas de 8 para 12 anos. O que acontece com o lucro e com o caixa do ano? *(→ A2, §4)*
3. Uma empresa tem lucro todo ano, mas o caixa das operações é negativo há três anos seguidos, e as contas a receber crescem mais que as vendas. O que você conclui e o que vai procurar? *(→ A3, A5, §5)*

<details><summary>Respostas</summary>

1. Lucro: 12.000 − 7.000 − 2.000 = **R$ 3.000** (o adiantamento não é receita). Caixa: −7.000 − 2.000 + 3.000 = **−R$ 6.000** (a venda ainda não entrou). (A1)
2. A depreciação de cada ano cai, então o **lucro sobe**; o **caixa não muda**, porque a máquina já foi paga. (A2, §4)
3. A empresa vende e não recebe: o lucro está preso em contas a receber. Não é prova de problema, mas pede explicação: prazos dados aos clientes, inadimplência, ou receita reconhecida cedo demais. (A3, A5, §5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Invente uma pequena empresa e um mês com as quatro situações da seção 2 (venda a prazo, compra a prazo usada no mês, uma máquina com depreciação, um adiantamento recebido). Monte a tabela de duas colunas da parte A1 e calcule o lucro e o caixa (A1, A2).
2. Para cada linha, diga em qual das quatro contas da parte A3 a diferença ficou guardada (A3).
3. Escreva duas frases explicando, para alguém que nunca estudou contabilidade, por que a WEG lucrou e o caixa caiu em 2025 (§3, A5).

## Frase-resumo

> **O lucro registra quando o fato acontece; o caixa, quando o dinheiro mexe. Venda a prazo, estoque, investimento e adiantamento separam os dois, e a diferença fica guardada no balanço.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Regime de competência | registra receitas e despesas quando o fato econômico acontece; é o que a lei manda as S.A. usarem |
| Regime de caixa | registra quando o dinheiro entra ou sai |
| Lucro (por competência) | receitas menos despesas do período, pela competência; não é o dinheiro que entrou |
| Caixa das operações | o dinheiro que as atividades do dia a dia geraram no período |
| Depreciação | o custo de um bem físico espalhado pelos anos de uso estimados |
| Amortização | o mesmo espalhamento, para bens que não são físicos (software, marca comprada) |
| Vida útil | por quantos anos a empresa estima que o bem vai trabalhar |
| Contas a receber (clientes) | o que a empresa vendeu e ainda não recebeu |
| Estoques | o que a empresa comprou ou produziu e ainda não vendeu |
| Fornecedores | o que a empresa comprou e ainda não pagou |
| Adiantamento de clientes | o que a empresa recebeu antes de entregar; vira receita na entrega |
| Reconhecer a receita | registrar a venda no resultado; em geral quando o controle passa ao cliente, ou ao longo do tempo em contratos longos |
