# Aula 14.1 — O mapa dos serviços de nuvem

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Duração-alvo | ~4,8 min de narração (≈ 833 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno traduz as caixinhas do desenho em serviços reais de nuvem (computação, banco, cache, fila, armazenamento, balanceador, CDN, DNS), conceito primeiro, com a equivalência entre AWS, GCP e Azure; sabe como cada um cobra, inclusive as linhas que surpreendem, o que "gerenciado" troca por controle, e acompanha toda proposta do seu custo mensal. |
| Pré-requisito | Módulos 6 (desempenho: balanceador, cache, CDN, fila) e 9 (evolução) · Aula 5.5 (estimativas) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V31` [19:31–21:00] (equivalências de banco, cache e fila na AWS; começar pela AWS; provisionar num projeto de brinquedo; arquitetar com experiência, não com o que ouviu falar) · E1, vídeo `E1:V20` [47:01–48:00] (armazenamento que "escala até o limite do cartão"; banco gerenciado pago pelo uso) · S3 L04 50:30–56:00 (insights I1-90, I1-91) · docs oficiais de preços e de produtos da AWS, do Google Cloud e do Azure (nomes dos serviços em 2026-12; conferir antes da produção) · modelo de responsabilidade compartilhada (docs da AWS) · página de preços da AWS (ElastiCache, NAT Gateway, transferência de dados entre zonas) e anúncio da Microsoft sobre a aposentadoria do Azure Cache for Redis em favor do Azure Managed Redis (reconferir antes da produção) · caixa de ferramentas do estudo privado, itens "qual o custo mensal desta mudança?" e "resumo de três linhas para quem aprova" (síntese nossa) |
| Aplicação de referência | o desenho do clone traduzido em serviços de nuvem, real (clone) (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): Azure Cache for Redis → Managed Redis na tabela; custos que surpreendem (tráfego entre zonas, gateway NAT, logs); custo mensal de uma mudança em três linhas, com conta de exemplo; bloco novo "Com a IA"; teste 1 vira cenário; exercício ganha as três linhas |
| Produção (vídeo) | não produzida |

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

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "estimativa mensal do desenho, linha por linha, com a fonte de cada preço". Ao lado, um cartão "confira", com dois itens: "preço ou nome de serviço desatualizado? ✗ (confira na página oficial)" e "conta sem saída para a internet, tráfego entre zonas, NAT, logs e backup? ✗".

**NARRAÇÃO:**
Com a IA, peça a estimativa mensal do seu desenho, linha por linha, com a fonte de cada preço. E confira duas coisas.
Primeiro, a data. A IA aprendeu com textos do passado e pode citar um preço antigo, ou um serviço que mudou de nome ou foi aposentado. Confira cada linha na página oficial do provedor.
Segundo, o que ficou de fora. É comum a conta somar máquinas e banco e esquecer a saída para a internet, o tráfego entre zonas, o gateway NAT, os logs e as cópias de segurança.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: desenhe com conceitos, traduza com uma tabela e saiba como cada peça cobra.
Na próxima aula: como pagar pelo pico só enquanto ele dura.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você propõe pôr um cache gerenciado na frente do catálogo, e quem aprova pergunta: "quanto isso custa?". Que três linhas você entrega, e que custos fáceis de esquecer entram na conta?
2. Num banco gerenciado, o que continua sendo responsabilidade sua?
3. Um app de fotos guarda pouco e entrega muito. Qual linha da conta tende a pesar mais, e que peça ajuda?

<details><summary>Respostas</summary>

1. Custo por mês (preço por hora × cerca de 730 horas, por nó e por réplica), o que a mudança evita (por exemplo, a latência do catálogo medida antes e o alvo depois) e o que ela destrava. Na conta entram também o tráfego entre zonas, a transferência de saída, os logs e as horas do time para operar; os preços são conferidos na página oficial do provedor, não na memória da IA.
2. Quem tem acesso, a configuração (rede, senhas, permissões) e os dados: o que se guarda, por quanto tempo e quem vê. O provedor cuida da instalação, das atualizações e do hardware.
3. A transferência de saída (dados que saem para a internet). A CDN ajuda, entregando de perto e com custo de saída normalmente menor.
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

Use o desenho do seu projeto-espinha (ou da loja do aluno, o padrão do curso).

1. Ponha embaixo de cada peça a **categoria** (máquina, contêiner, função, banco gerenciado, cache, fila, armazenamento, CDN, balanceador, DNS).
2. Traduza para os serviços de **um** provedor, usando a tabela da aula.
3. Para cada serviço, escreva **como ele cobra** (por hora, por chamada, por GB guardado, por GB que sai).
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, uma estimativa mensal para a carga que você estimou no Módulo 5. Confira cada número na calculadora oficial de preços do provedor e anote onde a IA errou (preço antigo? linha esquecida?).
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
