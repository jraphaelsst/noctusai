# Aula 5.7 — Custo é requisito

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~4,3 min de narração (≈ 751 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno trata custo como requisito não funcional com número (por mês e por unidade) e compara nuvem × servidor próprio, elasticidade × capacidade fixa e serviço gerenciado × operado pelo time. |
| Pré-requisito | Aulas 5.4 e 5.5 |
| Fontes (internas, não narradas) | S3 L03 e L05 (lacunas G3 e G16; insight I1-90: nuvem paga por uso costuma sair mais barata, mas não sempre; insight I2-45: base, pico e margem, por exemplo 2, 5 e 7 instâncias, e desligar a capacidade de pico depois do evento) · E1, vídeo `E1:V31` [24:01–25:01] (controle de custo como o tema principal do arquiteto de soluções) · E1, vídeo `E1:V20` [45:01–46:30] (servir pedaços de vídeo direto do armazenamento de objetos, em grande escala, custa caro; CDN na frente) e [47:31–48:00] (banco distribuído operado pelo próprio time dá muito trabalho; versão gerenciada) · E1, vídeo `E1:V48` [06:31–07:00] (elasticidade e "pague só pelo que usa"; ⚠ simplificado: vale para carga que varia, e parte da conta não encolhe) · documentação pública de autoescalonamento dos grandes provedores (aumento agendado, tempo de aquecimento, limites de conta) · conta da aula: 7 × 730 h = 5.110 instância-hora × (2 × 730 + 5 × 72) = 1.820 instância-hora, ≈ 36% |
| Aplicação de referência | startup pequena na nuvem × servidor próprio (simulada; a loja do aluno) · plataforma de vídeo com CDN (real, como o YouTube) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 14 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): a elasticidade reage em minutos (aumento agendado antes de pico com hora marcada; limite de máquinas da conta); bloco novo "Com a IA" (a fatura além da hora de máquina; preço com fonte e data); teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (custo por unidade e onde achar os números da fatura, com alerta de orçamento; a conta de quando o compromisso vence a elasticidade; custo total de gerenciado × operado e de nuvem × servidor próprio, com o caso Dropbox; a CDN na conta, pela taxa de acerto); ponteiros no teste; exercício passo 7 aponta o A1–A3; narração sem mudança |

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

### 6. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "monte a estimativa de custo mensal linha por linha: máquinas, banco, armazenamento, tráfego de saída, registros e monitoramento, com a fonte e a data de cada preço". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "só a hora de máquina sob demanda? ✗" e "preço sem fonte nem data? ✗".

**NARRAÇÃO:**
Com a IA, peça a estimativa de custo linha por linha, com a fonte e a data de cada preço.
E confira dois erros comuns. Contar só a hora de máquina, esquecendo tráfego de saída, armazenamento, o mínimo do banco gerenciado e o custo de guardar registros e métricas, que cresce em silêncio. E preço sem fonte: tabela de preço muda, e o assistente pode estar lembrando uma tabela antiga.

### 7. Fechamento do módulo (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a faixa do módulo com as sete etapas acesas: perguntas → requisitos → carga → capacidade → guardanapo → leitura × escrita → custo.

**NARRAÇÃO:**
Resumindo: custo é requisito, com número por mês e por unidade. Elasticidade vence quando a carga varia; capacidade fixa com desconto vence quando ela é estável.
Com isso, o módulo fecha: você já decide com números. No próximo módulo, desempenho: o que fazer quando o sistema fica lento.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A fatura mensal subiu 40% em um trimestre, e o número de pedidos dobrou. Isso é um problema? Que número responde? *(→ §2, A1)*
2. Um sistema tem carga alta e estável o ano inteiro. A elasticidade ajuda muito na conta? Por quê? *(→ §3, A2)*
3. A sua loja fica sem nenhum pedido de madrugada, mas a fatura diária quase não cai nesse horário. Onde você procura? *(→ §5, §6, A1)*

<details><summary>Respostas</summary>

1. Provavelmente não: o custo por pedido caiu (1,4 ÷ 2 = 0,7 do valor anterior, uns 30% a menos). O custo por unidade mostra se o custo cresce mais rápido que o negócio; o custo por mês sozinho não diz isso (§2, A1).
2. Pouco: não há o que encolher. Um compromisso de longo prazo com o provedor ou um servidor próprio tende a sair mais barato (§3; a conta do ponto de equilíbrio está no A2).
3. Nas partes que não encolhem com a carga: dado guardado, tráfego de saída (incluindo cópias de segurança e réplicas), o valor mínimo de serviços gerenciados, como o banco, registros e métricas guardados, e capacidade fixa ou de pico esquecida ligada. Se as máquinas também não descem, confira se a elasticidade está mesmo configurada. Para achar qual serviço pesa, abra o relatório de custos do provedor agrupado por serviço (§5, §6, A1).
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

## Para aprofundar (leitura, fora do vídeo)

### A1 — Custo por unidade: a conta e onde achar os números

**A conta.** Custo por unidade = custo do mês ÷ unidades do negócio no mês. Uma loja que gastou R$ 4.500 de nuvem e vendeu 30.000 pedidos gastou R$ 0,15 por pedido. Se no mês seguinte gastou R$ 6.000 com 50.000 pedidos, o custo por pedido caiu para R$ 0,12: a fatura subiu, mas a eficiência melhorou. Se gastou R$ 6.000 com 32.000 pedidos, subiu para ~R$ 0,19: o custo está crescendo mais rápido que o negócio, e isso é o alarme (§2).

**Onde achar os números.** Todo provedor grande tem um relatório de custos: na AWS, o Cost Explorer; no Google Cloud, os relatórios de faturamento; na Azure, o Cost Management. O que fazer nele:
1. **Agrupe por serviço** (máquinas, banco, armazenamento, tráfego de saída, registros). Assim você vê qual linha pesa, e não só o total.
2. **Olhe por hora ou por dia.** A parte que não desce de madrugada é a parte que não encolhe (§5).
3. **Marque os recursos com etiquetas** (*tags*, como "projeto: loja" ou "ambiente: teste"). Sem etiqueta, você não separa o custo da loja do custo de um teste esquecido ligado.
4. **Crie um alerta de orçamento:** o provedor avisa quando o gasto do mês passa de um valor (por exemplo, 80% do teto do requisito). É a forma mais simples de o requisito de custo virar algo que alguém acompanha.

As unidades do negócio (pedidos, usuários ativos) vêm do seu próprio banco, não da fatura.

### A2 — Quando o compromisso vence a elasticidade

No §3, a regra foi: carga estável pede capacidade fixa com desconto. A conta que decide é simples. Chame de **d** o desconto do compromisso (fração do preço sob demanda que você deixa de pagar) e de **u** a fração das horas do mês em que a máquina é de fato necessária.

- Sob demanda, elástico: você paga **u** × preço cheio.
- Com compromisso: você paga **(1 − d)** × preço cheio, o mês inteiro, usando ou não.

O compromisso vence quando **u > 1 − d**. Com um desconto de 40% (valor de exemplo), ele vence se a máquina é necessária mais de 60% do tempo.

Na loja do §3: as 2 instâncias do dia a dia são necessárias 100% do tempo, então valem compromisso. As 5 extras da Black Friday ficam ligadas 72 das 730 horas (u ≈ 10%): ficam sob demanda. A melhor fatura costuma ser a **mistura**: compromisso para a base, elasticidade para o morro.

Os descontos reais variam por provedor, tipo de máquina e prazo; a AWS, por exemplo, anuncia "até 72%" em planos de 3 anos. Consulte a tabela do dia, com fonte e data (§6).

### A3 — O custo total: gerenciado × operado, nuvem × servidor próprio

A fatura não é o custo todo. O **custo total** inclui as horas de gente.

**Gerenciado × operado** (valores de exemplo): um banco gerenciado custa R$ 2.000 por mês. O mesmo banco em máquinas suas custa R$ 800 por mês de máquina, mais umas 20 horas por mês de alguém do time para atualizar, fazer backup, testar a restauração e acordar de madrugada quando ele cai. A R$ 150 a hora, são R$ 3.000: o "barato" sai R$ 3.800. Para um time pequeno, o gerenciado vence (§3). A conta vira quando o volume é tão grande que a diferença na unidade paga um time dedicado.

**Nuvem × servidor próprio:** do lado próprio entram a compra das máquinas (dividida pelos anos de uso), energia, espaço, rede, peças de reposição, gente, e a capacidade que fica parada esperando o pico. Compensa quando a carga é grande, estável e conhecida. Um caso público: o Dropbox tirou a maior parte do armazenamento de arquivos da AWS e passou a usar infraestrutura própria em 2015–2016, e relatou economia relevante no prospecto de abertura de capital de 2018 [valor exato não verificado nesta revisão]. O mesmo movimento não faria sentido para uma loja pequena com carga que ainda ninguém conhece.

E o custo que não aparece em nenhuma fatura: o **aprisionamento ao fornecedor** (§4). Quanto mais recursos específicos de um provedor você usa, mais caro fica sair dele depois.

### A4 — A CDN na conta: a taxa de acerto

A CDN (§5) só reduz a fatura na fração dos pedidos que ela responde sozinha. Essa fração se chama **taxa de acerto**.

Exemplo (valores de exemplo): 2 bilhões de pedidos de pedaços de vídeo por mês. Sem CDN, os 2 bilhões chegam ao armazenamento, cada um cobrado por pedido e por byte que sai. Com CDN e taxa de acerto de 95%, só 5% vão até a origem: 100 milhões de pedidos. A CDN também cobra pelo que entrega; a economia vem dos pedidos e bytes que deixam de sair da origem, e de preços de entrega que, em grande volume, costumam ser negociados ou escalonados [compare as tabelas do seu provedor, com data]. Ela ainda deixa o vídeo mais perto de quem assiste.

Para saber a taxa de acerto real, o painel do provedor de CDN mostra a proporção de acertos (*hits*) e de idas à origem (*misses*). Conteúdo que muda o tempo todo ou que cada pessoa vê diferente tem taxa de acerto baixa, e aí a CDN ajuda pouco. O módulo 6 (aula 6.7) aprofunda o que vai para a borda.
