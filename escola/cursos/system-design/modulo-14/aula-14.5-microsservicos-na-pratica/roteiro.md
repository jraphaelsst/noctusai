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
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): disponibilidade em cadeia se multiplica (5 × 99,9% ≈ 99,5%); amplificação de retry (3 × 3 × 3 = 27); bloco novo "Com a IA" (monólito distribuído); teste 2 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) |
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

1. Que três problemas o gateway resolve para o cliente, e o que ele não deveria fazer?
2. O checkout chama, em cadeia e de forma síncrona, quatro serviços, cada um com 99,9% de disponibilidade, e cada camada tenta de novo três vezes. Qual a disponibilidade esperada do checkout, o que acontece com o último serviço quando ele fica lento, e o que você muda?
3. O serviço de pedidos precisa saber se o pagamento foi aprovado antes de confirmar. E precisa avisar a entrega, o e-mail e os relatórios. Qual conversa usar em cada caso?

<details><summary>Respostas</summary>

1. Um endereço só (roteamento), autenticação centralizada e limite de taxa (além de terminar o TLS). Ele não deveria carregar regra de negócio, e não substitui a checagem de autorização de cada serviço.
2. Cerca de 99,6% (0,999⁴ ≈ 0,996): as disponibilidades em cadeia se multiplicam, quase 3 horas fora do ar por mês. Quando o último fica lento, as novas tentativas se multiplicam (até 3 × 3 × 3 = 27 chamadas por pedido) e pioram a queda. Mudanças: tempo limite em cada chamada, retry numa camada só, disjuntor; e tirar da cadeia síncrona o que só avisa um fato (entrega, e-mail), passando a assíncrono com consumidor idempotente.
3. Pagamento: síncrono, porque a resposta é necessária para continuar. Entrega, e-mail e relatórios: assíncrono, publicando "pedido feito" para quem quiser reagir, com consumidores idempotentes.
</details>

---

## Exercício (≈ 60 min, fora do vídeo) · projeto-espinha

Este exercício fecha o Módulo 14 no seu **projeto-espinha**. Capacidade nova: **o desenho traduzido em serviços de nuvem, com custo, auto-scaling e segurança de infraestrutura**. Use o seu projeto ou, se não tiver um, o padrão do curso: **a loja do aluno**. É um plano no papel: uma loja pequena não ganha microsserviço só porque o módulo ensinou.

1. Traduza o desenho do projeto em serviços de **um** provedor (aula 14.1) e escreva como cada um cobra.
2. Faça a **estimativa mensal de custo** para a carga do Módulo 5, com o fator de pico. Conferida na calculadora oficial.
3. Escreva a configuração de **escala**: mínimo, máximo, métrica-alvo e a regra para o pico conhecido (aula 14.2). Marque o que vira função (aula 14.3).
4. Desenhe a **segurança**: o que é público, as regras de acesso, onde ficam os segredos, o que é cifrado e o inventário de cópias de um dado pessoal (aula 14.4).
5. Faça o **inventário de custo** da aula: algum módulo do seu projeto pagaria todas as linhas de virar serviço separado? Se não, registre "fica módulo" e o motivo. Se sim, desenhe o gateway e diga qual conversa (síncrona ou assíncrona) liga ele aos outros.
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
