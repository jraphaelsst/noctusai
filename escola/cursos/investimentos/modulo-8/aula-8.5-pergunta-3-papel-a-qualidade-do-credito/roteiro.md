# Aula 8.5 — Pergunta 3, papel: a qualidade do crédito

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · O que é um ativo sólido |
| Duração-alvo | ~9,5 min de narração (≈ 1.669 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno julga a **qualidade do crédito** de um FII de papel: diferencia **high grade, middle risk e high yield** e diz quanto o mercado cobrava a mais pelo risco; calcula e critica o **LTV** (e o laudo por trás dele); ordena as **garantias** da mais forte à mais fraca (alienação fiduciária de imóvel pela Lei 9.514, cessão fiduciária de recebíveis, fundo de reserva e razão mínima, subordinação pela Res. CVM 60, aval ou fiança); explica por que **permuta** é risco de incorporação, não de crédito com garantia; acha esses dados na tabela de CRIs do relatório; e conhece as opções para aceitar ou não high yield. |
| Pré-requisito | Aula 8.3 (concentração por grupo → aula 8.3 §3, A1) e aula 7.9 (LTV, maior devedor, high grade × high yield → aula 7.9 A3; spread → aula 7.9 A2); usa o sinal de alerta (→ aula 8.1 A4), as faixas de prêmio (→ aula 7.7 A5), o CRI e as permutas (→ aula 6.3 §2, A3) e a securitizadora (→ aula 7.12 A1) |
| Fontes (internas, não narradas) | Caderno `M8-ativo-solido.md` §3.2 (HG × MR × HY: KNCR11 CRIs a CDI + ~2,0%; KNUQ11 a CDI + ~4,6–4,9%; RBRY11 se apresenta como middle risk; ~2,6–2,9 pontos = preço do risco de crédito; LTV: CRI de R$ 60 mi com garantia de R$ 100 mi = 60%, "laudo pode estar velho"; garantias da mais forte à mais fraca, "ordem didática [análise]"; alienação fiduciária, Lei 9.514 arts. 22, 26, 27; cessão fiduciária; fundo de reserva e razão mínima; subordinação, Res. CVM 60 art. 41; aval ou fiança; permutas; onde: tabela de CRIs; "termo de securitização: como achar não ensinado"; bom/médio/ruim: faixas de prêmio por perfil (`10` §4), LTV "[referência a definir pelo dono]", garantia "alienação fiduciária de imóvel líquido > recebíveis > aval", "Aceitar high yield? decisão do dono"); objetivos 3 e 4 (parte); banco B2, B5 (a), B10, B13; Teste 1; "Em aberto" itens 4 e 5 (GRADE: "§3.2 Papel (CRI) → 8.5"; "item 4 'high yield com teto de peso na carteira' → 8.5 (aceitar ou não) e 17.9 (o teto)") · **Lei 9.514/1997**, https://www.planalto.gov.br/ccivil_03/leis/l9514.htm (lida em 15/12/2026 pela checagem do caderno): art. 22 (alienação fiduciária: transferência ao credor da propriedade resolúvel do imóvel em garantia), art. 26 (vencida e não paga a dívida, intimação e prazo de 15 dias para purgar a mora; depois, consolidação da propriedade no credor), art. 27 (leilão público) · **Res. CVM 60, art. 41**, https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/001/resol060.pdf (lido 2026-12-15 pela checagem do caderno): CRI em classe única ou em sênior e subordinada; a subordinada pode ter subclasses · `10-benchmarks-premio-papel.md` §1 (RBRY11 "Pátria / middle risk CDI"), §3 (KNCR ~CDI+2,0% × KNUQ ~CDI+4,6–4,9%; KNIP IPCA+9,67% × KNHY IPCA+11,65%), §4 (faixas de prêmio: high grade CDI +0,9 a +1,4; high grade/misto IPCA +1 a +3,3; high yield de gestora grande +2,5 a +3,5; high yield independente com desconto forte +4 a +7,6) · **Relatório gerencial MXRF11, out/2026**, Fundos.NET id 1399950, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true (lido 2026-12-15, pela aula 7.9): LTV médio 60%; permutas 5,8% da carteira a INCC+/IPCA+ 13,81%, duration 3,14 anos; mandato ~80% em CRI · InfoMoney, "FIIs HCTR11, DEVA11 e VSLH11 vão executar garantias de CRIs inadimplentes da Gramado Parks", https://www.infomoney.com.br/?p=2126021 (título lido na busca de 2026-12-15, via aula 7.7) · **Correção do caderno:** permutas do MXRF11 "~INCC + 13%" → INCC+/IPCA+ **13,81%** (relatório, como na aula 7.9) · ordem das garantias e "leilão com desconto": **[análise]** · como achar o termo de securitização: **[não verificado: fica como lacuna; a aula não cobra]** · exemplos com fundos inventados: **[exemplo]** |
| Caso real | **Dois fundos da mesma gestora (Kinea), dezembro de 2026** (casos de estudo, não recomendação): KNCR11, high grade, CRIs a CDI + ~2,0%; KNUQ11, high yield, CDI + ~4,6 a 4,9%. A diferença de ~2,6 a 2,9 pontos é o preço que o mercado cobra pelo risco de crédito. E as permutas do MXRF11: 5,8% da carteira a INCC+/IPCA+ 13,81%, risco de obra e de venda. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M8 §3.2 no formato módulo → aulas, sem perder número; banco B2 (P6), B5 (a) (P4), B10 (P2), B13 (teste 1; P13). **Corrigida** a taxa das permutas do MXRF11 (13,81%, não "~13%"). **Decisão aplicada por recomendação (dono avalia), GRADE D8:** "aceitar high yield?" ((a) não; (b) sim, com teto de peso na carteira; (c) só de gestora grande) e "LTV máximo": a aula ensina as opções e não escolhe; o teto de peso na carteira é só menção ao módulo de estratégias. Também D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois CRIs de R$ 50 milhões, lado a lado, marcados "[exemplo]". "CRI A · devedor: rede de supermercados grande · garantia: galpão avaliado em R$ 100 mi". "CRI B · devedor: incorporadora pequena · garantia: aval do sócio". Um raio cai sobre os dois devedores: "calote". Uma pergunta: "quanto o fundo recupera em cada um?".

**NARRAÇÃO:**
Dois títulos de dívida do mesmo tamanho. Um empresta a uma grande rede de supermercados, com um galpão como garantia. O outro, a uma incorporadora pequena, com a assinatura do sócio como garantia. Se os dois devedores deixarem de pagar, quanto o fundo recupera em cada um? Esta é a pergunta três do checklist para os fundos de papel: a qualidade do crédito.

### 2. O conceito: quem deve, quanto, e o que segura (≈ 1 min 55 s)

**TELA:** três camadas. "1 · quem deve: high grade (devedor corporativo sólido) · middle risk · high yield (incorporadoras, loteamentos, recebíveis pulverizados, permutas)". "2 · quanto deve contra a garantia: LTV = dívida ÷ valor da garantia · CRI de R$ 60 mi, garantia de R$ 100 mi → 60%". "3 · o que segura: alienação fiduciária de imóvel · cessão fiduciária de recebíveis · fundo de reserva e razão mínima · subordinação · aval ou fiança".

**NARRAÇÃO:**
A qualidade do crédito se lê em três camadas.
A primeira é **quem deve**. O mercado separa os devedores em três grupos. **High grade**, em inglês "grau alto": empresas grandes e sólidas, que pagam juros menores e dão menos calote. **High yield**, "rendimento alto": incorporadoras, loteamentos, carteiras de muitos pequenos compradores, permutas; pagam mais e dão mais calote. E, no meio do caminho, o **middle risk**, risco médio.
A segunda é **quanto se deve contra a garantia**: o LTV, da aula sete nove. Um CRI de sessenta milhões garantido por imóveis avaliados em cem tem LTV de sessenta por cento. Se o devedor quebrar e o imóvel for vendido até quarenta por cento abaixo do laudo, ainda cobre a dívida. Cuidado: o laudo pode estar velho.
A terceira é **o que segura** quando dá errado: as garantias. Da mais forte à mais fraca, numa ordem que é didática, raciocínio nosso: o imóvel em alienação fiduciária; os recebíveis em cessão fiduciária; um fundo de reserva e uma razão mínima de garantia; a subordinação; e o aval ou a fiança de alguém.
Devedor bom, LTV baixo, garantia forte: crédito de qualidade. Cada camada que piora pede um juro maior.

### 3. Exemplo real: a mesma gestora, dois preços do risco (≈ 1 min 25 s)

**TELA:** dois cartões da mesma gestora, dezembro de 2026. "KNCR11 · high grade · CRIs a CDI + ~2,0%". "KNUQ11 · high yield · CRIs a CDI + ~4,6 a 4,9%". Uma régua entre os dois: "≈ 2,6 a 2,9 pontos = preço do risco de crédito". Embaixo, um terceiro cartão: "RBRY11 · se apresenta como middle risk". E, para o IPCA: "KNIP11 IPCA + 9,67% × KNHY11 IPCA + 11,65% → ~2 pontos". Rodapé: "estudo do curso `10`, 15/12/2026 · casos de estudo, não recomendação".

**NARRAÇÃO:**
Um caso real que isola o risco de crédito, porque a gestora é a mesma.
Em dezembro de 2026, a Kinea tinha um fundo de crédito de primeira linha atrelado ao CDI, o KNCR onze, com títulos pagando o CDI mais uns dois por cento ao ano. E um fundo de crédito mais arriscado, o KNUQ onze, com títulos a CDI mais quatro vírgula seis a quatro vírgula nove.
A diferença, de dois vírgula seis a dois vírgula nove pontos por ano, é o preço que o mercado cobra pelo risco de crédito. Nos títulos corrigidos pela inflação da mesma gestora, a diferença era de uns dois pontos.
Entre os dois extremos, há fundos que se apresentam como de risco médio, como o RBRY onze. Ler como o próprio fundo se classifica, no relatório e no regulamento, é o primeiro passo.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "High grade: paga menos, dorme melhor" × "high yield: paga mais, exige ler cada CRI e aceitar calotes". Etiqueta: "o juro a mais paga o calote médio; o seu fundo pode não ter a média".

**NARRAÇÃO:**
O que você abre mão. O high grade paga menos. O high yield paga mais, e o juro a mais existe para cobrir os calotes que virão, em média. O problema é que o seu fundo não tem a média: tem os seus devedores. Com high yield, você troca rendimento por trabalho de leitura e por perdas que vão acontecer.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "num CRI grande, leia três colunas antes de todas as outras: devedor, LTV, garantia".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: na tabela de CRIs, comece pelos maiores e leia três colunas antes de todas as outras: quem deve, o LTV e a garantia. Taxa alta sem essas três é só uma promessa.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o LTV com contas, e o laudo", "A2 · as garantias, uma por uma", "A3 · a subordinação", "A4 · permutas: risco de obra, não de crédito", "A5 · onde achar, bom, médio, ruim, as opções e as crenças".

**NARRAÇÃO:**
Até aqui, o básico: quem deve, quanto contra a garantia, e o que segura. Agora, cinco partes: o LTV com contas, cada garantia por dentro, a subordinação, as permutas, e onde achar tudo, com as faixas, as opções e as crenças erradas.

#### A1 — O LTV com contas, e o laudo

**TELA:** três contas. "CRI R$ 35 mi · garantia R$ 50 mi → LTV 70% · folga: a garantia pode cair 30%". "A garantia cai 20% (para R$ 40 mi) → LTV 87,5% · folga: 12,5%". "Leilão vende com 35% de desconto sobre R$ 50 mi → R$ 32,5 mi < R$ 35 mi → falta R$ 2,5 mi". Uma etiqueta: "LTV médio do MXRF11 (out/2026): 60% · a média esconde o pior CRI". Rodapé: "exemplos [exemplo]; relatório MXRF11 out/2026".

**NARRAÇÃO:**
O LTV, com contas. Um CRI de trinta e cinco milhões com garantia de cinquenta: setenta por cento. A garantia pode perder trinta por cento do valor antes de deixar de cobrir a dívida.
Agora a garantia cai vinte por cento, para quarenta milhões. O LTV vai a oitenta e sete e meio, e a folga encolhe para doze e meio.
E o mundo real: se o devedor quebra, o imóvel vai a leilão, e leilão costuma vender abaixo do laudo. Se vender com trinta e cinco por cento de desconto sobre os cinquenta, entram trinta e dois e meio. Faltam dois milhões e meio. O LTV que parecia confortável não bastou.
Duas lições. O LTV é tão bom quanto o laudo que está no denominador: confira a data da avaliação. E a média esconde: o fundo do curso tinha LTV médio de sessenta por cento em outubro de 2026, mas a média mistura títulos bem garantidos com outros nem tanto. Olhe o LTV dos maiores CRIs, um por um.

#### A2 — As garantias, uma por uma

**TELA:** uma escada de cinco degraus, do mais forte ao mais fraco ("ordem didática [análise]"). "1 · Alienação fiduciária de imóvel (Lei 9.514, art. 22): o devedor transfere ao credor a propriedade do imóvel até pagar → sem pagamento: intimação e 15 dias para pagar → a propriedade se consolida no credor (art. 26) → leilão (art. 27)". "2 · Cessão fiduciária de recebíveis: o credor fica com o direito de receber os aluguéis ou as parcelas de venda". "3 · Fundo de reserva e razão mínima de garantia: caixa separado para atrasos e um mínimo que a garantia precisa manter". "4 · Subordinação (A3)". "5 · Aval ou fiança: vale o que vale quem assina". Uma etiqueta no degrau 1: "fica fraca se o imóvel vale pouco ou é difícil de vender".

**NARRAÇÃO:**
As garantias, uma por uma.
A mais forte é a **alienação fiduciária de imóvel**, criada pela lei nove mil quinhentos e catorze, de 1997. O devedor transfere ao credor a **propriedade** do imóvel como garantia, até pagar. Se não pagar, é intimado e tem quinze dias para quitar o atraso. Se não quitar, a propriedade passa de vez para o credor, que leva o imóvel a **leilão**. É forte porque o credor não disputa o imóvel com outros credores. Fica fraca quando o imóvel vale pouco perto da dívida, ou é difícil de vender.
Depois vem a **cessão fiduciária de recebíveis**: o credor fica com o direito de receber os aluguéis, ou as parcelas que os compradores de apartamentos pagam. Vale quanto valem esses pagamentos: se os compradores desistirem, encolhe.
Depois, o **fundo de reserva**, um caixa separado para cobrir atrasos, e a **razão mínima de garantia**, um mínimo que a garantia precisa manter em relação à dívida; se cair abaixo, o devedor tem de reforçar.
E, no último degrau, o **aval ou a fiança**: alguém, em geral o controlador, promete pagar se o devedor não pagar. Vale o que vale quem assina. Se o grupo inteiro quebrar, o aval vai junto.
Em 2023, os fundos atingidos pelo caso do grupo de parques anunciaram que iam **executar as garantias**. Executar leva tempo e custa; a garantia reduz a perda, não a evita.

#### A3 — A subordinação

**TELA:** um prédio de dois andares representando um CRI. "Andar de cima: classe sênior · recebe primeiro". "Andar de baixo: classe subordinada · recebe depois · pode ter mezanino e júnior". Uma enchente de perdas sobe por baixo: primeiro molha a subordinada; só depois a sênior. Uma conta: "CRI de R$ 100 mi: sênior R$ 80 mi, subordinada R$ 20 mi → perdas de até R$ 20 mi não chegam à sênior". Rodapé: "Res. CVM 60, art. 41 · exemplo [exemplo]".

**NARRAÇÃO:**
A subordinação é uma fila dentro do próprio título. Pela regra da CVM, um CRI pode ser emitido numa classe única, ou dividido em **sênior** e **subordinada**. A sênior não fica atrás de ninguém para receber a amortização e o resgate. A subordinada só recebe depois dela, e pode ser dividida de novo, em mezanino e júnior.
Na prática, a subordinada absorve as primeiras perdas. Um CRI de cem milhões, com oitenta de sênior e vinte de subordinada: perdas de até vinte milhões não chegam a quem tem a sênior.
Para o cotista, a pergunta é: o fundo comprou qual classe? Ter a sênior com muita subordinação embaixo é proteção. Ter a subordinada é ser o primeiro a perder, em troca de um juro maior. A classe aparece na tabela de CRIs do relatório, e o detalhe completo fica no documento da emissão, o termo de securitização, que o curso não ensina a achar nesta aula.

#### A4 — Permutas: risco de obra, não de crédito

**TELA:** o MXRF11, out/2026: "permutas: 5,8% da carteira · INCC+/IPCA+ 13,81% · duration 3,14 anos". Duas colunas. "Crédito com garantia: o devedor deve; se não pagar, executa-se a garantia". "Permuta / participação em incorporação: o fundo divide o resultado de uma obra; se a obra atrasar ou os apartamentos não venderem, o resultado encolhe". Etiqueta: "paga mais porque o risco é outro".

**NARRAÇÃO:**
As **permutas**, que você conheceu na aula seis três. Numa permuta, ou numa participação em incorporação, o fundo não empresta dinheiro com garantia: ele divide o resultado de uma obra. Se a obra atrasar, se os apartamentos não venderem, ou venderem mais barato, o resultado encolhe.
Por isso pagam mais. No fundo do curso, em outubro de 2026, as permutas eram cinco vírgula oito por cento da carteira e rendiam em torno de treze vírgula oito por cento mais a inflação da construção ou o IPCA. É um risco de **incorporação**, não um risco de crédito com garantia. Na pergunta três, ela entra como a fatia de risco de obra do fundo, e não se mistura com o crédito high grade.

#### A5 — Onde achar, bom, médio, ruim, as opções e as crenças

**TELA:** a tabela de CRIs de um relatório, com as colunas destacadas: "devedor · setor · indexador · taxa · LTV · garantias · classe · % do PL". Ao lado, a régua: "perfil: high grade < middle risk < high yield (em risco e em spread) · prêmio por perfil, 15/12/2026: high grade CDI +0,9 a +1,4 · high yield de gestora grande +2,5 a +3,5 · high yield independente com desconto forte +4 a +7,6 · LTV máximo: sem fonte de mercado · garantia: alienação fiduciária de imóvel líquido > recebíveis > aval". Um quadro de opções: "Aceitar high yield? (a) não · (b) sim, com teto de peso · (c) só de gestora grande". Quatro frases com ✗: "taxa alta = bom crédito", "com garantia não se perde nada", "LTV médio baixo = todos bem garantidos", "permuta é um CRI como os outros".

**NARRAÇÃO:**
Onde achar: na **tabela de CRIs** do relatório gerencial, com o devedor, o setor, o indexador, a taxa, o LTV, as garantias, a classe e o peso no patrimônio.
O que é bom, médio e ruim. No perfil, há uma ordem clara de risco: high grade, middle, high yield. E há um retrato de quanto o mercado pagava a mais em dezembro de 2026, que você viu na aula sete sete: de zero vírgula nove a um vírgula quatro ponto para o high grade em CDI; de dois e meio a três e meio para o high yield de gestoras grandes; de quatro a sete vírgula seis para o high yield independente com desconto forte. No LTV, nenhuma fonte de mercado com faixa foi lida: o máximo é escolha de quem investe. Nas garantias, imóvel líquido em alienação fiduciária vem antes de recebíveis, e recebíveis antes de aval.
E uma decisão que cada investidor toma: aceitar high yield? Não aceitar; aceitar com um limite de peso; ou aceitar só de gestoras grandes. O limite de peso entre vários fundos é assunto do módulo de estratégias. A aula mostra as opções e não escolhe por você.
As crenças erradas, para fechar. "Taxa alta é bom crédito": é o contrário, a taxa paga o risco. "Com garantia não se perde nada": depende do valor e da liquidez do imóvel, do prazo e do custo do leilão. "LTV médio baixo, todos bem garantidos": a média esconde o pior. "Permuta é um CRI como os outros": é risco de obra.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, classificar a carteira de CRIs. Depois, as garantias e o LTV sob estresse.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: relatório gerencial que eu baixei] Classifique os 10 maiores CRIs em high grade, middle risk ou high yield, com o devedor, o LTV e a garantia de cada um, e a página." Marcas: "classificou com o motivo e a página ✓"; "chamou de high grade porque a taxa é baixa, sem olhar o devedor ✗"; "pôs a permuta junto com os CRIs ✗".

**NARRAÇÃO:**
Dê à IA o relatório e peça a classificação dos dez maiores CRIs, com o devedor, o LTV, a garantia e a página. Confira o motivo de cada classificação: ela deve olhar o devedor, não só a taxa. E confira se separou as permutas.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Se as garantias destes 3 CRIs caírem 25% e o leilão vender com 30% de desconto, quais deixam de cobrir a dívida?" Confira: "refez o LTV e aplicou o desconto sobre o valor já reduzido ✓"; "aplicou só um dos dois ✗". "2 · Este CRI é sênior ou subordinado, e o que isso muda?" Confira: "achou a classe na tabela ou disse que não está no documento ✓"; "afirmou 'sênior' sem fonte ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, um teste de estresse: as garantias caem vinte e cinco por cento e o leilão vende com trinta de desconto; quais CRIs deixam de cobrir a dívida? Refaça você: o desconto incide sobre o valor já reduzido. O erro típico é aplicar só um dos dois choques.
Segundo, pergunte a classe de um CRI. A resposta boa mostra onde está a informação, ou diz que ela não está no relatório. Desconfie de um "sênior" sem fonte.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: pergunta 4, a estrutura financeira aguenta?".

**NARRAÇÃO:**
Resumindo: no papel, qualidade é quem deve, quanto deve contra a garantia, e o que segura quando dá errado. A taxa alta é o preço do risco, não a prova de qualidade.
Na próxima aula, a quarta pergunta: além dos devedores do fundo, quanto o próprio fundo deve?

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um fundo de papel paga DY 17% a P/VP 0,72. O maior CRI é 4% do PL, mas três dos cinco maiores CRIs são do mesmo grupo de incorporação e somam 14%. O que você faz antes de comprar, e em quais perguntas ele fica fraco? *(→ §2, A5; aula 8.3 A1; aula 8.1 A4)*
2. CRI de R$ 48 mi garantido por um imóvel avaliado em R$ 64 mi. Calcule o LTV. Se o leilão vender com 30% de desconto sobre o laudo, a dívida fica coberta? *(→ §2, A1)*
3. Dois CRIs pagam CDI + 4,5%. O A tem alienação fiduciária de um galpão alugado, LTV 55%, e o fundo tem a classe sênior; o B tem aval do sócio de uma incorporadora e o fundo tem a classe subordinada. Qual tem melhor crédito, e por quê, se a taxa é a mesma? *(→ §2, A2, A3)*

<details><summary>Respostas</summary>

1. O prêmio enorme com desconto é o mercado precificando crédito; a concentração real é 14% num grupo de incorporação (pergunta 2 fraca) e o perfil é high yield (pergunta 3 fraca). Antes de comprar: ler os CRIs desse grupo (garantia, LTV, atrasos) no relatório. Se não achar, não compra. (§2, A5; aulas 8.3, 8.1)
2. 48 ÷ 64 = **75%**. Leilão: 64 × 0,7 = R$ 44,8 mi < 48: **não cobre**, faltam R$ 3,2 mi. (A1)
3. O **A**: garantia mais forte (imóvel em alienação fiduciária, com LTV que deixa folga) e posição sênior; o B tem a garantia mais fraca e está na fila de trás. Taxa igual com risco diferente: o B está mal pago pelo risco. (§2, A2, A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo)

1. Use o FII de papel do exercício da aula 8.3 (caso de estudo, não recomendação) e o último relatório gerencial (aula 7.1 A1).
2. Para os 5 maiores CRIs, anote devedor, perfil (high grade, middle, high yield), LTV, garantia e classe (§2, A5); marque "não verificado" onde o relatório não disser.
3. Faça o teste de estresse da A1: garantia −20% e leilão com 30% de desconto. Quais deixam de cobrir?
4. Some a fatia de permutas e de high yield em % do PL (A4).
5. Escreva a nota da pergunta 3 (boa, atenção, fraca) com o dado que a justifica, e qual das opções de "aceitar high yield" faria o fundo passar ou reprovar (A5).

## Frase-resumo

> **No papel, qualidade é quem deve, quanto deve contra a garantia e o que segura quando dá errado. A taxa alta é o preço do risco, não a prova de qualidade.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| High grade / middle risk / high yield | devedores de menor, médio e maior risco de crédito |
| LTV | dívida ÷ valor da garantia |
| Alienação fiduciária | o devedor transfere a propriedade do imóvel ao credor como garantia, até pagar (Lei 9.514) |
| Cessão fiduciária de recebíveis | o credor fica com o direito de receber aluguéis ou parcelas de venda |
| Fundo de reserva / razão mínima | caixa para cobrir atrasos / mínimo de garantia em relação à dívida |
| Subordinação | classe do CRI que só recebe depois da sênior e absorve as primeiras perdas (Res. CVM 60, art. 41) |
| Aval ou fiança | promessa de alguém de pagar se o devedor não pagar |
| Permuta | participação no resultado de uma obra: risco de incorporação, não de crédito com garantia |
