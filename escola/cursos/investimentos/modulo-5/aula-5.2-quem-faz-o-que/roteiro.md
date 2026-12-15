# Aula 5.2 — Quem faz o quê

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Fundos: a estrutura |
| Duração-alvo | ~7,5 min de narração (≈ 1.313 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diz o papel de cada participante de um fundo: o administrador (responde pelo fundo, calcula a cota, presta contas e contrata os serviços obrigatórios), o gestor (decide o que comprar e vender dentro da política), o custodiante (guarda os ativos e só cumpre ordens autorizadas), o auditor independente (confere as demonstrações uma vez por ano), o distribuidor e o escriturador, e o cotista (dono, que vota em assembleia e corre o risco); diz quem confere quem; acha os nomes de cada um no cadastro da CVM; e refuta "quem me vendeu é quem cuida do fundo" e "auditado quer dizer bom". |
| Pré-requisito | Aula 5.1 (fundo, cota, patrimônio, → aula 5.1 §2, A5); usa a CVM como fiscal e o Cadastro Geral (→ aula 2.1 A3, A5) e a custódia na bolsa (→ aula 4.2 A2) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §0 ("**Gestor** decide onde investir. **Administrador** cuida da parte legal e burocrática. Os dois são pagos por **taxas**"; GRADE: "§0 → 5.1, 5.2 (versão completa)") · **Res. CVM 175, texto consolidado**, https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid.pdf (lido 2026-12-15): art. 3º, I (administrador: pessoa jurídica autorizada pela CVM como "administrador fiduciário", "responsável pela administração do fundo"), XXVII (gestor: pessoa natural ou jurídica autorizada como "gestor de recursos", "cuja atribuição é realizar a gestão da carteira de ativos"), XXX ("prestadores de serviços essenciais: administrador e gestor"); art. 15 (registro de cotistas pelo administrador ou escriturador); art. 69 (demonstrações contábeis "auditadas anualmente por auditor independente registrado na CVM"); art. 70, I e II (assembleia delibera demonstrações contábeis e substituição de prestador essencial); art. 83 (administrador contrata "tesouraria, controle e processamento dos ativos", "escrituração das cotas" e "auditoria independente"); art. 85 (gestor contrata intermediação, distribuição, consultoria, classificação de risco, formador de mercado, cogestão); Anexo Normativo I, art. 25, I a III (no FIF, o administrador verifica, depois das operações do gestor, a compatibilidade dos preços com o mercado e os limites da carteira, informando gestor e CVM, e contrata o custodiante) e art. 27 (custodiante acata "somente as ordens emitidas pelo administrador, gestor" e cogestor, e executa só ordens "diretamente vinculadas às operações da classe") · **CVM, Dados Abertos, cadastro de fundos e classes (Res. 175)**, https://dados.cvm.gov.br/dados/FI/CAD/DADOS/registro_fundo_classe.zip (arquivos de 15/12/2026, lido 2026-12-15): MXRF11 (Maxi Renda FII, CNPJ 97.521.225/0001-25): administrador BTG Pactual Serviços Financeiros S/A DTVM; gestor XP Vista Asset Management Ltda.; custodiante Banco BTG Pactual S/A; auditor PricewaterhouseCoopers Auditores Independentes Ltda.; forma de condomínio "Fechado"; registro do fundo em 13/04/2012, adaptação à Res. 175 em 13/06/2025 · **CVM, Dados Abertos, informe mensal FII 2026** (lido 2026-12-15): MXRF11, out/2026, 1.617.116 cotistas · "a separação entre quem decide e quem guarda protege o cotista" e "conflito quando administrador, gestor e distribuidor são do mesmo grupo": **[análise]** |
| Caso real | Os prestadores do MXRF11 no cadastro da CVM, lido em 15/12/2026: administrado pela BTG Pactual Serviços Financeiros DTVM, gerido pela XP Vista Asset Management, com custódia no Banco BTG Pactual e auditoria da PwC; 1,6 milhão de cotistas. Quem decide os ativos (gestora) é de um grupo; quem administra e guarda é de outro. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 o §0, parte "gestor e administrador", na versão completa (com custodiante, auditor, escriturador, distribuidor e cotista). A assembleia é apresentada aqui como o lugar onde o cotista vota; o que ela decide é ensinado em 5.5. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um aplicativo de banco com o botão "aplicar no fundo". Atrás da tela, aparecem cinco silhuetas com crachás em branco. Pergunta: "quem são essas pessoas e o que cada uma faz com o seu dinheiro?".

**NARRAÇÃO:**
Você aperta "aplicar" no aplicativo do banco e pronto, está num fundo. Mas o banco que mostrou o botão quase nunca é quem decide onde o dinheiro vai, nem quem guarda os ativos, nem quem confere as contas. Atrás do botão há pelo menos cinco papéis diferentes. Saber quem é quem é saber a quem cobrar.

### 2. O conceito: os papéis do fundo (≈ 1 min 55 s)

**TELA:** um organograma. No centro, o cofre "fundo". Em cima, dois crachás grandes com a etiqueta "prestadores essenciais": "administrador · responde pelo fundo, calcula a cota, presta contas" e "gestor · decide o que comprar e vender". Ao lado: "custodiante · guarda os ativos", "auditor independente · confere as contas uma vez por ano", "distribuidor · vende as cotas", "escriturador · registra quem é cotista". Embaixo: "cotista · dono, vota, corre o risco". Rodapé: "Res. CVM 175, arts. 3º, 83 e 85".

**NARRAÇÃO:**
A regra da CVM chama dois papéis de **prestadores de serviços essenciais**. Sem eles, o fundo não existe.
O **administrador** é o responsável pelo fundo perante a lei e perante você. Ele calcula o valor da cota todo dia, mantém o registro dos cotistas, manda os informes à CVM, convoca as assembleias e contrata os serviços obrigatórios. Só pode ser administrador quem a CVM autorizou como administrador fiduciário.
O **gestor** é quem decide o que o fundo compra e vende: quais títulos, quais ações, quais imóveis. Ele trabalha dentro da política de investimento escrita no regulamento. Também precisa de autorização da CVM, como gestor de recursos.
Em volta deles, outros papéis. O **custodiante** guarda os ativos do fundo e só cumpre ordens de quem tem autorização. O **auditor independente** confere as contas do fundo uma vez por ano. O **distribuidor**, em geral um banco ou uma corretora, é quem vende as cotas para você. E o **escriturador** mantém o registro de quem é dono de quantas cotas.
E há você, o **cotista**: o dono. Você vota nas decisões grandes, na assembleia, e corre o risco do que o gestor decidir.

### 3. Exemplo real: os crachás de um fundo de verdade (≈ 1 min 15 s)

**TELA:** a ficha do MXRF11 no cadastro de fundos da CVM, lida em 15/12/2026, com os crachás preenchidos: "administrador: BTG Pactual Serviços Financeiros S/A DTVM"; "gestor: XP Vista Asset Management Ltda."; "custodiante: Banco BTG Pactual S/A"; "auditor: PricewaterhouseCoopers Auditores Independentes Ltda."; "cotistas: 1.617.116 (out/2026)". Uma linha liga "gestor" a um grupo e "administrador e custodiante" a outro. Rodapé: "CVM, Dados Abertos, cadastro de fundos e classes · caso de estudo, não recomendação".

**NARRAÇÃO:**
Veja os crachás do fundo do exemplo da aula passada, o MXRF onze, no cadastro público da CVM.
Quem decide os ativos é uma gestora, a XP Vista. Quem administra é outra empresa, a BTG Pactual Serviços Financeiros. A custódia fica com o Banco BTG Pactual. E as contas são auditadas pela PwC. Por trás disso, um milhão e seiscentos mil cotistas.
Repare em duas coisas. Primeira: quem decide e quem administra são de grupos diferentes. Segunda: nenhum desses nomes é necessariamente o da corretora onde você compraria a cota. Ela é só o caminho até o fundo.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "especialistas em cada papel", "um confere o outro". Do outro: "você não decide nada no dia a dia", "cada papel cobra pelo serviço (aula 5.3)", "você depende de que todos façam a sua parte".

**NARRAÇÃO:**
Com o fundo, você entrega o dia a dia a especialistas, e cada um confere um pedaço do trabalho do outro. Em troca, você não decide nada no dia a dia, paga por cada um desses serviços, e depende de que todos façam a sua parte. O seu poder fica na assembleia e na porta de saída.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de entrar, anote o nome do gestor. É a decisão dele que você está comprando".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de entrar num fundo, anote o nome do gestor. É a decisão dele que você está comprando, não a marca do banco que mostrou o botão.

### 6. Aprofundando (≈ 5 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o administrador por dentro", "A2 · o gestor por dentro", "A3 · custodiante, escriturador e auditor", "A4 · quem confere quem", "A5 · conferir os nomes, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: administrador e gestor são os essenciais; em volta, custodiante, auditor, distribuidor e escriturador; e você, o dono. Agora, cinco partes: cada papel em detalhe, quem confere quem, e como achar os nomes, com as crenças erradas.

#### A1 — O administrador por dentro

**TELA:** uma lista de tarefas do administrador, cada uma com um ícone. "Calcular o PL e a cota, todo dia". "Manter o registro de cotistas (ou contratar o escriturador)". "Enviar informes e demonstrações à CVM (aula 5.5)". "Convocar assembleias". "Contratar: tesouraria e controle dos ativos · escrituração · auditoria independente (art. 83)". "No fundo financeiro: contratar o custodiante e conferir preços e limites depois das operações do gestor (Anexo I, art. 25)".

**NARRAÇÃO:**
O administrador é o "síndico" do condomínio, com responsabilidade de verdade.
É ele quem calcula o patrimônio e o valor da cota todo dia, mantém o registro de quem é cotista, ou contrata alguém para isso, e manda à CVM os informes e as demonstrações contábeis, que você vai conhecer na aula de documentos.
A regra também diz o que ele é obrigado a contratar em nome do fundo: o controle e o processamento dos ativos, a escrituração das cotas e a auditoria independente. Nos fundos financeiros, os de renda fixa, ações e multimercado, ele também contrata o custodiante.
E há uma tarefa de fiscal: depois que o gestor compra ou vende, o administrador confere se o preço foi compatível com o mercado e se a carteira continua dentro dos limites. Se não estiver, ele avisa o gestor e a CVM.

#### A2 — O gestor por dentro

**TELA:** o gestor numa mesa, com o regulamento aberto ao lado: "política de investimento: o que pode, quanto pode". Setas para "compra", "venda", "voto em assembleias de empresas", "contratar a corretora que executa as ordens". Uma cerca em volta da mesa: "limites do regulamento". Lista do art. 85: "intermediação · distribuição · consultoria · classificação de risco · formador de mercado · cogestão".

**NARRAÇÃO:**
O gestor é quem faz o fundo ser bom ou ruim. Ele escolhe os ativos, decide quando comprar e vender e contrata as corretoras que executam as ordens do fundo. Também é ele quem contrata a distribuição das cotas, e, quando o regulamento pede, consultoria, agência de risco ou um formador de mercado.
Mas ele trabalha dentro de uma cerca: a **política de investimento** do regulamento, que diz o que o fundo pode comprar e em que proporção. Um gestor de fundo de renda fixa não pode, de repente, encher a carteira de ações.
Por isso, a pergunta certa sobre o gestor não é só "ele é bom?", mas também "o que o regulamento deixa ele fazer?".

#### A3 — Custodiante, escriturador e auditor

**TELA:** três cartões. "Custodiante: guarda os ativos e liquida as operações; só cumpre ordens do administrador, do gestor ou do cogestor, e só ligadas ao fundo (Anexo I, art. 27)". "Escriturador: o livro de quem é dono de quantas cotas (art. 15)". "Auditor independente: registrado na CVM; confere as demonstrações contábeis uma vez por ano (art. 69); o parecer vai à assembleia (art. 70)". Embaixo: "na bolsa, as cotas do cotista ficam na central depositária da B3 (aula 4.2)".

**NARRAÇÃO:**
O **custodiante** é o cofre do fundo. Os ativos ficam com ele, e ele só obedece a ordens do administrador, do gestor ou de um cogestor, e só ordens ligadas ao próprio fundo. Isso impede que alguém mande os ativos para outro lugar.
O **escriturador** é o livro de registro: quem é dono de quantas cotas. Quando as cotas são negociadas na bolsa, como as de fundos imobiliários, a posição de cada cotista aparece também na central depositária da B3, que você viu no módulo quatro.
O **auditor independente** é uma empresa de auditoria registrada na CVM. Uma vez por ano, ela confere se as demonstrações contábeis do fundo representam a realidade e emite um **parecer**. Esse parecer vai para a assembleia, que aprova ou não as contas.

#### A4 — Quem confere quem

**TELA:** um círculo de setas. "Gestor decide → custodiante só executa ordens autorizadas → administrador confere preço e limites → auditor confere as contas do ano → cotista aprova as contas e pode trocar administrador ou gestor (art. 70) → CVM fiscaliza todos". Uma nota "[análise]": "quando administrador, gestor e distribuidor são do mesmo grupo, a conferência é menos independente".

**NARRAÇÃO:**
A estrutura do fundo é feita para que ninguém trabalhe sem ser conferido.
O gestor decide, mas não segura os ativos. O custodiante segura, mas só executa ordens autorizadas. O administrador confere o preço e os limites. O auditor confere as contas do ano. Você, cotista, aprova as contas na assembleia e pode, junto com os outros, trocar o administrador ou o gestor. E a CVM fiscaliza todos eles.
Um ponto de atenção, raciocínio nosso: em muitos fundos, administrador, gestor e distribuidor são do mesmo grupo financeiro. Isso é permitido, mas a conferência fica menos independente, e vale olhar com mais cuidado.

#### A5 — Conferir os nomes, e as crenças erradas

**TELA:** o caminho: "1 · nome ou CNPJ do fundo → cadastro de fundos da CVM ou lâmina/regulamento → administrador, gestor, custodiante, auditor"; "2 · cada nome → Cadastro Geral da CVM (aula 2.1): tem registro? em que categoria?". Depois, três frases que ganham ✗: "quem me vendeu cuida do fundo", "auditado = bom investimento", "o administrador escolhe os ativos".

**NARRAÇÃO:**
Como conferir? Os nomes de todos esses prestadores estão no cadastro de fundos da CVM e nos documentos do fundo; a última aula do módulo mostra o caminho. Com os nomes na mão, cada um pode ser checado no Cadastro Geral da CVM, que você viu no módulo dois: tem registro, e na categoria certa?
Agora, as crenças erradas.
"Quem me vendeu é quem cuida do fundo." Em geral, não. O banco ou a corretora distribui; a gestora decide; o administrador responde.
"O fundo é auditado, então é um bom investimento." O auditor confere se as contas estão certas, não se as decisões foram boas. Um fundo pode ter contas perfeitas e perder dinheiro.
"O administrador escolhe os ativos." Quem escolhe é o gestor. O administrador confere e presta contas.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: entender os papéis. Depois, o aprofundamento: ler os prestadores de um fundo real e saber quem confere quem.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique, com um exemplo simples, o que fazem o administrador, o gestor, o custodiante, o auditor, o distribuidor e o cotista de um fundo de investimento no Brasil." A resposta aparece. Marcas: "gestor decide os ativos ✓"; "administrador responde e presta contas ✓"; "'o administrador escolhe os investimentos' ✗"; "'o auditor garante o resultado' ✗". Lista "confira": "1 · quem decide?"; "2 · quem guarda?"; "3 · o auditor confere contas, não escolhas".

**NARRAÇÃO:**
Peça à IA a explicação dos papéis com um exemplo.
Confira três pontos. Quem decide os ativos tem de ser o gestor. Quem guarda tem de ser o custodiante. E o auditor confere as contas, não garante o resultado. Assistentes de IA às vezes trocam administrador e gestor, porque em muitos fundos são do mesmo grupo.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Aqui estão os prestadores de um fundo, copiados do cadastro da CVM [cole a ficha, sem dados seus]. Monte uma tabela papel × empresa e diga quais são do mesmo grupo." Confira: "papéis certos ✓; inventou um prestador que não estava na ficha ✗; afirmou grupo econômico sem fonte ✗". "2 · Descreva quem confere quem neste fundo." Confira: "administrador confere preço e limites; custodiante só ordens autorizadas; auditor anual; assembleia aprova contas ✓".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, cole a ficha de um fundo do cadastro da CVM e peça uma tabela de papéis. Confira cada linha contra a ficha: a IA não pode acrescentar prestadores que não estão lá. E, se ela disser que duas empresas são do mesmo grupo, peça a fonte; às vezes é verdade, às vezes ela deduz pelo nome.
Segundo, peça o círculo de quem confere quem. Compare com a parte quatro do aprofundamento. Se a resposta disser que o auditor aprova as contas, corrija: quem aprova é a assembleia.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o gestor decide, o administrador responde e confere, o custodiante guarda, o auditor confere as contas e o distribuidor vende; o cotista é o dono, vota e corre o risco.
Na próxima aula, quanto cada um desses serviços custa para você: as taxas do fundo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. O fundo que você tem perdeu 8% num ano, e o relatório do auditor veio "sem ressalvas". Isso é contraditório? *(→ A3, A5)*
2. Você descobre que o gestor comprou para o fundo um ativo proibido pela política de investimento. Quem deveria ter percebido e avisado, e a quem? *(→ A1, A4)*
3. Seu banco tira do ar o botão de um fundo que você tem. O seu dinheiro corre risco por isso? *(→ §2, A5)*

<details><summary>Respostas</summary>

1. Não. O auditor confere se as contas representam a realidade, não se as decisões foram boas; o fundo pode ter contas corretas e perder dinheiro. (A3, A5)
2. O administrador, que confere os limites depois das operações do gestor e deve avisar o gestor e a CVM. (A1, A4)
3. Não por isso. O banco é só o distribuidor; o patrimônio é do fundo, guardado pelo custodiante, e o administrador continua responsável. (§2, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. Use a ficha do exemplo real (§3) e monte uma tabela "papel × empresa × o que faz" com os seis papéis da aula (§2, A1–A3).
2. Escolha dois nomes da tabela e confira no Cadastro Geral da CVM se têm registro e em que categoria (A5; caminho na aula 2.1).
3. Escreva em três linhas quem confere quem nesse fundo (A4).

## Frase-resumo

> **O gestor decide, o administrador responde e confere, o custodiante guarda, o auditor confere as contas e o distribuidor vende; o cotista é o dono, vota e corre o risco.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Prestadores de serviços essenciais | administrador e gestor, sem os quais o fundo não existe |
| Administrador (fiduciário) | responde pelo fundo: calcula a cota, presta contas, contrata os serviços obrigatórios |
| Gestor (de recursos) | decide o que o fundo compra e vende, dentro da política de investimento |
| Política de investimento | parte do regulamento que diz o que o fundo pode comprar e em que proporção |
| Custodiante | guarda os ativos do fundo e só executa ordens autorizadas |
| Escriturador | mantém o registro de quem é dono de quantas cotas |
| Auditor independente | empresa registrada na CVM que confere as demonstrações contábeis uma vez por ano |
| Parecer de auditoria | a opinião do auditor sobre as contas |
| Distribuidor | banco ou corretora que vende as cotas ao investidor |
| Cotista | o dono das cotas: vota em assembleia e corre o risco |
| Assembleia de cotistas | reunião em que os cotistas votam as decisões grandes (aula 5.5) |
