# Aula 11.4 — Governança: Novo Mercado, tag along e acordo de acionistas

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Ações |
| Duração-alvo | ~7,5 min de narração (≈ 1.305 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica governança como o conjunto de regras que protege o sócio minoritário do controlador e dos gestores; lê o segmento de listagem de uma empresa na B3 (Novo Mercado, Nível 2, Nível 1, Básico) e diz o que cada um exige (classes de ação, ações em circulação, tag along, conselheiros independentes); calcula o preço mínimo da oferta ao minoritário numa venda de controle (80% pela lei para a ON; 100% no Novo Mercado e no Nível 2); explica o que é e onde se vê um acordo de acionistas; e refuta "Novo Mercado é garantia de boa empresa" e "tag along protege em qualquer queda". |
| Pré-requisito | Aula 11.2 (ON, PN, controle e vantagens da PN, → aula 11.2 A1, A2); usa os direitos do acionista (→ aula 11.1 A1) |
| Fontes (internas, não narradas) | GRADE: `09` AF5 · "a escrever" (C-Pro I 1.8.12 · AF5) · **Lei 6.404/1976**, https://www.planalto.gov.br/ccivil_03/leis/l6404consol.htm (lido 2026-12-15): art. 118 (acordos de acionistas "sobre a compra e venda de suas ações, preferência para adquiri-las", exercício do voto ou do poder de controle, observados pela companhia quando arquivados na sede); art. 254-A (alienação de controle condicionada a oferta pública com preço "no mínimo igual a 80% (oitenta por cento) do valor pago por ação com direito a voto" do bloco de controle) · **B3, Regulamento do Novo Mercado (versão 2023)**, https://www.b3.com.br/data/files/ED/C4/C1/2D/F99068101BBF1068AC094EA8/Regulamento%20do%20Novo%20Mercado%20_Versao%202023_.pdf (lido 2026-12-15): art. 8º (capital "exclusivamente em ações ordinárias"); art. 9º (ações em circulação = todas, menos as do controlador, pessoas vinculadas, administradores e tesouraria); art. 10 (mínimo de 20% do capital, ou 15% se o volume financeiro médio diário dos últimos 12 meses for de pelo menos R$ 20.000.000,00); art. 15 (conselho com no mínimo 2 independentes ou 20%, o que for maior; parágrafo único: número fracionário arredondado "para o número inteiro imediatamente superior"); art. 37 (alienação de controle condicionada a OPA que assegure "tratamento igualitário àquele dado ao alienante") · **B3, "Sobre segmentos de listagem"**, https://www.b3.com.br/pt_br/produtos-e-servicos/solucoes-para-emissores/segmentos-de-listagem/sobre-segmentos-de-listagem/ (lido 2026-12-15; coluna do Novo Mercado "a partir de 22/02/2023"): Novo Mercado (só ON; circulação 20% ou 15%; tag along 100% ON; conselho mínimo 3, com 2 ou 20% independentes); Nível 2 (ON e PN "com direitos adicionais"; 20% ou 15%; tag along 100% ON e PN; conselho mínimo 5, 20% independentes); Nível 1 (ON e PN conforme a lei; 20% ou 15%; tag along 80% ON, conforme a lei; conselho mínimo 3, 20% independentes); Básico (ON e PN conforme a lei; sem regra de circulação; 80% ON) · **B3, dados das companhias** (API pública, lido 2026-12-15): WEG "NM", Itaú "N1", Taesa "N2" · **CVM, FCA 2026** (valores mobiliários; lido 2026-12-15): Taesa, segmento "Nível 2 de Governança Corporativa" · **CVM, FRE 2026 da WEG** (v4, dados abertos, lido 2026-12-15): controlador com 50,088%; ações em circulação 34,796%; campo "Participante_Acordo_Acionistas" = "N" para todos os acionistas listados · **B3, COTAHIST 2026**: volume médio diário de WEGE3 em 2026 (até 14/12) ≈ R$ 425 milhões · **Res. CVM 80/2022, Anexo C** (FRE), item 6.1, alínea "g" ("se participa de acordo de acionistas"), https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol080consolid.pdf (lido 2026-12-15) · contas de tag along: **[exemplo]**, números inventados · "Da prática": **[análise]** |
| Caso real | Três empresas, três segmentos. A WEG está no Novo Mercado: só ordinárias, 34,8% das ações em circulação (o mínimo é 20%) e oferta ao minoritário pelo mesmo preço do controlador se o controle for vendido. O Itaú está no Nível 1: tem ON e PN, e a lei garante a oferta de 80% só à ON. A Taesa está no Nível 2: tem ON e PN, e as duas têm 100%. No FRE de 2026 da WEG, nenhum acionista aparece marcado como participante de acordo de acionistas. Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero. A leitura do FRE (controle, remuneração, partes relacionadas) é a aula 11.5; aqui só o campo do acordo de acionistas. As exigências do Nível 1 e do Básico além das da tabela da B3 não foram detalhadas. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma manchete inventada: "Controlador vende a empresa por R$ 50 a ação; na bolsa, ela valia R$ 35". Dois balões: "e o minoritário?" e "recebe o quê?".

**NARRAÇÃO:**
O dono de uma empresa vende o controle por cinquenta reais a ação. Na bolsa, a mesma ação valia trinta e cinco. O comprador paga o prêmio ao controlador. E você, que tem cem ações? A resposta depende de duas coisas: o tipo da sua ação e as regras que a empresa aceitou seguir.

### 2. O conceito: regras que protegem o sócio pequeno (≈ 1 min 50 s)

**TELA:** um quadro com três personagens: "controlador (decide)", "gestores (executam)", "minoritário (você)". Setas de risco: "decidir em benefício próprio", "pagar caro a parte ligada", "vender o controle sem levar o minoritário". Três proteções: "segmento de listagem da B3: regras extras que a empresa aceita"; "tag along: a oferta ao minoritário quando o controle é vendido"; "acordo de acionistas: o combinado entre sócios, arquivado na empresa". Rodapé: "Lei 6.404, arts. 118 e 254-A · B3, Regulamento do Novo Mercado".

**NARRAÇÃO:**
Na aula passada, você viu que um controlador decide pela empresa inteira. Na maioria das vezes, o interesse dele e o seu andam juntos. Mas nem sempre. Ele pode tomar decisões que beneficiam a ele antes dos outros sócios.
**Governança** é o conjunto de regras que reduz esse risco: como o conselho é formado, que informações a empresa publica, que direitos o minoritário tem quando algo grande acontece.
Três peças importam para você. O **segmento de listagem**: a B3 tem níveis de regras, e a empresa escolhe em qual entrar. O **tag along**: o direito de vender as suas ações na oferta, quando o controle muda de mãos. E o **acordo de acionistas**: o que os sócios grandes combinaram entre si, sobre voto e sobre venda de ações, e que a empresa é obrigada a respeitar depois de arquivado.

### 3. Exemplo real: três empresas, três segmentos (≈ 1 min 30 s)

**TELA:** três colunas, marcadas "caso de estudo". "WEG · Novo Mercado · só ON · ações em circulação 34,8% (mínimo 20%) · tag along 100%". "Itaú Unibanco · Nível 1 · ON e PN · tag along 80% para a ON, pela lei". "Taesa · Nível 2 · ON e PN · tag along 100% para ON e PN". Rodapé: "B3, dados das companhias e segmentos de listagem; CVM, FRE 2026 da WEG e FCA 2026 da Taesa".

**NARRAÇÃO:**
Três empresas que você já conhece, cada uma num segmento.
A WEG está no **Novo Mercado**, o mais exigente: só ações ordinárias, todo mundo vota. Pelo formulário de referência de dois mil e vinte e seis, trinta e quatro vírgula oito por cento das ações estão em circulação, nas mãos do mercado; o mínimo da regra é vinte. E, se o controle for vendido, o comprador tem de oferecer a todos os acionistas o mesmo preço.
O Itaú está no **Nível 1**. Tem ordinárias e preferenciais, e a proteção na venda do controle é a da lei: oitenta por cento do preço, só para as ordinárias.
A Taesa está no **Nível 2**. Tem ordinárias e preferenciais, mas as duas têm direito à oferta com o mesmo preço do controlador.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois cadeados. "Governança forte não garante lucro nem preço". "O controlador continua decidindo: as regras limitam, não tiram o controle".

**NARRAÇÃO:**
Governança não é garantia de bom negócio. Uma empresa do Novo Mercado pode ir mal, e uma do Básico pode ir bem. E as regras limitam o controlador, mas não tiram dele o controle. Você continua minoritário.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "governança é o filtro de entrada; não é a tese".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: use a governança como um filtro. Saber o segmento e o tag along leva um minuto, e evita surpresas. Mas ela não substitui olhar o negócio e os números.

### 6. Aprofundando (≈ 5 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · os segmentos lado a lado", "A2 · o Novo Mercado por dentro", "A3 · a conta do tag along", "A4 · o acordo de acionistas", "A5 · onde conferir, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: segmento, tag along e acordo de acionistas. Agora, cinco partes: os segmentos comparados, as regras do Novo Mercado, a conta do tag along, o acordo de acionistas, e onde conferir tudo.

#### A1 — Os segmentos lado a lado

**TELA:** a tabela da B3. Colunas: "Novo Mercado · Nível 2 · Nível 1 · Básico". Linhas: "ações: só ON · ON e PN (PN com direitos a mais) · ON e PN, conforme a lei · ON e PN, conforme a lei"; "em circulação: 20% (ou 15%) · 20% (ou 15%) · 20% (ou 15%) · sem regra própria"; "tag along: 100% ON · 100% ON e PN · 80% ON (lei) · 80% ON (lei)"; "conselho: mín. 3, com 2 ou 20% independentes · mín. 5, 20% independentes · mín. 3, 20% independentes · —". Rodapé: "B3, 'Sobre segmentos de listagem', lido em 15/12/2026".

**NARRAÇÃO:**
A B3 publica uma tabela com os segmentos. Leia de cima para baixo.
No **Novo Mercado**, só ordinárias. No **Nível 2**, ordinárias e preferenciais, mas a preferencial ganha direitos a mais. No **Nível 1** e no **Básico**, ordinárias e preferenciais, nos termos da lei.
Ações em circulação: nos três níveis superiores, vinte por cento do capital, ou quinze em certas condições. No Básico, não há regra própria.
Tag along: cem por cento no Novo Mercado e no Nível 2, para todas as ações que o segmento admite. No Nível 1 e no Básico, o da lei: oitenta por cento, só para as ordinárias.
E o conselho de administração, com um mínimo de **conselheiros independentes**: pessoas sem vínculo com o controlador ou com a empresa, que olham por todos os sócios.

#### A2 — O Novo Mercado por dentro

**TELA:** quatro artigos do regulamento, com um ícone cada. "Art. 8º: capital só em ações ordinárias". "Art. 9º e 10: ações em circulação = todas menos controlador, ligados, administradores e tesouraria · mínimo 20% · ou 15% se o volume médio diário dos últimos 12 meses for de pelo menos R$ 20 milhões". "Art. 15: no mínimo 2 conselheiros independentes, ou 20%, o que for maior · fração → arredonda para cima (conselho de 11: 2,2 → 3)". "Art. 37: venda do controle só com oferta que dê aos demais 'tratamento igualitário'". Ao lado, a WEG: "circulação 34,8% ✓ · volume médio diário em 2026 ≈ R$ 425 mi".

**NARRAÇÃO:**
O regulamento do Novo Mercado tem dezenas de artigos. Quatro resumem o que importa para você.
Primeiro, só ordinárias: cada ação vota, e ninguém controla com um quarto do capital.
Segundo, **ações em circulação**: as que estão no mercado, ou seja, todas menos as do controlador, das pessoas ligadas a ele, dos administradores e as da tesouraria. A empresa tem de manter pelo menos vinte por cento do capital assim. Pode ser quinze, se a ação negociar em média pelo menos vinte milhões de reais por dia. A WEG tem trinta e quatro vírgula oito, e negociou uns quatrocentos e vinte e cinco milhões por dia em dois mil e vinte e seis.
Terceiro, conselheiros independentes: pelo menos dois, ou vinte por cento do conselho, o que for maior. Se a conta der fração, arredonda para cima: num conselho de onze, vinte por cento são dois vírgula dois, então três.
Quarto, a venda do controle: só com uma oferta que dê aos outros acionistas o mesmo tratamento dado a quem vendeu.

#### A3 — A conta do tag along

**TELA:** a manchete da abertura, agora com números, marcada "[exemplo]": "controlador vende o bloco a R$ 50,00 por ação ON · preço na bolsa antes: R$ 35,00". Três colunas: "Lei (ON, Nível 1 e Básico): oferta de pelo menos 80% × 50 = R$ 40,00". "Novo Mercado (ON) e Nível 2 (ON e PN): R$ 50,00". "PN no Nível 1, sem a vantagem no estatuto: nenhuma oferta obrigatória". E o seu lote: "100 ações: R$ 4.000 × R$ 5.000 × continua com as ações a R$ 35 (ou o que o mercado der)".

**NARRAÇÃO:**
Volte à abertura. O controlador vende o bloco a cinquenta reais por ação ordinária. Na bolsa, a ação valia trinta e cinco.
Pela lei, o comprador tem de fazer uma oferta às outras ordinárias por pelo menos oitenta por cento do preço pago: quarenta reais. Com cem ações, você pode vender por quatro mil.
No Novo Mercado, a oferta é pelo mesmo preço: cinquenta reais, cinco mil.
E se você tivesse preferenciais de uma empresa do Nível 1, sem essa vantagem no estatuto? A lei não obriga oferta nenhuma. Você continua com as ações, ao preço que o mercado der.
Repare: o tag along só funciona num evento, a venda do controle. Não protege de uma queda comum do preço.

#### A4 — O acordo de acionistas

**TELA:** um documento "Acordo de acionistas", com quatro cláusulas típicas: "como votar em bloco", "quem pode vender e para quem (direito de preferência entre os sócios)", "quem indica conselheiros", "o que precisa de aprovação conjunta". Uma seta: "arquivado na sede → a empresa é obrigada a respeitar (art. 118)". Outra: "onde ver: formulário de referência, item 6.1 ('se participa de acordo de acionistas') e o próprio acordo, divulgado pela empresa". Ao lado: "FRE 2026 da WEG: nenhum acionista marcado como participante de acordo".

**NARRAÇÃO:**
Quando o controle é dividido entre vários sócios, eles costumam assinar um **acordo de acionistas**: como vão votar em bloco, quem pode vender ações e para quem, quem indica os conselheiros. A lei diz que, arquivado na sede, a empresa tem de respeitá-lo.
Para você, o acordo responde à pergunta: quem manda de verdade? Um bloco de sócios unido por acordo pode controlar a empresa mesmo sem nenhum deles ter a maioria sozinho.
Onde ver: o formulário de referência, assunto da próxima aula, marca, para cada acionista grande, se ele participa de acordo. No da WEG de dois mil e vinte e seis, ninguém aparece marcado. Quando há acordo, a empresa também divulga o documento.

#### A5 — Onde conferir, e as crenças erradas

**TELA:** três fontes. "B3, página da empresa: o segmento (NM, N2, N1...)". "B3, COTAHIST: a especificação traz o segmento ('ON NM', 'PN N1', 'UNT N2')". "CVM, formulário cadastral (FCA): o segmento de cada valor mobiliário". Depois, três frases que ganham ✗: "Novo Mercado é garantia de boa empresa" → "é regra de governança, não de lucro (§4)"; "tag along protege em qualquer queda" → "só na venda do controle (A3)"; "PN nunca tem tag along" → "no Nível 2, tem 100%; fora dele, depende do estatuto (A1, A3)".

**NARRAÇÃO:**
Onde conferir. A página da empresa na B3 mostra o segmento. O arquivo de cotações da B3 traz o segmento junto com a especificação de cada código: "ON NM", "PN N1", "UNT N2". E o cadastro da empresa na CVM também informa.
E três crenças erradas.
"Novo Mercado é garantia de boa empresa." É uma regra de governança, não de lucro.
"Tag along me protege se a ação cair." Só na venda do controle.
"Preferencial nunca tem tag along." No Nível 2, tem cem por cento; fora dele, depende do estatuto.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: o que muda de um segmento para outro. Depois, o aprofundamento: a conta do tag along e a regra de circulação.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Compare Novo Mercado, Nível 2 e Nível 1 da B3: tipos de ação, tag along e ações em circulação." Marcas: "NM só ON ✓; N2 com tag along para PN ✓"; "free float mínimo de 25% ✗ (regra antiga; hoje 20% ou 15%)". Lista "confira": "1 · a versão do regulamento"; "2 · o 80% é só para ON e vem da lei"; "3 · confira na tabela da B3".

**NARRAÇÃO:**
Peça a comparação. Um erro comum: a IA citar vinte e cinco por cento de ações em circulação no Novo Mercado, regra de uma versão antiga. Hoje são vinte, ou quinze em certas condições. Confira também se ela diz que os oitenta por cento vêm da lei e valem só para as ordinárias. E compare com a tabela da B3.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · O controle de uma empresa do Nível 1 é vendido a R$ 30,00 por ação ON. Tenho 500 ON e 500 PN sem vantagem de tag along no estatuto. Quanto, no mínimo, me oferecem?" Confira: "ON: 500 × 24,00 = R$ 12.000 ✓; PN: sem oferta obrigatória ✓; ofereceu R$ 30,00 ✗; incluiu as PN ✗". "2 · Uma empresa do Novo Mercado tem 600 mi de ações; o controlador tem 450 mi; administradores, 10 mi; tesouraria, 5 mi. Cumpre a regra de circulação?" Confira: "circulação 135 mi = 22,5% ≥ 20% ✓; contou a tesouraria como circulação ✗".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, a oferta na venda do controle. Para as ordinárias, oitenta por cento de trinta reais: vinte e quatro, doze mil reais. Para as preferenciais sem a vantagem, nada obrigatório. A IA erra ao dar o preço cheio, que é regra do Novo Mercado, ou ao incluir as preferenciais.
O segundo, a circulação. Tire do total o controlador, os administradores e a tesouraria: cento e trinta e cinco milhões, vinte e dois e meio por cento. Cumpre. Confira se a IA não deixou a tesouraria dentro.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: governança são as regras que protegem o minoritário. Leia o segmento da empresa na B3: no Novo Mercado, só ordinárias e oferta pelo mesmo preço se o controle for vendido; no Nível 1 e no Básico, a lei garante oitenta por cento, e só à ordinária. E pergunte quem manda de verdade: o acordo de acionistas responde.
Na próxima aula, o documento onde tudo isso está escrito: o formulário de referência.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. O controle de uma empresa é vendido a R$ 72,00 por ação ON. Quanto, no mínimo, oferecem por 200 ON se ela estiver no Nível 1? E no Novo Mercado? *(→ A1, A3)*
2. Uma empresa do Nível 2 tem ON e PN. Você tem PN. O controle é vendido. Você tem direito à oferta? Por quanto? *(→ A1, A3)*
3. Uma empresa tem 1 bilhão de ações; controlador 700 milhões, administradores 20 milhões, tesouraria 30 milhões; a ação negocia R$ 50 milhões por dia em média nos últimos 12 meses. Ela pode estar no Novo Mercado? *(→ A2)*

<details><summary>Respostas</summary>

1. Nível 1 (lei): 80% × 72 = R$ 57,60 → **R$ 11.520**. Novo Mercado: R$ 72,00 → **R$ 14.400**. (A1, A3)
2. **Sim**, pelo mesmo preço do controlador: no Nível 2, o tag along é de 100% para ON e PN. (A1, A3)
3. A circulação não impede: 1.000 − 700 − 20 − 30 = 250 mi = **25%** ≥ 20% (e o volume permitiria até 15%). Mas **só se o capital for todo em ON**: o Novo Mercado não admite PN. (A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha duas empresas (como caso de estudo) de segmentos diferentes. Na B3, anote o segmento de cada uma e os tipos de ação que têm (A1, A5).
2. Para cada uma, diga quanto você receberia, no mínimo, por 100 ações de cada tipo se o controle fosse vendido a R$ 40,00 por ação ordinária (A3).
3. No formulário de referência de uma delas, procure no item 6.1 se algum acionista participa de acordo de acionistas (A4).

## Frase-resumo

> **Governança são as regras que protegem o minoritário. Leia o segmento: no Novo Mercado, só ordinárias e oferta pelo mesmo preço na venda do controle; no Nível 1 e no Básico, 80% pela lei, só para a ordinária. E pergunte quem manda de verdade.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Governança corporativa | regras de como a empresa é dirigida e de como protege todos os sócios |
| Minoritário | acionista sem o controle |
| Segmento de listagem | conjunto de regras da B3 que a empresa aceita: Novo Mercado, Nível 2, Nível 1, Básico |
| Novo Mercado | o segmento mais exigente: só ON, 20% (ou 15%) em circulação, tag along 100% |
| Nível 2 | admite PN com direitos a mais; tag along 100% para ON e PN |
| Nível 1 | ON e PN conforme a lei; tag along da lei (80% para a ON) |
| Ações em circulação (free float) | todas as ações menos as do controlador, ligados, administradores e tesouraria |
| Conselheiro independente | membro do conselho sem vínculo com o controlador ou a empresa |
| Tag along | direito de vender as ações na oferta feita quando o controle é vendido |
| Alienação de controle | venda do bloco de ações que dá o controle |
| OPA | oferta pública de aquisição de ações |
| Acordo de acionistas | contrato entre sócios sobre voto e venda de ações; a empresa respeita depois de arquivado |
