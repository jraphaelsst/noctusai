# Aula 5.7 — Custo é requisito

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~10,5 min de narração (≈ 1839 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação |
| Objetivo | Ao final, o aluno trata custo como requisito não funcional com número (por mês e por unidade) e compara nuvem × servidor próprio, elasticidade × capacidade fixa e serviço gerenciado × operado pelo time. |
| Pré-requisito | Aulas 5.4 e 5.5 |
| Fontes (internas, não narradas) | S3 L03 e L05 (lacunas G3 e G16; insight I1-90: nuvem paga por uso costuma sair mais barata, mas não sempre; insight I2-45: base, pico e margem, por exemplo 2, 5 e 7 instâncias, e desligar a capacidade de pico depois do evento) · E1, vídeo `E1:V31` [24:01–25:01] (controle de custo como o tema principal do arquiteto de soluções) · E1, vídeo `E1:V20` [45:01–46:30] (servir pedaços de vídeo direto do armazenamento de objetos, em grande escala, custa caro; CDN na frente) e [47:31–48:00] (banco distribuído operado pelo próprio time dá muito trabalho; versão gerenciada) · E1, vídeo `E1:V48` [06:31–07:00] (elasticidade e "pague só pelo que usa"; ⚠ simplificado: vale para carga que varia, e parte da conta não encolhe) · documentação pública de autoescalonamento dos grandes provedores (aumento agendado, tempo de aquecimento, limites de conta) · conta da aula: 7 × 730 h = 5.110 instância-hora × (2 × 730 + 5 × 72) = 1.820 instância-hora, ≈ 36% · **Checagem de fatos 2026-12-15:** Dropbox, Form S-1 (SEC, 23/02/2018), "Infrastructure Optimization": queda líquida de US$ 39,5 mi nos custos de infraestrutura em 2016 e de US$ 35,1 mi em 2017, migração concluída no 4º tri de 2016: https://www.sec.gov/Archives/edgar/data/1467623/000119312518055809/d451946ds1.htm (lido 2026-12-15); blog Dropbox, "Magic Pocket" (14/03/2016: início em 2015, mais de 90% dos dados em infraestrutura própria em out/2015): https://dropbox.tech/infrastructure/magic-pocket-infrastructure (lido 2026-12-15); AWS Savings Plans, "up to 72%" sobre On-Demand: https://aws.amazon.com/savingsplans/ e prazo de 1 ou 3 anos em https://aws.amazon.com/savingsplans/faq/ (lido 2026-12-15) |
| Aplicação de referência | startup pequena na nuvem × servidor próprio (simulada; a loja do aluno) · plataforma de vídeo com CDN (real, como o YouTube) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 15 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): a elasticidade reage em minutos (aumento agendado antes de pico com hora marcada; limite de máquinas da conta); bloco novo "Com a IA" (a fatura além da hora de máquina; preço com fonte e data); teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (custo por unidade e onde achar os números da fatura, com alerta de orçamento; a conta de quando o compromisso vence a elasticidade; custo total de gerenciado × operado e de nuvem × servidor próprio, com o caso Dropbox; a CDN na conta, pela taxa de acerto); ponteiros no teste; exercício passo 7 aponta o A1–A3; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a lista de requisitos de uma loja online pequena, com todas as caixas marcadas: rápida, disponível, aguenta a Black Friday. Embaixo, chega uma fatura da nuvem; o valor, na cor de alerta, passa do faturamento do mês (valores de exemplo).

**NARRAÇÃO:**
Uma loja online pequena cumpre todos os requisitos: é rápida, fica no ar, aguenta a Black Friday.
Aí chega a fatura da nuvem, e ela é maior que o faturamento do mês. O sistema funciona. O negócio, não.
Faltou um requisito na lista: **custo**.

### 2. O conceito: custo com número, e três escolhas (≈ 1 min 10 s)

**TELA:** um novo requisito não funcional entra na lista com dois números: "custo por mês: até R$ 3.000" e "custo por pedido: até R$ 0,15" (valores de exemplo). Depois, três chaves de escolha, uma embaixo da outra: "nuvem × servidor próprio", "elástico × capacidade fixa", "gerenciado × operado pelo time".

**NARRAÇÃO:**
Custo é um requisito não funcional como os outros, e também precisa de número. Dois números ajudam muito: quanto o sistema pode custar **por mês**, e quanto pode custar **por unidade** do negócio, como por pedido ou por usuário ativo. O segundo mostra se o custo cresce mais rápido que a receita.
E três escolhas de arquitetura mexem direto nesse número.
Nuvem ou **servidor próprio**: alugar por uso, ou comprar a máquina e pagar energia, espaço e gente para cuidar.
**Elástico** ou **capacidade fixa**: o número de máquinas acompanha a carga, ou fica sempre do tamanho do pico.
**Gerenciado** ou operado pelo time: pagar a um fornecedor para cuidar do banco, por exemplo, ou cuidar você mesmo.

### 3. Exemplo: as duas curvas (≈ 1 min 50 s)

**TELA:** um gráfico de um mês. A carga é baixa e plana, com um morro de três dias na Black Friday. Duas curvas de custo:
- "capacidade fixa": uma linha reta no alto, do tamanho do pico: "7 instâncias × 730 h = 5.110 instância-hora";
- "elástica": acompanha a carga: "2 × 730 h + 5 extras × 72 h = 1.820 instância-hora" → "≈ 36%".
Depois, um segundo gráfico: carga alta e plana o mês inteiro. Agora a curva elástica fica acima de uma linha marcada "compromisso de 1 a 3 anos ou servidor próprio". Por fim, de volta ao primeiro gráfico: um degrau de capacidade sobe às 23h40, antes do morro da meia-noite, com a etiqueta "aumento agendado"; uma versão sem o degrau mostra a curva de capacidade chegando atrasada e um ✗ no começo do pico (valores de exemplo).

**NARRAÇÃO:**
Vamos à loja, com valores de exemplo. No dia a dia, duas instâncias bastam. Na Black Friday, por três dias, ela precisa de sete, já com a margem.
Com **capacidade fixa**, a loja paga sete instâncias o mês inteiro: sete vezes setecentas e trinta horas, umas cinco mil e cem instância-hora.
Com **elasticidade**, paga duas o mês inteiro e as cinco extras só nas setenta e duas horas do evento: umas mil oitocentas e vinte. Pouco mais de um terço.
Mas veja o caso oposto. Um sistema com carga alta e estável, vinte e quatro horas por dia. Ali a elasticidade não tem o que encolher, e a hora sob demanda costuma ser a mais cara. Um **compromisso** de um a três anos com o provedor, ou até um servidor próprio, pode sair bem mais barato.
A regra: carga que varia, ou que você ainda não conhece, pede elasticidade. Carga grande e estável pede capacidade fixa, comprada com desconto.
Um detalhe que derruba lojas: a elasticidade automática reage em minutos, não em segundos. Uma instância nova precisa ligar, aquecer e passar na verificação de saúde. Para um pico com hora marcada, como a abertura da Black Friday, agende o aumento antes, e confira se a sua conta no provedor tem limite de máquinas suficiente.
E o terceiro eixo: um time pequeno quase sempre ganha com serviço gerenciado. A unidade sai mais cara, mas as horas de gente para operar, atualizar e recuperar também entram na conta.

### 4. O que você abre mão (≈ 35 s)

**TELA:** um painel de custos com três etiquetas: "medir custo dá trabalho", "o mais barato hoje pode prender amanhã (gerenciado)", "economizar demais derruba outro requisito". Uma das etiquetas liga com uma linha ao requisito "disponível" da lista.

**NARRAÇÃO:**
Tratar custo como requisito também tem preço. Alguém precisa medir e acompanhar a conta.
O serviço gerenciado mais barato hoje pode prender você a um fornecedor amanhã.
E economizar demais derruba outro requisito: cortar a instância de folga da aula cinco ponto quatro reduz a conta e também a disponibilidade.

### 5. Da prática (≈ 1 min)

**TELA:** uma plataforma de vídeo: o **Cliente** busca pedaços de vídeo direto na peça **Armazenamento de arquivos**; um contador "pedidos e bytes cobrados" corre rápido. Uma **CDN** (contorno tracejado) entra no meio; a maioria dos pedidos para nela e o contador desacelera. Depois, a frase escrita à mão: "elástico ≠ tudo encolhe", com três itens que não encolhem: "dado guardado", "bytes que saem", "mínimo do banco gerenciado".

**NARRAÇÃO:**
Um conselho de quem já assinou essas faturas: entre todos os requisitos não funcionais, **custo é o que mais se esquece e o que mais derruba projetos**. Um desenho que a empresa não consegue pagar não resolve problema nenhum.
Um exemplo da plataforma de vídeo. Servir cada pedaço de vídeo direto do armazenamento de arquivos, bilhões de vezes, sai caro: paga-se por pedido e por byte que sai. Uma **CDN** na frente guarda cópias perto de quem assiste. A maior parte dos pedidos para nela, e a conta cai.
No mesmo caso, operar um banco distribuído nas próprias máquinas, espalhado pelo mundo, exige um time inteiro só para isso. A versão gerenciada custa mais por unidade, e mesmo assim costuma sair mais barata no total.
E uma correção a uma frase comum: nuvem é "pague só pelo que usa". Isso vale para a parte que encolhe. Dado guardado, bytes que saem e o mínimo de um banco gerenciado continuam na fatura de madrugada. E capacidade de pico esquecida ligada depois do evento é dinheiro jogado fora.

### 6. Aprofundando (≈ 5 min 15 s)

**TELA:** as duas curvas do §3 encolhem para o canto. Entra o título "Aprofundando" e quatro rótulos: A1, A2, A3, A4.

**NARRAÇÃO:**
Até aqui, o básico: custo é requisito, com número, e as três escolhas que mexem na fatura. Agora, quatro contas: o custo por unidade e onde achar os números, quando o compromisso vence a elasticidade, o custo total com as horas de gente, e a CDN na conta.

#### A1 — Custo por unidade: a conta e onde achar os números

**TELA:** a conta "custo por unidade = custo do mês ÷ unidades do negócio no mês" e três meses lado a lado (valores de exemplo):
- R$ 4.500 ÷ 30.000 pedidos = **R$ 0,15 por pedido**
- R$ 6.000 ÷ 50.000 pedidos = **R$ 0,12** (fatura subiu, eficiência melhorou ✓)
- R$ 6.000 ÷ 32.000 pedidos = **~R$ 0,19** (custo cresce mais rápido que o negócio: alarme ✗)
Depois, um relatório de custos genérico ("AWS: Cost Explorer · Google Cloud: relatórios de faturamento · Azure: Cost Management") com quatro passos que acendem: "1. agrupe por serviço · 2. olhe por hora ou por dia · 3. etiquetas (*tags*: 'projeto: loja', 'ambiente: teste') · 4. alerta de orçamento (ex.: 80% do teto)". Nota: "unidades do negócio vêm do seu banco, não da fatura".

**NARRAÇÃO:**
A conta do custo por unidade é: o custo do mês dividido pelas unidades do negócio no mês.
Uma loja gastou quatro mil e quinhentos reais de nuvem e vendeu trinta mil pedidos: quinze centavos por pedido. No mês seguinte, gastou seis mil com cinquenta mil pedidos: o custo por pedido caiu para doze centavos. A fatura subiu, mas a eficiência melhorou.
Agora, se gastou seis mil com trinta e dois mil pedidos, o custo por pedido subiu para uns dezenove centavos. O custo está crescendo mais rápido que o negócio. Esse é o alarme.
Onde achar os números? Todo provedor grande tem um relatório de custos. O que fazer nele, em quatro passos.
Agrupe por serviço: máquinas, banco, armazenamento, tráfego de saída, registros. Assim você vê qual linha pesa, e não só o total.
Olhe por hora ou por dia. A parte que não desce de madrugada é a parte que não encolhe.
Marque os recursos com etiquetas, como "projeto: loja" ou "ambiente: teste". Sem etiqueta, você não separa o custo da loja do custo de um teste esquecido ligado.
E crie um alerta de orçamento: o provedor avisa quando o gasto do mês passa de um valor, por exemplo, oitenta por cento do teto. É a forma mais simples de o requisito de custo virar algo que alguém acompanha.
E as unidades do negócio, pedidos ou usuários ativos, vêm do seu próprio banco, não da fatura.

#### A2 — Quando o compromisso vence a elasticidade

**TELA:** duas linhas de conta:
- "sob demanda (elástico): **u** × preço cheio"
- "compromisso: **(1 − d)** × preço cheio, o mês inteiro"
Legenda: "d = desconto do compromisso · u = fração das horas em que a máquina é necessária". A regra acende: "**compromisso vence quando u > 1 − d**" → "d = 40% (exemplo) → vence se u > 60%". Depois, a loja do §3: uma base de 2 instâncias (u = 100%, etiqueta "compromisso") e um morro de 5 instâncias extras na Black Friday (72 de 730 h, u ≈ 10%, etiqueta "sob demanda"). Rodapé: "descontos reais variam; em dez/2026, a página de Savings Plans da AWS anunciava 'até 72%' sobre o preço sob demanda, com compromisso de 1 ou 3 anos · consulte a tabela do dia, com fonte e data".

**NARRAÇÃO:**
Na aula, a regra foi: carga estável pede capacidade fixa com desconto. A conta que decide é simples.
Chame de **d** o desconto do compromisso, a fração do preço que você deixa de pagar. E chame de **u** a fração das horas do mês em que a máquina é de fato necessária.
Sob demanda, você paga **u** vezes o preço cheio. Com compromisso, você paga um menos **d** vezes o preço cheio, o mês inteiro, usando ou não.
Então o compromisso vence quando **u** é maior que um menos **d**. Com um desconto de quarenta por cento, ele vence se a máquina é necessária mais de sessenta por cento do tempo.
Na loja da aula, as duas instâncias do dia a dia são necessárias o tempo todo: valem compromisso. As cinco extras da Black Friday ficam ligadas setenta e duas das setecentas e trinta horas do mês, uns dez por cento: ficam sob demanda.
A melhor fatura costuma ser a **mistura**: compromisso para a base, elasticidade para o morro.
Os descontos reais variam por provedor, tipo de máquina e prazo. A AWS, por exemplo, anunciava em dezembro de dois mil e vinte e seis "até setenta e dois por cento" sobre o preço sob demanda, com compromisso de um ou três anos. Consulte a tabela do dia, com fonte e data.

#### A3 — O custo total: gerenciado × operado, nuvem × servidor próprio

**TELA:** duas colunas (valores de exemplo):
- "banco gerenciado: **R$ 2.000/mês**"
- "banco operado: R$ 800 de máquina + 20 h/mês × R$ 150/h = R$ 3.000 de gente → **R$ 3.800/mês**"
Ícones das 20 h: atualizar, backup, testar a restauração, acordar de madrugada. Depois, a lista do servidor próprio: compra das máquinas ÷ anos de uso, energia, espaço, rede, peças, gente, capacidade parada esperando o pico. Um cartão: "Dropbox · tirou a maior parte do armazenamento de arquivos da AWS em 2015–2016 · prospecto de 2018: custo de infraestrutura −US$ 39,5 mi (2016) e −US$ 35,1 mi (2017) ≈ US$ 75 mi em dois anos". Por fim, uma corrente presa a um logotipo genérico de nuvem: "aprisionamento ao fornecedor (§4)".

**NARRAÇÃO:**
A fatura não é o custo todo. O **custo total** inclui as horas de gente.
Um banco gerenciado custa dois mil reais por mês. O mesmo banco em máquinas suas custa oitocentos de máquina, mais umas vinte horas por mês de alguém do time: para atualizar, fazer backup, testar a restauração e acordar de madrugada quando ele cai. A cento e cinquenta reais a hora, são três mil. O "barato" sai três mil e oitocentos. Para um time pequeno, o gerenciado vence. A conta só vira quando o volume é tão grande que a diferença por unidade paga um time dedicado.
E nuvem contra servidor próprio? Do lado próprio entram a compra das máquinas, dividida pelos anos de uso, energia, espaço, rede, peças de reposição, gente, e a capacidade que fica parada esperando o pico. Compensa quando a carga é grande, estável e conhecida.
Um caso público: o Dropbox tirou a maior parte do armazenamento de arquivos da AWS e passou a usar infraestrutura própria, entre dois mil e quinze e dois mil e dezesseis. No prospecto de abertura de capital, em dois mil e dezoito, a empresa atribuiu a essa mudança uma queda de uns setenta e cinco milhões de dólares nos custos de infraestrutura, somando dois anos. O mesmo movimento não faria sentido para uma loja pequena, com uma carga que ninguém conhece ainda.
E há um custo que não aparece em nenhuma fatura: o **aprisionamento ao fornecedor**. Quanto mais recursos específicos de um provedor você usa, mais caro fica sair dele depois.


#### A4 — A CDN na conta: a taxa de acerto

**TELA:** um funil (valores de exemplo): "2 bilhões de pedidos de pedaços de vídeo por mês" → a CDN responde 95% ("acertos", *hits*) → só 5% vão à origem ("idas à origem", *misses*): **100 milhões de pedidos**. Duas etiquetas: "a CDN também cobra pelo que entrega" e "preço de entrega em grande volume: negociado ou escalonado [compare as tabelas do seu provedor, com data]". Depois, o painel genérico de uma CDN com "taxa de acerto". Rodapé: "conteúdo que muda o tempo todo ou é diferente para cada pessoa → taxa de acerto baixa · aula 6.7".

**NARRAÇÃO:**
A CDN, a rede de servidores perto de quem assiste, só reduz a fatura na fração dos pedidos que ela responde sozinha. Essa fração se chama **taxa de acerto**.
Um exemplo: dois bilhões de pedidos de pedaços de vídeo por mês. Sem CDN, os dois bilhões chegam ao armazenamento, e cada um é cobrado por pedido e por byte que sai. Com CDN e taxa de acerto de noventa e cinco por cento, só cinco por cento vão até a origem: cem milhões de pedidos.
A CDN também cobra pelo que entrega. A economia vem dos pedidos e bytes que deixam de sair da origem, e de preços de entrega que, em grande volume, costumam ser negociados ou escalonados. Compare as tabelas do seu provedor, com data. E ela ainda deixa o vídeo mais perto de quem assiste.
Para saber a taxa de acerto real, o painel do provedor de CDN mostra a proporção de acertos e de idas à origem. Conteúdo que muda o tempo todo, ou que cada pessoa vê diferente, tem taxa de acerto baixa, e aí a CDN ajuda pouco. A aula 6.7 aprofunda o que vai para a borda.

### 7. Com a IA (≈ 1 min 10 s)

#### IA1 — o básico com a IA

**TELA:** um terminal com o Claude Code aberto (exemplo; qualquer assistente de IA serve). O pedido aparece em texto: "Minha loja usa 2 instâncias no dia a dia e 7 nos 3 dias da Black Friday. Compare capacidade fixa e elasticidade em instância-hora num mês de 730 h, e diga quando cada uma vence." A resposta entra, curta (exemplo plausível):
- "Fixa: 7 × 730 = 5.110 instância-hora."
- "Elástica: 2 × 730 + 5 × 72 = 1.820 instância-hora."
- "Carga que varia pede elasticidade; carga alta e estável pede capacidade fixa com desconto."
Ao lado, um cartão "confira" com três itens que ganham ✓ um a um: "custo com número", "conta refeita bate", "regra de decisão, não só um vencedor".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. No curso, o exemplo é o Claude Code; qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Dê o uso da loja e peça a comparação entre capacidade fixa e elasticidade, em número.
Confira com a aula. As duas contas batem com as suas: umas cinco mil e cem contra umas mil oitocentas e vinte instância-hora. E ela deu a regra, e não só um vencedor: carga que varia pede elasticidade; carga alta e estável pede capacidade fixa, comprada com desconto.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Monte a estimativa de custo mensal da loja linha por linha, com a fonte e a data de cada preço. Diga o custo por pedido, com 30.000 pedidos no mês, e quais instâncias valem compromisso, com desconto de 40%." A resposta (exemplo) entra; três trechos ganham ✗, com a correção ao lado:
- "custo = instâncias × horas × preço da hora" (só isso) ✗ "faltam tráfego de saída, armazenamento, o mínimo do banco e os registros (§5, A1)"
- "preço da hora: R$ 0,40" (sem fonte nem data) ✗ "a tabela muda; a IA pode lembrar uma antiga"
- "compromisso para as 7 instâncias" ✗ "as 5 extras são usadas ~10% do mês; só vence se u > 1 − d = 60% (A2)"

**NARRAÇÃO:**
Agora, aprofundando. Peça a estimativa de custo linha por linha, com a fonte e a data de cada preço, o custo por pedido e quais instâncias valem compromisso.
Na revisão, três erros típicos. Primeiro, contar só a hora de máquina, esquecendo tráfego de saída, armazenamento, o mínimo do banco gerenciado e o custo de guardar registros e métricas, que cresce em silêncio. Segundo, preço sem fonte: tabela de preço muda, e o assistente pode estar lembrando uma tabela antiga. Terceiro, compromisso para tudo. As cinco instâncias extras ficam ligadas uns dez por cento do mês; com quarenta por cento de desconto, o compromisso só vence acima de sessenta.

### 8. Fechamento do módulo (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a faixa do módulo com as sete etapas acesas: perguntas → requisitos → carga → capacidade → guardanapo → leitura × escrita → custo.

**NARRAÇÃO:**
Resumindo: custo é requisito, com número por mês e por unidade. Elasticidade vence quando a carga varia; capacidade fixa com desconto vence quando ela é estável.
Com isso, o módulo fecha: você já decide com números. No próximo módulo, desempenho: o que fazer quando o sistema fica lento.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A fatura mensal subiu 40% em um trimestre, e o número de pedidos dobrou. Isso é um problema? Que número responde? *(→ §2, A1)*
2. Um sistema tem carga alta e estável o ano inteiro. A elasticidade ajuda muito na conta? Por quê? *(→ §3, A2)*
3. A sua loja fica sem nenhum pedido de madrugada, mas a fatura diária quase não cai nesse horário. Onde você procura? *(→ §5, §7, A1)*

<details><summary>Respostas</summary>

1. Provavelmente não: o custo por pedido caiu (1,4 ÷ 2 = 0,7 do valor anterior, uns 30% a menos). O custo por unidade mostra se o custo cresce mais rápido que o negócio; o custo por mês sozinho não diz isso (§2, A1).
2. Pouco: não há o que encolher. Um compromisso de longo prazo com o provedor ou um servidor próprio tende a sair mais barato (§3; a conta do ponto de equilíbrio está no A2).
3. Nas partes que não encolhem com a carga: dado guardado, tráfego de saída (incluindo cópias de segurança e réplicas), o valor mínimo de serviços gerenciados, como o banco, registros e métricas guardados, e capacidade fixa ou de pico esquecida ligada. Se as máquinas também não descem, confira se a elasticidade está mesmo configurada. Para achar qual serviço pesa, abra o relatório de custos do provedor agrupado por serviço (§5, §7, A1).
</details>

---

## Exercício (≈ 30 min, fora do vídeo) — fechamento do módulo no projeto-espinha

Este exercício dá ao seu **projeto-espinha** a capacidade deste módulo: uma **ficha de números** que justifica cada decisão. Use o seu projeto ou, se não tiver um, o padrão do curso: **a loja do aluno** (catálogo, carrinho, checkout, pagamento, avisos).

1. **Perguntas (5.1):** a pergunta zero e as respostas da prancheta, com as suposições marcadas.
2. **Requisitos (5.2):** 3 funcionais e 3 não funcionais com número, incluindo o alvo de disponibilidade em minutos por dia.
3. **Perfil de carga (5.3):** o parâmetro que manda, hoje, no pico e daqui a um ano.
4. **Guardanapo (5.5):** requisições por segundo (média e pico), armazenamento em um ano e uma fonte de tráfego de fundo.
5. **Capacidade (5.4):** quantas instâncias o pico pede, com teto de utilização e uma de folga (suponha quanto uma instância aguenta e diga que é suposição).
6. **Leitura × escrita (5.6):** a proporção e o que você pré-calcularia.
7. **Custo (5.7):** um teto por mês e por pedido; elástico ou fixo, e gerenciado ou operado por você, cada um com uma linha de justificativa (as contas estão no A1, A2 e A3).

Depois, peça à IA que você usa (no curso, o Claude Code serve de exemplo) para revisar a ficha e apontar o número mais frágil. Antes de aceitar qualquer correção, explique com as suas palavras por que ela está certa. Guarde a ficha: os próximos módulos vão usá-la.

## Frase-resumo

> **Custo é requisito, com número por mês e por unidade. Carga que varia pede elasticidade; carga grande e estável pede capacidade fixa com desconto.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Custo por unidade | quanto o sistema custa por pedido, por usuário ativo ou por outra unidade do negócio |
| Servidor próprio (*on-premises*) | máquinas compradas pela empresa, com energia, espaço e gente para cuidar |
| Elasticidade | o número de máquinas acompanha a carga, para cima e para baixo, de forma automática |
| Capacidade fixa | recursos sempre do tamanho previsto para o pico |
| Compromisso (reserva) | pagar adiantado ou assinar por um a três anos em troca de desconto na hora de máquina |
| Serviço gerenciado | o fornecedor opera a peça (por exemplo, o banco); você paga mais pela unidade e menos em horas de gente |
| Aumento agendado | subir a capacidade antes de um pico com hora marcada, em vez de esperar a elasticidade reagir |
| Instância-hora | uma máquina ligada por uma hora; a unidade básica da conta de capacidade |
| Tráfego de saída | bytes que saem do provedor para a internet; costuma ser cobrado |
| CDN | rede de servidores perto de quem usa, guardando cópias do conteúdo |
| Aprisionamento ao fornecedor (*lock-in*) | quando sair de um fornecedor fica tão caro ou trabalhoso que, na prática, você não sai |
| Custo total | tudo o que a escolha custa: fatura, máquinas compradas, energia, espaço e horas de gente |
| Taxa de acerto (da CDN) | a fração dos pedidos que a CDN responde sozinha, sem ir até a origem |
| Alerta de orçamento | aviso automático do provedor quando o gasto do mês passa de um valor combinado |
