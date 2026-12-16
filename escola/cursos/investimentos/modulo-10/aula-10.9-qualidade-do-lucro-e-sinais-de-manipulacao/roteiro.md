# Aula 10.9 — Qualidade do lucro e sinais de manipulação

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Contabilidade para investidor |
| Duração-alvo | ~9,0 min de narração (≈ 1572 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diz o que é um lucro "de qualidade" (recorrente, convertido em caixa, sem truques de classificação); mede a conversão em caixa (caixa operacional ÷ lucro) e a parte do lucro que é só competência (accruals ÷ ativo médio); separa itens não recorrentes e lê "ajustes" com desconfiança; reconhece os sinais de alerta no balanço (clientes, estoques e fornecedores fora do ritmo das vendas, risco sacado), na DFC e no entorno (reapresentação, ressalva, troca de auditor, atraso de entrega); e explica, com o caso Americanas, por que nenhum sinal sozinho prova fraude e por que vários juntos pedem uma decisão. |
| Pré-requisito | Aula 10.8 (prazos médios e capital de giro, → aula 10.8 A4); usa a diferença entre competência e caixa (→ aula 10.1 A5), a DFC (→ aula 10.4 A4), o relatório do auditor (→ aula 10.5 A4), as versões dos documentos (→ aula 10.6 A5) e o EBITDA ajustado (→ aula 10.3 A3) |
| Fontes (internas, não narradas) | `09-analise-fundamentalista.md` AF3 ("qualidade do lucro e sinais de manipulação") e §3 · **CVM Dados Abertos, DFP 2021 e DFP 2022**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2021.zip e …_2022.zip (lidos 2026-12-15): **Americanas S.A.** (CD_CVM 020990), consolidado, R$ mil. DFP 2021 (recebida 24/02/2022; relatório da PwC sem ressalva): receita 22.695.918; lucro 543.795; fornecedores 8.646.354; passivo circulante 13.336.874; PL 15.911.004; caixa operacional −825.627. DFP 2022 (recebida 16/11/2023; relatório da BDO de 14/11/2023 com **abstenção de opinião**): 2021 reapresentado: receita 22.521.199; prejuízo −6.237.362; fornecedores 10.970.287; passivo circulante 43.013.109; PL −12.621.889; caixa operacional −2.564.496; 2022: prejuízo −12.911.538; PL −26.666.621 · **Fatos relevantes da Americanas** (consulta de documentos da CVM, lidos 2026-12-15): 11/01/2023 ("inconsistências em lançamentos contábeis redutores da conta fornecedores realizados em exercícios anteriores, incluindo o exercício de 2022", "da ordem de R$ 20 bilhões na data-base de 30 de setembro de 2022"); 13/06/2023 (demonstrações "fraudadas pela sua diretoria anterior"; verbas de propaganda cooperada (VPC) sem contrato, juros de operações de risco sacado, "forfait" e "confirming" não registrados como despesa financeira, e efeito de "redução de dívida financeira bruta"); pedido de recuperação judicial em 19/01/2023 · **WEG** (DFP 2025 e 2024, R$ mil): lucro 6.775.958 / 6.318.763; caixa operacional 6.451.033 / 7.252.268; ativo total 42.645.030 / 41.489.701; clientes 7.837.018 / 7.394.393; estoques 9.911.053 / 9.904.012; receita 40.804.110 / 37.986.941 · **Brava Energia** (DFP 2025): ganho na alienação de ativos 297.500 (2024: 720.307) e baixa de recebível 849.364 em 2025 (linhas da DFC/notas nos dados abertos; lidos 2026-12-15) · índices de conversão e de accruals: contas nossas · "Da prática": [análise] |
| Caso real | A Americanas, contada pelos números da CVM: em 2021, lucro publicado de R$ 0,54 bi com caixa operacional de −R$ 0,83 bi, auditoria sem ressalva; em janeiro de 2023, o fato relevante dos R$ 20 bi em fornecedores; o mesmo 2021 refeito como prejuízo de R$ 6,24 bi; abstenção de opinião do novo auditor. E a WEG como contraste: caixa operacional de 95% do lucro em 2025 (115% em 2024). Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). Fecha o módulo; liga-se ao M14 (vieses, só menção) e à aula 11.x (governança, só menção). Modelos estatísticos de detecção (como o M-Score de Beneish) ficaram fora: só os sinais que o aluno calcula com as aulas 10.1–10.8. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a manchete de 11 de janeiro de 2023, esquemática: "Americanas: inconsistências contábeis de R$ 20 bilhões". Abaixo, o balanço de 2021: "lucro R$ 0,54 bi · auditado, sem ressalva". Uma lupa sobre uma linha esquecida: "caixa operacional: −R$ 0,83 bi".

**NARRAÇÃO:**
Em janeiro de dois mil e vinte e três, uma das maiores varejistas do país anunciou um buraco contábil de cerca de vinte bilhões de reais. O balanço anterior mostrava lucro e tinha sido auditado sem ressalva. Ninguém viu? Uma linha mostrava algo estranho havia tempo. Esta aula ensina a ler essa linha, e as outras.

### 2. O conceito: o que é lucro de qualidade (≈ 1 min 50 s)

**TELA:** três perguntas sobre o lucro, com um ✓ cada. "1 · Ele vira caixa? → caixa operacional ÷ lucro, por vários anos". "2 · Ele se repete? → sem ganhos e perdas de uma vez só". "3 · Ele está no lugar certo? → sem despesas escondidas no balanço nem dívida chamada de fornecedor". Uma legenda: "qualidade do lucro ≠ tamanho do lucro".

**NARRAÇÃO:**
Desde a primeira aula do módulo você sabe que o lucro é uma opinião bem fundamentada: ele depende de quando a receita e a despesa são reconhecidas. O caixa é um fato. **Qualidade do lucro** é o quanto aquela opinião se parece com a realidade. Três perguntas.
Primeira: ele vira caixa? Ao longo de vários anos, o caixa das operações tem de andar perto do lucro. Um ano de diferença é normal. Anos seguidos de lucro sem caixa, não.
Segunda: ele se repete? Venda de um prédio, um ganho na justiça, uma reversão de provisão: tudo isso entra no lucro uma vez. Para estimar o futuro, você separa.
Terceira: ele está no lugar certo? Uma despesa pode ser tratada como investimento e ir para o ativo; uma dívida bancária pode aparecer como conta de fornecedor. O lucro sobe, a dívida some, e nada disso é visível só pela última linha.
Nenhuma dessas perguntas prova fraude. Elas dizem onde olhar.

### 3. Exemplo real: a Americanas em 2021 (≈ 1 min 40 s)

**TELA:** duas colunas, R$ bilhões. "2021, como publicado (fev/2022, auditoria sem ressalva): receita 22,70 · lucro +0,54 · caixa operacional −0,83 · fornecedores 8,65 · PL 15,91". "2021, refeito (nov/2023, comparativo da DFP 2022): receita 22,52 · lucro −6,24 · caixa operacional −2,56 · fornecedores 10,97 · PL −12,62". Rodapé: "CVM, Dados Abertos (DFP 2021 e 2022); fatos relevantes de 11/01/2023 e 13/06/2023. Caso de estudo".

**NARRAÇÃO:**
A Americanas publicou, em fevereiro de dois mil e vinte e dois, o balanço de dois mil e vinte e um. Receita de vinte e dois vírgula sete bilhões, lucro de meio bilhão, patrimônio de quase dezesseis bilhões, auditoria sem ressalva. Mas o caixa das operações estava negativo: menos zero vírgula oito bilhão. O negócio dava lucro e consumia caixa.
Em janeiro de dois mil e vinte e três, a empresa anunciou inconsistências de cerca de vinte bilhões em lançamentos que reduziam a conta de fornecedores. Em junho, disse que as demonstrações tinham sido fraudadas pela diretoria anterior. Os mecanismos descritos: verbas de propaganda de fornecedores lançadas sem contrato, que inflavam o lucro, e o **risco sacado**, uma dívida com bancos que aparecia como se fosse conta de fornecedor, com os juros fora da despesa financeira.
O mesmo ano de dois mil e vinte e um, refeito: prejuízo de seis vírgula dois bilhões, patrimônio negativo. E o caixa operacional, que já era negativo, ficou ainda pior.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois pratos de balança. "Desconfiar de tudo: você não investe em nada; todo balanço tem estimativas". "Confiar em tudo: você só descobre no fato relevante". No meio: "regra: sinais somados pedem explicação; sem explicação, pedem distância".

**NARRAÇÃO:**
Olhar a qualidade do lucro custa tempo, e tem um risco do outro lado: desconfiar de tudo. Todo balanço tem estimativas e quase toda empresa tem um item estranho num ano. Você não procura perfeição; procura sinais que se somam e que a empresa não explica.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "monte uma folha de sinais por empresa e atualize a cada DFP".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: monte uma pequena folha de sinais para cada empresa que você acompanha, com os indicadores desta aula, e atualize a cada DFP. Um sinal novo que aparece é mais informativo do que o número sozinho.

### 6. Aprofundando (≈ 5 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · lucro × caixa, em número", "A2 · o que se repete e o que não", "A3 · os sinais no balanço", "A4 · os sinais em volta dos números", "A5 · o caso inteiro, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: lucro de qualidade vira caixa, se repete e está no lugar certo; e a Americanas tinha lucro com caixa negativo. Agora, cinco partes: os dois índices de conversão, os itens não recorrentes, os sinais no balanço, os sinais em volta dos números, e o caso inteiro, com as crenças erradas.

#### A1 — Lucro × caixa, em número

**TELA:** dois índices. "Conversão em caixa = caixa operacional ÷ lucro: WEG 2025: 6,45 ÷ 6,78 = 0,95 · 2024: 7,25 ÷ 6,32 = 1,15 · Americanas 2021 (publicado): −0,83 ÷ 0,54 = negativo". "Accruals = (lucro − caixa operacional) ÷ ativo médio: WEG 2025: (6,78 − 6,45) ÷ 42,07 = 0,8%". Uma régua "[análise]": "conversão perto de 1 na média de 3 a 5 anos: bom · abaixo de 1 por anos: investigar · negativa com lucro: alerta".

**NARRAÇÃO:**
Dois números para medir o quanto o lucro vira caixa.
A **conversão em caixa**: o caixa das operações dividido pelo lucro. Na WEG, noventa e cinco por cento em dois mil e vinte e cinco e cento e quinze no ano anterior. Na média, perto de um: o lucro vira caixa.
Na Americanas de dois mil e vinte e um, como publicado, a conta dá negativa: lucro positivo, caixa negativo.
O segundo número são os **accruals**, palavra em inglês para a parte do lucro que é só competência: lucro menos caixa operacional, dividido pelo ativo médio. Na WEG, menos de um por cento do ativo. Quanto maior e mais persistente essa parcela, mais o lucro depende de estimativas e prazos.
Dois cuidados. Um ano isolado não diz muito: uma empresa que cresce rápido prende caixa em clientes e estoques, como você viu na aula de capital de giro. Olhe três a cinco anos. E lembre de onde estão os juros pagos na DFC de cada empresa, para comparar caixa operacional com caixa operacional.

#### A2 — O que se repete e o que não

**TELA:** uma DRE com etiquetas amarelas em linhas de "outras receitas e despesas operacionais": "venda de ativos", "reversão de provisão", "baixa de recebível", "acordo judicial". A Brava: "ganho na venda de ativos: 0,72 bi em 2024 · 0,30 bi em 2025 · baixa de um recebível: 0,85 bi em 2025". Ao lado, um release "[exemplo]": "EBITDA ajustado = EBITDA + 'despesas não recorrentes' (todo ano)". Etiqueta: "não recorrente que aparece todo ano é recorrente".

**NARRAÇÃO:**
O lucro que importa para o futuro é o que se repete. Por isso analistas separam os **itens não recorrentes**: ganho na venda de um ativo, reversão de uma provisão, baixa de um valor a receber, um acordo na justiça. Eles moram, muitas vezes, em outras receitas e despesas operacionais, e as notas explicam.
Na Brava, por exemplo, a venda de ativos rendeu um ganho de zero vírgula sete bilhão em dois mil e vinte e quatro e de três décimos em dois mil e vinte e cinco; e em dois mil e vinte e cinco houve uma baixa de zero vírgula oito bilhão de um recebível. Para estimar o lucro normal, você tira os dois lados.
O cuidado oposto: quando a empresa faz os ajustes por você. Um EBITDA ajustado que soma "despesas não recorrentes" todo ano está, na prática, tirando uma despesa recorrente. Leia a conciliação e pergunte: isso aparece todo ano?

#### A3 — Os sinais no balanço

**TELA:** uma tabela de sinais com a conta que mede cada um. "Clientes crescendo mais que a receita (PMR subindo) → receita reconhecida cedo ou cliente que não paga". "Estoques crescendo mais que o custo (PME subindo) → produto encalhado ou custo empurrado para o estoque". "Fornecedores ou 'outras contas a pagar' crescendo muito (PMP subindo) → financiamento disfarçado: risco sacado". "Ativo intangível ou 'outros ativos' crescendo sem explicação → despesa tratada como investimento". Na WEG 2025: "receita +7,4% · clientes +6,0% · estoques +0,1% → sem sinal". Na Americanas 2021: "fornecedores 8,65 publicado × 10,97 refeito".

**NARRAÇÃO:**
No balanço, a regra é simples: as contas de giro devem andar no ritmo das vendas. Quando uma dispara, pergunte por quê.
**Clientes** crescendo bem mais que a receita: a empresa pode estar reconhecendo receita cedo, ou vendendo para quem não paga.
**Estoques** crescendo mais que o custo: produto encalhado, ou custo empurrado para o estoque, o que melhora o lucro do ano.
**Fornecedores** crescendo muito, ou o prazo de pagamento esticando: pode ser poder de negociação, ou pode ser financiamento disfarçado. No **risco sacado**, o banco paga o fornecedor e a empresa paga o banco depois, com juros. Economicamente, é dívida. Foi aí que a Americanas escondeu o problema: a dívida aparecia como conta de fornecedor, e os juros não entravam como despesa financeira.
**Ativos** intangíveis ou "outros ativos" crescendo sem explicação: despesas podem estar sendo tratadas como investimento.
Na WEG de dois mil e vinte e cinco, receita subiu sete por cento, clientes seis e estoques ficaram estáveis: sem sinal.

#### A4 — Os sinais em volta dos números

**TELA:** uma lista de sinais "fora dos números", cada um com a aula em que foi visto. "Reapresentação de demonstrações (aula 10.6)". "Ressalva, abstenção ou ênfase no relatório do auditor (aula 10.5)". "Troca de auditor ou de diretor financeiro sem explicação". "Atraso na entrega da DFP/ITR". "Mudança de prática contábil que melhora o lucro". "Muitas transações com partes relacionadas (nota)". Na Americanas: "PwC sem ressalva (2021) → BDO, abstenção (2022) · DFP 2022 entregue em nov/2023".

**NARRAÇÃO:**
Alguns sinais não estão nas contas, e sim em volta delas.
Uma **reapresentação** de demonstrações, como você viu na aula de onde achar os dados. Uma **ressalva** ou **abstenção** do auditor. A **troca de auditor** sem explicação, ou a saída repentina do diretor financeiro. O **atraso** na entrega da DFP ou do ITR. Uma **mudança de prática contábil** que, por coincidência, melhora o lucro. E muitas transações com **partes relacionadas**, empresas dos próprios controladores, descritas numa nota.
Na Americanas, a DFP de dois mil e vinte e dois, que deveria chegar até março de dois mil e vinte e três, só foi entregue em novembro, com um novo auditor que se absteve de opinar.
Repare: quase todos esses sinais aparecem depois do problema. O sinal que aparecia antes estava nos números, no caixa.

#### A5 — O caso inteiro, e as crenças erradas

**TELA:** uma linha do tempo. "fev/2022: DFP 2021 · lucro +0,54 · caixa operacional −0,83 · sem ressalva" → "11/01/2023: fato relevante, ≈ R$ 20 bi em fornecedores" → "19/01/2023: pedido de recuperação judicial" → "13/06/2023: 'fraudadas pela sua diretoria anterior'" → "nov/2023: DFP 2022, 2021 refeito com prejuízo de −6,24 · abstenção de opinião". Depois, quatro frases que ganham ✗: "auditado sem ressalva = número verdadeiro", "empresa grande e conhecida não frauda", "lucro crescente = empresa saudável", "um sinal de alerta = fraude".

**NARRAÇÃO:**
O caso inteiro, em ordem. Fevereiro de dois mil e vinte e dois: lucro com caixa operacional negativo, auditoria sem ressalva. Janeiro de dois mil e vinte e três: o fato relevante dos vinte bilhões e, oito dias depois, o pedido de recuperação judicial. Junho: a empresa diz que as demonstrações foram fraudadas. Novembro: o balanço refeito, com prejuízo e patrimônio negativo, e um auditor que não opina.
Quem olhava só o lucro não viu. Quem olhava o caixa via um negócio que não gerava dinheiro, e podia pedir uma explicação antes.
E as crenças erradas.
"Auditado sem ressalva é número verdadeiro." A auditoria dá segurança razoável, não absoluta, como na aula do auditor. Fraude feita pela própria diretoria é o caso mais difícil de detectar.
"Empresa grande e conhecida não frauda." O tamanho não protege.
"Lucro crescente é empresa saudável." Sem caixa, não.
E a última, que vale para o outro lado: "um sinal de alerta é fraude." Não. Um sinal é uma pergunta. Vários sinais juntos, sem explicação convincente, são motivo para ficar de fora.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: a conversão em caixa de três anos. Depois, o aprofundamento: uma folha de sinais.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Lucro em 3 anos: 400, 520, 650. Caixa operacional: 380, 300, 150. Calcule a conversão em caixa e diga o que chama a atenção." A resposta. Marcas: "0,95 · 0,58 · 0,23 ✓"; "conversão caindo enquanto o lucro cresce ✓"; "conclui 'é fraude' ✗"; "sugere olhar clientes, estoques e fornecedores ✓". Lista "confira": "1 · a conta"; "2 · a tendência"; "3 · não confundir sinal com prova".

**NARRAÇÃO:**
Dê à IA três anos de lucro e de caixa operacional e peça a conversão.
Confira três pontos. A conta, ano a ano. A tendência: lucro subindo e caixa caindo é o padrão que importa. E o tom: se a IA concluir que é fraude, ela foi longe demais. Uma boa resposta diz onde olhar a seguir: clientes, estoques, fornecedores.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Receita +8%; clientes +35%; estoques +30%; fornecedores +60%. Quais sinais?" Confira: "PMR, PME e PMP subindo ✓; pergunta por risco sacado ✓; 'tudo normal, a empresa cresceu' ✗". "2 · O EBITDA ajustado soma 'reestruturação' há 5 anos. É não recorrente?" Confira: "não: recorrente na prática ✓". "3 · Monte uma folha de sinais para esta empresa [cole a DFP]." Confira: "cada sinal com a conta e a fonte ✓; números inventados que não estão no texto colado ✗ (confira cada um)".

**NARRAÇÃO:**
Três pedidos.
Primeiro, contas de giro disparando muito acima das vendas. A boa resposta aponta os três prazos subindo e pergunta pelo risco sacado. A ruim diz que a empresa só cresceu.
Segundo, um ajuste não recorrente que aparece há cinco anos. A resposta certa: é recorrente.
Terceiro, peça uma folha de sinais a partir da DFP colada. Aqui está o maior risco: a IA pode inventar um número que não está no texto. Confira cada número contra o documento.

### 8. Fechamento (≈ 30 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o mapa do módulo com as nove aulas acesas.

**NARRAÇÃO:**
Resumindo: lucro de qualidade vira caixa, se repete e está no lugar certo. Compare lucro e caixa por vários anos, separe o que não se repete, olhe as contas de giro e o que acontece em volta dos números. Um sinal é uma pergunta; vários, sem resposta, são um motivo para ficar de fora.
Com isso, você fecha o módulo: lê as demonstrações de uma empresa, tira os números da fonte oficial e calcula os indicadores. O próximo passo é usar tudo isso para analisar a empresa e o preço.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Lucro R$ 800 mi; caixa operacional R$ 280 mi; ativo no início R$ 9.000 mi e no fim R$ 11.000 mi. Calcule a conversão em caixa e os accruals. *(→ A1)*
2. Uma empresa teve lucro de R$ 300 mi, dos quais R$ 120 mi vieram da venda de um terreno. Ela anuncia "lucro recorde". O que você responde? *(→ A2)*
3. A receita subiu 5%, mas a conta de fornecedores subiu 50% e a empresa usa uma linha bancária para pagar fornecedores. Que sinal é esse e o que você procura? *(→ A3)*

<details><summary>Respostas</summary>

1. Conversão = 280 ÷ 800 = **0,35**; accruals = (800 − 280) ÷ 10.000 = **5,2%** do ativo médio. Lucro pouco convertido em caixa: olhar a série e as contas de giro. (A1)
2. O lucro recorrente é R$ 180 mi; o terreno não se repete. "Recorde" só vale se o recorrente também for. (A2)
3. Possível **risco sacado**: dívida bancária com cara de fornecedor. Procurar nas notas a operação, o valor, os juros e onde eles são contabilizados. (A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo) — fecha o exercício do módulo

1. Com a empresa do exercício da aula 10.6, baixe três DFPs seguidas nos dados abertos (A1; aula 10.6 A3).
2. Calcule a conversão em caixa e os accruals dos três anos (A1).
3. Calcule a variação de receita, clientes, estoques e fornecedores, e os prazos médios (A3; aula 10.8 A4).
4. Leia as outras receitas e despesas operacionais e separe os itens não recorrentes (A2).
5. Anote os sinais em volta dos números: relatório do auditor, reapresentações, datas de entrega (A4).
6. Escreva uma folha de sinais com, no máximo, cinco linhas: o sinal, a conta, a fonte e se há explicação (§5).

## Frase-resumo

> **Lucro de qualidade vira caixa, se repete e está no lugar certo. Um sinal de alerta é uma pergunta; vários, sem resposta, são um motivo para ficar de fora.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Qualidade do lucro | o quanto o lucro contábil vira caixa, se repete e está classificado corretamente |
| Conversão em caixa | caixa operacional ÷ lucro |
| Accruals | lucro − caixa operacional: a parte do lucro que é só competência; dividido pelo ativo médio para comparar |
| Item não recorrente | ganho ou perda que não deve se repetir (venda de ativo, acordo, reversão) |
| Lucro recorrente | o lucro sem os itens não recorrentes |
| Risco sacado | o banco paga o fornecedor e a empresa paga o banco depois, com juros; economicamente, dívida |
| Verba de propaganda cooperada (VPC) | valor que o fornecedor paga ao varejista para divulgar produtos |
| Reapresentação | nova versão de demonstrações já publicadas |
| Abstenção de opinião | quando o auditor não consegue evidência suficiente e não opina |
| Partes relacionadas | empresas ou pessoas ligadas aos controladores ou administradores |
| Folha de sinais | lista curta dos sinais de alerta de uma empresa, com conta e fonte, atualizada a cada DFP |
