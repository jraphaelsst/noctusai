# Aula 14.1 — O mapa dos serviços de nuvem

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Duração-alvo | ~10,2 min de narração (≈ 1.782 palavras a ~175 palavras/min, das quais 791 na seção "Aprofundando" e 245 na seção "Com a IA"), sem teto de tempo, mais as pausas de interação |
| Objetivo | Ao final, o aluno traduz as caixinhas do desenho em serviços reais de nuvem (computação, banco, cache, fila, armazenamento, balanceador, CDN, DNS), conceito primeiro, com a equivalência entre AWS, GCP e Azure; sabe como cada um cobra, inclusive as linhas que surpreendem, o que "gerenciado" troca por controle, e acompanha toda proposta do seu custo mensal. |
| Pré-requisito | Módulos 6 (desempenho: balanceador, cache, CDN, fila) e 9 (evolução) · Aula 5.5 (estimativas) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V31` [19:31–21:00] (equivalências de banco, cache e fila na AWS; começar pela AWS; provisionar num projeto de brinquedo; arquitetar com experiência, não com o que ouviu falar) · E1, vídeo `E1:V20` [47:01–48:00] (armazenamento que "escala até o limite do cartão"; banco gerenciado pago pelo uso) · S3 L04 50:30–56:00 (insights I1-90, I1-91) · docs oficiais de preços e de produtos da AWS, do Google Cloud e do Azure (nomes dos serviços em 2026-12; conferir antes da produção) · modelo de responsabilidade compartilhada (docs da AWS) · página de preços da AWS (ElastiCache, NAT Gateway, transferência de dados entre zonas) e anúncio da Microsoft sobre a aposentadoria do Azure Cache for Redis em favor do Azure Managed Redis (reconferir antes da produção) · caixa de ferramentas do estudo privado, itens "qual o custo mensal desta mudança?" e "resumo de três linhas para quem aprova" (síntese nossa) · checagem de fatos 2026-12-15: lista de preços da AWS (API pública de preços, us-east-1, publicação 2026-12-10): https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSDataTransfer/current/us-east-1/index.json e https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonElastiCache/current/us-east-1/index.json · NAT: https://aws.amazon.com/vpc/pricing/ · 37signals: David Heinemeier Hansson (CTO), "We stand to save $7m over five years from our cloud exit", 21/2/2023, https://world.hey.com/dhh/we-stand-to-save-7m-over-five-years-from-our-cloud-exit-53996caa (US$ 3,2 milhões em nuvem em 2022; ~US$ 7 milhões em cinco anos) · Cloud Run functions: https://cloud.google.com/blog/products/serverless/google-cloud-functions-is-now-cloud-run-functions (21/8/2024) · Azure Cache for Redis: https://learn.microsoft.com/en-us/azure/azure-cache-for-redis/retirement-faq (Basic/Standard/Premium aposentados em 30/9/2028; Enterprise em 31/3/2027; destino Azure Managed Redis); todos lido 2026-12-15 |
| Aplicação de referência | o desenho do clone traduzido em serviços de nuvem, real (clone) (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): Azure Cache for Redis → Managed Redis na tabela; custos que surpreendem (tráfego entre zonas, gateway NAT, logs); custo mensal de uma mudança em três linhas, com conta de exemplo; bloco novo "Com a IA"; teste 1 vira cenário; exercício ganha as três linhas · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 15 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A5 (as contas de hora/mês, saída, NAT e entre zonas; onde fica a calculadora e o alerta de orçamento, que avisa e não desliga; desconto por compromisso só para a base; caso 37signals 2022–2023; nomes que mudam e Pub/Sub × Cloud Tasks), que ensina o "como fazer" do exercício; preços de exemplo marcados como não verificados em 2026-12; ponteiros no teste; narração inalterada · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · checagem de fatos, 2026-12-15: preços de exemplo conferidos na lista oficial da AWS (dez. 2026), nota interna atualizada · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** à esquerda, o desenho do clone com as peças do curso: **Cliente**, **DNS**, **Balanceador**, dois **Servidor (API)**, **Banco de dados**, **Cache**, **Fila**, um worker, **Armazenamento de arquivos** e a CDN. À direita, uma grade com dezenas de quadradinhos cinza sem nome, com o rótulo "200+ serviços".

**NARRAÇÃO:**
O seu desenho tem dez caixas. O console de um provedor de nuvem mostra mais de duzentos serviços.
O erro mais comum é começar pela lista de serviços. O caminho de arquiteto é o contrário: **o conceito primeiro, o nome do produto depois**.

### 2. O conceito: cada peça vira uma categoria (≈ 1 min 10 s)

**TELA:** uma régua horizontal com quatro marcas: "máquina virtual", "contêiner gerenciado", "função", "serviço gerenciado". Sobre a régua, duas setas em sentidos opostos: "você opera" diminui para a direita, "você controla" também diminui. Um cartão com o título **responsabilidade compartilhada**: "o provedor cuida do prédio, do hardware e, quanto mais gerenciado, de mais camadas; você sempre cuida dos seus dados, acessos e configuração".

**NARRAÇÃO:**
Toda peça do desenho cai numa categoria, e toda categoria existe nos três grandes provedores.
Para rodar código, há uma escala. Numa ponta, a **máquina virtual**: você recebe um computador e cuida de tudo dentro dele. No meio, o **contêiner gerenciado**: você entrega a imagem e o provedor roda. Na outra ponta, a **função**: você entrega só o código.
Para guardar e mover dados, existem os **serviços gerenciados**: banco relacional, cache, fila, armazenamento de arquivos. O provedor instala, aplica atualizações, faz cópia de segurança e troca o disco que queimou.
Quanto mais gerenciado, menos você opera e menos você controla. Mas uma parte nunca sai da sua mão: quem tem acesso, como está configurado e o que acontece com os dados. É o modelo de **responsabilidade compartilhada**.

### 3. Exemplo real: o clone na nuvem (≈ 1 min)

**TELA:** o desenho do clone ganha etiquetas pequenas embaixo de cada peça, com os nomes da AWS: DNS → "Route 53"; Balanceador → "ELB"; Servidor (API) → "ECS / Fargate"; worker → "ECS"; Banco de dados → "RDS (Postgres)"; Cache → "ElastiCache"; Fila → "SQS"; Armazenamento de arquivos → "S3"; CDN → "CloudFront". Depois aparece uma tabela de equivalência:

| Peça | AWS | Google Cloud | Azure |
|---|---|---|---|
| Servidor (contêiner) | ECS / Fargate | Cloud Run | Container Apps |
| Máquina virtual | EC2 | Compute Engine | Virtual Machines |
| Função | Lambda | Cloud Run functions | Functions |
| Banco relacional | RDS | Cloud SQL | Database for PostgreSQL |
| Cache | ElastiCache | Memorystore | Managed Redis (antes: Cache for Redis) |
| Fila | SQS | Pub/Sub | Service Bus |
| Armazenamento de arquivos | S3 | Cloud Storage | Blob Storage |
| CDN | CloudFront | Cloud CDN | Front Door |
| Balanceador | ELB | Cloud Load Balancing | Load Balancer |
| DNS | Route 53 | Cloud DNS | Azure DNS |

**NARRAÇÃO:**
Agora o clone. O servidor da API vira um contêiner gerenciado, duas cópias atrás de um balanceador. O banco vira um Postgres gerenciado. O cache, um Redis gerenciado. A fila, uma fila gerenciada, e o worker que a consome é mais um contêiner. As fotos vão para o armazenamento de objetos, servido por uma CDN.
Repare que o desenho não mudou. Só ganhou etiquetas.
Neste curso, as etiquetas padrão são as da AWS, porque é o provedor que você mais vai encontrar nas vagas do mercado brasileiro. A tabela mostra o equivalente no Google Cloud e no Azure. **Quem entende a categoria troca de provedor lendo uma tabela.**

### 4. Como a nuvem cobra (≈ 1 min 45 s)

**TELA:** quatro cartões com um medidor cada: "por hora ligada" (máquina, contêiner, banco), "por requisição e milissegundo" (função), "por GB guardado por mês" (armazenamento), "por GB que sai" (transferência para a internet). O último ganha o halo de alerta. Embaixo: "valores de exemplo; consulte a calculadora de preços do provedor". Depois, três cartões menores, também com halo: "tráfego entre zonas", "gateway NAT (por GB)", "ingestão de logs". Por fim, uma ficha de mudança com três linhas: "custo/mês: nó de cache US$ 0,034/h × 730 h ≈ US$ 25; com réplica em outra zona ≈ US$ 50" · "o que evita: p95 do catálogo de 400 ms para 40 ms" · "o que destrava: aguentar a campanha de dezembro" (valores de exemplo).

**NARRAÇÃO:**
Saber o serviço é metade. A outra metade é saber **como ele cobra**, porque o custo entra no desenho como qualquer requisito.
Máquinas, contêineres e bancos cobram por hora ligada, usando ou não. Funções cobram por chamada e por tempo de execução. Armazenamento cobra por gigabyte guardado por mês.
E existe a cobrança que mais surpreende: a **transferência de saída**, o dado que sai da nuvem para a internet. Um app de vídeo ou de fotos paga mais por entregar arquivos do que por guardá-los. É um dos motivos da CDN.
E três linhas que costumam surpreender quem só olhou o preço das máquinas: o tráfego entre zonas de disponibilidade, o gateway NAT, que leva as máquinas da rede privada até a internet e cobra por gigabyte que passa por ele, e a ingestão de logs.
Por isso, nuvem não é sempre mais barata. Ela é barata para começar e para variar. Para uma carga grande e constante, faça a conta.
E some um custo que não aparece na fatura: as horas do seu time operando tudo o que não é gerenciado.
Daí sai um hábito de arquiteto: **toda proposta diz quanto custa por mês**. Um mês tem cerca de setecentas e trinta horas. Um nó pequeno de cache a uns três centavos e meio de dólar por hora dá perto de vinte e cinco dólares por mês; com uma réplica em outra zona, cinquenta. Ao lado do custo, escreva o que a mudança evita e o que ela destrava. São três linhas, e a decisão fica fácil de defender para quem aprova.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma corrente fina ligando o desenho do clone a um tile genérico com o rótulo "provedor", com o rótulo **dependência do fornecedor**. Ao lado, três cartões com ✓: "Postgres", "Redis", "API de armazenamento de objetos compatível", com o rótulo "padrões que saem com você".

**NARRAÇÃO:**
O custo é a **dependência do fornecedor**. Quanto mais você usa recursos exclusivos de um provedor, mais caro fica sair dele.
Uma defesa barata é preferir padrões abertos quando eles resolvem: Postgres, Redis, a interface de armazenamento de objetos que vários provedores imitam. A porta da aula dez ponto cinco entra só onde a troca é provável.

### 6. Da prática (≈ 50 s)

**TELA:** um tile genérico de pessoa diante de uma conta de nuvem de brinquedo. Peças vão sendo criadas: banco, fila, cache, armazenamento. No canto, um cartão "alerta de orçamento: R$ 50 (valor de exemplo)" acende quando a barra de gasto passa da metade.

**NARRAÇÃO:**
Um conselho para quem quer arquitetar na nuvem: escolha um provedor, a AWS é o que tem mais vagas hoje (opinião de mercado), e crie de verdade as peças num projeto seu. Suba um banco, brinque com uma fila, ponha um cache na frente de um código lento, guarde arquivos num balde. Quem nunca provisionou arquiteta com base no que ouviu falar, e isso é perigoso. A camada gratuita ajuda, mas as regras dela mudam: confira a atual.
Ele também gosta de dizer que o armazenamento de arquivos escala até o limite do seu cartão de crédito. A frase é boa e tem uma lição escondida: escala, e a conta escala junto. **Antes de criar o primeiro recurso, crie um alerta de orçamento.**

### 7. Aprofundando (≈ 4 min 30 s)

**TELA:** o desenho do clone traduzido em serviços, como na seção 3. Cinco etiquetas se acendem: "A1 as contas", "A2 calculadora e alerta", "A3 desconto por compromisso", "A4 caso 37signals", "A5 nomes que mudam". Um aviso fixo no rodapé durante toda a seção: "preços = valores de exemplo · o real se confere na página oficial do provedor, na região que você vai usar".

> Nota interna: preços de exemplo conferidos em 2026-12-15 na lista oficial de preços da AWS (us-east-1, publicação de 10/12/2026): saída para a internet US$ 0,09/GB nos primeiros 10 TB/mês; tráfego entre zonas US$ 0,01/GB em cada sentido; nó `cache.t3.small` (Redis) US$ 0,034/h. Gateway NAT US$ 0,045/h e US$ 0,045/GB no exemplo da página de preços da VPC (região US East). O banco a US$ 0,20/h é valor redondo de exemplo. Narração segue dizendo "valores de exemplo"; reconferir antes da gravação.

**NARRAÇÃO:**
Até aqui, o básico: a categoria primeiro, o nome do serviço depois, e as linhas da conta que surpreendem. Agora, as contas por inteiro, onde fazê-las e como não ser pego de surpresa. Todos os preços desta parte são de exemplo, para treinar a conta. O preço real você confere sempre na página oficial do provedor, na região que vai usar.

#### A1 — As contas que mais aparecem

**TELA:** quatro cartões de conta, um de cada vez.
1. "Hora ligada → mês": `8.760 h ÷ 12 = 730 h/mês` → `0,20 US$/h × 730 × 2 cópias = US$ 292`.
2. "Transferência de saída": `4.000 GB × 0,09 US$/GB = US$ 360/mês`, ao lado de uma linha menor "armazenamento das mesmas fotos".
3. "Gateway NAT": `0,045 US$/h × 730 = US$ 33` + `2.000 GB × 0,045 US$/GB = US$ 90` → `US$ 123`; workers que baixam e enviam arquivos passam por dentro dele.
4. "Entre zonas": `10.000 GB × 0,01 US$/GB × 2 pontas = US$ 200`.

**NARRAÇÃO:**
Quatro contas aparecem o tempo todo.
A primeira: hora ligada para mês. Um ano tem oito mil setecentas e sessenta horas. Dividido por doze, dá **setecentas e trinta horas por mês**. O custo mensal é o preço por hora, vezes setecentos e trinta, vezes o número de cópias. Um banco a vinte centavos de dólar por hora, com uma réplica em outra zona: duzentos e noventa e dois dólares por mês.
A segunda: transferência de saída. Gigabytes que saem, vezes o preço por gigabyte. Um app que entrega quatro terabytes por mês, a nove centavos o gigabyte: trezentos e sessenta dólares. Provavelmente mais do que guardar as mesmas fotos.
A terceira: o gateway NAT. Ele cobra por hora **e** por gigabyte que passa. Trinta e três dólares fixos, mais noventa pelo tráfego: cento e vinte e três por mês. E repare: os workers que baixam e enviam arquivos pela internet passam tudo por ele.
A quarta: tráfego entre zonas da mesma região. Costuma ser cobrado nos dois sentidos, um centavo por gigabyte em cada ponta. Dez terabytes por mês entre o servidor e uma réplica em outra zona: duzentos dólares.

#### A2 — Onde fazer a conta e onde criar o alerta

**TELA:** três logotipos genéricos com os nomes das calculadoras oficiais: "AWS Pricing Calculator", "Google Cloud Pricing Calculator", "Azure Pricing Calculator". Uma estimativa sendo montada: serviço, região, tamanho, quantidades (horas, GB guardados, GB que saem, requisições); o resultado sai em linhas mensais, e um botão "salvar link" leva a estimativa para dentro da proposta.

**NARRAÇÃO:**
Onde fazer a conta? Cada provedor tem uma calculadora oficial de preços.
Nela você escolhe o serviço, a região e o tamanho, e informa as quantidades: horas, gigabytes guardados, gigabytes que saem, requisições. O resultado é a estimativa mensal, linha por linha.
Salve o link da estimativa junto da proposta. Quem for revisar refaz a sua conta.

**TELA:** os caminhos do alerta de orçamento: "AWS: Billing and Cost Management → Budgets" · "Google Cloud: Faturamento → Orçamentos e alertas" · "Azure: Cost Management → Budgets". Um orçamento mensal com marcas em 50%, 80% e 100% e um e-mail. A barra passa de 100%: o e-mail chega, mas o recurso continua ligado, com um contador de custo que segue subindo. Um cartão: "cortar = ação configurada à parte (AWS: *budget actions*) ou alguém agindo no aviso".

**NARRAÇÃO:**
E o alerta de orçamento fica no painel de cobrança de cada provedor. Você define um valor mensal, os limites de aviso, por exemplo cinquenta, oitenta e cem por cento, e um e-mail.
Agora, um cuidado que pega muita gente: **o alerta avisa, não desliga.**
Por padrão, nenhum dos três provedores corta o gasto quando o orçamento estoura. O recurso continua ligado, e cobrando.
Cortar exige uma ação configurada à parte. Na AWS, por exemplo, uma ação de orçamento pode aplicar uma política que bloqueia criar recursos ou para certas máquinas. Ou alguém precisa agir quando o aviso chega.

#### A3 — Carga constante: o desconto por compromisso

**TELA:** um gráfico de uso ao longo de um ano: uma faixa de base constante e alguns picos. A faixa de base é pintada "compromisso de 1 ou 3 anos" (com os nomes: AWS *Savings Plans* e instâncias reservadas · Google Cloud descontos por compromisso de uso · Azure reservas). Os picos são pintados "sob demanda (aula 14.2)". Uma tentativa de pintar o pico como compromisso ganha ✗: "pagar o ano inteiro por algo que roda poucas semanas".

**NARRAÇÃO:**
Para uma carga que roda vinte e quatro horas por dia, o ano inteiro, pagar por hora sem compromisso é o preço mais caro.
Os provedores dão desconto relevante em troca de um compromisso de um ou três anos de uso. Cada um tem o seu nome para isso.
A regra de decisão: compromisso só para a **base**, a parte que você tem certeza de usar o ano todo. O pico continua sob demanda, como você vai ver na próxima aula.
Comprometer-se com o pico é pagar o ano inteiro por algo que roda poucas semanas.

#### A4 — Caso real: sair da nuvem quando a carga é grande e constante (37signals, 2022–2023)

**TELA:** um cartão de caso: "37signals (Basecamp, HEY) · 2022–2023". Dois números: "conta de nuvem em 2022: ~US$ 3,2 milhões" e "economia projetada: ~US$ 7 milhões em 5 anos", com a etiqueta "segundo a própria empresa; não auditados". Uma curva de carga quase plana, rotulada "grande, estável, previsível", e um ícone "time que opera hardware". Por fim, a frase: "a conta muda com o formato da carga e com o time que você tem".

**NARRAÇÃO:**
Um caso real. A 37signals, empresa do Basecamp e do HEY, anunciou em dois mil e vinte e dois que estava tirando os seus sistemas da nuvem pública e voltando para servidores próprios, alugados num centro de dados.
Em textos públicos do CTO, a empresa contou uma conta de nuvem de cerca de três milhões e duzentos mil dólares em dois mil e vinte e dois. E projetou economizar cerca de sete milhões em cinco anos. São números da própria empresa, não auditados.
O motivo é o da seção quatro. A carga deles é grande, estável e previsível. E a empresa tem gente para operar hardware.
O caso não diz que nuvem é cara. Diz que **a conta muda com o formato da carga e com o time que você tem**. Para uma empresa pequena, com carga variável e sem time de operação, a mesma conta costuma sair a favor da nuvem.

#### A5 — O que muda quando o serviço "muda de nome"

**TELA:** a tabela da seção 3 com duas células trocando de nome em animação: "Cloud Functions → Cloud Run functions (2024)" e "Azure Cache for Redis → Azure Managed Redis (aposentadoria anunciada)". A coluna "categoria" fica parada, em tinta. Depois, a célula "fila" do Google Cloud: "Pub/Sub (tópicos e assinaturas, aula 13.2) · funciona como fila quando os consumidores de uma assinatura repartem as mensagens" e, ao lado, "Cloud Tasks: tarefas agendadas com controle de ritmo".

**NARRAÇÃO:**
Os nomes da tabela da seção três mudam com o tempo. O Google renomeou o Cloud Functions para Cloud Run functions, em dois mil e vinte e quatro. A Microsoft anunciou a aposentadoria do Azure Cache for Redis, em favor do Azure Managed Redis.
Por isso o curso ensina a categoria primeiro. A categoria fica; o nome muda.
Ao ler uma estimativa, sua ou da IA, confira na documentação oficial se o serviço citado ainda existe com aquele nome, e se o preço é da região certa.
E um detalhe da tabela. No Google Cloud, o Pub/Sub é um serviço de tópicos e assinaturas, como na aula treze ponto dois. Ele funciona como fila quando os consumidores de uma assinatura repartem as mensagens. E, para tarefas agendadas com controle de ritmo, existe também o Cloud Tasks.

### 8. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (o assistente de exemplo do curso; vale qualquer um), com o selo "a IA executa, você julga". O pedido: "Traduza este desenho para serviços da AWS, com o equivalente no Google Cloud e no Azure, e diga como cada um cobra: API em contêiner com 2 cópias atrás de um balanceador, Postgres, Redis, fila com worker, fotos em armazenamento de objetos com CDN." A resposta (exemplo plausível) vem em tabela: categoria, AWS, Google Cloud, Azure, "cobra por". Numa linha, "Redis → … · Azure Cache for Redis". Cartão "confira": "categorias ✓" · "como cobra (hora ligada, GB guardado) ✓" · "nome aposentado ou renomeado? ✗ → confira na documentação oficial (A5)".

**NARRAÇÃO:**
Agora, a aula inteira com um assistente de IA. No curso, o Claude Code serve de exemplo; vale qualquer um. A regra não muda: a IA executa, você julga.
Primeiro, o básico. Peça a tradução do desenho do clone para os três provedores, e como cada peça cobra.
A resposta típica acerta as categorias: contêiner gerenciado, banco relacional gerenciado, cache, fila, armazenamento de objetos com CDN. E acerta o jeito de cobrar: hora ligada, gigabyte guardado.
Confira os nomes. A IA aprendeu com textos do passado e pode citar um serviço que mudou de nome ou foi aposentado, como o Azure Cache for Redis. A categoria, ela acerta; o nome, você confere na página oficial.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Estime o custo mensal deste desenho, linha por linha, com a fonte de cada preço, na região de São Paulo. A carga é constante, 24 h por dia." A resposta lista contêineres, banco com réplica e cache (× 730 h), armazenamento, e um total. Três marcas se acendem: "preço de quando? ✗ → calculadora oficial, link salvo (A2)"; "faltam saída para a internet, tráfego entre zonas, NAT, logs e backup ✗ (§4, A1)"; a sugestão "compromisso de 3 anos para o pico da Black Friday": "✗ → compromisso só para a base (A3)". O aluno acrescenta uma linha: `4 TB × US$ 0,09 = US$ 360` (valores de exemplo) e um ✓.

**NARRAÇÃO:**
Agora, aprofundando. Peça a estimativa mensal do desenho, linha por linha, com a fonte de cada preço. E confira três coisas.
Primeiro, a data. A IA pode citar um preço antigo. Refaça cada linha na calculadora oficial do provedor, na região certa, e salve o link junto da proposta.
Segundo, o que ficou de fora. É comum a conta somar máquinas e banco e esquecer a saída para a internet, o tráfego entre zonas, o gateway NAT, os logs e as cópias de segurança. Acrescente cada uma, com as contas da A1.
Terceiro, o compromisso. Se ela propuser compromisso para o pico, recuse: compromisso só para a base, a parte que roda o ano todo.
E o alerta de orçamento, que a estimativa costuma esquecer, entra antes do primeiro recurso.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: desenhe com conceitos, traduza com uma tabela e saiba como cada peça cobra.
Na próxima aula: como pagar pelo pico só enquanto ele dura.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você propõe pôr um cache gerenciado na frente do catálogo, e quem aprova pergunta: "quanto isso custa?". Que três linhas você entrega, e que custos fáceis de esquecer entram na conta? (→ §4, A1)
2. Num banco gerenciado, o que continua sendo responsabilidade sua? (→ §2)
3. Um app de fotos guarda pouco e entrega muito. Qual linha da conta tende a pesar mais, e que peça ajuda? (→ §4)

<details><summary>Respostas</summary>

1. Custo por mês (preço por hora × cerca de 730 horas, por nó e por réplica), o que a mudança evita (por exemplo, a latência do catálogo medida antes e o alvo depois) e o que ela destrava. Na conta entram também o tráfego entre zonas, a transferência de saída, os logs e as horas do time para operar; os preços são conferidos na página oficial do provedor, não na memória da IA (§4; as contas em A1, a calculadora em A2).
2. Quem tem acesso, a configuração (rede, senhas, permissões) e os dados: o que se guarda, por quanto tempo e quem vê. O provedor cuida da instalação, das atualizações e do hardware (§2).
3. A transferência de saída (dados que saem para a internet). A CDN ajuda, entregando de perto e com custo de saída normalmente menor (§4).
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

Use o desenho do seu projeto-espinha (ou da loja do aluno, o padrão do curso).

1. Ponha embaixo de cada peça a **categoria** (máquina, contêiner, função, banco gerenciado, cache, fila, armazenamento, CDN, balanceador, DNS).
2. Traduza para os serviços de **um** provedor, usando a tabela da aula.
3. Para cada serviço, escreva **como ele cobra** (por hora, por chamada, por GB guardado, por GB que sai).
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, uma estimativa mensal para a carga que você estimou no Módulo 5. Confira cada número na calculadora oficial de preços do provedor (onde fica e como usar: A2 da seção "Aprofundando") e anote onde a IA errou (preço antigo? linha esquecida?).
5. Escolha uma mudança que você pretende fazer no projeto (um cache, uma réplica, uma CDN) e escreva as três linhas: **custo por mês, o que evita, o que destrava**.

## Frase-resumo

> **Desenhe com conceitos, traduza com uma tabela e saiba como cada peça cobra.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Máquina virtual | um computador alugado em que você cuida de tudo, do sistema operacional para cima |
| Contêiner gerenciado | você entrega a imagem do contêiner e o provedor roda, escala e substitui |
| Função (serverless) | você entrega só o código, que roda quando um evento chega |
| Serviço gerenciado | banco, cache, fila ou armazenamento que o provedor instala, atualiza e mantém |
| Responsabilidade compartilhada | o provedor cuida da infraestrutura; você cuida de acessos, configuração e dados |
| Transferência de saída (*egress*) | dado que sai da nuvem para a internet; costuma ser cobrado por GB |
| Dependência do fornecedor (*lock-in*) | o custo de sair de um provedor depois de usar recursos exclusivos dele |
| Alerta de orçamento | aviso automático quando o gasto passa de um valor definido |
| Zona de disponibilidade | um ou mais centros de dados separados dentro de uma região; o tráfego entre zonas costuma ser cobrado |
| Gateway NAT | peça que deixa máquinas sem endereço público saírem para a internet; cobra por hora e por GB que passa |
| Custo mensal de uma mudança | três linhas que acompanham toda proposta: quanto custa por mês, o que evita, o que destrava |
| Calculadora de preços | página oficial do provedor que estima o custo mensal, linha por linha, para um serviço, região e quantidade (A2) |
| Desconto por compromisso | preço menor em troca de prometer usar um volume por 1 ou 3 anos; serve para a base constante, não para o pico (A3) |
