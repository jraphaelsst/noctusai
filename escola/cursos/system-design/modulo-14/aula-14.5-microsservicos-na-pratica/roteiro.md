# Aula 14.5 — Microsserviços na prática: gateway, descoberta, comunicação

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Duração-alvo | ~11,1 min de narração (≈ 1.938 palavras a ~175 palavras/min, das quais 925 na seção "Aprofundando" e 247 na seção "Com a IA"), sem teto de tempo, mais as pausas de interação |
| Objetivo | Ao final, o aluno monta as peças que todo desenho de microsserviços tem (gateway, descoberta de serviços, comunicação síncrona e assíncrona) e faz o inventário de custo de cada peça antes de decidir separar um serviço. |
| Pré-requisito | Aula 9.4 (monólito modular primeiro) · Módulo 10 (contextos) · Aulas 7.4 (retry e circuit breaker), 7.5 (idempotência) e 6.8 (fila e worker) · Aulas 14.1 a 14.4 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V01` [04:01–05:01] (gateway como porteiro que sabe o endereço de cada serviço) · E1, vídeo `E1:V44` [04:01–06:31] (banco próprio, escala e times independentes; a lista do que um microsserviço exige: comunicação, pipelines, versionamento, monitoramento, rastreio, logs, mensageria, time de operação) · E1, vídeo `E1:V17` [15:01–16:00] (gateway com roteamento, autenticação centralizada e limite de taxa) · S3 L05 0:47:30–0:53:30 (insights I2-34 a I2-40) · Netflix OSS (Zuul e Eureka, repositórios e blog de tecnologia públicos) · Uber Engineering, "Introducing Domain-Oriented Microservice Architecture" (2020) · Newman, *Building Microservices*, 2ª ed. (2021) · Google SRE Book, cap. 3 e 22 (disponibilidade em série; sobrecarga e amplificação de retry) · checagem de fatos 2026-12-15: Uber, "Introducing Domain-Oriented Microservice Architecture", 23/7/2020, https://www.uber.com/blog/microservice-architecture/ ("around 2,200 critical microservices"; gateway como ponto de entrada único de um domínio) · Netflix OSS: repositórios públicos https://github.com/Netflix/eureka (criado em 26/7/2012) e https://github.com/Netflix/zuul (criado em 13/3/2013), datas lidas pela API do GitHub; o blog da Netflix recusou a leitura automática; todos lido 2026-12-15 |
| Aplicação de referência | Netflix (gateway e descoberta) · Uber (serviços agrupados por domínio), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): disponibilidade em cadeia se multiplica (5 × 99,9% ≈ 99,5%); amplificação de retry (3 × 3 × 3 = 27); bloco novo "Com a IA" (monólito distribuído); teste 2 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 15 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A6 (orçamento de tempo na cadeia e as contas com outros números, gateway na prática com tabela de rotas e 429, descoberta por DNS interno e verificação de saúde, inventário de custo com números, achar o monólito distribuído pelas permissões de escrita, datas dos casos Netflix e Uber); ponteiros no teste; narração inalterada · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o **Cliente** do app ligado por linhas diretas a seis tiles **Servidor (API)**, cada um com um rótulo: "pedidos", "pagamento", "catálogo", "entrega", "avaliações", "usuários". O Cliente segura seis chaves e uma lista de seis endereços, na cor de alerta.

**NARRAÇÃO:**
Na aula nove ponto quatro, a recomendação foi começar pelo monólito modular. Mas digamos que o seu sistema cresceu, os times cresceram, e separar alguns serviços se pagou.
Agora o app no celular precisa conhecer seis endereços, se autenticar seis vezes e lidar com seis jeitos de errar?
Não. Todo desenho de microsserviços tem três peças que resolvem isso.

### 2. Peça um: o gateway (≈ 1 min)

**TELA:** um portão entra entre o Cliente e os seis serviços: a peça **Gateway** (variante do Servidor (API), mesma cor, com um portão no glifo). O Cliente agora tem uma linha só. Dentro do Gateway, quatro funções acendem uma por vez: "roteia", "confere o token", "limita a taxa", "termina o TLS".

**NARRAÇÃO:**
A primeira é o **gateway de API**: o porteiro. O cliente conhece um endereço só, e o gateway sabe para onde mandar cada pedido. Pedido de catálogo vai para o catálogo. Pedido de pagamento vai para o pagamento.
Por ser a única porta, o gateway concentra o que todos precisam: confere o token de login uma vez, aplica o **limite de taxa** para que ninguém abuse, e termina a conexão cifrada.
A Netflix popularizou esse desenho e abriu o código do gateway que usava.
Um cuidado: o gateway deve rotear e proteger, não carregar regra de negócio. Regra no gateway vira um monólito escondido na porta. E cada serviço continua conferindo se aquele usuário pode mexer naquele recurso.

### 3. Peça dois: a descoberta de serviços (≈ 50 s)

**TELA:** uma lista telefônica com o título **registro de serviços**. Cópias do serviço "pagamento" entram e saem (auto-scaling) e, a cada mudança, a lista atualiza os endereços. O Gateway consulta a lista antes de repassar.

**NARRAÇÃO:**
A segunda peça resolve um problema que a aula de auto-scaling criou: as cópias dos serviços nascem e morrem o tempo todo, e cada uma tem um endereço diferente.
A **descoberta de serviços** é uma lista telefônica viva. Cada cópia se registra quando liga e sai quando desliga. Quem precisa chamar o pagamento pergunta à lista, ou a um balanceador que já faz isso por ele.
A Netflix também abriu o código do registro que criou. Hoje, as plataformas de contêiner e os provedores de nuvem costumam entregar isso pronto, com nomes de DNS internos.

### 4. Peça três: como os serviços conversam (≈ 1 min 40 s)

**TELA:** dois modelos sobre as mesmas peças. À esquerda, "síncrono": pedidos → pagamento → antifraude, com um relógio somando a latência de cada salto e um ✗ "timeout" que se espalha para trás. À direita, "assíncrono": pedidos publica "pedido feito" numa **Fila**, e entrega, e-mail e relatórios consomem cada um no seu ritmo, com o selo "consumidor idempotente". Depois, duas contas sobre a cadeia síncrona: "5 serviços × 99,9% = 99,5% ≈ 3,6 h fora do ar por mês (em vez de ~44 min)" e "3 camadas × 3 tentativas = 27 chamadas no último serviço", esta em alerta (valores de exemplo).

**NARRAÇÃO:**
A terceira peça é a conversa entre serviços, e ela tem dois jeitos.
**Síncrono**: um serviço chama o outro e espera a resposta, por HTTP ou gRPC. É simples de entender. Mas a latência de cada salto se soma, e quando um cai, quem espera por ele também sofre. Toda chamada síncrona precisa de tempo limite, retry com cuidado e disjuntor, como no módulo sete.
E faça duas contas antes de desenhar uma cadeia síncrona. A primeira: as disponibilidades se **multiplicam**. Cinco serviços em fila, cada um com noventa e nove vírgula nove por cento, entregam juntos uns noventa e nove vírgula cinco. São cerca de três horas e meia fora do ar por mês, em vez de uns quarenta minutos.
A segunda: as novas tentativas também se multiplicam, a conta dos vinte e sete da aula seis ponto nove, justo quando o serviço do fim está sofrendo. Tente de novo numa camada só.
**Assíncrono**: um serviço publica um evento ou uma mensagem numa fila, e os interessados consomem quando puderem. Quem publica não espera e não sabe quem consome. Em troca, o resultado chega depois, e o consumidor precisa ser idempotente, porque a mensagem pode chegar duas vezes.
A regra prática: **se você precisa da resposta para continuar, síncrono. Se está avisando um fato a quem quiser reagir, assíncrono.**

### 5. O que você abre mão: o inventário de custo (≈ 1 min)

**TELA:** o desenho completo vira uma lista de compras, um item por vez, cada um com uma etiqueta de custo: "gateway", "registro de serviços", "fila", "um pipeline de deploy por serviço", "um banco por serviço", "versionamento de contratos", "rastreio entre serviços", "logs centralizados", "um time responsável por serviço". No fim, o total aparece com o halo de alerta.

**NARRAÇÃO:**
Agora o lado honesto. Cada peça dessas é algo para instalar, pagar, monitorar e manter acordado de madrugada.
E a lista não para no gateway. Cada serviço precisa do próprio pipeline de deploy, do próprio banco, de contratos versionados, de rastreio que siga um pedido entre serviços e de logs reunidos num lugar só. E, principalmente, de um time que seja dono dele.
Por isso, antes de separar um serviço, faça esse inventário. Se a separação não paga cada linha, ela não se paga.

### 6. Da prática (≈ 1 min)

**TELA:** o desenho da venda de ingressos com um Gateway e cinco serviços. Os cinco serviços se juntam como módulos dentro de um retângulo único com o rótulo **um deploy**; só a **Busca** fica separada, com o rótulo "outro tipo de armazenamento". Ao lado, um cartão: "microsserviço = deploy e dono independentes".

**NARRAÇÃO:**
Pense no gateway como esse porteiro que conhece o endereço de cada serviço. E faça, sem rodeios, a lista de tudo o que um microsserviço exige, da mensageria ao time de operação. É dessa lista que sai o nosso inventário.
Num dos casos dele, a venda de ingressos, o desenho já começa com microsserviços e gateway, como se fossem obrigatórios. Aqui fazemos diferente. Numa entrevista ou num projeto real, apresente os serviços como módulos de um deploy, e diga qual separação tem motivo de verdade. No caso dos ingressos, é a busca, que pede outro tipo de armazenamento.
E guarde a definição: **microsserviço é deploy e dono independentes, não quantidade de caixas.** A Uber chegou a mais de dois mil serviços e, em dois mil e vinte, contou publicamente que passou a agrupá-los por domínio, com um gateway por grupo. É o módulo dez voltando, em escala.

### 7. Aprofundando (≈ 5 min 15 s)

**TELA:** o desenho de microsserviços da seção 2 volta: gateway, descoberta de serviços e a cadeia de chamadas. Seis etiquetas se acendem: "A1 orçamento de tempo", "A2 o gateway", "A3 a lista telefônica", "A4 inventário de custo", "A5 monólito distribuído", "A6 casos".

**NARRAÇÃO:**
Até aqui, o básico: as peças que microsserviços pedem e a conta que elas cobram. Agora, cada peça na prática, as contas com números, e como reconhecer quando a separação deu errado.

#### A1 — O orçamento de tempo de uma cadeia síncrona

**TELA:** uma barra horizontal "2.000 ms" (limite total do gateway). O gateway chama pedidos: "pedidos gasta 100 ms" consome um pedaço da barra. Pedidos chama pagamento: o pedaço que sobra, menos uma folga para pedidos responder, fica rotulado "≈ 1.600 ms: o limite de pagamento". Ao lado, a versão errada: cada serviço com um limite fixo "2 s"; o cliente desiste em 2 s, e a cadeia continua trabalhando, com o rótulo "para ninguém".

**NARRAÇÃO:**
O gateway tem um tempo limite total para responder ao cliente. Por exemplo, dois segundos.
Cada salto da cadeia gasta uma parte. E o tempo limite de cada chamada tem de caber **no que sobrou**.
Exemplo: o gateway chama pedidos, com dois mil milissegundos no total. Pedidos gasta cem e chama pagamento. Pagamento só pode ter o que sobra, menos a folga para pedidos responder. Algo como mil e seiscentos milissegundos. Não "os dois segundos de sempre".
Se cada serviço usa um tempo limite fixo de dois segundos, o cliente já desistiu, e a cadeia continua trabalhando para ninguém.

**TELA:** um cabeçalho viajando com cada chamada: "responder até: 14:00:02.000" (valor de exemplo). Um serviço que recebe a chamada com pouco tempo restante recusa começar um trabalho longo. Nota: "tempo limite a partir do p99: aula 7.4, A1". Depois, as duas contas da seção 4, para refazer: `0,999⁶ ≈ 0,994 → ≈ 4 h 22 min fora por mês de 730 h` e `retry em todas as camadas: 2 tentativas ^ 4 camadas = 2⁴ = 16 chamadas`.

**NARRAÇÃO:**
A prática é **passar o prazo adiante**. Cada chamada leva, num cabeçalho, até quando a resposta ainda serve. E quem recebe não começa um trabalho que não termina a tempo. Como escolher cada tempo limite a partir do p noventa e nove, você viu na aula sete ponto quatro.
E refaça as duas contas da seção quatro com os números na tela.
A disponibilidade da cadeia é o produto das disponibilidades. Seis serviços a noventa e nove vírgula nove dão uns noventa e nove vírgula quatro. Cerca de quatro horas e vinte e dois minutos fora, por mês.
E as chamadas que chegam no último serviço, quando todas as camadas repetem: tentativas, elevado ao número de camadas. Duas tentativas, em quatro camadas: dezesseis chamadas.

#### A2 — O gateway, na prática

**TELA:** a tabela de rotas do gateway, montando-se linha a linha (valores de exemplo):

| Rota | Vai para | Regra |
|---|---|---|
| `/catalogo/*` | serviço catálogo | sem login; limite 300 pedidos/min por endereço |
| `/pedidos/*` | serviço pedidos | token obrigatório; limite 60 pedidos/min por usuário |
| `/pagamentos/*` | serviço pagamento | token obrigatório; limite 10 pedidos/min por usuário |

Depois, um cliente passa do limite e recebe `429` com o cabeçalho `Retry-After: 30`.

**NARRAÇÃO:**
A configuração de um gateway é, no essencial, uma tabela de rotas, mais algumas regras para todas elas.
Cada linha diz: esta rota vai para este serviço, com esta regra. O catálogo, sem login, com um limite por endereço. Pedidos e pagamentos, com token obrigatório e limites por usuário. O de pagamento, bem mais apertado.
Quando alguém passa do limite, o gateway responde quatrocentos e vinte e nove: muitos pedidos. De preferência com um cabeçalho que diz em quantos segundos tentar de novo. A aula sete ponto quatro mostrou o lado de quem recebe essa resposta.

**TELA:** duas regras tentam entrar na tabela do gateway e são devolvidas com ✗: "pedido acima de R$ 500 exige análise" e "cliente bloqueado não compra"; as duas vão parar dentro do serviço dono delas. Depois, uma chamada com token válido passa pelo gateway e chega ao serviço pedidos, que ainda confere "este usuário pode mexer neste pedido?" (módulo 4).

**NARRAÇÃO:**
E o que **não** vai no gateway? "Pedido acima de quinhentos reais exige análise." "Cliente bloqueado não compra." Isso é regra de negócio. Mora no serviço dono dela.
E mais um cuidado: o gateway conferir o token não dispensa o serviço de conferir se **aquele** usuário pode mexer **naquele** pedido. É a autorização por recurso, do módulo quatro.

#### A3 — A descoberta de serviços, na prática

**TELA:** um nome de DNS interno se monta: `pagamento.loja.svc.cluster.local`, com as partes rotuladas "serviço", "espaço", "resto fixo do Kubernetes". Atrás do nome, três cópias vivas recebem chamadas repartidas. Nota: "AWS ECS: Service Connect, Cloud Map". Depois, a plataforma chama `/saude` em cada cópia; uma responde mal e sai da lista, acinzentada, até se recuperar. Por fim, duas versões da rota de saúde: "processo ligado ✓" (riscada) e "consegue atender, inclusive alcança o banco ✓" (em tinta).

**NARRAÇÃO:**
Na maioria das plataformas de hoje, a lista telefônica dos serviços é um **nome de DNS interno**.
No Kubernetes, por exemplo, um serviço chamado "pagamento", no espaço "loja", responde por um nome que junta os dois. E a plataforma reparte as chamadas entre as cópias vivas. Na AWS, o ECS tem recursos equivalentes.
O que mantém a lista viva é a **verificação de saúde**. A plataforma chama, de tempos em tempos, uma rota de saúde em cada cópia. A cópia que não responde bem sai da lista até se recuperar.
Por isso a rota de saúde deve dizer se a cópia consegue atender, inclusive se alcança o banco. E não só "o processo está ligado".

#### A4 — O inventário de custo, com números

**TELA:** a tabela do inventário para separar o serviço "avaliações" de um monólito, por mês (valores de exemplo), linha a linha:

| Linha | Custo |
|---|---|
| contêiner com 2 cópias (14.1: US$ 0,05/h × 730 × 2) | US$ 73 |
| banco próprio gerenciado (pequeno, com réplica) | US$ 120 |
| pipeline de deploy, logs e rastreio do serviço novo | US$ 40 |
| fila ou eventos para receber "pedido entregue" | US$ 10 |
| horas de gente: plantão, versões de contrato, deploys separados | 10 h de engenharia |

No fim, o total: "≈ US$ 243/mês + 10 h de gente, todo mês".

**NARRAÇÃO:**
O inventário de custo, com números. Exemplo: separar o serviço de avaliações de um monólito.
O contêiner com duas cópias, pela conta da aula catorze ponto um: setenta e três dólares por mês. Um banco próprio, pequeno, com réplica: cento e vinte. Pipeline de deploy, logs e rastreio do serviço novo: quarenta. Uma fila para receber "pedido entregue": dez.
E a linha que todo mundo esquece: horas de gente. Plantão, versões de contrato, deploys separados. Umas dez horas de engenharia.
Total: cerca de duzentos e quarenta e três dólares por mês, mais dez horas de gente. Todo mês.

**TELA:** uma balança. De um lado, o total do inventário. Do outro, possíveis ganhos: "time próprio que hoje espera o deploy dos outros toda semana" e "carga que pede outro tipo de armazenamento" (a balança pende a favor da separação); depois, "fica mais organizado" sozinho (a balança não se mexe), e um cartão "módulo bem separado dentro do monólito (aula 9.4)".

**NARRAÇÃO:**
A pergunta da seção cinco é: o que a separação **paga** em troca?
Se avaliações têm um time próprio que hoje espera o deploy dos outros toda semana, ou uma carga que precisa de outro tipo de armazenamento, talvez pague.
Se a resposta é "fica mais organizado", um módulo bem separado dentro do monólito, como na aula nove ponto quatro, organiza sem a conta.

#### A5 — Como achar um monólito distribuído

**TELA:** a consulta:
```sql
SELECT grantee, table_name, privilege_type
FROM information_schema.role_table_grants
WHERE privilege_type IN ('INSERT','UPDATE','DELETE')
ORDER BY table_name, grantee;
```
O resultado, agrupado por tabela: `pedidos` aparece com dois usuários, `svc_pedidos` e `svc_entrega`, e ganha o halo de alerta. Depois, a correção: `pedidos` fica só com `svc_pedidos`; `svc_entrega` manda uma seta "pede a mudança (chamada ou evento)" ao dono, ou lê "uma cópia publicada pelo dono".

**NARRAÇÃO:**
O sinal mais concreto de um monólito distribuído é: **dois serviços escrevendo nas mesmas tabelas**.
Para enxergar isso, dê a cada serviço o **próprio usuário de banco**. Depois, pergunte ao banco quem pode escrever onde. No Postgres, a consulta da tela lista, para cada tabela, quais usuários podem inserir, alterar e apagar.
Leia por tabela. Se a tabela de pedidos aparece com dois usuários diferentes, o de pedidos e o de entrega, dois serviços escrevem nela. E uma mudança na tabela obriga os dois a mudar juntos.
Outros sinais: um serviço que não sobe sem o outro. E deploys que precisam sair sempre juntos.
A correção é dar à tabela um dono só. Os outros pedem a mudança ao dono, por chamada ou evento, ou leem uma cópia publicada por ele.

#### A6 — Os casos da aula, com datas

**TELA:** uma linha do tempo. "2012: Netflix abre o código do Eureka (registro de serviços)" · "2013: Netflix abre o código do Zuul (gateway)", sob o rótulo "Netflix OSS". "Julho de 2020: Uber publica 'Introducing Domain-Oriented Microservice Architecture' · ~2.200 microsserviços críticos, agrupados por domínio, cada grupo atrás de um gateway próprio". No fim, a frase: "peças feitas para centenas de serviços e de times".

**NARRAÇÃO:**
Os casos da aula, com datas.
A Netflix abriu o código do seu registro de serviços, o Eureka, em dois mil e doze. E do seu gateway, o Zuul, em dois mil e treze.
A Uber publicou, em julho de dois mil e vinte, um texto contando que tinha cerca de dois mil e duzentos microsserviços críticos. E que passou a agrupá-los por domínio, cada grupo atrás de um gateway próprio.
O sentido dos dois casos é o mesmo da aula. Essas peças nasceram para resolver problemas de empresas com centenas de serviços e de times. O desenho que elas pedem só se paga com problemas desse tamanho.

### 8. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (o assistente de exemplo do curso; vale qualquer um), com o selo "a IA executa, você julga". O pedido: "Meu app de celular fala com seis serviços. Que peças um desenho de microsserviços precisa, e como os serviços devem conversar?" A resposta (exemplo plausível): "gateway de API (um endereço, token, limite de taxa); descoberta de serviços (DNS interno); chamadas HTTP síncronas entre todos, que é mais simples; e a regra 'pedido acima de R$ 500 exige análise' no gateway, para valer para todos." Cartão "confira": "gateway ✓" · "descoberta ✓" · "síncrono para tudo ✗ → avisar um fato: assíncrono (§4)" · "regra de negócio no gateway ✗ (§2)".

**NARRAÇÃO:**
Agora, a aula inteira com um assistente de IA. No curso, o Claude Code serve de exemplo; vale qualquer um. A regra não muda: a IA executa, você julga.
Primeiro, o básico. Peça as peças de que o app precisa e como os serviços devem conversar.
A resposta acerta as duas primeiras peças: o gateway, com um endereço só, o token e o limite de taxa; e a descoberta, por DNS interno.
Confira a terceira. "Use chamadas síncronas entre todos, é mais simples." A regra é outra: se você precisa da resposta para continuar, síncrono; se está avisando um fato, assíncrono.
E repare na regra de negócio que ela pôs no gateway. Regra no gateway vira um monólito escondido na porta.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Revise este desenho como um arquiteto cético: gateway → pedidos → pagamento → antifraude, tudo síncrono, 3 tentativas em cada camada. Avalie também separar o serviço de avaliações." A resposta propõe separar ainda avaliações, notificações e catálogo. Marcas se acendem: "separar mais do que a carga pede? → inventário de custo: ≈ US$ 243 por mês + 10 h de gente, por serviço (A4)"; "cadeia síncrona sem tempo limite ✗ → orçamento de tempo, prazo passado adiante (A1)"; "retry em todas as camadas ✗ → 3 × 3 × 3 = 27 chamadas no antifraude (§4)"; "pedidos e entrega gravando a tabela de pedidos ✗ → monólito distribuído (A5)".

**NARRAÇÃO:**
Agora, aprofundando. Peça uma revisão do desenho de serviços, como um arquiteto cético. Muitas vezes ela vai propor separar mais do que a carga pede, então confira o inventário de custo, com a conta da A4: o que a separação paga em troca?
E procure três erros que aparecem muito em código gerado.
A cadeia de chamadas síncronas sem tempo limite. Cada salto tem de caber no que sobrou do prazo, como na A1.
O retry repetido em todas as camadas. Três tentativas em três camadas são vinte e sete chamadas no último serviço.
E dois serviços lendo e gravando as mesmas tabelas. Isso não é microsserviço. É um monólito distribuído, com os custos dos dois. A consulta de permissões da A5 mostra quem escreve onde.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: todo desenho de microsserviços tem um porteiro, uma lista telefônica e uma regra de conversa. E cada peça tem um custo que a separação precisa pagar.
Com isso fecha o módulo catorze. No próximo, juntamos tudo em projetos de ponta a ponta.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Que três problemas o gateway resolve para o cliente, e o que ele não deveria fazer? (→ §2, A2)
2. O checkout chama, em cadeia e de forma síncrona, quatro serviços, cada um com 99,9% de disponibilidade, e cada camada tenta de novo três vezes. Qual a disponibilidade esperada do checkout, o que acontece com o último serviço quando ele fica lento, e o que você muda? (→ §4, A1)
3. O serviço de pedidos precisa saber se o pagamento foi aprovado antes de confirmar. E precisa avisar a entrega, o e-mail e os relatórios. Qual conversa usar em cada caso? (→ §4)

<details><summary>Respostas</summary>

1. Um endereço só (roteamento), autenticação centralizada e limite de taxa (além de terminar o TLS). Ele não deveria carregar regra de negócio, e não substitui a checagem de autorização de cada serviço (§2; exemplos em A2).
2. Cerca de 99,6% (0,999⁴ ≈ 0,996): as disponibilidades em cadeia se multiplicam, quase 3 horas fora do ar por mês. Quando o último fica lento, as novas tentativas se multiplicam (até 3 × 3 × 3 = 27 chamadas por pedido) e pioram a queda. Mudanças: tempo limite em cada chamada, retry numa camada só, disjuntor; e tirar da cadeia síncrona o que só avisa um fato (entrega, e-mail), passando a assíncrono com consumidor idempotente (§4; o orçamento de tempo em A1).
3. Pagamento: síncrono, porque a resposta é necessária para continuar. Entrega, e-mail e relatórios: assíncrono, publicando "pedido feito" para quem quiser reagir, com consumidores idempotentes (§4).
</details>

---

## Exercício (≈ 60 min, fora do vídeo) · projeto-espinha

Este exercício fecha o Módulo 14 no seu **projeto-espinha**. Capacidade nova: **o desenho traduzido em serviços de nuvem, com custo, auto-scaling e segurança de infraestrutura**. Use o seu projeto ou, se não tiver um, o padrão do curso: **a loja do aluno**. É um plano no papel: uma loja pequena não ganha microsserviço só porque o módulo ensinou.

1. Traduza o desenho do projeto em serviços de **um** provedor (aula 14.1) e escreva como cada um cobra.
2. Faça a **estimativa mensal de custo** para a carga do Módulo 5, com o fator de pico. Conferida na calculadora oficial.
3. Escreva a configuração de **escala**: mínimo, máximo, métrica-alvo e a regra para o pico conhecido (aula 14.2). Marque o que vira função (aula 14.3).
4. Desenhe a **segurança**: o que é público, as regras de acesso, onde ficam os segredos, o que é cifrado e o inventário de cópias de um dado pessoal (aula 14.4).
5. Faça o **inventário de custo** da aula (modelo com números em A4 da seção "Aprofundando"): algum módulo do seu projeto pagaria todas as linhas de virar serviço separado? Se não, registre "fica módulo" e o motivo. Se sim, desenhe o gateway e diga qual conversa (síncrona ou assíncrona) liga ele aos outros.
6. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para revisar o plano como um arquiteto cético, procurando custo esquecido, porta aberta e ponto único de falha. Antes de aceitar cada crítica, explique você mesmo por que ela procede.
7. Feche com **uma frase de decisão e um número** no diário de arquitetura do projeto (ex.: "a loja roda com mínimo de 2 contêineres e custa cerca de R$ X por mês; nenhum módulo vira serviço, porque nenhum paga o inventário abaixo de N pedidos por segundo").

## Frase-resumo

> **Todo desenho de microsserviços tem um porteiro, uma lista telefônica e uma regra de conversa. E cada peça tem um custo que a separação precisa pagar.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Gateway de API | porta única de entrada que roteia, autentica e limita a taxa antes dos serviços |
| Limite de taxa (*rate limit*) | quantos pedidos cada cliente pode fazer num intervalo |
| Descoberta de serviços | registro vivo de onde cada cópia de cada serviço está agora |
| Comunicação síncrona | chamar e esperar a resposta (HTTP, gRPC) |
| Comunicação assíncrona | publicar uma mensagem ou evento para ser consumido depois |
| gRPC | protocolo de chamada entre serviços, com contrato definido e formato binário |
| Rastreio distribuído (*tracing*) | seguir um mesmo pedido por todos os serviços que ele atravessa |
| Microsserviço | serviço com deploy e dono independentes |
| Inventário de custo | a lista de tudo que um serviço separado exige, com o custo de cada item |
| Disponibilidade em cadeia | numa cadeia síncrona, as disponibilidades se multiplicam: 5 × 99,9% ≈ 99,5% |
| Amplificação de retry | novas tentativas em várias camadas se multiplicam (3 camadas × 3 tentativas = 27 chamadas) |
| Monólito distribuído | serviços separados que dividem tabelas ou só funcionam juntos; tem os custos dos dois mundos |
| Orçamento de tempo (prazo propagado) | o tempo que resta para responder ao cliente, passado adiante em cada chamada; nenhum salto usa mais do que sobrou (A1) |
| Verificação de saúde | chamada periódica a cada cópia; quem não responde bem sai da lista da descoberta (A3) |
| 429 (muitos pedidos) | resposta do gateway a quem passou do limite de taxa, de preferência com `Retry-After` (A2) |
