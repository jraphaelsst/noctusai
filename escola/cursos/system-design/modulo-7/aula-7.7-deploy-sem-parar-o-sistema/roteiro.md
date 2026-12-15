# Aula 7.7 — Deploy sem parar o sistema

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~4,8 min de narração (≈ 839 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno entrega uma versão nova sem parar o sistema: artefato construído uma vez (container), pipeline de CI/CD, rollout gradual (rolling, blue-green, canário, feature flag) e rollback rápido, com o código e o banco compatíveis entre a versão velha e a nova; e sabe que réplicas da mesma imagem não protegem contra um deploy ruim (modo comum), o que exige canário com observação suficiente e rollback. |
| Pré-requisito | Aula 7.2 (balanceador e checagem de saúde) · Aula 7.3 (orçamento de erro) · Aula 7.6 (métricas) |
| Fontes (internas, não narradas) | **Sem material do especialista** (mapa v2 §1: 7.6, hoje 7.7, segue com fonte nossa; o vídeo `E1:V32` só cita CI/CD). Google, *Site Reliability Engineering* (2016), cap. 1 (cerca de 70% das quedas vêm de mudanças num sistema em produção; rollout gradual, detectar rápido, voltar atrás com segurança) e cap. 8 (engenharia de release) · Forsgren, Humble e Kim, *Accelerate* (2018): as quatro métricas DORA · documentação do Kubernetes: Deployment com rolling update e readiness probe · documentação da Apple (App Store Connect, lançamento em fases de 7 dias para atualizações automáticas) e do Google Play (lançamento gradual por porcentagem) · S3 insights I1-88 (container acaba com o "funciona na minha máquina"), I1-93 (CI/CD: push → teste → build → imagem → registro → deploy), I2-64 (deploy consome o orçamento de disponibilidade) · lacuna G4 · relatório Lions (Ariane 5) e aula 7.2 para o modo comum aplicado a deploy · Google SRE cap. 8 e *SRE Workbook* cap. 16 (canário: tamanho da fatia e tempo de observação; configuração como código) · caixa de ferramentas (privada) item 28 |
| Precisão (⚠) | Durante o rollout as duas versões rodam juntas: o código novo precisa aceitar o dado do velho e o velho precisa aguentar o dado do novo. Migração de banco em duas fases (expandir, depois contrair), para o rollback não quebrar. Deploy ≠ lançamento: a feature flag separa os dois. O "Da prática" é **experiência nossa** (e das pesquisas DORA), marcado como tal. |
| Aplicação de referência | lançamento gradual de recurso em app grande (lojas de aplicativo com lançamento em fases), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (15 perguntas, com gabarito) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 15 perguntas em `banco-de-perguntas.md`; "Para aprofundar" A1–A6 (prontidão e saída limpa no rolling, conta do canário, expandir e contrair passo a passo com preenchimento em lotes, flag por porcentagem grudenta, as quatro métricas medidas, imagem única pelo digest e segredos fora do arquivo); ponteiros no teste; narração sem mudança |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** um aviso genérico de site: "Em manutenção. Voltamos às 6h de domingo." Depois, a barra de orçamento de erro da aula 7.3 ("43 min/mês") perde um bloco grande com o rótulo "deploy".

**NARRAÇÃO:**
Você já viu esse aviso: sistema em manutenção, voltamos às seis da manhã de domingo.
Para um sistema com três noves, isso é impossível: uma única janela dessas gasta o orçamento de erro do mês inteiro.
E tem mais. Quem opera grandes sistemas conta que a maior parte das quedas vem de mudanças: um deploy, uma configuração nova. Entregar é o momento mais perigoso da vida de um sistema.

### 2. Construir uma vez, entregar sempre igual (≈ 50 s)

**TELA:** uma esteira da esquerda para a direita: "push" → "testes" → "build" → uma caixa fechada com o rótulo "imagem v42 (valor de exemplo)" → "registro" → "teste" → "produção". A mesma caixa, sem mudar, passa por "teste" e "produção". Um ✗ sobre um balão "funciona na minha máquina".

**NARRAÇÃO:**
O primeiro passo é parar de montar o sistema à mão em cada servidor.
O código vira uma **imagem de container**: um pacote fechado com o programa e tudo de que ele precisa. Ele é construído **uma vez** e é esse mesmo pacote que roda no teste e na produção. Acabou o "na minha máquina funciona".
Em volta disso, uma esteira automática. A **integração contínua**, o CI, roda os testes e constrói a imagem a cada mudança. A **entrega contínua**, o CD, leva a imagem até a produção sem passos manuais.

### 3. Trocar o pneu com o carro andando (≈ 1 min 30 s)

**TELA:** três cenas, no mesmo molde (as mesmas peças nos mesmos lugares). Cena "rolling": um **Balanceador** na frente de quatro **Servidor (API)**; um por vez fica com o rótulo "v2", e o balanceador só manda tráfego a ele depois de um ✓ "pronto". Cena "blue-green": dois grupos completos, "azul v1" e "verde v2"; uma chave no balanceador vira do azul para o verde, e volta. Cena "canário": uma régua "1% → 10% → 50% → 100%"; ao lado, dois gráficos de erro, "v1" e "v2"; quando a linha da v2 sobe, a régua volta para 0% sozinha com o rótulo "rollback automático".

**NARRAÇÃO:**
Agora, como trocar a versão sem parar. Existem três jeitos principais, e todos usam o balanceador que você já conhece.
**Rolling**: troca uma instância por vez. Cada servidor novo só recebe tráfego depois de responder que está pronto. Em nenhum momento o sistema inteiro está fora.
**Blue-green**: você sobe um segundo ambiente completo com a versão nova e vira a chave do balanceador de uma vez. Voltar atrás é virar a chave de volta. O custo é manter dois ambientes.
**Canário**: a versão nova recebe primeiro uma fatia pequena, um por cento dos usuários. Você compara erros e latência com a versão velha. Se estiver igual, aumenta para dez, cinquenta, cem. Se piorar, volta para zero, de preferência sozinho.
As lojas de aplicativo fazem isso com você. A atualização de um app grande pode chegar aos usuários em fases, ao longo de uma semana, começando por uma porcentagem pequena. Se um defeito aparece, o lançamento é pausado antes de chegar a todo mundo.

### 4. Por que redundância não salva de um deploy ruim (≈ 50 s)

**TELA:** o quadro da aula 7.2 volta: três **Servidor (API)** atrás do **Balanceador**, todos com o cartão "imagem v43 (valor de exemplo)"; os três caem juntos e o rótulo "modo comum" acende. Depois, a mesma cena com a régua do canário: só um servidor recebe a v43, cai, e a régua volta sozinha para a v42. Por fim, uma conta pequena: "10 pedidos/s × 1% = 1 pedido a cada 10 s (valores de exemplo)" e um relógio "observar por 30 min antes de subir".

**NARRAÇÃO:**
Lembre do modo comum da aula sete ponto dois. Três réplicas da mesma imagem não protegem contra uma versão ruim: se você troca as três de uma vez, elas caem juntas, pelo mesmo motivo. Contra o defeito que vem no deploy, a defesa não é ter mais cópias, é **mudar poucas cópias de cada vez e saber voltar**. É por isso que o canário e o rollback existem.
Mas faça a conta antes de confiar no canário. Numa loja com dez pedidos por segundo, um por cento é um pedido a cada dez segundos. Em cinco minutos, são trinta pedidos: pouco para notar uma diferença pequena de erro. Em sistemas pequenos, o canário precisa de mais tempo de observação, ou de uma fatia maior.

### 5. Para voltar atrás, as duas versões precisam conviver (≈ 1 min 10 s)

**TELA:** duas caixas lado a lado, "v1" e "v2", ligadas ao mesmo **Banco de dados**. Uma tabela ganha uma coluna nova em três passos: "1. expandir: adicionar a coluna (v1 ignora)" → "2. v2 passa a usar" → "3. contrair: remover o que sobrou, só depois". Depois, um interruptor com o rótulo "nova tela de checkout: 5%" (valor de exemplo), separado da esteira de deploy.

**NARRAÇÃO:**
Tem um detalhe que quase todo mundo descobre do jeito difícil. Durante o rollout, a versão velha e a nova **rodam ao mesmo tempo**, e usam o mesmo banco.
Então a versão nova precisa entender o dado que a velha grava, e a velha precisa aguentar o dado que a nova grava. Senão, o rollback quebra.
Para o banco, a regra é mudar em duas fases. Primeiro **expandir**: adicionar a coluna nova, de um jeito que a versão velha ignora. Depois que todo mundo está na versão nova e você não vai mais voltar, **contrair**: remover o que ficou sobrando.
E mais uma ferramenta: a **feature flag**. Ela separa o **deploy**, que é colocar o código no ar, do **lançamento**, que é ligar o recurso para as pessoas. O código novo vai para produção desligado, e você liga para cinco por cento, depois para todos. Se der errado, desliga, sem deploy nenhum.

### 6. O que você abre mão (≈ 20 s)

**TELA:** uma balança. Num prato, "entregar sem parar"; no outro, "esteira para manter · duas versões compatíveis · migrações em fases · flags velhas para limpar".

**NARRAÇÃO:**
O preço: uma esteira para construir e manter, disciplina para deixar duas versões convivendo, migrações em fases, e flags antigas que precisam ser apagadas antes de virarem dívida.

### 7. Da prática (≈ 55 s)

**TELA:** dois caminhões. Um enorme, "1 entrega por trimestre", com um ✗ na cor de alerta; outro pequeno, fazendo várias viagens, "várias entregas por dia". Embaixo, quatro medidores: "frequência de deploy · tempo até produção · taxa de mudanças com falha · tempo para restaurar". Depois, um arquivo "configuração" entra na mesma esteira das imagens, com o rótulo "também é deploy".

**NARRAÇÃO:**
Um conselho da nossa experiência, que as pesquisas com milhares de times confirmam: entregas pequenas e frequentes são mais seguras que entregas grandes e raras. Quando algo quebra, a mudança é pequena e você sabe onde olhar.
Meça quatro coisas: quantas vezes você entrega, quanto tempo uma mudança leva até a produção, que fração das entregas dá problema, e quanto tempo você leva para se recuperar.
E pratique o rollback. Se voltar atrás exige uma reunião, ele não é rápido.
Mais um, também nosso: mudança de configuração é deploy. Uma variável trocada direto no painel, em todos os servidores ao mesmo tempo, pula o canário e o rollback. Passe a configuração pela mesma esteira.

### 8. Com a IA (≈ 30 s)

**TELA:** uma conversa genérica com uma IA. O pedido: "renomeie a coluna nome para nome_completo". A resposta mostra uma única migração "renomear coluna", e um ✗ na cor de alerta aparece sobre a caixa "v1 ainda rodando". Ao lado, a versão em fases: "adicionar · copiar · v2 usa · remover depois".
**NARRAÇÃO:**
A IA escreve pipelines e migrações muito rápido. Confira duas coisas. A migração feita de um passo só, como renomear uma coluna: ela quebra a versão velha que ainda está rodando durante o rollout, e quebra o rollback. Peça sempre em fases, expandir e contrair. E o pipeline que constrói a imagem de novo para cada ambiente: aí o que você testou não é o que vai para a produção.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: construa uma vez, entregue aos poucos, mantenha as versões compatíveis e saiba voltar atrás em minutos.
Na próxima aula: quebrar o sistema de propósito, para confiar nele.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você tem quatro servidores e faz rolling update de todos em dois minutos. A versão nova passa na checagem de saúde, mas tem um defeito que só aparece com pedidos reais depois de alguns minutos. A redundância protegeu? O que teria protegido? *(→ §4, §3)*
2. A v2 renomeia a coluna `nome` para `nome_completo` numa única migração, aplicada antes do rollout. O que quebra durante o rollout, e o que quebra se você precisar voltar para a v1? Escreva as fases certas. *(→ §5, A3)*
3. O time quer lançar um checkout novo, mas o marketing só anuncia na sexta. Hoje é segunda. Como entregar o código hoje sem que ninguém veja o checkout novo antes da hora, e como desligar se ele der problema no sábado? *(→ §5, A4)*

<details><summary>Respostas</summary>

1. Não: os quatro rodam a mesma imagem, e um defeito da versão é um modo comum; trocar todos depressa só garantiu que caíssem juntos. Protegeria um canário com tempo de observação suficiente, comparando erros e latência com a versão velha, e um rollback automático. (§4, §3)
2. Durante o rollout, a v1, ainda rodando, procura `nome` e não acha: erro. No rollback, a v1 volta e a coluna continua sem `nome`: erro de novo. Fases: (1) expandir: adicionar `nome_completo`, com o código gravando nas duas e copiando o que já existe; (2) a v2 passa a ler `nome_completo`; (3) contrair: só quando não houver mais volta para a v1, remover `nome`. (§5, A3)
3. Deploy hoje, com o checkout novo atrás de uma feature flag desligada; na sexta, ligar a flag (de preferência aos poucos). No sábado, se der problema, desligar a flag, sem deploy. Depois de estável, apagar a flag e o código velho. (§5, A4)
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Descreva como o clone (ou um app seu) vai para a produção hoje, passo a passo. Quais passos são manuais?
2. Desenhe a esteira que você gostaria de ter: o que roda a cada push, onde a imagem é construída, e como ela chega à produção.
3. Escolha uma mudança de banco que você vai precisar (por exemplo, renomear uma coluna). Escreva as fases **expandir** e **contrair** dela, e o que cada versão do código faz em cada fase.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para escrever um pipeline de CI que rode os testes e construa a imagem a cada push, no serviço de CI que você usa. Revise você mesmo: a imagem é construída uma vez só e reaproveitada? Um teste falhando impede a entrega? Os segredos ficam fora do arquivo?

## Frase-resumo

> **Construa uma vez, entregue aos poucos, mantenha as versões compatíveis e saiba voltar atrás em minutos.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Deploy | colocar uma versão nova do código em produção |
| Imagem de container | pacote fechado com o programa e o que ele precisa para rodar, construído uma vez |
| CI (integração contínua) | rodar os testes e construir a imagem automaticamente a cada mudança |
| CD (entrega contínua) | levar a imagem até a produção por uma esteira automática |
| Rolling update | trocar as instâncias uma por vez, sem parar o sistema |
| Blue-green | dois ambientes completos; o tráfego vira de um para o outro de uma vez |
| Canário | a versão nova recebe primeiro uma fatia pequena dos usuários |
| Rollback | voltar para a versão anterior |
| Expandir e contrair | mudar o banco em duas fases, para que as duas versões do código convivam |
| Feature flag | interruptor que liga ou desliga um recurso sem novo deploy |
| Checagem de prontidão | pergunta que o balanceador faz à instância nova: "já pode receber pedidos?" |
| Drenagem | parar de mandar pedidos novos a uma instância e deixá-la terminar os que já está atendendo antes de desligar |
| Preenchimento (*backfill*) | copiar o dado antigo para a coluna nova, em lotes, durante a fase de expandir |
| Digest | a impressão digital (`sha256:…`) de uma imagem; mesma imagem, mesmo digest |
| Métricas DORA | frequência de deploy, tempo até produção, taxa de mudanças com falha e tempo para restaurar |

## Para aprofundar (leitura, fora do vídeo)

**A1 · Rolling sem derrubar ninguém: entrar pronto, sair limpo.** O rolling da §3 tem duas pontas. **Na entrada**, a instância nova só recebe tráfego depois de passar na **checagem de prontidão**: "já carreguei a configuração, conectei ao banco, posso atender?" (a checagem de saúde certa é a da aula 7.2 A6). **Na saída**, a instância velha não pode simplesmente ser desligada: os pedidos que ela está atendendo cairiam. Ela é **drenada**: o balanceador para de mandar pedidos novos, ela termina os que estão em curso e só então desliga. No Kubernetes, isso aparece assim: o processo recebe o sinal de término (`SIGTERM`) e tem um prazo de encerramento (30 s por padrão) para terminar; e o Deployment controla quantas instâncias podem ficar fora ou sobrar durante a troca (`maxUnavailable` e `maxSurge`, 25% cada por padrão). Um app que ignora o `SIGTERM` e morre na hora derruba pedidos a cada deploy, mesmo com rolling.

**A2 · A conta do canário.** Antes de confiar no canário, conte quantos pedidos e quantos erros a fatia vai ver. **Pedidos na fatia = pedidos por segundo × fatia × segundos de observação.** **Erros esperados = pedidos na fatia × taxa de erro normal.** Exemplo: 20 pedidos/s, fatia de 5%, 15 minutos → 20 × 0,05 × 900 = 900 pedidos. Com taxa de erro normal de 0,5%, espera-se ~4,5 erros. Se a versão nova dobrar os erros, você veria ~9 em vez de ~4,5, uma diferença que o acaso também produz. Regra prática nossa (não é um teste estatístico formal): observe até a fatia acumular dezenas de erros esperados na taxa normal, ou aumente a fatia. E compare a versão nova com a velha **no mesmo período**, lado a lado, nunca com "ontem": o tráfego de ontem era outro.

**A3 · Expandir e contrair, passo a passo.** Renomear `nome` para `nome_completo` sem quebrar nada leva seis passos, cada um com o próprio deploy:
1. **Expandir o banco:** adicionar `nome_completo`, aceitando vazio. A v1 nem sabe que ela existe.
2. **Gravar nas duas:** uma versão do código passa a gravar em `nome` e em `nome_completo`.
3. **Preencher:** copiar `nome` para `nome_completo` nas linhas antigas, **em lotes** (por exemplo, mil linhas por vez), para não travar a tabela inteira numa transação gigante.
4. **Ler a nova:** a v2 passa a ler `nome_completo` (e continua gravando nas duas).
5. **Parar de gravar na velha:** só quando você não vai mais voltar para uma versão que lê `nome`.
6. **Contrair:** remover `nome`.
Até o passo 4, voltar para a versão anterior é seguro, porque as duas colunas estão cheias e certas. Depois do passo 6, não há mais volta para a v1: por isso ele vem por último, e só depois de dias estável.

**A4 · Feature flag por porcentagem.** "Ligar para 5%" precisa ser **grudento**: o mesmo usuário vê sempre o mesmo lado, senão o checkout muda de cara a cada clique. O jeito comum é calcular, a partir do id do usuário, um número de 0 a 99 que nunca muda para aquele usuário (um *hash* do id), e ligar o recurso para quem cair abaixo de 5. Para subir para 20%, basta trocar o limite: quem já via continua vendo. Três cuidados: a flag tem um dono e uma data para ser apagada; o código velho sai junto com ela; e a mudança do valor da flag passa por registro e revisão, porque ela muda produção sem deploy (o conselho da §7 sobre configuração vale para flags).

**A5 · As quatro métricas, medidas.** As pesquisas DORA (Forsgren, Humble e Kim, *Accelerate*, 2018) usam quatro números: **frequência de deploy** (quantos por dia ou semana); **tempo até produção** (do commit aprovado até rodar em produção); **taxa de mudanças com falha** (deploys que causaram incidente, rollback ou correção urgente ÷ total de deploys); e **tempo para restaurar** (do início do incidente até o serviço normal). Exemplo: num mês, 40 deploys, 6 causaram rollback ou correção urgente → taxa de 15%. Os quatro saem do histórico do pipeline e do registro de incidentes; não precisam de ferramenta nova, só de anotar.

**A6 · Como conferir que a imagem foi construída uma vez, e onde ficam os segredos.** Toda imagem tem um **digest**, a impressão digital do conteúdo, no formato `sha256:…`. Etiquetas como `v42` ou `latest` podem ser movidas para outra imagem; o digest não. O pipeline certo constrói a imagem uma vez, etiqueta com o commit e **promove o mesmo digest** de ambiente em ambiente. Para conferir, compare o digest da imagem que roda no teste com o que roda em produção (o registro e o comando `docker inspect` mostram): se diferem, o que você testou não é o que está no ar. Os **segredos** (senhas de banco, chaves de API) nunca ficam dentro da imagem nem do arquivo do pipeline, que vão para o repositório: ficam no cofre de segredos do serviço de CI ou da nuvem e entram como variáveis na hora de rodar.
