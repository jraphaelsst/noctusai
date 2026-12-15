# Aula 14.5 — Microsserviços na prática: gateway, descoberta, comunicação

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Duração-alvo | ~4,8 min de narração (≈ 841 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno monta as peças que todo desenho de microsserviços tem (gateway, descoberta de serviços, comunicação síncrona e assíncrona) e faz o inventário de custo de cada peça antes de decidir separar um serviço. |
| Pré-requisito | Aula 9.4 (monólito modular primeiro) · Módulo 10 (contextos) · Aulas 7.4 (retry e circuit breaker), 7.5 (idempotência) e 6.8 (fila e worker) · Aulas 14.1 a 14.4 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V01` [04:01–05:01] (gateway como porteiro que sabe o endereço de cada serviço) · E1, vídeo `E1:V44` [04:01–06:31] (banco próprio, escala e times independentes; a lista do que um microsserviço exige: comunicação, pipelines, versionamento, monitoramento, rastreio, logs, mensageria, time de operação) · E1, vídeo `E1:V17` [15:01–16:00] (gateway com roteamento, autenticação centralizada e limite de taxa) · S3 L05 0:47:30–0:53:30 (insights I2-34 a I2-40) · Netflix OSS (Zuul e Eureka, repositórios e blog de tecnologia públicos) · Uber Engineering, "Introducing Domain-Oriented Microservice Architecture" (2020) · Newman, *Building Microservices*, 2ª ed. (2021) · Google SRE Book, cap. 3 e 22 (disponibilidade em série; sobrecarga e amplificação de retry) |
| Aplicação de referência | Netflix (gateway e descoberta) · Uber (serviços agrupados por domínio), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (15 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): disponibilidade em cadeia se multiplica (5 × 99,9% ≈ 99,5%); amplificação de retry (3 × 3 × 3 = 27); bloco novo "Com a IA" (monólito distribuído); teste 2 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 15 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A6 (orçamento de tempo na cadeia e as contas com outros números, gateway na prática com tabela de rotas e 429, descoberta por DNS interno e verificação de saúde, inventário de custo com números, achar o monólito distribuído pelas permissões de escrita, datas dos casos Netflix e Uber); ponteiros no teste; narração inalterada |
| Produção (vídeo) | não produzida |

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

### 7. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA": "revise este desenho de serviços como um arquiteto cético". Ao lado, um cartão "confira", com três itens: "cadeia síncrona sem tempo limite? ✗" · "retry em todas as camadas? ✗" · "dois serviços gravando nas mesmas tabelas? ✗ (monólito distribuído)".

**NARRAÇÃO:**
Com a IA, peça uma revisão do desenho de serviços. Muitas vezes ela vai propor separar mais do que a carga pede, então confira o inventário de custo. E procure três erros que aparecem muito em código gerado: a cadeia de chamadas síncronas sem tempo limite; o retry repetido em todas as camadas; e dois serviços lendo e gravando as mesmas tabelas. Isso não é microsserviço. É um monólito distribuído, com os custos dos dois.

### 8. Fechamento (≈ 15 s)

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
5. Faça o **inventário de custo** da aula (modelo com números em A4 do "Para aprofundar"): algum módulo do seu projeto pagaria todas as linhas de virar serviço separado? Se não, registre "fica módulo" e o motivo. Se sim, desenhe o gateway e diga qual conversa (síncrona ou assíncrona) liga ele aos outros.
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

## Para aprofundar (leitura, fora do vídeo)

> Leitura para depois do vídeo. Cada item ensina algo que o teste, o exercício do projeto-espinha e o banco de perguntas podem cobrar.

**A1 · O orçamento de tempo de uma cadeia síncrona.** O gateway tem um tempo limite total para responder ao cliente, por exemplo 2 s. Cada salto da cadeia gasta uma parte, e o tempo limite de cada chamada tem de caber **no que sobrou**. Exemplo: o gateway chama pedidos (limite total 2.000 ms); pedidos gasta 100 ms e chama pagamento; pagamento só pode ter, no máximo, o que sobra menos a folga para pedidos responder: algo como 1.600 ms, e não "os 2 s de sempre". Se cada serviço usa um tempo limite fixo de 2 s, o cliente já desistiu e a cadeia continua trabalhando para ninguém. A prática é **passar o prazo adiante**: cada chamada leva no cabeçalho até quando a resposta ainda serve, e quem recebe não começa um trabalho que não termina a tempo. A escolha de cada tempo limite a partir do p99 está na aula 7.4 (A1).
As duas contas da §4, para refazer com outros números: disponibilidade da cadeia = produto das disponibilidades (0,999⁶ ≈ 0,994, ou seja, cerca de 4 h 22 min fora por mês de 730 h); chamadas no último serviço com retry em todas as camadas = tentativas ^ camadas (2 tentativas em 4 camadas = 2⁴ = 16).

**A2 · O gateway, na prática.** A configuração de um gateway é, no essencial, uma tabela de rotas e algumas regras para todas elas:

| Rota | Vai para | Regra |
|---|---|---|
| `/catalogo/*` | serviço catálogo | sem login; limite 300 pedidos/min por endereço |
| `/pedidos/*` | serviço pedidos | token obrigatório; limite 60 pedidos/min por usuário |
| `/pagamentos/*` | serviço pagamento | token obrigatório; limite 10 pedidos/min por usuário |

(valores de exemplo). Quando alguém passa do limite, o gateway responde **429** (muitos pedidos), de preferência com o cabeçalho `Retry-After`, que diz em quantos segundos tentar de novo (a aula 7.4 mostrou o lado de quem recebe o 429). O que **não** vai no gateway: "pedido acima de R$ 500 exige análise", "cliente bloqueado não compra". Isso é regra de negócio, mora no serviço dono dela. E o gateway conferir o token não dispensa o serviço de conferir se **aquele** usuário pode mexer **naquele** pedido (a autorização por recurso do módulo 4).

**A3 · A descoberta de serviços, na prática.** Na maioria das plataformas de hoje, a lista telefônica é um **nome de DNS interno**. No Kubernetes, por exemplo, um serviço chamado `pagamento` no espaço `loja` responde pelo nome `pagamento.loja.svc.cluster.local`, e a plataforma reparte as chamadas entre as cópias vivas. Na AWS, o ECS tem recursos equivalentes (Service Connect, Cloud Map). O que mantém a lista viva é a **verificação de saúde**: a plataforma chama, de tempos em tempos, uma rota como `/saude` em cada cópia; a cópia que não responde bem sai da lista até se recuperar. Por isso a rota de saúde deve dizer se a cópia consegue atender (inclusive se alcança o banco), e não só "o processo está ligado".

**A4 · O inventário de custo, com números.** Exemplo para separar o serviço "avaliações" de um monólito (valores de exemplo, por mês):

| Linha | Custo |
|---|---|
| contêiner com 2 cópias (14.1: US$ 0,05/h × 730 × 2) | US$ 73 |
| banco próprio gerenciado (pequeno, com réplica) | US$ 120 |
| pipeline de deploy, logs e rastreio do serviço novo | US$ 40 |
| fila ou eventos para receber "pedido entregue" | US$ 10 |
| horas de gente: plantão, versões de contrato, deploys separados | 10 h de engenharia |

Total: cerca de US$ 243 por mês mais 10 horas de gente, todo mês. A pergunta da §5 é: o que a separação **paga** em troca? Se avaliações têm um time próprio que hoje espera o deploy dos outros toda semana, ou uma carga que precisa de outro tipo de armazenamento, talvez pague. Se a resposta é "fica mais organizado", um módulo bem separado dentro do monólito (aula 9.4) organiza sem a conta.

**A5 · Como achar um monólito distribuído.** O sinal mais concreto é **dois serviços escrevendo nas mesmas tabelas**. Para enxergar, dê a cada serviço o **próprio usuário de banco** e olhe quem pode escrever onde. No PostgreSQL:
```sql
SELECT grantee, table_name, privilege_type
FROM information_schema.role_table_grants
WHERE privilege_type IN ('INSERT','UPDATE','DELETE')
ORDER BY table_name, grantee;
```
Leia por tabela: se `pedidos` aparece com dois usuários diferentes (`svc_pedidos` e `svc_entrega`), dois serviços escrevem nela, e uma mudança na tabela obriga os dois a mudar juntos. Outros sinais: um serviço que não sobe sem o outro, e deploys que precisam sair sempre juntos. A correção é dar à tabela um dono só; os outros pedem a mudança ao dono (por chamada ou evento) ou leem uma cópia publicada por ele.

**A6 · Os casos da aula, com datas.** A Netflix abriu o código do seu registro de serviços, o **Eureka**, em 2012, e do seu gateway, o **Zuul**, em 2013, como parte do Netflix OSS. A Uber publicou em julho de 2020 o texto "Introducing Domain-Oriented Microservice Architecture", contando que tinha cerca de 2.200 microsserviços críticos e que passou a agrupá-los por domínio, cada grupo atrás de um gateway próprio. O sentido dos dois casos é o mesmo da aula: essas peças nasceram para resolver problemas de empresas com centenas de serviços e de times; o desenho que elas pedem só se paga com problemas desse tamanho.
