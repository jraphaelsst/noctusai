# Aula 7.10 — Vacância física × financeira e inadimplência

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~10,8 min de narração (≈ 1.888 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula a vacância física (área vaga ÷ área total), a vacância financeira (aluguel perdido pela área vaga ÷ aluguel potencial) e a inadimplência (aluguel cobrado e não pago ÷ aluguel cobrado); diz qual das três dói no provento e por que a financeira pode ficar acima ou abaixo da física; diferencia vacância de inadimplência; acha os três números no relatório gerencial e no informe trimestral da CVM, lendo a nota de cálculo do gestor; julga a tendência e a concentração; e refuta "20% de área vaga = 20% de renda a menos". |
| Pré-requisito | Aula 7.1 (o relatório gerencial e os documentos oficiais → aula 7.1 A1, A2); usa os segmentos de tijolo (→ aula 6.4 A1), o informe trimestral nos dados abertos (→ aula 6.4 A4; aula 5.7 A2), o prazo dos contratos (→ aula 6.5 A4), o risco de concentração (→ aula 2.6 A4) e a renda mínima garantida (→ aula 7.3 A1) |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §5 (lista das métricas de tijolo), §5.1 (vacância física × financeira: definições, "convenção de mercado: não achamos definição oficial da CVM ou da B3 (`02` §4)", galpão de 10.000 m² em três módulos, C vago 20% × 33,3%, B vago 30% × 25%, "o que dói no provento é a financeira", "olhe a tendência") e §5.2 (inadimplência: definição, galpão com B atrasado = 37,5%, concentração ~80% de um inquilino, fato relevante, no papel o devedor do CRI) (GRADE: "§5 Métricas de tijolo (resumo) · §5.1 · §5.2 → 7.10"); O7; banco B8, B14; Checagem 6 · `02-metodo-de-analise-fii.md` §4 (vacância física e financeira sem definição T1/T2 [convenção]; inadimplência: Caderno CVM 6, só conceito; concentração: exemplo B3 de um locatário com ~80% da receita) · **Bora Investir (B3), "Como avaliar a carteira de um FII de tijolo"**, 27/05/2024, https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/como-avaliar-a-carteira-de-um-fii-de-tijolo/ (lido 2026-12-15, via caderno): "esse número está disponível nos relatórios gerenciais"; "todo imóvel vai ficar vago em algum momento"; inquilino com ~80% da receita como exemplo de risco · **Res. CVM 175, Anexo III, art. 40, §1º** (atraso no pagamento de rendimentos e vacância significativa como exemplos de fato relevante), https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid_Anexo03.pdf (lido 2026-12-15, via `11` §1) · **Fundos.NET, Relatório Gerencial do Pátria Log (HGLG11), novembro/2026**, id 1407904, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1407904&cvm=true (entregue 10/12/2026, lido 2026-12-15): vacância física 2,9% e vacância financeira 4,2%; 41 imóveis, 189 locatários, ABL 2.275.227 m²; nota "A vacância física desconsidera a RMG: mesmo com o recebimento da renda, o espaço segue contabilizado como vago, com impacto apenas na vacância financeira"; "todas as informações desta seção referem-se à receita contratada potencial do mês"; movimentações de novembro (entradas e saídas de locatários) e projeção de vacância física de 3,5% em out/2027, que "considera apenas contratos de locação assinados e desocupações formalizadas" · **CVM, Dados Abertos, Informe Trimestral FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_TRIMESTRAL/DADOS/inf_trimestral_fii_2026.zip (arquivo de 12/12/2026, lido 2026-12-15), tabela `imovel`, campos `Area`, `Percentual_Vacancia`, `Percentual_Inadimplencia`, `Percentual_Receitas_FII`, fundo CNPJ 11.728.688/0001-47 (Pátria Log), referência 30/09/2026, 36 imóveis: imóvel "São José dos Campos", 72.487 m², vacância 25,41%, inadimplência 0, 1,98% das receitas do fundo; inadimplência 0 em todos os imóveis; média da vacância ponderada pela área ≈ 2,5% (**[análise]**: conta nossa sobre o arquivo) · Sem definição oficial das duas vacâncias: **[convenção de mercado]** (`02` §4) · "a financeira passa a física quando o espaço vago é o mais caro" e "olhe a tendência": raciocínio do caderno, **[análise]** · exemplos inventados (galpão, prédio): **[exemplo]** |
| Caso real | O relatório gerencial do Pátria Log (HGLG11) de novembro de 2026: vacância física de 2,9% e financeira de 4,2%, com a nota do gestor de que um espaço vago que recebe renda mínima garantida conta como vago na física e só pesa na financeira; e, no informe trimestral de setembro/2026 à CVM, o mesmo fundo declarando a vacância e a inadimplência imóvel por imóvel. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §5 (lista), §5.1 e §5.2 no formato módulo → aulas, com o galpão do caderno e o caso real novo do HGLG11 (relatório de nov/2026 e informe trimestral de set/2026). Banco: B8 (como P4), B14 (como P8) e a Checagem 6 (como P2). WALT, típico × atípico e qualidade do imóvel ficam como menção: o prazo foi visto na aula 6.5 e o julgamento da qualidade é do módulo 8. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D2 (aula AF7 dentro do módulo), D6 (Com a IA), D7 (Da prática [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um galpão visto de cima, dividido em três módulos. Um deles se apaga: "20% da área vazia". Um balão: "então o fundo perde 20% do aluguel?".

**NARRAÇÃO:**
Um galpão tem um quinto da área vazia. Quanto de aluguel o fundo perdeu? A resposta mais natural é um quinto. E pode estar errada, para cima ou para baixo. Esta aula ensina as duas medidas de espaço vazio, a medida do inquilino que não paga, e qual delas mexe no seu provento.

### 2. O conceito: duas vacâncias e a inadimplência (≈ 1 min 50 s)

**TELA:** três cartões. "Vacância física = área vaga ÷ área total". "Vacância financeira = aluguel que deixa de entrar por causa da área vaga ÷ aluguel que entraria com tudo alugado". "Inadimplência = aluguel cobrado e não pago ÷ aluguel cobrado". Embaixo, duas etiquetas: "a física diz quanto falta alugar" e "a financeira diz quanto de renda falta". Um selo: "convenção de mercado: sem definição oficial da CVM ou da B3; leia a nota do relatório".

**NARRAÇÃO:**
Num fundo de tijolo, a renda vem do aluguel, como você viu no módulo seis. Três números dizem quanto desse aluguel está faltando.
A **vacância física** mede o espaço: a área vaga dividida pela área total. Ela diz quanto falta alugar.
A **vacância financeira** mede o dinheiro: o aluguel que deixa de entrar por causa da área vaga, dividido pelo aluguel que entraria se tudo estivesse alugado. Ela diz quanto de renda falta.
As duas só são iguais quando todo metro quadrado paga o mesmo aluguel. Se o espaço vazio é o mais caro, a financeira fica maior que a física. Se é o mais barato, fica menor.
E a **inadimplência** é outra coisa. O espaço está alugado, o aluguel foi cobrado, e o inquilino não pagou. Divide-se o aluguel não pago pelo aluguel cobrado.
Para o seu provento, o que dói é o dinheiro que não entra: a vacância financeira e a inadimplência. A física serve para entender o tamanho do trabalho do gestor.
Um cuidado desde já: essas medidas são **convenção de mercado**. A pesquisa do curso não achou definição oficial da CVM ou da B3. Cada gestora pode calcular de um jeito, e o relatório costuma explicar numa nota.

### 3. Exemplo real: 2,9% de um jeito, 4,2% do outro (≈ 1 min 25 s)

**TELA:** a capa de indicadores do relatório gerencial do Pátria Log (HGLG11), novembro de 2026, com campos em destaque: "41 imóveis · 189 locatários · ABL 2.275.227 m² · vacância física 2,9% · vacância financeira 4,2%". Uma nota de rodapé ampliada: "a vacância física desconsidera a RMG: mesmo com o recebimento da renda, o espaço segue contabilizado como vago, com impacto apenas na vacância financeira". Rodapé: "Fundos.NET, id 1407904, lido em 15/12/2026 · caso de estudo, não recomendação".

**NARRAÇÃO:**
Um caso real. O Pátria Log é um fundo de galpões logísticos com quarenta e um imóveis e cento e oitenta e nove inquilinos. No relatório gerencial de novembro de 2026, ele mostra lado a lado: vacância física de dois vírgula nove por cento e vacância financeira de quatro vírgula dois.
A diferença diz que os espaços que faltam alugar valem, em aluguel, mais do que a média da área. Em renda, o buraco é maior do que parece pela área.
E a nota de rodapé ensina mais uma coisa. Quando um espaço vago recebe uma renda mínima garantida, aquela garantia paga por um tempo combinado que você viu na aula de renda recorrente, este gestor conta o espaço como vago na física, e o efeito aparece só na financeira. Outro gestor pode fazer diferente. Por isso a regra é ler a nota antes de comparar dois fundos.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "uma vacância só, um número fácil". Do outro: "as três medidas + a nota + a tendência = mais trabalho, menos surpresa". Etiqueta: "um número de um mês, de um gestor, é um retrato".

**NARRAÇÃO:**
Olhar só a vacância física é mais fácil, e quase todo site mostra esse número. O preço é a surpresa: o provento cai mais do que a área sugeria. Olhar as três medidas, a nota de cálculo e a tendência de vários meses dá mais trabalho, e às vezes os números de dois gestores nem são comparáveis. Mas é o que diz quanto de renda falta de verdade.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "anote física, financeira e inadimplência todo mês, numa planilha; a pergunta é para onde a linha vai, não onde ela está".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: anote as três medidas todo mês, numa planilha. Um mês sozinho quase não diz nada. O que diz é a direção da linha ao longo de um ano.

### 6. Aprofundando (≈ 5 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as duas vacâncias, com a conta", "A2 · inadimplência e concentração", "A3 · onde achar, e a nota de cálculo", "A4 · ler a tendência", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a física mede o espaço, a financeira mede o dinheiro, a inadimplência é o inquilino que não pagou, e o relatório explica como calculou. Agora, cinco partes: as contas, a inadimplência com a concentração, onde achar cada número, como ler a tendência, e as crenças erradas.

#### A1 — As duas vacâncias, com a conta

**TELA:** a tabela do caderno, marcada "[exemplo]": "Galpão de 10.000 m² · módulo A: 5.000 m² × R$ 30 = R$ 150 mil/mês · módulo B: 3.000 m² × R$ 30 = R$ 90 mil · módulo C (perto da rodovia): 2.000 m² × R$ 60 = R$ 120 mil · total: R$ 360 mil". Cenário 1: "C vago → física 2.000 ÷ 10.000 = 20% · financeira 120 ÷ 360 = 33,3%". Cenário 2: "B vago → física 3.000 ÷ 10.000 = 30% · financeira 90 ÷ 360 = 25%". Uma seta: "o espaço mais caro vago → financeira acima da física; o mais barato → abaixo".

**NARRAÇÃO:**
A conta, com um galpão de exemplo de dez mil metros quadrados, em três módulos.
O módulo A tem cinco mil metros, a trinta reais o metro por mês: cento e cinquenta mil. O B tem três mil metros, também a trinta: noventa mil. O C tem dois mil metros, mas fica colado à rodovia e vale o dobro, sessenta reais o metro: cento e vinte mil. Com tudo alugado, o galpão rende trezentos e sessenta mil reais por mês. Esse é o **aluguel potencial**.
Primeiro cenário: o C fica vago. Física: dois mil dividido por dez mil, vinte por cento. Financeira: cento e vinte mil dividido por trezentos e sessenta mil, trinta e três vírgula três por cento. O espaço vago é o mais caro, então a renda perdida passa a área perdida.
Segundo cenário: em vez do C, o B fica vago. Física: três mil dividido por dez mil, trinta por cento. Financeira: noventa dividido por trezentos e sessenta, vinte e cinco por cento. Agora a área vaga é maior, mas a renda perdida é menor.
A regra que sai daí: a vacância física diz quanto falta alugar; a financeira, quanto de renda falta. Para o provento, use a financeira.

#### A2 — Inadimplência e concentração

**TELA:** o mesmo galpão, com o C vago. "Cobrado: A R$ 150 mil + B R$ 90 mil = R$ 240 mil". "B atrasou: R$ 90 mil". "Inadimplência = 90 ÷ 240 = 37,5% no mês". Depois, um fundo com um inquilino só: "1 inquilino = 100% da receita → um atraso para o provento inteiro". Um cartão: "exemplo de risco citado pela Bora Investir (B3): um inquilino com ~80% da receita". Outro cartão: "Res. CVM 175, Anexo III, art. 40, §1º: atraso no pagamento de rendimentos e vacância significativa são exemplos de fato relevante". Rodapé: "no fundo de papel, o equivalente é o devedor do CRI que atrasa".

**NARRAÇÃO:**
A inadimplência, com o mesmo galpão. O C continua vago, então o fundo cobra de A e de B: cento e cinquenta mais noventa, duzentos e quarenta mil. O inquilino do B atrasa o mês. Inadimplência: noventa dividido por duzentos e quarenta, trinta e sete vírgula cinco por cento naquele mês.
Repare na diferença para a vacância. O B não está vago: está alugado e tem contrato. O problema é de pagamento, não de espaço. Em geral, o atraso é cobrado e pode ser recebido depois; o espaço vago só volta a render quando alguém aluga.
Agora junte isso ao risco de **concentração**, que você conheceu no módulo dois. Num fundo com um inquilino só, um atraso para o provento inteiro. Uma matéria do portal de educação da B3 usa como exemplo de risco um fundo em que um único inquilino responde por cerca de oitenta por cento da receita. Quanto mais espalhada a renda, menos um inquilino sozinho consegue machucar. Medir a concentração de um fundo, inquilino por inquilino, é trabalho do módulo oito.
E uma regra da CVM: atraso no pagamento de rendimentos e vacância significativa estão entre os exemplos de **fato relevante**, aquilo que o fundo tem de comunicar ao mercado. Se acontecer de forma grande, não fica escondido no relatório: sai um comunicado no Fundos.NET.
Nos fundos de papel, a mesma ideia tem outro nome: é o devedor do CRI que atrasa as parcelas.

#### A3 — Onde achar, e a nota de cálculo

**TELA:** dois documentos. À esquerda, o relatório gerencial de um fundo de tijolo: "capa de indicadores: vacância física, vacância financeira · páginas da carteira: imóvel por imóvel · notas de rodapé: como calculou". À direita, o informe trimestral nos dados abertos da CVM: "tabela imóvel · campos: Área · Percentual de vacância · Percentual de inadimplência · Percentual das receitas do fundo". Uma linha real, de set/2026, do HGLG11: "São José dos Campos · 72.487 m² · vacância 25,41% · inadimplência 0 · 1,98% das receitas". Embaixo: "média dos 36 imóveis, ponderada pela área: ≈ 2,5% [conta nossa]". Selo: "o informe trimestral não traz a vacância financeira".

**NARRAÇÃO:**
Onde achar cada número.
O primeiro lugar é o **relatório gerencial**, que você aprendeu a ler na primeira aula deste módulo. Nos fundos de tijolo, a capa de indicadores costuma trazer as duas vacâncias, as páginas da carteira mostram imóvel por imóvel, e as notas de rodapé dizem como o gestor calculou. É ali que estava a nota da renda mínima garantida do caso real.
O segundo lugar é oficial: o **informe trimestral**, que você baixa nos dados abertos da CVM, como na aula dos segmentos de tijolo. Na tabela de imóveis, cada imóvel tem a área, o percentual de vacância, o percentual de inadimplência e quanto ele representa das receitas do fundo. No mesmo fundo do caso real, em setembro de 2026, um imóvel de setenta e dois mil metros em São José dos Campos estava com vinte e cinco por cento vago, mas respondia por só dois por cento das receitas. Nenhum imóvel tinha inadimplência declarada.
Com esse arquivo, você mesmo faz a média da vacância física ponderada pela área: cada imóvel pesa pelo tamanho. Na nossa conta, deu perto de dois e meio por cento, perto dos números do relatório, mas não igual. A data é outra e a base de área pode ser outra. O informe não traz a vacância financeira: essa, só o relatório.
Antes de comparar dois fundos, leia as notas dos dois. Pergunte: a área é a do fundo ou a do imóvel inteiro? Espaço com renda garantida conta como vago? A inadimplência é do mês ou acumulada?

#### A4 — Ler a tendência

**TELA:** duas linhas de doze meses, marcadas "[exemplo]". Fundo X: vacância financeira 8% → 7% → 6% → 5%. Fundo Y: 2% → 3% → 5% → 7%. Um balão sobre o X: "alto, mas caindo: o gestor está alugando". Um balão sobre o Y: "baixo, mas subindo: por quê?". Depois, o caso real: "HGLG11, nov/2026: física 2,9% · projeção do gestor: 3,5% em out/2027, contando só contratos assinados e saídas já avisadas". Uma lista "o que procurar no comentário do gestor": "saída anunciada · contrato vencendo (aula 6.5 A4) · área em negociação · revisional".

**NARRAÇÃO:**
Um mês de vacância é um retrato. O que importa é o filme.
Veja dois fundos de exemplo. O X começou o ano com oito por cento de vacância financeira e vem caindo até cinco. O Y começou com dois e subiu até sete. Pelo número de hoje, o Y parece melhor. Pela direção, o X está alugando o que tinha vago, e o Y está perdendo inquilinos. A pergunta certa para o Y é por quê.
A fonte da matéria da B3 diz isso de um jeito simples: todo imóvel vai ficar vago em algum momento; o ponto de atenção é a vaga longa. E uma área vaga também é potencial: se for alugada, vira renda nova.
O relatório ajuda a olhar para a frente. No caso real, o gestor projetou a vacância física subindo de dois vírgula nove para três vírgula cinco por cento até outubro de 2027, e explicou que a projeção conta só contratos assinados e saídas já avisadas. No comentário do gestor, procure saídas anunciadas, contratos perto de vencer, que a aula de contrato típico e atípico ensinou a achar, e áreas em negociação.
Raciocínio nosso para fechar: vacância alta e caindo, num imóvel bem localizado, pode ser menos preocupante que vacância baixa e subindo. Julgar a localização e a qualidade dos imóveis é assunto do módulo oito.

#### A5 — As crenças erradas

**TELA:** três frases que ganham ✗. "20% de área vaga = 20% de renda a menos." "Inquilino que não pagou é vacância." "Vacância de 3% num fundo é igual a 3% em outro." Cada uma com a resposta ao lado.

**NARRAÇÃO:**
Três crenças erradas.
"Vinte por cento de área vaga é vinte por cento de renda a menos." Só se todo metro pagar igual. No galpão de exemplo, os mesmos vinte por cento de área vaga custaram trinta e três por cento da renda.
"Inquilino que não pagou é vacância." Não: o espaço está alugado e o contrato existe. É inadimplência, e o caminho para resolver é a cobrança, não uma nova locação.
"Vacância de três por cento num fundo é igual a três por cento em outro." Só se os dois calcularem do mesmo jeito. Um conta espaço com renda garantida como vago, outro não; um usa a área do imóvel, outro a parte do fundo. Leia as duas notas.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: as duas vacâncias de um imóvel. Depois, o aprofundamento: a inadimplência e a média dos imóveis de um informe.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Um prédio tem estes andares, com área e aluguel por m² [tabela]. Os andares X e Y estão vagos. Calcule a vacância física e a financeira e diga qual pesa no provento." A resposta aparece. Marcas: "física pela área ✓"; "financeira pelo aluguel potencial ✓"; "'as duas são iguais, 25%' ✗"; "usou o aluguel recebido em vez do potencial no denominador ✗". Lista "confira": "1 · o denominador da financeira é o aluguel com tudo alugado", "2 · refaça uma das contas à mão", "3 · a resposta diz que o provento sente a financeira".

**NARRAÇÃO:**
Dê à IA a tabela de um prédio, com a área e o aluguel de cada andar, diga quais estão vagos e peça as duas vacâncias. Confira três pontos. O denominador da financeira tem de ser o aluguel com tudo alugado; um erro comum é dividir pelo aluguel que sobrou. Refaça uma das contas você mesmo. E a resposta tem de dizer que o provento sente a financeira. Desconfie se ela devolver o mesmo número para as duas.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Com os andares X vago e o inquilino do andar Z atrasado, qual a inadimplência?" Confira: "denominador = só o aluguel cobrado (sem o andar vago) ✓; somou o atraso à vacância ✗". "2 · Este é o trecho da tabela de imóveis do informe trimestral de um fundo [cole as linhas]. Calcule a vacância física média ponderada pela área." Confira: "pesa cada imóvel pela área ✓; fez a média simples dos percentuais ✗; leu 0,2541 como 0,25% em vez de 25,41% ✗; inventou uma vacância financeira que o informe não traz ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, a inadimplência. Com um andar vago e outro inquilino atrasado, peça a inadimplência. O denominador é só o aluguel cobrado: o andar vago fica fora. Um erro típico é somar o atraso à vacância, como se fossem a mesma coisa.
Segundo, o informe. Cole algumas linhas da tabela de imóveis do informe trimestral e peça a vacância física média. Confira se ela pesou cada imóvel pela área, e não fez a média simples dos percentuais. Confira a escala: no arquivo da CVM, zero vírgula dois cinco quatro um quer dizer vinte e cinco vírgula quarenta e um por cento. E desconfie se ela devolver uma vacância financeira: o informe não traz esse número.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: quanto de aluguel o preço da cota compra".

**NARRAÇÃO:**
Resumindo: a vacância física diz quanto falta alugar; a financeira, quanto de renda falta; e a inadimplência é o aluguel cobrado que não entrou. O provento sente a financeira e a inadimplência, e a tendência vale mais que um mês.
Agora você sabe quanto aluguel o fundo deixa de receber. Na próxima aula, a pergunta do outro lado: quanto de aluguel por ano você compra com o preço de hoje.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um shopping de 20.000 m² tem uma loja âncora de 8.000 m² que paga R$ 40 por m² e 12.000 m² de lojas pequenas a R$ 120 por m². A âncora sai. Calcule a vacância física e a financeira. *(→ §2, A1)*
2. Dois fundos de galpões têm vacância física de 6% hoje. No fundo M, ela era 12% há um ano; no fundo N, era 1%. Qual merece mais investigação, e o que você procura no relatório? *(→ A4)*
3. Um fundo cobrou R$ 500 mil de aluguel no mês e recebeu R$ 440 mil. Ele também tem um andar vago que renderia R$ 60 mil. Qual a inadimplência? Esse andar entra na conta? *(→ §2, A2)*

<details><summary>Respostas</summary>

1. Física: 8.000 ÷ 20.000 = 40%. Potencial: 8.000 × 40 + 12.000 × 120 = R$ 320 mil + R$ 1.440 mil = R$ 1.760 mil; financeira: 320 ÷ 1.760 ≈ 18,2%. A área vaga é grande, mas é o espaço mais barato. (§2, A1)
2. O N: a vacância subiu de 1% para 6%. Procure no comentário do gestor as saídas, os contratos vencendo e as áreas em negociação; e leia a nota de cálculo. O M está alugando o que tinha vago. (A4)
3. 60 ÷ 500 = 12%. O andar vago não entra: é vacância, não inadimplência; o denominador é só o aluguel cobrado. (§2, A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha um fundo de tijolo do IFIX (caso de estudo, não recomendação) e abra o último relatório gerencial no Fundos.NET (aula 7.1 A1; aula 6.12 A1).
2. Anote a vacância física, a financeira e, se houver, a inadimplência. Copie a nota de rodapé que explica a conta (A3).
3. Escreva, em uma frase, por que a financeira está acima ou abaixo da física nesse fundo (A1).
4. Nos dados abertos da CVM, baixe o informe trimestral e ache os imóveis do fundo na tabela de imóveis. Calcule a vacância física média ponderada pela área e compare com a do relatório (A3; aula 6.4 A4).
5. Abra os relatórios dos três meses anteriores e anote as duas vacâncias. A linha está subindo ou descendo? O que o comentário do gestor diz sobre saídas e contratos vencendo? (A4)

## Frase-resumo

> **A vacância física diz quanto falta alugar; a financeira, quanto de renda falta; a inadimplência é o aluguel cobrado que não entrou. O provento sente a financeira e a inadimplência, e a tendência vale mais que um mês.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Vacância física | área vaga ÷ área total; quanto falta alugar |
| Vacância financeira | aluguel perdido pela área vaga ÷ aluguel potencial; quanto de renda falta |
| Aluguel potencial | o aluguel que o imóvel renderia com toda a área alugada |
| Inadimplência | aluguel cobrado e não pago ÷ aluguel cobrado; o espaço está alugado |
| ABL (área bruta locável) | a área que pode ser alugada, em m² |
| Nota de cálculo | a nota do relatório que diz como o gestor mediu cada número |
| Concentração | quanto da receita depende de um só inquilino ou imóvel |
| Fato relevante | comunicado obrigatório ao mercado sobre algo que pode mexer no preço da cota |
| Tabela de imóveis do informe trimestral | dados oficiais da CVM por imóvel: área, vacância, inadimplência e peso nas receitas |
