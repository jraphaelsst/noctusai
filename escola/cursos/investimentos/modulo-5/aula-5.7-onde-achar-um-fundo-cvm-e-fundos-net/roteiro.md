# Aula 5.7 — Onde achar um fundo: CVM e Fundos.NET

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Fundos: a estrutura |
| Duração-alvo | ~8,3 min de narração (≈ 1.453 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno localiza qualquer fundo pelo CNPJ (a identidade do fundo; o nome e o código de bolsa não bastam), sabe em qual porta procurar (o site da CVM para qualquer fundo registrado; o Fundos.NET para fundos imobiliários, ETFs, Fiagro, FIDC e FIP; os dados abertos da CVM para planilhas), baixa o regulamento e o informe mais recente de um fundo real usando os filtros certos, confere data de referência e versão (a reapresentação vale), confirma o registro do fundo antes de investir, e refuta "o site de ranking basta". |
| Pré-requisito | Aula 5.5 (o que cada documento traz, → aula 5.5 §2, A3, A5); usa os prestadores do fundo (→ aula 5.2 §3, A5) e a checagem de registro contra golpes (→ aula 4.8 A4) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §6, parte geral (GRADE: "§6 Onde achar os dados e classificar → 6.12 (parte geral de Fundos.NET → 5.7)"): "Fundos.NET (https://fnet.bmfbovespa.com.br): os documentos oficiais de todos os FIIs, sem login. Busque pelo nome do fundo e filtre pelo tipo"; tipos de documento (relatório gerencial, informe mensal, trimestral, aviso de rendimentos, regulamento); "Prazos dos informes: Res. CVM 175, Anexo III, art. 36"; crença errada "site de ranking basta. Sites de ranking copiam esses documentos e às vezes erram ou atrasam. Na dúvida, vale o documento oficial"; banco Q30 · `03-fontes-de-dados.md` §1 (CVM Dados Abertos: informe mensal, trimestral, anual de FII; cadastros; licença ODbL) e §2 (Fundos.NET, "B3 em convênio com CVM e ANBIMA"; consulta "sem ser necessário logar", manual da B3 de 08/2022, https://www.b3.com.br/data/files/CD/E1/F3/6B/D0CA2810F9BC5928AC094EA8/Manual%20do%20Sistema%20FundosNet%20-%2008.2022-a.pdf; avisos reapresentados: ficar com a última versão) · **Res. CVM 175, Anexo Normativo I, Suplemento B** (lido 2026-12-15): "O nome completo do fundo/da classe e seu CNPJ devem constar do rodapé de todas as páginas da lâmina" · **Fundos.NET, gerenciador público de documentos**, https://fnet.bmfbovespa.com.br/fnet/publico/abrirGerenciadorDocumentosCVM (lido 2026-12-15): filtros "Tipo de Fundo" (ETF, ETF RF, FIAGRO, FIDC, FIP, Fundo Imobiliário, Fundo Setorial), "Administrador", "Nome do Fundo", "Categoria" (ex.: "Fato Relevante", "Regulamento", "Informe Trimestral"), "Tipo", "Espécie", "Situação", "CNPJ", "Data de Referência" (com "Última data de referência"), "Período de Entrega", "Modalidade de Envio" (Apresentação, Reapresentação por Exigência, Reapresentação Espontânea), "Palavra chave", e um campo de captcha; colunas do resultado: Nome do Fundo, Fundo/Classe, Categoria, Tipo, Espécie, Data de Referência, Data de Entrega, Status, Versão, Modalidade de Envio, Ações · **gov.br, Portal do Investidor, "Consulta a Fundos"**, https://www.gov.br/investidor/pt-br/ferramentas/consulta-a-fundos (lido 2026-12-15): informações e documentos "podem ser acessadas na página de Fundos de Investimentos do site da CVM"; opções "Consulta por nome ou CNPJ do Fundo", "Consulta por tipo de documento", "Dados abertos de fundos de investimentos" · **CVM, Dados Abertos, cadastro de fundos e classes**, https://dados.cvm.gov.br/dados/FI/CAD/DADOS/registro_fundo_classe.zip (arquivos de 15/12/2026, lido 2026-12-15): três tabelas (registro_fundo, registro_classe, registro_subclasse); MXRF11: fundo CNPJ 97.521.225/0001-25, denominação "MAXI RENDA FUNDO DE INVESTIMENTO IMOBILIÁRIO - FII - RESPONSABILIDADE LIMITADA", situação "Em Funcionamento Normal", registrado em 13/04/2012, "Data_Adaptacao_RCVM175" 13/06/2025; classe com o mesmo CNPJ, registrada em 13/06/2025, "Fechado", situação "Em Funcionamento Normal" · **CVM, Dados Abertos, informe mensal FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_2026.zip (arquivo de 12/12/2026, lido 2026-12-15): MXRF11, referência set/2026, entregue em 15/10/2026, versão 1 · **Fundos.NET, lista pública de documentos do MXRF11**, https://fnet.bmfbovespa.com.br/fnet/publico/abrirGerenciadorDocumentosCVM (lido 2026-12-15; registrado no `modulo-6/README.md`, "Achado para o módulo 5", e usado na parte A1 da aula 6.12): categorias e tipos com os nomes exatos "Relatórios › Relatório Gerencial"; "Informes Periódicos › Informe Mensal Estruturado / Informe Trimestral Estruturado / Informe Anual Estruturado / Demonstrações Financeiras"; "Aviso aos Cotistas - Estruturado › Rendimentos e Amortizações"; "Regulamento"; "Assembleia › AGO / AGE"; "Fato Relevante"; "Oferta Pública de Distribuição de Cotas › Anúncio de Início / Prospecto / Anúncio de Encerramento" · as opções de "Espécie" e de "Situação" (a TELA da A3 usa "ativo" como rótulo de trabalho), as categorias que não aparecem na lista de um FII (ETF, FIDC, FIP…) e o caminho de menus no site da CVM: **[não verificado: a lista lida é de um único FII e não mostra as espécies; conferir na tela antes de gravar]** · "o código de bolsa pode mudar, o CNPJ não": **[análise]** |
| Caso real | Achar o MXRF11 de verdade, como exercício guiado: no cadastro aberto da CVM, o CNPJ 97.521.225/0001-25 aparece duas vezes, como fundo (registrado em 2012) e como classe (registrada em 13/06/2025, quando o fundo se adaptou à Resolução CVM 175); no Fundos.NET, o mesmo CNPJ com o tipo "Fundo Imobiliário" traz o regulamento e os informes, cada um com data de referência, data de entrega e versão. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1.1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 a parte geral do §6 (Fundos.NET sem login, filtrar pelo tipo, prazos, crença "site de ranking basta", Q30); a leitura específica dos documentos de FII e a classificação ficam em 6.12. Fecha o exercício do módulo (achar o regulamento e o informe de um fundo real). Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. v1.1 (2026-12-15): os nomes de categoria e tipo do Fundos.NET, antes rótulos de trabalho [não verificado], trocados pelos lidos na lista pública de documentos do MXRF11 (achado do módulo 6, aula 6.12); na §3, na A3 e no glossário. Continua [não verificado]: as opções de "Espécie" e de "Situação" e o caminho de menus da CVM (A2). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma busca na internet: "fundo XYZ é bom?". Resultados: um blog, um vídeo, um site de ranking com estrelas, um anúncio. Nenhum com o selo "documento oficial". Pergunta: "onde está o documento de verdade?".

**NARRAÇÃO:**
Quando alguém pesquisa um fundo, a internet devolve opiniões, rankings e anúncios. O documento oficial, aquele que o fundo é obrigado a mandar à CVM, raramente aparece no topo. Ele existe, é público e de graça. Esta aula mostra as duas portas onde ele fica e a chave que abre as duas: o CNPJ.

### 2. O conceito: a chave e as duas portas (≈ 1 min 50 s)

**TELA:** uma chave com a etiqueta "CNPJ do fundo (14 dígitos)". Duas portas. "Porta 1 · CVM: qualquer fundo registrado; consulta por nome ou CNPJ; e os dados abertos, em planilha". "Porta 2 · Fundos.NET (B3, em convênio com CVM e ANBIMA): fundos imobiliários, ETFs, Fiagro, FIDC, FIP; sem login". Ao lado, um aviso: "nome e código de bolsa ajudam a achar; o CNPJ identifica".

**NARRAÇÃO:**
Todo fundo tem um **CNPJ**, o número de catorze dígitos que o identifica, como o CPF de uma pessoa. O nome comercial pode ser parecido com o de outros fundos, e o código de bolsa só existe para quem é negociado na bolsa. O CNPJ é único. Ele é a chave.
E há duas portas.
A primeira é a **CVM**. No site dela, você consulta qualquer fundo registrado pelo nome ou pelo CNPJ, e vê os dados de cadastro e os documentos. A CVM também publica tudo em **dados abertos**: planilhas gratuitas com os cadastros e os informes de todos os fundos.
A segunda é o **Fundos.NET**, um sistema da B3, em convênio com a CVM e a ANBIMA, onde os fundos negociados na bolsa e os chamados estruturados entregam os documentos: imobiliários, ETFs, do agronegócio, de direitos creditórios e de participações. A consulta é pública e não pede login.
Regra de bolso: fundo de banco, de renda fixa, ações ou multimercado, comece pela CVM. Fundo imobiliário ou ETF, vá ao Fundos.NET.

### 3. Exemplo real: achar um fundo de verdade (≈ 1 min 25 s)

**TELA:** o cadastro aberto da CVM, filtrado pelo CNPJ 97.521.225/0001-25. Duas linhas: "fundo · Maxi Renda Fundo de Investimento Imobiliário · registrado em 13/04/2012 · adaptado à Res. CVM 175 em 13/06/2025" e "classe · mesmo CNPJ · registrada em 13/06/2025 · Fechado · em funcionamento normal". Depois, a tela de busca do Fundos.NET com os filtros preenchidos: "Tipo de Fundo: Fundo Imobiliário · CNPJ: 97521225000125 · Categoria: Informes Periódicos". Na lista de resultados, uma linha destacada: "Informes Periódicos › Informe Mensal Estruturado · referência 09/2026 · entrega 15/10/2026 · versão 1". Rodapé: "CVM, Dados Abertos (15/12/2026); Fundos.NET · caso de estudo, não recomendação".

**NARRAÇÃO:**
Vamos achar o fundo que acompanhou o módulo inteiro.
No cadastro aberto da CVM, o CNPJ dele aparece duas vezes. Uma como **fundo**, registrado em 2012. Outra como **classe**, registrada em junho de 2025, quando o fundo se adaptou à regra nova da CVM, a das classes que você viu na primeira aula. Aqui, fundo e classe têm o mesmo CNPJ; em outros fundos, cada classe tem o seu.
No Fundos.NET, você escolhe o tipo "Fundo Imobiliário", digita o CNPJ, só os números, e escolhe a categoria de documento. Aparecem os informes, cada um com três datas e um número: a **data de referência**, o mês a que o documento se refere; a **data de entrega**; e a **versão**. O informe de setembro, por exemplo, foi entregue em quinze de outubro, versão um, dentro do prazo que você viu na aula de documentos.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "fonte oficial, gratuita, completa, com data e versão". Do outro: "telas pouco amigáveis, captcha, PDFs longos", "o trabalho de procurar e ler é seu". Etiqueta: "site de ranking: rápido, mas é cópia".

**NARRAÇÃO:**
A fonte oficial é gratuita, completa e datada. Em troca, as telas são pouco amigáveis, há captcha, e os documentos são longos. Sites de ranking e aplicativos são mais rápidos, mas são cópias: às vezes certas, às vezes atrasadas, às vezes erradas. A decisão importante se toma no original.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "guarde o CNPJ de cada fundo que você tem, numa lista; é por ele que você acha tudo".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: mantenha uma lista com o CNPJ de cada fundo que você tem ou estuda. Com ela, qualquer documento está a três cliques, e você nunca confunde dois fundos de nome parecido.

### 6. Aprofundando (≈ 5 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · do nome ao CNPJ", "A2 · a porta da CVM, passo a passo", "A3 · o Fundos.NET, passo a passo", "A4 · data, versão e o documento certo", "A5 · conferir antes de investir, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o CNPJ é a chave; a CVM e o Fundos.NET são as portas. Agora, cinco partes: como chegar ao CNPJ, cada porta passo a passo, como escolher o documento certo pela data e pela versão, e como conferir um fundo antes de investir, com as crenças erradas.

#### A1 — Do nome ao CNPJ

**TELA:** três caminhos até o CNPJ. "1 · na lâmina, no regulamento ou no extrato do fundo: o CNPJ está no cabeçalho ou no rodapé (a lâmina traz o CNPJ em todas as páginas)". "2 · na consulta da CVM, buscando por parte do nome: confira administrador e gestor (aula 5.2) para não pegar o fundo errado". "3 · fundo de bolsa: do código (ex.: XXXX11) ao nome do fundo, e daí ao CNPJ". Aviso: "[análise] o código de bolsa pode mudar; o CNPJ, não".

**NARRAÇÃO:**
O primeiro passo é ter o CNPJ.
Se você já tem algum documento do fundo, a lâmina, o regulamento ou o extrato, o CNPJ está lá; na lâmina, ele aparece em todas as páginas, por regra.
Se você só tem o nome, busque por parte dele na consulta da CVM. Vão aparecer vários fundos parecidos. Para escolher o certo, compare o administrador e o gestor, que você aprendeu a ler na aula de quem faz o quê.
Se é um fundo de bolsa e você só tem o código, como os de quatro letras e o número onze, procure o nome do fundo a partir do código e, daí, o CNPJ. Raciocínio nosso: guarde o CNPJ, porque um código de bolsa pode mudar numa reorganização; o CNPJ acompanha o fundo.

#### A2 — A porta da CVM, passo a passo

**TELA:** o caminho, em três passos: "1 · site da CVM → Fundos de Investimento → Consulta por nome ou CNPJ do fundo". "2 · ficha do fundo: situação, classe, administrador, gestor, custodiante, auditor; documentos (regulamento, lâmina, informes)". "3 · ou 'Consulta por tipo de documento'". Ao lado: "Dados abertos (dados.cvm.gov.br): cadastro de fundos e classes · informes mensais, trimestrais, anuais de FII · arquivos em planilha, atualizados com frequência". Uma etiqueta: "os nomes exatos dos menus mudam: confira na tela".

**NARRAÇÃO:**
Na CVM, o caminho é a página de fundos de investimento. Lá estão a consulta por nome ou CNPJ, a consulta por tipo de documento e o acesso aos dados abertos. Os nomes exatos dos menus mudam de tempos em tempos, então siga a ideia, não o botão.
A ficha do fundo traz a situação, se está funcionando ou cancelado, a classe, os prestadores de serviço e os documentos, como regulamento, lâmina e informes.
Os **dados abertos** são a mesma informação em planilha, para todos os fundos ao mesmo tempo. O cadastro tem três tabelas: fundos, classes e subclasses. Os informes dos fundos imobiliários vêm por ano, num arquivo compactado. É dali que saíram os números do exemplo do módulo: patrimônio, cotas, cotistas, taxa e datas de entrega. Para um fundo só, a consulta na tela basta; para comparar dezenas, a planilha é o caminho.

#### A3 — O Fundos.NET, passo a passo

**TELA:** a tela de busca do Fundos.NET, com os filtros numerados. "1 · Tipo de Fundo: Fundo Imobiliário (ou ETF, FIAGRO, FIDC, FIP…)". "2 · CNPJ: só os números". "3 · Categoria: Regulamento · Informes Periódicos · Relatórios · Aviso aos Cotistas - Estruturado · Assembleia · Fato Relevante · Oferta Pública de Distribuição de Cotas" (nomes como aparecem na lista de um FII, lidos em 15/12/2026). "4 · Data de Referência: 'última data de referência' ou um período". "5 · Situação: ativo". "6 · captcha". Na lista: colunas "categoria · tipo · espécie · data de referência · data de entrega · status · versão · modalidade de envio · ações (baixar)". Rodapé: "consulta pública, sem login (manual da B3, 2022)".

**NARRAÇÃO:**
No Fundos.NET, a busca tem muitos filtros, mas você usa poucos.
Escolha o **tipo de fundo**: fundo imobiliário, ETF, do agronegócio e outros. Digite o **CNPJ**, só os números. Escolha a **categoria** do documento: regulamento, informes periódicos, relatórios, aviso aos cotistas, assembleia, fato relevante. Se quiser só o mais recente, marque a última data de referência. Resolva o captcha e busque.
A lista mostra, para cada documento, a categoria e o tipo, como "informes periódicos" e "informe mensal estruturado", a data de referência, a data de entrega, a versão e como foi enviado: apresentação ou reapresentação. Na última coluna, o botão de baixar ou abrir.
Um cuidado: o regulamento é o documento mais importante e o que menos muda. Às vezes, o mais recente é de anos atrás, e está certo: ele só muda quando a assembleia aprova uma alteração, como você viu na aula passada.

#### A4 — Data, versão e o documento certo

**TELA:** três documentos de exemplo, marcados "[exemplo]". "Informe mensal · ref. 08/2026 · entrega 15/09 · v1". "Informe mensal · ref. 08/2026 · entrega 22/09 · v2 · reapresentação espontânea ← use este". "Regulamento · entrega 2023 · v1 ← ainda vigente se não houve alteração". Regras: "o mês do dado é a data de referência, não a de entrega"; "versão maior = correção; vale a última"; "fato relevante e ata de assembleia: leia em ordem de data, do mais novo para trás".

**NARRAÇÃO:**
Três regras para não ler o documento errado.
Primeira: o mês do dado é a **data de referência**, não a de entrega. O informe entregue em outubro fala de setembro.
Segunda: quando há duas versões do mesmo documento, a de número maior é uma correção, uma **reapresentação**, e é ela que vale. Ela pode ser espontânea, quando o próprio administrador corrige, ou por exigência da CVM.
Terceira: para entender o que aconteceu com o fundo, leia os fatos relevantes e as atas de assembleia do mais novo para o mais antigo. Um fato relevante de ontem pode mudar o que o informe do mês passado dizia.

#### A5 — Conferir antes de investir, e as crenças erradas

**TELA:** um checklist de cinco minutos: "1 · o fundo está no cadastro da CVM, 'em funcionamento normal'?"; "2 · administrador e gestor batem com o material que você recebeu? (aula 5.2)"; "3 · o regulamento e o último informe estão lá, no prazo? (aula 5.5)"; "4 · algum fato relevante recente?"; "5 · oferta de 'fundo' sem registro: sinal de golpe (aula 4.8)". Depois, três frases que ganham ✗: "site de ranking basta", "o nome do fundo basta para achá-lo", "se não achei, é porque o fundo é novo".

**NARRAÇÃO:**
Antes de investir em qualquer fundo, cinco minutos de conferência.
O fundo está no cadastro da CVM, em funcionamento normal? O administrador e o gestor são os mesmos do material que você recebeu? O regulamento e o último informe estão lá, dentro do prazo? Há algum fato relevante recente? E, se alguém oferecer um "fundo" que não aparece em lugar nenhum, lembre do módulo quatro: oferta sem registro é um dos sinais de golpe.
Agora, as crenças erradas.
"Site de ranking basta." Rankings copiam os documentos oficiais e às vezes erram ou atrasam. Para a decisão, vale o documento oficial.
"O nome basta para achar o fundo." Há muitos fundos com nomes quase iguais. O CNPJ é a identidade.
"Se não achei o fundo, é porque ele é novo." Todo fundo oferecido ao público tem registro na CVM antes de captar. Não achar é motivo para parar, não para confiar.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: montar o caminho até os documentos. Depois, o aprofundamento: ler o que você baixou sem deixar a IA inventar.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Quero achar o regulamento e o último informe mensal de um fundo imobiliário com CNPJ 97.521.225/0001-25. Diga onde procurar e quais filtros usar. Não invente links." A resposta aparece. Marcas: "Fundos.NET, tipo Fundo Imobiliário, CNPJ, categoria ✓"; "CVM, consulta por CNPJ ✓"; "inventou um link direto para o PDF ✗"; "'o CNPJ é de tal gestora' sem fonte ✗". Lista "confira": "1 · as portas certas"; "2 · nada de link inventado: siga o caminho você mesmo"; "3 · confira no resultado o nome do fundo".

**NARRAÇÃO:**
Peça à IA o caminho até os documentos de um fundo pelo CNPJ.
Confira três pontos. As portas têm de ser a CVM e o Fundos.NET. A IA não pode inventar um link direto para um PDF; links de documentos mudam, e uma IA às vezes fabrica um endereço que parece real. Siga o caminho você mesmo. E, no resultado, confira se o nome do fundo bate com o CNPJ.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Estes são os resultados da minha busca no Fundos.NET [cole a lista: categoria, referência, entrega, versão]. Qual informe mensal devo usar para o mês de agosto?" Confira: "escolheu a maior versão da referência 08 ✓; escolheu pela data de entrega mais recente de outro mês ✗". "2 · Leia este informe mensal [cole o texto] e me diga patrimônio líquido, cotas e valor da cota, citando o campo." Confira: "cita o campo ✓; refaça PL ÷ cotas (aula 5.1) ✓; número sem campo de origem ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, cole a lista de resultados da sua busca e pergunte qual informe usar para um mês. Confira se a IA escolheu pela data de referência e pela maior versão, não pela entrega mais recente.
Segundo, cole o texto de um informe e peça três números, com o campo de onde saíram. Refaça a conta da cota da primeira aula do módulo. Se a IA der um número sem dizer o campo, ou se a conta não bater, volte ao documento.

### 8. Fechamento (≈ 30 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o mapa do módulo: "5.1 cota · 5.2 papéis · 5.3 taxas · 5.4 aberto × fechado · 5.5 documentos · 5.6 tipos e imposto · 5.7 onde achar".

**NARRAÇÃO:**
Resumindo: o CNPJ é a identidade do fundo; com ele, a CVM e os dados abertos mostram qualquer fundo registrado, e o Fundos.NET guarda os documentos dos fundos de bolsa e estruturados; use a data de referência e a versão mais nova, e confira o registro antes de investir.
Com isso, você fecha o módulo de fundos: sabe o que é uma cota, quem cuida do fundo, quanto ele custa, como se sai dele, que documentos lê, que tipos existem e onde achar tudo. No próximo módulo, um fundo em particular: o fundo imobiliário.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. O gerente oferece o "Fundo Alfa Crédito" e manda um PDF de apresentação. O que você procura e onde, antes de decidir? *(→ A1, A2, A5)*
2. No Fundos.NET, o informe trimestral do 2º trimestre de um FII aparece duas vezes: versão 1, entregue em 14/08, e versão 2, entregue em 03/09. Qual você usa, e por quê? *(→ A4)*
3. Um site de ranking mostra uma taxa de administração diferente da que está no regulamento do fundo. Em qual você confia? *(→ A5, §4)*

<details><summary>Respostas</summary>

1. O CNPJ (no material ou na consulta da CVM por nome, conferindo administrador e gestor); na CVM, se está em funcionamento normal, o regulamento, a lâmina, o último informe e fatos relevantes. Se não estiver registrado, não entra. (A1, A2, A5)
2. A versão 2: é uma reapresentação do mesmo período (mesma data de referência) e corrige a primeira. (A4)
3. No regulamento, que é o documento oficial; o ranking é cópia e pode estar desatualizado. (A5, §4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício do módulo (≈ 30 min, fora do vídeo)

Achar o regulamento e o informe de um fundo real (exercício do módulo 5, GRADE).

1. Escolha um fundo imobiliário do IFIX ou um fundo de renda fixa que você conheça pelo nome. Caso de estudo, não recomendação. Ache o CNPJ (A1).
2. Na porta certa (A2 para fundo de banco, A3 para fundo imobiliário), baixe o **regulamento** vigente e o **último informe** (mensal, ou a lâmina, se for fundo aberto de banco). Anote data de referência, data de entrega e versão (A4).
3. No regulamento, ache: se a classe é aberta ou fechada (aula 5.4 §2), as taxas (aula 5.3 A5) e o administrador e o gestor (aula 5.2 §2).
4. No informe, ache o patrimônio líquido e o número de cotas e refaça o valor da cota (aula 5.1 §3).
5. Passe o checklist de cinco minutos da parte A5. Nada disso sai do seu computador: não cole dados seus numa IA.

## Frase-resumo

> **O CNPJ é a identidade do fundo; com ele, a CVM e os dados abertos mostram qualquer fundo registrado, e o Fundos.NET guarda os documentos dos fundos de bolsa e estruturados; use a data de referência e a versão mais nova, e confira o registro antes de investir.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| CNPJ do fundo | o número que identifica o fundo (e, às vezes, cada classe) |
| Consulta de fundos da CVM | busca por nome ou CNPJ de qualquer fundo registrado, com ficha e documentos |
| Dados abertos da CVM | planilhas gratuitas com cadastros e informes de todos os fundos |
| Fundos.NET | sistema da B3, em convênio com CVM e ANBIMA, onde fundos de bolsa e estruturados entregam documentos; consulta sem login |
| Categoria / tipo / espécie | os níveis de classificação de um documento no Fundos.NET (ex.: categoria "Informes Periódicos", tipo "Informe Mensal Estruturado") |
| Data de referência | o período a que o documento se refere |
| Data de entrega | quando o documento foi enviado |
| Versão / reapresentação | número da entrega; a versão maior corrige a anterior e passa a valer |
| Situação do fundo | se está em funcionamento normal, em liquidação ou cancelado |
| Site de ranking | cópia de documentos oficiais; útil para triagem, não para decidir |
