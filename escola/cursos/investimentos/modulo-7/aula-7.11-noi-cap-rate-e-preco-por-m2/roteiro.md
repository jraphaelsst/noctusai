# Aula 7.11 — NOI, cap rate e preço por m²

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~11,5 min de narração (≈ 2.020 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica o NOI (renda operacional líquida) de um fundo de tijolo; calcula o valor do fundo para o mercado (preço × cotas + dívida − caixa), o cap rate implícito (NOI ÷ esse valor), o cap rate do laudo (NOI ÷ valor do laudo) e o preço por m² (valor ÷ ABL); compara o cap rate com o Tesouro IPCA+ respeitando "real com real" e "líquido com líquido"; calcula o preço justo da cota por um cap rate exigido; diz o que falta para comparar o preço por m² com o custo de construir; e refuta "cap rate alto é sempre barato". |
| Pré-requisito | Aulas 7.10 (o aluguel que de fato entra → aula 7.10 A1), 7.6 (P/VP e o laudo → aula 7.6 A1, A2) e 3.10 (a régua: IPCA+ real e líquido → aula 3.10 A1, A3); usa "juros sobem, preço cai" no tijolo (→ aula 6.4 A2), a taxa real (→ aula 1.4 A1) e a renda líquida de um imóvel (→ aula 6.2 A2) |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §5.3 (NOI, valor do fundo para o mercado, cap rate implícito, preço por m²; exemplo `05` §4a: 10 milhões de cotas a R$ 100, caixa R$ 20 milhões, sem dívida, NOI R$ 85 milhões, laudo R$ 1.100 milhões, ABL 100.000 m² → R$ 980 milhões, 8,67% × 7,73%, R$ 9.800/m²; contra o Tesouro IPCA+ 7,49% em 14/12/2026, "≈ 1,2 ponto a mais"; "é o P/VP do §3 visto pelo aluguel"; custo de reposição "ainda não foi pesquisado [não verificado]") (GRADE: "§5.3 Cap rate e preço por m² → 7.11"); O8; banco B9 · `05-valuation-e-preco-justo.md` §4a (fórmulas: EV de mercado = preço × cotas + dívida − caixa; cap implícito = NOI 12m ÷ EV; cap do laudo = NOI ÷ laudo; preço justo por cap exigido = (NOI ÷ cap + caixa − dívida) ÷ cotas → R$ 108,25 (8%), R$ 96,44 (9%), R$ 87,00 (10%); cap ≈ r_real − g_real; custo implícito por m² × custo de reposição; VP R$ 112, P/VP 0,89) e §4d (P/VP no tijolo depende do laudo; comparar cap implícito × cap do laudo × transações) · `02` §4 (cap rate = NOI ÷ valor; comparar com o juro real da NTN-B; "juro alto puxa cap rate para cima e valor para baixo", fonte T4) · `10` Réguas (Tesouro IPCA+ 2035: 7,49% real, compra 14/12/2026, Tesouro Transparente) · aula 3.10 A1 (IPCA+ 2035 real e líquido: 5,68%) · **Fundos.NET, Relatório Gerencial do Pátria Log (HGLG11), novembro/2026**, id 1407904, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1407904&cvm=true (entregue 10/12/2026, lido 2026-12-15): valor de mercado R$ 6,9 bilhões, patrimônio líquido R$ 7,8 bilhões, P/VP 0,88x, ABL 2.275.227 m², "Valor médio do Portfólio (mercado)" R$ 3.306/m², "Aluguel Médio do Portfólio" R$ 28,9/m², vacância física 2,9%, financeira 4,2%; definição exata desses dois campos no glossário do gestor (link "clique aqui" do PDF): **[não verificado: glossário não aberto]**; "R$ 28,9 por m² por mês" lido pela ordem de grandeza (galpão) **[análise]** · renda bruta anual por m² ÷ valor de mercado por m² = 28,9 × 12 ÷ 3.306 ≈ 10,5%: **[análise]**, conta nossa, não é cap rate (sem vacância nem custos) · comparação com o IPCA+ líquido (5,68%) e o efeito das despesas do fundo: **[análise]** · custo de reposição por m²: **[não verificado]** (GRADE, lacuna L4: sem fonte; não pesquisado) · exemplos inventados: **[exemplo]** |
| Caso real | O relatório gerencial do Pátria Log (HGLG11) de novembro de 2026 mostra o "valor médio do portfólio a preço de mercado", R$ 3.306 por m², ao lado do aluguel médio, R$ 28,9 por m² por mês, com P/VP de 0,88. Daí sai, em conta nossa, uma renda bruta de cerca de 10,5% ao ano sobre o valor que o mercado paga por metro. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §5.3 no formato módulo → aulas, com o exemplo de `05` §4a e o caso real novo do HGLG11. Traz de `05` §4a o preço justo pelo cap rate exigido (não estava no caderno). **Correção de método em relação ao caderno:** o caderno comparava o cap rate (8,67%) com o IPCA+ 2035 **bruto** (7,49%) e achava ~1,2 ponto; a aula mostra essa conta e a versão "líquido com líquido" da aula 3.10 (IPCA+ real líquido 5,68% → ~3,0 pontos), e explica que o cap rate ainda não desconta as despesas do fundo [análise]. Banco: B9 (como P5). Custo de reposição segue [não verificado] (lacuna L4). Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D2 (aula AF7 dentro do módulo), D6 (Com a IA), D7 (Da prática [análise]); D8 (o cap rate exigido não é escolhido pela aula: ela mostra as opções). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma cota de FII de tijolo na tela da corretora. Ao lado, uma chave e um contrato de aluguel. Um balão: "quanto de aluguel por ano você compra com o preço de hoje?".

**NARRAÇÃO:**
Quem compra um apartamento para alugar faz uma conta simples: quanto o aluguel rende sobre o que eu paguei. Quem compra a cota de um fundo de tijolo pode fazer a mesma conta, só que para o fundo inteiro. Esta aula ensina essa conta, e contra o que comparar o resultado.

### 2. O conceito: NOI, cap rate e preço por m² (≈ 2 min)

**TELA:** quatro cartões, um de cada vez. "NOI (renda operacional líquida) = aluguel recebido − custos do imóvel que ficam com o fundo (condomínio e IPTU de área vaga, manutenção)". "Valor do fundo para o mercado = preço da cota × número de cotas + dívida − caixa". "Cap rate implícito = NOI de 12 meses ÷ valor do fundo para o mercado". "Preço por m² = valor do fundo para o mercado ÷ ABL". Rodapé: "ABL = área bruta locável, a área que pode ser alugada".

**NARRAÇÃO:**
Quatro peças.
A primeira é o **NOI**, a sigla em inglês de renda operacional líquida. É o aluguel que o fundo recebeu, menos os custos do imóvel que ficam com ele: o condomínio e o IPTU das áreas vagas, a manutenção. É o aluguel que de fato sobra do imóvel, antes das despesas do próprio fundo, como a taxa de administração.
A segunda é o **valor do fundo para o mercado**: o preço da cota vezes o número de cotas, mais a dívida, menos o caixa. Soma-se a dívida porque quem compra o fundo inteiro herda o que ele deve; tira-se o caixa porque esse dinheiro não é imóvel.
A terceira é o **cap rate implícito**: o NOI de doze meses dividido por esse valor. É o aluguel por ano que você compra, em percentual, pelo preço de hoje. Cap rate vem do inglês, taxa de capitalização.
A quarta é o **preço por metro quadrado**: o mesmo valor dividido pela área bruta locável, a ABL, que é a área que pode ser alugada.
Uma ideia junta tudo: o cap rate é para o imóvel o que o rendimento é para a cota. Quanto mais barato o preço, maior o cap rate; quanto mais caro, menor.

### 3. Exemplo real: quanto o mercado paga por metro (≈ 1 min 30 s)

**TELA:** a página de indicadores do relatório gerencial do Pátria Log (HGLG11), novembro de 2026: "valor de mercado R$ 6,9 bilhões · patrimônio líquido R$ 7,8 bilhões · P/VP 0,88 · ABL 2.275.227 m² · valor médio do portfólio (mercado) R$ 3.306/m² · aluguel médio do portfólio R$ 28,9/m²". Uma conta, marcada "[conta nossa]": "28,9 × 12 = R$ 346,80 por m² por ano · 346,80 ÷ 3.306 ≈ 10,5% de aluguel bruto sobre o preço de mercado". Uma etiqueta: "não é o cap rate: falta tirar vacância e custos (NOI)". Rodapé: "Fundos.NET, id 1407904, lido em 15/12/2026 · caso de estudo, não recomendação".

**NARRAÇÃO:**
Um caso real. O Pátria Log, fundo de galpões logísticos, mostra no relatório de novembro de 2026 quanto o mercado está pagando pelo portfólio dele: três mil trezentos e seis reais por metro quadrado, em média. Ao lado, o aluguel médio: vinte e oito reais e noventa por metro, por mês.
Com esses dois números, uma conta nossa. Vinte e oito e noventa vezes doze meses dá trezentos e quarenta e seis reais e oitenta de aluguel por metro, por ano. Dividido pelos três mil trezentos e seis que o mercado paga por metro: perto de dez e meio por cento ao ano.
Cuidado com o nome: isso ainda **não** é o cap rate. É o aluguel bruto, como se tudo estivesse alugado e não houvesse custo. O NOI tira a vacância, que você aprendeu a medir na aula anterior, e os custos do imóvel. Mesmo assim, a conta mostra a ideia: o preço da cota define quanto aluguel você está comprando. E o P/VP de zero vírgula oitenta e oito diz que o mercado paga menos do que o laudo diz que os imóveis valem.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "uma conta que todo fundo de tijolo permite". Do outro: "NOI nem sempre publicado", "laudo uma vez por ano", "dívida e caixa em outros documentos". Etiqueta: "estimativa, não verdade".

**NARRAÇÃO:**
O cap rate é uma das poucas contas que deixam comparar fundos de tijolo com imóveis e com o Tesouro. O preço é o trabalho e a incerteza: nem todo relatório publica o NOI, o laudo é feito uma vez por ano, e a dívida e o caixa estão em documentos diferentes. O resultado é uma estimativa. Útil, mas uma estimativa.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "calcule o cap rate implícito e o do laudo lado a lado; a distância entre os dois é a pergunta, não a resposta".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: calcule sempre os dois cap rates, o do preço e o do laudo, lado a lado. Quando eles se afastam, o mercado e o avaliador discordam. Descobrir quem tem razão é a sua análise.

### 6. Aprofundando (≈ 5 min 40 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · NOI e o valor do fundo para o mercado", "A2 · cap rate implícito × cap rate do laudo", "A3 · contra o Tesouro IPCA+", "A4 · preço por m² e preço justo pelo cap rate", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o NOI é o aluguel que sobra do imóvel, o cap rate é esse aluguel sobre o valor que o mercado paga, e o preço por metro diz quanto se paga pelo espaço. Agora, cinco partes: as contas passo a passo, os dois cap rates, a comparação com o Tesouro, o preço por metro e o preço justo, e as crenças erradas.

#### A1 — NOI e o valor do fundo para o mercado

**TELA:** um fundo de exemplo, marcado "[exemplo]": "10 milhões de cotas a R$ 100 · caixa R$ 20 milhões · sem dívida · NOI de 12 meses R$ 85 milhões · laudo dos imóveis R$ 1.100 milhões · ABL 100.000 m²". Passo 1: "valor para o mercado = 10 mi × 100 + 0 − 20 = R$ 980 milhões". Ao lado, o NOI montado: "aluguel recebido (aula 7.10: o que entrou, não o potencial) − condomínio e IPTU de área vaga − manutenção = NOI". Um cartão: "a taxa de administração e as outras despesas do fundo saem depois do NOI".

**NARRAÇÃO:**
As contas com um fundo de exemplo. Dez milhões de cotas a cem reais; vinte milhões em caixa; nenhuma dívida; NOI de doze meses de oitenta e cinco milhões; laudo dos imóveis de um bilhão e cem milhões; e cem mil metros de área bruta locável.
Primeiro, o NOI. Ele parte do aluguel que **entrou**, não do potencial. É aí que a vacância financeira e a inadimplência da aula anterior aparecem: o que não entrou não está no NOI. Depois, tiram-se os custos do imóvel que ficam com o fundo. A taxa de administração e as outras despesas do fundo vêm depois do NOI: é por isso que o provento é sempre menor que o NOI.
Segundo, o valor para o mercado. Dez milhões de cotas vezes cem reais, um bilhão. Mais a dívida, zero. Menos o caixa, vinte milhões. Novecentos e oitenta milhões de reais.
Se o fundo tivesse uma dívida de cem milhões, o valor subiria para um bilhão e oitenta: quem compra o fundo inteiro assume a dívida. A dívida de um fundo, e onde achá-la, é a próxima aula.

#### A2 — Cap rate implícito × cap rate do laudo

**TELA:** o mesmo exemplo. "Cap rate implícito = 85 ÷ 980 = 8,67%". "Cap rate do laudo = 85 ÷ 1.100 = 7,73%". Uma seta entre os dois: "o mercado pede ~0,9 ponto a mais que o laudo". Ao lado, o P/VP: "VP por cota = (1.100 + 20) ÷ 10 = R$ 112 · P/VP = 100 ÷ 112 = 0,89". Etiqueta: "cap implícito > cap do laudo ⇔ P/VP < 1 (o mesmo desconto, visto pelo aluguel)".

**NARRAÇÃO:**
Com o NOI e os dois valores, saem dois cap rates.
O **implícito**, pelo preço da bolsa: oitenta e cinco divididos por novecentos e oitenta, oito vírgula sessenta e sete por cento.
O **do laudo**, pelo valor que o avaliador deu aos imóveis: oitenta e cinco divididos por um bilhão e cem, sete vírgula setenta e três por cento.
O mercado está pedindo quase um ponto a mais de aluguel por real investido do que o laudo sugere. Ou ele desconfia do laudo, ou exige mais retorno para correr esse risco.
Agora olhe o mesmo fundo pelo P/VP, da aula de preço e patrimônio. O valor patrimonial é o laudo mais o caixa, um bilhão cento e vinte milhões, dividido por dez milhões de cotas: cento e doze reais por cota. A cota a cem dá P/VP de zero vírgula oitenta e nove. É o mesmo desconto, visto de dois lados: P/VP abaixo de um e cap rate implícito acima do laudo dizem a mesma coisa. Num fundo de tijolo, o cap rate ajuda a entender **por que**: ele mostra quanto de aluguel aquele desconto compra.

#### A3 — Contra o Tesouro IPCA+

**TELA:** duas réguas. "Real com real: o aluguel costuma ser reajustado pela inflação → o cap rate se parece com um rendimento real (aula 1.4)". "IPCA+ 2035 em 14/12/2026: 7,49% real, bruto". "Ganho real líquido do mesmo título: 5,68% (aula 3.10 A1)". Duas contas: "8,67 − 7,49 ≈ +1,2 ponto (conta do caderno, contra o bruto)"; "8,67 − 5,68 ≈ +3,0 pontos (líquido com líquido, aula 3.10 A3)". Um cartão amarelo, "[análise]": "mas o cap rate ainda não tirou as despesas do fundo nem a vacância futura; o prêmio verdadeiro fica entre os dois". Depois: "cap rate ≈ juro real exigido − crescimento real do aluguel".

**NARRAÇÃO:**
Contra o quê comparar um cap rate?
Como o aluguel costuma ser reajustado pela inflação, como você viu na aula dos segmentos, o cap rate se parece com um rendimento **real**: um ganho acima da inflação. Então a comparação natural é com o Tesouro IPCA mais, que também paga um ganho real. Em catorze de dezembro de 2026, o IPCA mais 2035 pagava sete vírgula quarenta e nove por cento ao ano acima da inflação.
A conta mais simples: oito vírgula sessenta e sete menos sete vírgula quarenta e nove, um vírgula dois ponto a mais, por um imóvel que pode ficar vago. Mas lembre da regra da aula da régua: líquido com líquido. A renda do fundo é isenta para você; o Tesouro paga imposto. O ganho real **líquido** do mesmo título, que você calculou naquela aula, era cinco vírgula sessenta e oito. Contra ele, a diferença sobe para perto de três pontos.
Qual das duas vale? Raciocínio nosso: nenhuma é exata. O cap rate ainda não tirou a taxa de administração e as outras despesas do fundo, e supõe que o aluguel de hoje continua. Por isso, o prêmio de verdade fica em algum lugar entre as duas contas. O que você não pode fazer é misturar: cap rate real contra o CDI, que é nominal, ou um número isento contra um bruto sem dizer.
E uma relação para guardar, de um documento de pesquisa do curso: o cap rate fica perto do juro real que o investidor exige menos o crescimento real do aluguel. Se o aluguel cresce acima da inflação, o mercado aceita um cap rate menor. Se o juro real sobe, o cap rate exigido sobe, e o preço cai. É a conta da aula dos segmentos de tijolo, juros sobem e preço cai, escrita com aluguel.

#### A4 — Preço por m² e preço justo pelo cap rate

**TELA:** primeiro, o preço por m²: "980 milhões ÷ 100.000 m² = R$ 9.800 por m²". Ao lado, o caso real: "HGLG11, nov/2026: R$ 3.306 por m² (valor médio do portfólio a mercado, segundo o gestor)". Um cartão: "comparar com o custo de construir um imóvel igual hoje (custo de reposição): [não verificado: sem fonte pesquisada]". Depois, o preço justo, marcado "[exemplo]": "preço justo = (NOI ÷ cap rate exigido + caixa − dívida) ÷ cotas". Tabela: "cap exigido 8% → (85 ÷ 0,08 + 20 − 0) ÷ 10 = R$ 108,25 · 9% → R$ 96,44 · 10% → R$ 87,00". Etiqueta: "cota a R$ 100".

**NARRAÇÃO:**
Duas contas que saem das mesmas peças.
A primeira é o **preço por metro quadrado**. No exemplo, novecentos e oitenta milhões divididos por cem mil metros: nove mil e oitocentos reais por metro. No caso real, o gestor informa três mil trezentos e seis por metro, porque galpão logístico custa muito menos por metro do que um escritório de exemplo.
Para que serve? Para comparar com o **custo de reposição**: quanto custaria comprar um terreno parecido e construir um imóvel igual hoje. Se o mercado paga pelo fundo bem menos que esse custo, é difícil alguém construir um concorrente novo ao lado, e isso protege o aluguel. O curso ainda não tem uma fonte confiável para o custo de construção por tipo de imóvel; por isso a conta fica aqui como ideia, sem número de referência.
A segunda é o **preço justo pelo cap rate**. É a conta do cap rate de trás para a frente: você escolhe o cap rate que exige e calcula quanto pagaria. O NOI dividido pelo cap rate exigido dá o valor dos imóveis; soma-se o caixa, tira-se a dívida e divide-se pelo número de cotas.
No exemplo: exigindo oito por cento, oitenta e cinco dividido por zero vírgula zero oito dá um bilhão e sessenta e dois milhões e meio; mais vinte de caixa, dividido por dez milhões de cotas, cento e oito reais e vinte e cinco. Exigindo nove, noventa e seis e quarenta e quatro. Exigindo dez, oitenta e sete.
Com a cota a cem, quem exige oito acha o fundo barato; quem exige nove ou dez, não. O preço justo depende do cap rate que **você** exige, e a aula não escolhe esse número por você: ele depende da régua do dia, do risco do imóvel e do quanto o aluguel pode crescer.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "Cap rate alto é sempre barato." "O laudo é o valor de verdade." "Cap rate de 9% ganha do CDI de 13,65%? Então é ruim." "Preço por m² baixo é pechincha." Cada uma com a resposta ao lado.

**NARRAÇÃO:**
Quatro crenças erradas.
"Cap rate alto é sempre barato." Ele pode estar alto porque o mercado espera vacância, um inquilino saindo ou um aluguel acima do mercado que vai cair na revisão. O cap rate usa o aluguel de hoje; o mercado olha o de amanhã.
"O laudo é o valor de verdade." O laudo é a opinião de um avaliador, feita uma vez por ano e contratada pelo próprio fundo. Ele ajuda, mas não manda no preço.
"Um cap rate de nove por cento perde para o CDI de treze vírgula sessenta e cinco, então é ruim." Comparação errada: o cap rate é real, o CDI é nominal. Compare com o IPCA mais, e líquido com líquido.
"Preço por metro baixo é pechincha." Depende do tipo, da região e do estado do imóvel. Um galpão velho, longe da rodovia, pode valer pouco por metro e ainda assim ser caro.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: o cap rate implícito de um fundo. Depois, o aprofundamento: a comparação com o Tesouro e o preço justo.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Um FII de tijolo tem estas informações [cotas, preço, dívida, caixa, NOI de 12 meses, laudo, ABL]. Calcule o valor para o mercado, o cap rate implícito, o do laudo e o preço por m²." A resposta aparece. Marcas: "somou a dívida e tirou o caixa ✓"; "esqueceu a dívida (usou só preço × cotas) ✗"; "usou o provento no lugar do NOI ✗". Lista "confira": "1 · valor = preço × cotas + dívida − caixa", "2 · NOI, não provento nem aluguel potencial", "3 · refaça uma divisão à mão".

**NARRAÇÃO:**
Dê à IA as peças do fundo e peça as quatro contas. Confira três pontos. O valor para o mercado tem de somar a dívida e tirar o caixa; o erro mais comum é usar só o preço vezes as cotas, o que infla o cap rate quando o fundo deve. O numerador é o NOI, não o provento e não o aluguel potencial. E refaça pelo menos uma divisão você mesmo.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Compare esse cap rate com o Tesouro IPCA+ de hoje." Confira: "usou um título IPCA+ (real) ✓; mostrou bruto e líquido e disse qual usou ✓; comparou com o CDI ✗; citou uma taxa do Tesouro sem data ✗". "2 · Qual o preço justo da cota exigindo cap rate de X%?" Confira: "(NOI ÷ cap + caixa − dívida) ÷ cotas ✓; esqueceu de tirar a dívida ✗; tratou o resultado como 'o preço certo' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, a comparação. Peça para comparar o cap rate com o Tesouro IPCA mais de hoje. A resposta certa usa um título real, mostra o bruto e o líquido e diz qual usou. Desconfie se ela comparar com o CDI, ou se citar uma taxa do Tesouro sem data: confira no site do Tesouro, como a aula da régua ensinou.
Segundo, o preço justo. Peça o preço justo com um cap rate exigido. Confira se ela somou o caixa e tirou a dívida antes de dividir pelas cotas. E desconfie de quem trata o resultado como "o preço certo": ele vale o que valem o NOI e o cap rate que você escolheu.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: o fundo também deve dinheiro".

**NARRAÇÃO:**
Resumindo: o cap rate implícito é o NOI dividido pelo valor que o mercado paga pelo fundo, dívida incluída. Compare com o do laudo e com o Tesouro IPCA mais, real com real e líquido com líquido.
Nesta aula, a dívida entrou numa conta. Na próxima, ela é o assunto: como um fundo imobiliário se endivida, onde achar a dívida e por que a parcela vem antes do seu provento.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um fundo tem 8 milhões de cotas a R$ 75, dívida de R$ 120 milhões, caixa de R$ 40 milhões e NOI de 12 meses de R$ 61 milhões. Qual o valor para o mercado e o cap rate implícito? *(→ §2, A1, A2)*
2. Um colega compara o cap rate de 8,2% de um fundo com o CDI de 13,65% e conclui que o fundo "rende pouco". O que está errado na comparação e qual seria a certa? *(→ A3)*
3. Com o fundo da pergunta 1, qual o preço justo da cota se você exige cap rate de 9%? Ele está acima ou abaixo de R$ 75? *(→ A4)*

<details><summary>Respostas</summary>

1. Valor = 8 × 75 + 120 − 40 = R$ 680 milhões. Cap implícito = 61 ÷ 680 ≈ 8,97%. (§2, A1, A2)
2. O cap rate é um rendimento real (o aluguel costuma acompanhar a inflação); o CDI é nominal. A comparação certa é com o Tesouro IPCA+ real, líquido com líquido, lembrando que o cap rate ainda não tirou as despesas do fundo. (A3)
3. (61 ÷ 0,09 + 40 − 120) ÷ 8 = (677,8 − 80) ÷ 8 ≈ R$ 74,72. Praticamente igual a R$ 75: a cota está perto do preço justo para quem exige 9%. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Escolha um fundo de tijolo do IFIX (caso de estudo, não recomendação) e abra o último relatório gerencial no Fundos.NET (aula 7.1 A1).
2. Anote o preço da cota, o número de cotas, o caixa e a dívida, se o relatório mostrar (a próxima aula ensina a achar a dívida nos documentos oficiais; por enquanto, use o que o relatório traz) (A1).
3. Procure o NOI ou a receita de aluguel de 12 meses e os custos dos imóveis. Se o relatório não publicar o NOI, anote isso e use a receita de aluguel menos os custos que encontrar, dizendo que é uma estimativa (A1, §4).
4. Calcule o valor para o mercado, o cap rate implícito e, com o valor dos imóveis do laudo (no informe ou no relatório), o cap rate do laudo (A1, A2; aula 7.6 A2).
5. Compare o cap rate implícito com o IPCA+ de prazo longo do dia, bruto e líquido, e escreva qual comparação usou (A3; aula 3.10 A1).
6. Se o relatório trouxer a ABL, calcule o preço por m² (A4).

## Frase-resumo

> **O cap rate implícito é o NOI dividido pelo valor que o mercado paga pelo fundo, dívida incluída. Compare com o do laudo e com o Tesouro IPCA+, real com real e líquido com líquido.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| NOI (renda operacional líquida) | aluguel recebido menos os custos do imóvel que ficam com o fundo, antes das despesas do fundo |
| Valor do fundo para o mercado | preço da cota × número de cotas + dívida − caixa |
| Cap rate implícito | NOI de 12 meses ÷ valor do fundo para o mercado |
| Cap rate do laudo | NOI ÷ valor dos imóveis no laudo de avaliação |
| Cap rate exigido | o cap rate mínimo que você aceita; serve para calcular o preço justo |
| ABL (área bruta locável) | a área que pode ser alugada, em m² |
| Preço por m² | valor do fundo para o mercado ÷ ABL |
| Custo de reposição | quanto custaria comprar o terreno e construir um imóvel igual hoje |
| Laudo de avaliação | opinião de um avaliador sobre o valor dos imóveis; base do VP no tijolo |
