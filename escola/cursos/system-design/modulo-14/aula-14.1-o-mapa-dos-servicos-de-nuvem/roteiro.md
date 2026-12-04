# Aula 14.1 — O mapa dos serviços de nuvem

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Duração-alvo | ~3,5 min de narração (≈ 615 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno traduz as caixinhas do desenho em serviços reais de nuvem (computação, banco, cache, fila, armazenamento, balanceador, CDN, DNS), conceito primeiro, com a equivalência entre AWS, GCP e Azure; sabe como cada um cobra e o que "gerenciado" troca por controle. |
| Pré-requisito | Módulos 6 (desempenho: balanceador, cache, CDN, fila) e 9 (evolução) · Aula 5.5 (estimativas) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `FfigYiI2fKc` [19:31–21:00] (equivalências de banco, cache e fila na AWS; começar pela AWS; provisionar num projeto de brinquedo; arquitetar com experiência, não com o que ouviu falar) · Renato Augusto, YouTube `JBivKeZVex0` [47:01–48:00] (armazenamento que "escala até o limite do cartão"; banco gerenciado pago pelo uso) · S3 L04 50:30–56:00 (insights I1-90, I1-91) · docs oficiais de preços e de produtos da AWS, do Google Cloud e do Azure (nomes dos serviços em 2026-12; conferir antes da produção) · modelo de responsabilidade compartilhada (docs da AWS) |
| Aplicação de referência | o desenho do clone traduzido em serviços de nuvem, real (clone) (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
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
| Cache | ElastiCache | Memorystore | Cache for Redis |
| Fila | SQS | Pub/Sub | Service Bus |
| Armazenamento de arquivos | S3 | Cloud Storage | Blob Storage |
| CDN | CloudFront | Cloud CDN | Front Door |
| Balanceador | ELB | Cloud Load Balancing | Load Balancer |
| DNS | Route 53 | Cloud DNS | Azure DNS |

**NARRAÇÃO:**
Agora o clone. O servidor da API vira um contêiner gerenciado, duas cópias atrás de um balanceador. O banco vira um Postgres gerenciado. O cache, um Redis gerenciado. A fila, uma fila gerenciada, e o worker que a consome é mais um contêiner. As fotos vão para o armazenamento de objetos, servido por uma CDN.
Repare que o desenho não mudou. Só ganhou etiquetas.
Neste curso, as etiquetas padrão são as da AWS, porque é o provedor que você mais vai encontrar nas vagas do mercado brasileiro. A tabela mostra o equivalente no Google Cloud e no Azure. **Quem entende a categoria troca de provedor lendo uma tabela.**

### 4. Como a nuvem cobra (≈ 1 min)

**TELA:** quatro cartões com um medidor cada: "por hora ligada" (máquina, contêiner, banco), "por requisição e milissegundo" (função), "por GB guardado por mês" (armazenamento), "por GB que sai" (transferência para a internet). O último ganha o halo de alerta. Embaixo: "valores de exemplo; consulte a calculadora de preços do provedor".

**NARRAÇÃO:**
Saber o serviço é metade. A outra metade é saber **como ele cobra**, porque o custo entra no desenho como qualquer requisito.
Máquinas, contêineres e bancos cobram por hora ligada, usando ou não. Funções cobram por chamada e por tempo de execução. Armazenamento cobra por gigabyte guardado por mês.
E existe a cobrança que mais surpreende: a **transferência de saída**, o dado que sai da nuvem para a internet. Um app de vídeo ou de fotos paga mais por entregar arquivos do que por guardá-los. É um dos motivos da CDN.
Por isso, nuvem não é sempre mais barata. Ela é barata para começar e para variar. Para uma carga grande e constante, faça a conta.
E some um custo que não aparece na fatura: as horas do seu time operando tudo o que não é gerenciado.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma corrente fina ligando o desenho do clone a um tile genérico com o rótulo "provedor", com o rótulo **dependência do fornecedor**. Ao lado, três cartões com ✓: "Postgres", "Redis", "API de armazenamento de objetos compatível", com o rótulo "padrões que saem com você".

**NARRAÇÃO:**
O custo é a **dependência do fornecedor**. Quanto mais você usa recursos exclusivos de um provedor, mais caro fica sair dele.
Uma defesa barata é preferir padrões abertos quando eles resolvem: Postgres, Redis, a interface de armazenamento de objetos que vários provedores imitam. A porta da aula dez ponto cinco entra só onde a troca é provável.

### 6. Da prática (≈ 50 s)

**TELA:** um tile genérico de pessoa diante de uma conta de nuvem de brinquedo. Peças vão sendo criadas: banco, fila, cache, armazenamento. No canto, um cartão "alerta de orçamento: R$ 50 (valor de exemplo)" acende quando a barra de gasto passa da metade.

**NARRAÇÃO:**
O conselho do Renato Augusto para quem quer arquitetar na nuvem: comece pela AWS, que tem mais mercado, e crie de verdade as peças num projeto seu. Suba um banco, brinque com uma fila, ponha um cache na frente de um código lento, guarde arquivos num balde. Quem nunca provisionou arquiteta com base no que ouviu falar, e isso é perigoso. A camada gratuita ajuda, mas as regras dela mudam: confira a atual.
Ele também gosta de dizer que o armazenamento de arquivos escala até o limite do seu cartão de crédito. A frase é boa e tem uma lição escondida: escala, e a conta escala junto. **Antes de criar o primeiro recurso, crie um alerta de orçamento.**

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: desenhe com conceitos, traduza com uma tabela e saiba como cada peça cobra.
Na próxima aula: como pagar pelo pico só enquanto ele dura.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que começar pelo conceito (banco, fila, cache) e não pela lista de serviços do provedor?
2. Num banco gerenciado, o que continua sendo responsabilidade sua?
3. Um app de fotos guarda pouco e entrega muito. Qual linha da conta tende a pesar mais, e que peça ajuda?

<details><summary>Respostas</summary>

1. Porque o desenho é o mesmo em qualquer provedor; o serviço é só a etiqueta. Quem entende a categoria troca de provedor lendo uma tabela de equivalência.
2. Quem tem acesso, a configuração (rede, senhas, permissões) e os dados: o que se guarda, por quanto tempo e quem vê. O provedor cuida da instalação, das atualizações e do hardware.
3. A transferência de saída (dados que saem para a internet). A CDN ajuda, entregando de perto e com custo de saída normalmente menor.
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

Use o desenho do seu projeto-espinha (ou da loja do aluno, o padrão do curso).

1. Ponha embaixo de cada peça a **categoria** (máquina, contêiner, função, banco gerenciado, cache, fila, armazenamento, CDN, balanceador, DNS).
2. Traduza para os serviços de **um** provedor, usando a tabela da aula.
3. Para cada serviço, escreva **como ele cobra** (por hora, por chamada, por GB guardado, por GB que sai).
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, uma estimativa mensal para a carga que você estimou no Módulo 5. Confira cada número na calculadora oficial de preços do provedor e anote onde a IA errou.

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
