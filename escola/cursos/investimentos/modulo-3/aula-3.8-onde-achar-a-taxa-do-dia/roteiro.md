# Aula 3.8 — Onde achar a taxa do dia

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Renda fixa e Tesouro: a régua |
| Duração-alvo | ~12,6 min de narração (≈ 2212 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno acha a taxa do dia de um título do Tesouro na fonte oficial: no site do Tesouro Direto (a taxa do momento) e na planilha oficial do Tesouro Transparente (`PrecoTaxaTesouroDireto.csv`, todo o histórico); lê a planilha coluna por coluna; filtra um título, ordena por data e compara duas datas; acha a taxa real da NTN-B do dia e a transforma em taxa real líquida; e acha Selic, CDI e IPCA oficiais no SGS do Banco Central, sempre anotando a data do número. |
| Pré-requisito | Aulas 3.3 (os títulos e seus nomes, → aula 3.3 A1, A2, A3), 3.7 (taxa de compra × resgate, → aula 3.7 A4), 3.2 (IR de 15% acima de 720 dias, → aula 3.2 A1) e 1.4 (taxa real e caminho de volta, → aula 1.4 A1; o imposto come a inflação, → aula 1.4 A4); onde achar Selic, CDI e IPCA: aulas 2.2 A5, 2.3 A5 e 1.3 A5; "número de mercado tem data": aula 0.1 A2 |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §6 (site do Tesouro Direto, menu "Títulos"; planilha do Tesouro Transparente; SGS do BCB), §6.1 (arquivo `PrecoTaxaTesouroDireto.csv`, separador `;`, vírgula decimal, uma linha por título por dia; colunas `Tipo Titulo`, `Data Vencimento`, `Data Base`, `Taxa Compra Manha`, `Taxa Venda Manha`, `PU Compra Manha`, `PU Venda Manha`, `PU Base Manha`; passo a passo de filtro e ordenação), §6.2 (taxa real da NTN-B = `Taxa Compra Manha` do Tesouro IPCA+ ou IPCA+ com Juros Semestrais; já real e bruta; transformar em real líquida; vencimento parecido com o horizonte), Exercício 1 e banco P24, P25 · `03-fontes-de-dados.md` §4 (link direto do CSV; SGS: 11 Selic diária, 12 CDI diário, 432 meta Selic, 433 IPCA mensal, 4389 CDI anualizado, 13522 IPCA 12m; API `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{código}/dados?formato=json&dataInicial=…&dataFinal=…`) · Tesouro Transparente, `PrecoTaxaTesouroDireto.csv`, https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv (conferido para o caderno em 15/12/2026; datas-base 23/10, 26/10 e 14/12/2026) · B3, Tesouro Direto, Informações técnicas, https://www.b3.com.br/pt_br/produtos-e-servicos/tesouro-direto/informacoes-tecnicas.htm (lido 2026-12-15): ainda diz "aplicações iniciais a partir de R$30", desatualizado pelo B3 Ofício Circular 133/2024-PRE (0,01 título, sem mínimo em reais desde 18/11/2024; link no caderno, lido 2026-12-15) — usado como caso de "a página também envelhece" · taxas de 14/12/2026 (compra): IPCA+ 2035 7,49%, IPCA+ 2045 7,12%; IPCA 12m 4,82% (`02` §0) · conta da taxa real líquida do IPCA+ 2045 (12,28% nominal → 10,44% líquido → 5,36% real líquido): [conta nossa], com a inflação dos últimos 12 meses como aproximação da futura [análise] · Selic 1178, CDI 4391 e IPCA 433/13522: códigos já ensinados em 2.2 A5, 2.3 A5, 1.3 A5 · API do SGS, últimos valores: https://api.bcb.gov.br/dados/serie/bcdata.sgs.13522/dados/ultimos/3?formato=json (lido 2026-12-15: 01/09/2026 4,58 · 01/10/2026 4,63 · 01/11/2026 4,82) · layout do site do Tesouro Direto (página de preços e taxas com os lados "investir" e "resgatar"): [não verificado: tesourodireto.com.br respondeu 403 na leitura automática em 2026-12-15; descrição pelo caderno §6] |
| Caso real | As linhas da própria planilha: o Prefixado 2031 e o IPCA+ 2035 em 23/10 e 26/10/2026 (a queda da eleição, que o aluno já viu em 2.4 §3, 3.6 e 3.7, sai deste arquivo) e o IPCA+ 2045 em 14/12/2026 (taxa real de compra 7,12%). E um caso de página desatualizada: a página técnica da B3 ainda dizia "a partir de R$ 30" em 15/12/2026, dois anos depois do fim do mínimo. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): reescrita do caderno C-M3 §6, §6.1 e §6.2 no formato aula (GRADE v1, linha 3.8), com os códigos do SGS de `03` §4. A parte 1 do exercício do módulo (`08` §2: achar a taxa real da NTN-B do dia) é o exercício desta aula; a parte 2 (usá-la como custo de oportunidade) fica na 3.10. A transformação "real bruta → real líquida" usa a 3.2 e a 1.4; a régua inteira é a 3.10. Ordem de seções conforme a mudança de formato do dono de 2026-12-15 (Da prática em §5, Aprofundando em §6, Com a IA em §7 com IA1 e IA2). Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** três telas com "Tesouro IPCA+ 2035" e três taxas diferentes: um blog "IPCA + 6,2%", um vídeo "IPCA + 6,9%", uma conversa "IPCA + 8%". Nenhuma tem data. Uma lupa procura a data e não acha.

**NARRAÇÃO:**
Você procura quanto paga o Tesouro IPCA mais e acha três números: seis vírgula dois, seis vírgula nove e oito por cento. Qual é o certo? Talvez os três, em dias diferentes. Talvez nenhum, hoje. Nesta aula, você aprende a ir direto à fonte oficial e a achar a taxa de **hoje**, com data.

### 2. O conceito: duas fontes oficiais, uma para hoje, outra para o histórico (≈ 1 min 30 s)

**TELA:** dois cartões. "1 · Site do Tesouro Direto → menu Títulos: as taxas e os preços **do momento**, para comprar e para resgatar". "2 · Tesouro Transparente → planilha `PrecoTaxaTesouroDireto.csv`: **todos os dias**, todos os títulos, desde o início". Um terceiro, menor: "Selic, CDI e IPCA: Banco Central, SGS (aulas 2.2, 2.3 e 1.3)". Embaixo, um carimbo: "todo número tem data".

**NARRAÇÃO:**
A taxa de um título do Tesouro muda todo dia, às vezes ao longo do dia, como você viu nas aulas de marcação a mercado e de duration. Por isso, número sem data não serve. E a fonte certa é a oficial. São duas.
A primeira é o **site do Tesouro Direto**, no menu de títulos. Ele mostra as taxas e os preços do momento: a que você recebe se comprar agora, e a que vale se resgatar.
A segunda é a **planilha oficial**, publicada no portal Tesouro Transparente, com o nome "Preços e taxas históricas dos títulos negociados no Tesouro Direto". Ela tem todos os dias e todos os títulos. É dela que saíram os números de todas as aulas deste módulo: o dia da eleição, a tabela do custo de desfazer, as taxas de catorze de dezembro.
O site responde "quanto paga agora?". A planilha responde "quanto pagava em tal dia?" e "como a taxa andou?".
E para a inflação, a Selic e o CDI, que você precisa para transformar essas taxas em ganho real, a fonte é o Banco Central, no sistema de séries que você já usou nos módulos um e dois.
Uma regra para tudo: ao anotar uma taxa, anote o dia junto. Uma taxa sem data é uma opinião.

### 3. Exemplo real: a eleição saiu desta planilha (≈ 1 min 10 s)

**TELA:** a planilha aberta, filtrada. Linhas: "Tesouro Prefixado · 01/01/2031 · 23/10/2026 · venda 12,94% · PU venda R$ 603,15" e "… · 26/10/2026 · venda 15,87% · PU venda R$ 542,58"; "Tesouro IPCA+ · 2035 · 23/10/2026 · venda 6,88% · R$ 2.710,07" e "26/10/2026 · venda 8,14% · R$ 2.454,10". Uma seta para a tabela da aula 2.4: "mesmos números". Depois, uma linha de 14/12/2026: "Tesouro IPCA+ · 2045 · compra 7,12% · venda 7,24%".

**NARRAÇÃO:**
Lembra da queda da eleição de 2026? O Prefixado 2031 caindo dez por cento, o IPCA mais 2035 nove vírgula quatro? Esses números não vieram de notícia. Vieram desta planilha.
Filtre o Tesouro Prefixado com vencimento em primeiro de janeiro de 2031 e olhe duas datas. Em vinte e três de outubro, taxa de venda de doze vírgula noventa e quatro e preço de venda de seiscentos e três e quinze. Em vinte e seis, quinze vírgula oitenta e sete e quinhentos e quarenta e dois e cinquenta e oito. Faça o mesmo com o IPCA mais 2035, e aparecem os seis vírgula oitenta e oito e os oito vírgula catorze.
Agora pule para catorze de dezembro e filtre o Tesouro IPCA mais com vencimento em 2045. A taxa de compra era de sete vírgula doze por cento, além da inflação. Isso é o que o mercado pagava, naquele dia, para quem emprestasse ao governo até 2045 com proteção contra a inflação.
Qualquer pessoa pode refazer essas contas. É isso que torna o número confiável: ele tem fonte, data e pode ser conferido.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois cartões. "Fonte oficial: dá trabalho (baixar, filtrar), mas tem data e não muda depois". "Atalho (blog, vídeo, IA, app): é rápido, mas a data some e o número envelhece". Rodapé: "a planilha mostra a abertura do dia ('Manhã'); a taxa da tela pode ter mudado à tarde".

**NARRAÇÃO:**
Ir à fonte oficial custa alguns minutos: baixar, filtrar, achar a linha. O atalho é rápido, mas a data some, e o número envelhece sem avisar.
E a própria planilha tem um limite: ela registra os números da abertura do dia, por isso as colunas terminam em "manhã". Num dia agitado, a taxa da tela do Tesouro à tarde pode ser outra. Para julgar um investimento, a da manhã serve. Para comprar, vale a da tela na hora da compra.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "salve uma linha por mês: data, título, taxa de compra, IPCA 12m. Em um ano, você tem a sua própria série da régua".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: uma vez por mês, anote numa planilha sua a data, a taxa real de um IPCA mais longo e a inflação de doze meses. Em um ano, você tem a sua própria série da régua, e passa a perceber quando a taxa está alta ou baixa para o padrão.

### 6. Aprofundando (≈ 7 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · O site do Tesouro Direto", "A2 · A planilha oficial, coluna por coluna", "A3 · Filtrar, ordenar e comparar datas", "A4 · A taxa real da NTN-B do dia", "A5 · Selic, CDI e IPCA no Banco Central, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o site do Tesouro mostra a taxa de agora; a planilha oficial, todo o histórico; e todo número leva data. Agora, cinco partes. O site, por dentro. A planilha, coluna por coluna. Como filtrar e comparar datas. Como achar a taxa real da NTN-B do dia e transformá-la em ganho real líquido. E os números do Banco Central, com as crenças erradas.

#### A1 — O site do Tesouro Direto

**TELA:** o site do Tesouro Direto, menu "Títulos", na página de preços e taxas. Uma tabela com duas abas: "investir" (taxa e preço de compra) e "resgatar" (taxa e preço de venda). Setas apontando: "nome do título com o ano de vencimento", "rentabilidade anual", "preço unitário". Ao lado, um recorte de outra página oficial, a da B3, lida em 15/12/2026: "aplicações iniciais a partir de R$ 30", com um carimbo: "desatualizada: sem mínimo em reais desde 18/11/2024 (B3, Ofício Circular 133/2024)".

**NARRAÇÃO:**
No site do Tesouro Direto, o menu de títulos leva à página de preços e taxas. Ela tem dois lados. O de **investir** mostra a taxa e o preço de compra: é a taxa que você trava se comprar agora. O de **resgatar** mostra a taxa e o preço de venda: o que vale se você vender agora. São as duas taxas da aula três ponto sete.
Cada linha é um título, com o nome comercial e o ano do vencimento: Tesouro Selic 2031, Tesouro Prefixado 2031, Tesouro IPCA mais 2035, e assim por diante. A rentabilidade aparece ao ano: "Selic mais zero vírgula onze", "catorze vírgula dezenove por cento", "IPCA mais sete vírgula quarenta e nove". E o preço é o de um título inteiro, o PU, mesmo que você compre uma fração, como você viu na aula três ponto três.
Uma lição que vale para qualquer página. Em quinze de dezembro de 2026, a página técnica do Tesouro Direto no site da B3 ainda dizia "aplicações iniciais a partir de trinta reais". Mas a própria B3 tinha acabado com o valor mínimo em reais em dezoito de novembro de 2024, num ofício oficial. Página oficial também envelhece. Quando duas fontes oficiais discordam, vale a mais nova, com data.

#### A2 — A planilha oficial, coluna por coluna

**TELA:** o arquivo `PrecoTaxaTesouroDireto.csv` abrindo no Google Planilhas, com a escolha "separador: ponto e vírgula". A tabela das colunas: "`Tipo Titulo` · nome comercial (ex.: Tesouro IPCA+, Tesouro IPCA+ com Juros Semestrais)"; "`Data Vencimento` · quando vence; com o tipo, identifica o título"; "`Data Base` · o dia daquele preço"; "`Taxa Compra Manha` / `Taxa Venda Manha` · taxa de compra e de resgate, da abertura"; "`PU Compra Manha` / `PU Venda Manha` · preço de compra e de resgate"; "`PU Base Manha` · preço de referência do dia".

**NARRAÇÃO:**
Para achar a planilha, entre no portal Tesouro Transparente e busque por "Tesouro Direto preços e taxas". O arquivo se chama Preço Taxa Tesouro Direto, em formato CSV, um texto em colunas que abre no Excel ou no Google Planilhas. Dois cuidados ao abrir: as colunas são separadas por ponto e vírgula, e os números usam vírgula decimal, o jeito brasileiro. Se tudo aparecer numa coluna só, escolha o ponto e vírgula como separador.
Cada linha é **um título num dia**. As colunas que importam:
**Tipo Título**: o nome comercial, como "Tesouro IPCA mais" ou "Tesouro IPCA mais com Juros Semestrais". Atenção: são títulos diferentes.
**Data Vencimento**: quando o título vence. Tipo e vencimento, juntos, identificam o título.
**Data Base**: o dia daquele preço.
**Taxa Compra Manhã** e **Taxa Venda Manhã**: a taxa de compra e a de resgate, na abertura do dia. Num IPCA mais, é a taxa que vem depois do "IPCA mais". Num Prefixado, a taxa ao ano inteira. Num Tesouro Selic, o pequeno prêmio sobre a Selic.
**PU Compra Manhã** e **PU Venda Manhã**: os preços de compra e de resgate de um título inteiro.
E **PU Base Manhã**: um preço de referência do dia.
Taxa e PU andam em sentidos contrários: na mesma linha, a taxa de venda é a maior e o PU de venda é o menor, como a aula três ponto sete mostrou.

#### A3 — Filtrar, ordenar e comparar datas

**TELA:** três passos animados na planilha. "1 · Filtro em `Tipo Titulo` = Tesouro Prefixado". "2 · Filtro em `Data Vencimento` = 01/01/2031". "3 · Ordenar por `Data Base`, da mais nova para a mais antiga". A primeira linha acende: "a taxa mais recente". Depois, duas linhas marcadas, 23/10 e 26/10/2026, e a conta: "542,58 ÷ 603,15 − 1 = −10,0%" e "15,87 − 12,94 = +2,93 pontos".

**NARRAÇÃO:**
O arquivo é grande, porque tem todo o histórico. O caminho para achar um título é sempre o mesmo, em três passos.
Um: filtre a coluna Tipo Título pelo título que você quer. Dois: filtre a Data Vencimento pelo ano certo. Três: ordene pela Data Base, da mais nova para a mais antiga. A primeira linha é a taxa mais recente publicada.
Se o programa não ordenar as datas direito, é porque leu a coluna como texto: transforme a coluna em data antes de ordenar.
Para ver como um título se comportou, compare duas linhas. Foi assim que se montou o caso da eleição: o PU de venda de vinte e seis de outubro dividido pelo de vinte e três, menos um, dá menos dez por cento. E a taxa subiu de doze vírgula noventa e quatro para quinze vírgula oitenta e sete: dois vírgula noventa e três **pontos**, a palavra certa que você aprendeu na aula um ponto dois.
Com a mesma técnica, você monta a curva de juros de um dia: filtre só a Data Base daquele dia e o tipo "Tesouro Prefixado", e leia a taxa de cada vencimento, como na aula três ponto cinco.

#### A4 — A taxa real da NTN-B do dia

**TELA:** a planilha filtrada: "Tesouro IPCA+ · vencimento 2045 · Data Base 14/12/2026 · Taxa Compra Manha 7,12". Um selo: "real e bruta". Depois, três passos: "1 · nominal: 1,0712 × 1,0482 − 1 = 12,28%"; "2 · tira 15% de IR: 12,28 × 0,85 = 10,44%"; "3 · tira a inflação: 1,1044 ÷ 1,0482 − 1 = 5,36% real líquido". Rodapé: "inflação de 12 meses usada como estimativa da futura [análise]".

**NARRAÇÃO:**
No mercado, se fala muito em "a taxa real da NTN-B". É a taxa que vem depois do "IPCA mais", no Tesouro IPCA mais, que é a NTN-B Principal, ou no Tesouro IPCA mais com Juros Semestrais, que é a NTN-B. Na planilha, é a coluna Taxa Compra Manhã desses títulos.
Ela já é uma taxa **real**: está acima da inflação. Mas é **bruta**: antes do imposto. Para usá-la como comparação com um investimento isento, ou só para saber o que sobra, transforme em **real líquida**, em três passos que você já conhece.
Pegue o IPCA mais 2045 de catorze de dezembro de 2026, a sete vírgula doze.
Um: volte para a taxa nominal, com a fórmula da aula um ponto quatro. Um vírgula zero sete um dois, vezes um vírgula zero quatro oito dois, a inflação de doze meses, menos um. Doze vírgula vinte e oito por cento.
Dois: tire o imposto. Levando até o vencimento, muito acima de dois anos, a alíquota é de quinze por cento: doze vírgula vinte e oito vezes zero vírgula oitenta e cinco, dez vírgula quarenta e quatro.
Três: tire a inflação de novo, dividindo. Um vírgula um zero quatro quatro, dividido por um vírgula zero quatro oito dois, menos um. Cinco vírgula trinta e seis por cento de ganho real líquido ao ano.
Repare: o imposto levou quase dois pontos dos sete de ganho real, porque incide também sobre a parte que só repôs a inflação, como na aula um ponto quatro.
Uma simplificação honesta: usamos a inflação dos últimos doze meses como se ela fosse a dos próximos anos. Ninguém sabe a inflação futura; a conta dá uma boa ideia, não um número garantido.
E qual vencimento usar? O que tiver prazo parecido com o seu horizonte. Para julgar uma renda de longo prazo, um vencimento longo, como 2035 ou 2045. A aula três ponto dez usa esse número como régua.

#### A5 — Selic, CDI e IPCA no Banco Central, e as crenças erradas

**TELA:** o SGS do Banco Central, com uma tabela de códigos: "432 · meta Selic"; "1178 · Selic efetiva"; "4389 · CDI ao ano"; "4391 · CDI no mês"; "433 · IPCA do mês"; "13522 · IPCA em 12 meses". Um navegador com o endereço "api.bcb.gov.br/dados/serie/bcdata.sgs.13522/dados/ultimos/3?formato=json" e a resposta: "01/09/2026 · 4,58 · 01/10/2026 · 4,63 · 01/11/2026 · 4,82". Depois, quatro frases que ganham ✗: "a taxa da notícia serve", "o PU é a taxa", "a taxa de venda é a de compra", "a taxa real da NTN-B já é o que sobra no bolso".

**NARRAÇÃO:**
Para a conta do ganho real, você precisa da inflação, e para comparar com o pós-fixado, do CDI e da Selic. Todos estão no sistema de séries do Banco Central, o SGS, que você já usou. A meta Selic é a série quatrocentos e trinta e dois; a Selic efetiva, mil cento e setenta e oito. O CDI ao ano, quatro mil trezentos e oitenta e nove; no mês, quatro mil trezentos e noventa e um. O IPCA do mês, quatrocentos e trinta e três; em doze meses, treze mil quinhentos e vinte e dois. Você viu esses códigos nas aulas um ponto três, dois ponto dois e dois ponto três.
O jeito mais direto de consultar é um endereço do próprio Banco Central, que você cola no navegador. Ele termina com o código da série, a palavra "últimos" e quantos valores você quer. Pedindo os três últimos do IPCA em doze meses, a resposta, em quinze de dezembro de 2026, veio com data e valor: quatro vírgula cinquenta e oito em setembro, quatro vírgula sessenta e três em outubro, e quatro vírgula oitenta e dois em novembro. Cada número já vem com a data dele. Troque o código e você tem a Selic ou o CDI.
E as crenças erradas.
"A taxa da notícia serve." Só se tiver data, e mesmo assim confira. A taxa muda todo dia.
"O PU é a taxa." O PU é o preço de um título inteiro, em reais. A taxa é o rendimento ao ano. Taxa sobe, PU cai.
"A taxa de venda é a de compra." Na planilha, são colunas diferentes, lado a lado. Para saber quanto você trava ao comprar, use a de compra. Para saber quanto recebe ao vender, a de venda.
"A taxa real da NTN-B já é o que sobra no bolso." Ela é real, mas bruta. Depois do imposto, sobra menos, como você calculou na parte anterior.

### 7. Com a IA (≈ 1 min 10 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Qual a taxa de hoje do Tesouro IPCA+ 2035? Diga a data do número e a fonte". A resposta da IA aparece com "IPCA + 6,4% (2024)". Um cartão "confira": "a data é de hoje?", "a fonte é o Tesouro Direto ou o Tesouro Transparente?", "é a taxa de compra ou de venda?".

**NARRAÇÃO:**
O erro mais comum de um assistente de IA neste assunto: dar uma taxa **velha**, da memória dele, sem data, como se fosse de hoje. Peça sempre a data e a fonte. Se a resposta não tiver data de hoje e fonte oficial, use a IA só para lembrar o caminho, e pegue o número você mesmo no site do Tesouro ou na planilha. E pergunte se é a taxa de compra ou a de venda.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA", com o CSV anexado: "Neste arquivo, filtre Tesouro IPCA+ com vencimento em 2045, pegue a Data Base mais recente e a Taxa Compra Manha. Depois calcule a taxa real líquida com IPCA de 12 meses de X% e IR de 15%, mostrando os três passos". Um cartão "erros típicos" com quatro itens que ganham ✗: "misturou Tesouro IPCA+ com IPCA+ com Juros Semestrais", "leu a vírgula decimal como separador de milhar (7,12 → 712)", "pegou a Taxa Venda", "tirou o IR da taxa real (7,12 × 0,85) em vez da nominal".

**NARRAÇÃO:**
No aprofundamento, a IA pode trabalhar a planilha por você, se você anexar o arquivo. Peça o filtro exato, a data mais recente, a coluna de compra, e a conta da taxa real líquida em três passos, mostrando cada um. Depois confira a linha na planilha você mesmo.
Quatro erros comuns. A IA pode misturar o Tesouro IPCA mais com o IPCA mais com Juros Semestrais, que são linhas diferentes. Pode ler a vírgula decimal como separador de milhar, e transformar sete vírgula doze em setecentos e doze. Pode pegar a taxa de venda no lugar da de compra. E pode tirar o imposto direto da taxa real, multiplicando sete vírgula doze por zero vírgula oitenta e cinco, o que dá um número errado: o imposto incide sobre o ganho nominal, como você fez no passo dois.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a taxa do dia está em duas fontes oficiais, o site do Tesouro Direto para agora e a planilha do Tesouro Transparente para o histórico, e todo número leva data. A taxa real da NTN-B é a taxa de compra do IPCA mais: real, mas bruta. Para usá-la, transforme em real líquida.
Na próxima aula, você sai do governo e vai para os bancos: CDB, LCI e LCA.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você quer saber quanto pagava o Tesouro Prefixado 2029 em 01/06/2026. Onde procura, e como isola a linha certa? *(→ §2, A2, A3)*
2. Na planilha, o Tesouro IPCA+ 2040 de hoje tem `Taxa Compra Manha` 6,95. A inflação de 12 meses é 5,0%. Quanto é a taxa real líquida, levando até o vencimento? *(→ A4)*
3. Um blog de 2024 diz que o Tesouro IPCA+ paga "IPCA + 5,5%" e que a compra mínima é R$ 30. O que você faz com essas duas informações antes de decidir? *(→ §2, A1)*

<details><summary>Respostas</summary>

1. Na planilha oficial do Tesouro Transparente (`PrecoTaxaTesouroDireto.csv`): filtrar `Tipo Titulo` = Tesouro Prefixado e `Data Vencimento` de 2029, e achar a `Data Base` 01/06/2026 (taxa em `Taxa Compra Manha` ou `Taxa Venda Manha`, conforme a pergunta). (§2, A2, A3)
2. Nominal 1,0695 × 1,05 − 1 = 12,30%; líquida 12,30 × 0,85 = 10,45%; real líquida 1,1045 ÷ 1,05 − 1 = **5,19%**. (A4)
3. As duas têm data velha: a taxa muda todo dia (conferir no site do Tesouro ou na planilha, com a data de hoje) e o mínimo de R$ 30 acabou em 18/11/2024 (hoje compra-se 0,01 título). Vale a fonte oficial mais nova. (§2, A1)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo) — a taxa real da NTN-B do dia (parte 1 do exercício do módulo)

1. Baixe a planilha oficial e abra no seu programa de planilha (A2).
2. Filtre um **Tesouro IPCA+** de vencimento longo (2035 ou mais) e ache a `Taxa Compra Manha` da `Data Base` mais recente (A3, A4). Anote a data.
3. No SGS do Banco Central, ache o IPCA dos últimos 12 meses, série 13522 (pelo endereço da A5), e anote a data (A5).
4. Calcule a taxa real líquida, levando até o vencimento, nos três passos (A4).
5. Guarde o resultado com as datas: a aula 3.10 usa esse número como régua.

## Frase-resumo

> **A taxa do dia está em duas fontes oficiais, o site do Tesouro Direto (agora) e a planilha do Tesouro Transparente (histórico), e todo número leva data. A taxa real da NTN-B é real, mas bruta: para usá-la, transforme em real líquida.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Tesouro Transparente | portal oficial do Tesouro Nacional com dados abertos, inclusive a planilha de preços e taxas |
| `PrecoTaxaTesouroDireto.csv` | planilha oficial com taxa e preço de cada título em cada dia |
| CSV | arquivo de texto em colunas; aqui, separadas por ponto e vírgula, com vírgula decimal |
| Data Base | o dia a que se referem a taxa e o preço de uma linha da planilha |
| Taxa Compra / Taxa Venda Manhã | taxa de compra e de resgate na abertura do dia |
| Taxa real da NTN-B | a taxa depois do "IPCA +" do Tesouro IPCA+ (com ou sem juros semestrais); real e bruta |
| Taxa real líquida | o ganho acima da inflação depois do imposto |
| SGS | sistema de séries do Banco Central (Selic 432 e 1178, CDI 4389 e 4391, IPCA 433 e 13522) |
