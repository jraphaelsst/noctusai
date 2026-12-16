# Aula 8.4 — Pergunta 3, tijolo: a qualidade dos imóveis

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · O que é um ativo sólido |
| Duração-alvo | ~8,8 min de narração (≈ 1.547 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno julga a **qualidade dos imóveis** de um FII de tijolo: lê a **vacância** (física e financeira) pela **tendência**, a **inadimplência**, o **tipo de contrato** (típico × atípico, Lei 8.245) e o que cada um protege; calcula o **WALT** (prazo médio restante dos contratos, ponderado pela receita) e o estima pelas faixas de vencimento do informe trimestral quando o relatório não dá; olha **quando** os contratos vencem e em que **indexador**; responde à pergunta de localização ("se o inquilino saísse amanhã, alguém alugaria, por quanto e em quanto tempo?"); e confere o **laudo** contra o preço do mercado. Sabe que não há faixa de vacância ou WALT com fonte de mercado. |
| Pré-requisito | Aula 8.3 (concentração → aula 8.3 §2, A3), aula 7.10 (vacâncias → aula 7.10 A1; inadimplência → aula 7.10 A2; tendência → aula 7.10 A4) e aula 7.11 (cap rate do laudo × implícito → aula 7.11 A2); usa típico × atípico (→ aula 6.5 §2, A1, A2, A4) e os segmentos de tijolo (→ aula 6.4 §2) |
| Fontes (internas, não narradas) | Caderno `M8-ativo-solido.md` §3.1 (vacância física e financeira e tendência de 12–24 meses; inadimplência; típico × atípico pela Lei 8.245 arts. 19 e 54-A §§1º–2º; "o que se abre mão" do atípico; WALT, exemplo A 60% com 8 anos + B 40% com 2 anos = 5,6 anos; vencimentos concentrados no mesmo ano; indexador e revisionais; localização: "se o inquilino saísse amanhã, alguém alugaria este imóvel, por quanto e em quanto tempo?" (`08` §3, item 7); vacância da região, idade e padrão, crédito dos inquilinos (`02` §4); onde: relatório e informe trimestral, Res. CVM 175 Supl. J itens 1.1.2.1.1 a 1.1.2.1.5; "o WALT não é campo do informe… estime pelas faixas"; bom/médio/ruim: "não há faixa de vacância, WALT ou cap rate com fonte T1/T2" (`02` §11 item 4)); objetivos 3 e 4 (parte); banco B4, B9, B11; Checagem 4; Teste 3 (GRADE: "§3.1 Tijolo → 8.4") · **Lei 8.245/1991**, https://www.planalto.gov.br/ccivil_03/leis/l8245.htm (lida 2026-12-15, pela aula 6.5): art. 19 (revisão judicial depois de três anos), art. 54-A (atípico; §1º renúncia à revisão; §2º multa até a soma dos aluguéis restantes) · **Res. CVM 175, Suplemento J**, https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid.pdf (conferido na checagem do caderno, lido 2026-12-15) · **CVM, Dados Abertos, informe trimestral FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_TRIMESTRAL/DADOS/inf_trimestral_fii_2026.zip (arquivo de 12/12/2026, lido 2026-12-15), HGLG11 (CNPJ 11.728.688/0001-47), 30/09/2026, tabela "complemento": vencimento em % da receita do fundo por faixa (até 3 meses 11,6%; 3–6 3,8%; 6–9 3,2%; 9–12 5,1%; … acima de 36 meses 41,1%; soma das faixas 78,0% da receita do fundo); indexadores em % do valor dos contratos (IPCA 79,4%; IGP-M 12,8%); texto "Contratos típicos que seguem a lei do inquilinato… bem como contratos atípicos de locação"; contas nossas: até 12 meses = 23,7% da receita do fundo (30,4% da receita das faixas); acima de 36 meses = 52,6% da receita das faixas; WALT estimado pelos pontos médios das faixas com "acima de 36" = 36 meses: **≈ 2,0 anos (piso)**; com "acima de 36" = 5 anos: ≈ 3,1; = 7 anos: ≈ 4,1 **[análise]** · **Relatório gerencial HGLG11, nov/2026**, Fundos.NET id 1407904 (lido 2026-12-15, pela aula 7.10): vacância física 2,9% × financeira 4,2% · faixas, "vacância caindo > estável > subindo", pergunta de localização e laudo: **[análise]** · exemplos com fundos inventados: **[exemplo]** |
| Caso real | O fundo de galpões do módulo 7 (**HGLG11**), visto pela pergunta 3 (caso de estudo, não recomendação): vacância física 2,9% e financeira 4,2% (relatório de nov/2026); contratos típicos e atípicos; 79,4% do valor dos contratos em IPCA e 12,8% em IGP-M; e uma escada de vencimentos em que ~24% da receita do fundo vence em até 12 meses e ~41% depois de 3 anos (informe trimestral, 30/09/2026). O WALT não aparece no informe: pelas faixas, ele é de pelo menos uns 2 anos, e o número exato depende do relatório. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M8 §3.1 no formato módulo → aulas, sem perder número; banco B4 (P4), B9 (P8), B11 (teste 3; P14) e Checagem 4 (P7). Ensina o **WALT** (prometido na aula 6.5 A4) e, com dado conferido, a estimativa pelas faixas do informe trimestral (o caderno só dizia "estime pelas faixas"). Acrescenta o laudo (linha da GRADE: "…e laudo") como conferência contra o cap rate implícito (aula 7.11 A2). **Decisão aplicada por recomendação (dono avalia), GRADE D8:** não há faixa de vacância, WALT ou cap rate com fonte; a aula ensina a leitura e não fixa cortes. Também D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um galpão alugado a uma grande empresa. A empresa sai, o galpão fica vazio. Três perguntas aparecem uma a uma: "alguém alugaria?", "por quanto?", "em quanto tempo?".

**NARRAÇÃO:**
Imagine que o inquilino de um galpão saia amanhã. Alguém alugaria esse galpão? Por quanto? Em quanto tempo? Essas três perguntas resumem a qualidade de um imóvel. Esta aula é a pergunta três do checklist para os fundos de tijolo: a qualidade do que está por baixo é boa?

### 2. O conceito: o imóvel, o contrato e o prazo (≈ 1 min 55 s)

**TELA:** um imóvel no centro, com cinco etiquetas em volta. "Vacância: física e financeira, e a tendência". "Inadimplência". "Contrato: típico ou atípico". "Prazo: WALT e quando vence". "Localização e qualidade: se o inquilino saísse amanhã…". Embaixo, a conta do WALT: "contrato A = 60% da receita, faltam 8 anos · B = 40%, faltam 2 anos → WALT = 0,6 × 8 + 0,4 × 2 = 5,6 anos".

**NARRAÇÃO:**
A qualidade de um fundo de tijolo se lê em cinco coisas.
A **vacância**, física e financeira, que você calculou na aula sete dez. Mais do que o número de hoje, importa a tendência de doze a vinte e quatro meses: caindo é bom sinal; parada alta há anos sugere problema de localização ou de imóvel.
A **inadimplência**: aluguel devido e não pago. Num fundo com poucos inquilinos, um só atrasado derruba o provento.
O **contrato**: típico ou atípico, da aula seis cinco. O típico pode ser revisado na Justiça depois de três anos; o atípico, feito sob medida, pode travar a revisão e ter multa de saída até a soma dos aluguéis que faltam.
O **prazo**. Aqui entra um número novo, prometido na aula seis cinco: o **WALT**, sigla em inglês para prazo médio restante dos contratos, ponderado pela receita. Cada contrato pesa pelo quanto do aluguel ele representa. Um exemplo: o contrato A é sessenta por cento da receita e faltam oito anos; o B é quarenta por cento e faltam dois. WALT: zero vírgula seis vezes oito, mais zero vírgula quatro vezes dois. Cinco vírgula seis anos. Mais longo quer dizer mais anos de renda contratada.
E a **localização e qualidade**, a pergunta da abertura: se o inquilino saísse amanhã, alguém alugaria este imóvel, por quanto e em quanto tempo?

### 3. Exemplo real: o fundo de galpões, pela pergunta 3 (≈ 1 min 35 s)

**TELA:** o HGLG11 em quatro cartões. "Vacância (relatório de nov/2026): física 2,9% · financeira 4,2%". "Contratos (informe trimestral, set/2026): típicos e atípicos". "Indexadores (% do valor dos contratos): IPCA 79,4% · IGP-M 12,8%". "Vencimentos (% da receita do fundo): até 12 meses ≈ 24% · acima de 36 meses ≈ 41%". Uma escada de barras por faixa, com o primeiro degrau (até 3 meses, 11,6%) em destaque. Rodapé: "CVM, informe trimestral FII 2026; relatório gerencial HGLG11 nov/2026 (Fundos.NET id 1407904) · caso de estudo, não recomendação".

**NARRAÇÃO:**
O fundo de galpões do módulo sete, agora pela pergunta três.
A vacância era baixa: dois vírgula nove por cento da área e quatro vírgula dois da receita, no relatório de novembro de 2026.
O fundo declara à CVM contratos típicos e atípicos, e a maior parte do valor dos contratos é corrigida pelo IPCA; uns treze por cento, pelo IGP-M.
E a escada dos vencimentos, no informe de setembro de 2026: perto de vinte e quatro por cento da receita do fundo vencia em até doze meses, sendo quase doze só nos três primeiros meses. E uns quarenta e um por cento vencia depois de três anos.
Leia como analista: a vacância está baixa, mas há uma fatia relevante de contratos para renovar ou renegociar no curto prazo. A pergunta seguinte é se esses galpões, nesses lugares, se alugam fácil. É isso que a localização responde.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Atípico longo: renda previsível, revisão travada, multa alta" × "imóvel feito para um inquilino só: difícil de realugar se ele quebrar ou sair no fim". Etiqueta: "renda mais segura, risco mais concentrado".

**NARRAÇÃO:**
O que você abre mão. O contrato atípico dá renda previsível e difícil de romper. Mas o imóvel costuma servir bem só àquele inquilino. Se ele quebrar, ou sair no fim do contrato, pode ser difícil realugar. Renda mais segura enquanto dura, risco mais concentrado quando acaba.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "abra o mapa: olhe o que há em volta do imóvel e quantos galpões vagos existem na mesma rodovia".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: abra o endereço do imóvel num mapa. Veja o que há em volta, a distância da rodovia ou do centro, e se há outros imóveis parecidos vagos por perto. Em dez minutos, você entende melhor a pergunta da abertura.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o WALT, e estimá-lo pelas faixas", "A2 · quando vence e em que índice", "A3 · localização, padrão e o laudo", "A4 · onde achar, e bom, médio, ruim", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: vacância pela tendência, inadimplência, tipo de contrato, prazo e localização. Agora, cinco partes: o WALT com mais contas, a escada de vencimentos e o índice, a localização e o laudo, onde achar cada dado e as faixas, e as crenças erradas.

#### A1 — O WALT, e estimá-lo pelas faixas

**TELA:** primeiro, um fundo "[exemplo]" com três contratos: "A 50% · 10 anos · B 30% · 4 anos · C 20% · 1 ano → 0,5 × 10 + 0,3 × 4 + 0,2 × 1 = 6,4 anos". Ao lado, em vermelho: "média simples (10 + 4 + 1) ÷ 3 = 5 anos ✗ (ignora o peso)". Depois, as faixas do informe trimestral do HGLG11 (set/2026), com o ponto médio de cada uma: "0–3 m → 1,5 m · 3–6 → 4,5 · … · 33–36 → 34,5 · acima de 36 → ?". "Se 'acima de 36' = 36 meses → WALT ≈ 2,0 anos (piso)" · "= 5 anos → ≈ 3,1" · "= 7 anos → ≈ 4,1". Etiqueta: "faixa aberta: o informe dá um piso, não o número; o número exato está no relatório, quando o gestor publica". Rodapé: "contas nossas [análise]".

**NARRAÇÃO:**
O WALT, de novo, com três contratos. A é metade da receita, faltam dez anos. B é trinta por cento, faltam quatro. C é vinte por cento, falta um. Zero vírgula cinco vezes dez, cinco. Mais zero vírgula três vezes quatro, um vírgula dois. Mais zero vírgula dois vezes um, zero vírgula dois. Seis vírgula quatro anos.
O erro mais comum é a média simples: dez mais quatro mais um, dividido por três, cinco anos. Ela trata o contrato pequeno igual ao grande.
Muitos relatórios gerenciais trazem o WALT pronto. Quando não trazem, há um caminho oficial: o informe trimestral não tem um campo de WALT, mas tem a receita que vence em cada faixa de prazo. Pegue o meio de cada faixa: um mês e meio para a de zero a três, quatro e meio para a de três a seis, e assim por diante. Multiplique pelo peso de cada faixa e some.
O problema é a última faixa: acima de trinta e seis meses não tem fim. No fundo de galpões, contando essa faixa como exatamente três anos, o WALT sai em uns dois anos. Isso é um **piso**: o verdadeiro é maior. Se os contratos longos tiverem em média cinco anos, ele vai a uns três; se tiverem sete, a uns quatro. O informe dá o piso; o número exato, só o relatório ou o gestor.

#### A2 — Quando vence e em que índice

**TELA:** duas escadas de vencimento de fundos "[exemplo]" com o mesmo WALT de 4 anos. "Fundo X: vencimentos espalhados, ~10% da receita por ano". "Fundo Y: 45% da receita vence no mesmo ano". Embaixo, os indexadores: "IPCA · IGP-M · revisões à frente (típicos com 3 anos ou mais) podem mexer na renda para os dois lados".

**NARRAÇÃO:**
O WALT é uma média, e médias escondem. Dois fundos de exemplo têm o mesmo WALT de quatro anos. No primeiro, os vencimentos estão espalhados, uns dez por cento da receita por ano. No segundo, quarenta e cinco por cento da receita vence no mesmo ano. O segundo tem um ano de risco concentrado: se vários inquilinos saírem juntos, a vacância sobe de uma vez. Por isso, além do WALT, olhe **quando** os contratos vencem; a escada do informe trimestral mostra isso.
E olhe o **índice**. A maioria dos aluguéis é corrigida pelo IPCA ou pelo IGP-M. Os dois são índices de inflação, mas medem coisas diferentes e, em alguns anos, se afastam bastante. E os contratos típicos com mais de três anos podem passar por revisão, para cima ou para baixo, conforme o aluguel de mercado. Muitas revisões à frente, num mercado em queda, são risco; num mercado em alta, oportunidade.

#### A3 — Localização, padrão e o laudo

**TELA:** a pergunta da abertura vira um roteiro de quatro itens. "1 · a vacância da região, citada no relatório" · "2 · a idade e o padrão do imóvel" · "3 · o crédito dos inquilinos: empresas grandes, setores diferentes" · "4 · o laudo: valor por m² e cap rate do laudo × cap rate implícito pelo preço (aula 7.11)". Um alerta: "laudo velho ou otimista → o desconto do mercado pode estar certo".

**NARRAÇÃO:**
A pergunta da localização não tem fórmula, mas tem roteiro.
Primeiro, a vacância da região: muitos relatórios citam a taxa de vacância do mercado onde o imóvel está. Um galpão vazio numa região com muito galpão vazio demora a alugar.
Segundo, a idade e o padrão: um imóvel novo, de padrão alto, compete melhor do que um antigo quando os dois estão vagos.
Terceiro, o crédito dos inquilinos: empresas grandes, de setores diferentes, pagam com mais regularidade e saem menos de surpresa.
Quarto, o **laudo**, a avaliação do imóvel feita por um avaliador. Na aula sete onze, você comparou o cap rate do laudo com o cap rate implícito pelo preço da bolsa. Aqui, ele vira uma conferência de qualidade: se o mercado paga um cap rate bem acima do laudo, ou desconfia do laudo ou desconfia do imóvel. Confira a data do laudo: um laudo velho, feito antes de a região mudar, pode estar otimista.

#### A4 — Onde achar, e bom, médio, ruim

**TELA:** dois documentos. "Relatório gerencial: vacância física e financeira, inadimplência, lista de inquilinos, vencimentos, às vezes o WALT, a vacância da região". "Informe trimestral (Res. CVM 175, Supl. J): por imóvel, área, % de vacância, % de inadimplência, % das receitas do fundo e setores dos inquilinos acima de 10% da receita do imóvel (1.1.2.1.1); contratos por faixa de vencimento (1.1.2.1.2) e por indexador (1.1.2.1.3); cláusulas de reajuste e revisão (1.1.2.1.4); contratos fora do padrão (1.1.2.1.5)". Embaixo, a régua sem números: "vacância caindo > estável > subindo · contratos longos com inquilinos de bom crédito > curtos e concentrados · faixas de vacância, WALT e cap rate: sem fonte de mercado".

**NARRAÇÃO:**
Onde achar. O **relatório gerencial** traz a vacância, a inadimplência, a lista de inquilinos, os vencimentos e, às vezes, o WALT. O **informe trimestral**, que tem formato fixado pela CVM, traz por imóvel a área, a vacância, a inadimplência, a parte das receitas do fundo e os setores dos inquilinos acima de dez por cento da receita do imóvel; traz os contratos por faixa de vencimento e por indexador; e traz as cláusulas de reajuste e revisão e os contratos que fogem do padrão.
E o bom, médio e ruim. A pesquisa do curso procurou faixas de vacância, de WALT e de cap rate com fonte oficial ou institucional, e não achou. Qualquer número de corte aqui é escolha de quem investe. O que vale sem número: vacância caindo é melhor que estável, e estável é melhor que subindo; contratos longos com inquilinos de bom crédito são melhores que contratos curtos e concentrados.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "Atípico é sempre melhor." "Vacância zero = imóvel excelente." "WALT longo = renda garantida." "O laudo diz quanto o imóvel vale." Respostas: "o imóvel feito para um pode não servir a outro"; "e o que vence no ano que vem?"; "o inquilino pode quebrar; a multa só existe se ele pagar"; "o laudo é uma opinião datada".

**NARRAÇÃO:**
As crenças erradas.
"Atípico é sempre melhor, porque o inquilino não sai." Ignora o fim do contrato e a quebra do inquilino, e o imóvel feito sob medida que demora a achar outro.
"Vacância zero é imóvel excelente." Pode ser, ou pode ser um imóvel cheio com metade dos contratos vencendo no ano que vem. Olhe a escada.
"WALT longo é renda garantida." Contrato longo protege enquanto o inquilino existe e paga. Uma multa de saída só vale se houver dinheiro para pagá-la.
"O laudo diz quanto o imóvel vale." O laudo é a opinião de um avaliador numa data. O preço que alguém pagaria hoje pode ser outro; o desconto da bolsa às vezes é o mercado discordando do laudo.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, a ficha da pergunta três a partir do relatório. Depois, o WALT pelas faixas e a localização.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: relatório gerencial que eu baixei] Monte a pergunta 3 de solidez para este fundo de tijolo: vacância física e financeira e a tendência, inadimplência, típicos × atípicos, WALT. Cite a página." Marcas: "números com página ✓"; "'vacância baixa, imóveis de qualidade' sem falar dos vencimentos ✗"; "WALT 'estimado' sem dizer como ✗".

**NARRAÇÃO:**
Dê à IA o relatório e peça a ficha da pergunta três com a página de cada número. Confira se ela olhou a tendência, e não só o número do mês, e se falou dos vencimentos. Se aparecer um WALT que não está no relatório, peça a conta.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · [cole as faixas de vencimento do informe trimestral] Estime o WALT." Confira: "usou o ponto médio e chamou o resultado de piso, por causa da faixa aberta ✓"; "deu um número exato ✗"; "fez a média das faixas sem peso ✗". "2 · Este galpão em [endereço] se alugaria fácil se o inquilino saísse?" Confira: "listou o que verificar (vacância da região, padrão, acesso) e disse que precisa de dado ✓"; "afirmou 'região valorizada' sem fonte ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, cole as faixas de vencimento do informe e peça o WALT. A resposta boa usa o ponto médio, pesa cada faixa e chama o resultado de piso, por causa da faixa aberta. Desconfie de um número exato.
Segundo, pergunte se um imóvel se alugaria fácil. A resposta boa lista o que verificar e pede dados. Desconfie de adjetivos como "região valorizada" sem fonte.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: pergunta 3 no papel, a qualidade do crédito".

**NARRAÇÃO:**
Resumindo: no tijolo, qualidade é vacância caindo, inquilinos que pagam, contratos longos que não vencem todos juntos, e um imóvel que outro inquilino alugaria amanhã.
Na próxima aula, a mesma pergunta três, nos fundos de papel: a qualidade do crédito.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Contratos de um fundo: A = 45% da receita, faltam 6 anos; B = 35%, faltam 3 anos; C = 20%, faltam 9 anos. Calcule o WALT. *(→ §2, A1)*
2. Dois fundos de lajes com vacância financeira de 9%. No X, a vacância caiu de 15% para 9% em 18 meses; no Y, subiu de 3% para 9%, e 40% da receita vence no próximo ano. Qual preocupa mais na pergunta 3, e por quê? *(→ §2, A2; aula 7.10 A4)*
3. Um fundo de tijolo com um único galpão, contrato atípico de 12 anos com uma grande varejista, paga DY 10%. Ele passa na pergunta 2? E na 3? O que você abre mão ao aceitá-lo? *(→ §2, §4, A5; aula 8.3 §2)*

<details><summary>Respostas</summary>

1. 0,45 × 6 + 0,35 × 3 + 0,2 × 9 = 2,7 + 1,05 + 1,8 = **5,55 anos**. (§2, A1)
2. O **Y**: tendência de alta e vencimentos concentrados no ano que vem (risco de vacância subir de uma vez). O X está alugando o que tinha vago. (§2, A2)
3. Pergunta 2: **falha** (monoativo, um inquilino = concentração máxima). Pergunta 3: contrato forte (atípico, longo, bom inquilino), mas a qualidade depende de "alguém alugaria este galpão se ela saísse?". Abre mão de diversificação em troca de previsibilidade; se aceitar, é exceção consciente e registrada. (§2, §4, A5; aula 8.3 §2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 35 min, fora do vídeo)

1. Use o FII de tijolo do exercício da aula 8.3 (caso de estudo, não recomendação), o último relatório e o informe trimestral mais recente da CVM (A4; aula 6.5 A4).
2. Anote a vacância física e financeira dos últimos 4 relatórios e diga a tendência (§2; aula 7.10 A1, A4).
3. Calcule o WALT se o relatório trouxer os contratos; se não, estime o piso pelas faixas do informe trimestral (A1).
4. Marque a fatia da receita que vence em até 12 meses e os indexadores (A2).
5. Para o maior imóvel, responda à pergunta de localização com os quatro itens (A3), marcando "não verificado" onde não achar dado.
6. Escreva a nota da pergunta 3 (boa, atenção, fraca) com o dado que a justifica (A4).

## Frase-resumo

> **No tijolo, qualidade é vacância caindo, inquilinos que pagam, contratos longos que não vencem todos juntos e um imóvel que outro inquilino alugaria amanhã.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| WALT | prazo médio restante dos contratos, ponderado pela receita de cada um |
| Escada de vencimentos | parte da receita que vence em cada faixa de prazo |
| Piso do WALT | estimativa pelas faixas, contando a faixa aberta (acima de 36 meses) como 36 meses |
| Revisional | revisão judicial do aluguel ao preço de mercado, possível no típico depois de 3 anos (Lei 8.245, art. 19) |
| Atípico (built-to-suit) | contrato sob medida; revisão pode ser renunciada e a multa de saída pode chegar aos aluguéis restantes (art. 54-A) |
| Laudo de avaliação | opinião datada de um avaliador sobre o valor do imóvel |
| Pergunta de localização | se o inquilino saísse amanhã, alguém alugaria, por quanto e em quanto tempo? |
