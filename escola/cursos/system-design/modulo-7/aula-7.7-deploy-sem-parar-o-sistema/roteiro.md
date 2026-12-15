# Aula 7.7 — Deploy sem parar o sistema

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~11,0 min de narração (≈ 1920 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno entrega uma versão nova sem parar o sistema: artefato construído uma vez (container), pipeline de CI/CD, rollout gradual (rolling, blue-green, canário, feature flag) e rollback rápido, com o código e o banco compatíveis entre a versão velha e a nova; e sabe que réplicas da mesma imagem não protegem contra um deploy ruim (modo comum), o que exige canário com observação suficiente e rollback. |
| Pré-requisito | Aula 7.2 (balanceador e checagem de saúde) · Aula 7.3 (orçamento de erro) · Aula 7.6 (métricas) |
| Fontes (internas, não narradas) | **Sem material do especialista** (mapa v2 §1: 7.6, hoje 7.7, segue com fonte nossa; o vídeo `E1:V32` só cita CI/CD). Google, *Site Reliability Engineering* (2016), cap. 1 (cerca de 70% das quedas vêm de mudanças num sistema em produção; rollout gradual, detectar rápido, voltar atrás com segurança) e cap. 8 (engenharia de release) · Forsgren, Humble e Kim, *Accelerate* (2018): as quatro métricas DORA · documentação do Kubernetes: Deployment com rolling update e readiness probe · documentação da Apple (App Store Connect, lançamento em fases de 7 dias para atualizações automáticas) e do Google Play (lançamento gradual por porcentagem) · S3 insights I1-88 (container acaba com o "funciona na minha máquina"), I1-93 (CI/CD: push → teste → build → imagem → registro → deploy), I2-64 (deploy consome o orçamento de disponibilidade) · lacuna G4 · relatório Lions (Ariane 5) e aula 7.2 para o modo comum aplicado a deploy · Google SRE cap. 8 e *SRE Workbook* cap. 16 (canário: tamanho da fatia e tempo de observação; configuração como código) · caixa de ferramentas (privada) item 28 · **Checagem de fatos 2026-12-15:** "roughly 70% of outages are due to changes in a live system": https://sre.google/sre-book/introduction/ (lido 2026-12-15); Apple, lançamento em fases de 7 dias (1%, 2%, 5%, 10%, 20%, 50%, 100%; pausa de até 30 dias): https://developer.apple.com/help/app-store-connect/update-your-app/release-a-version-update-in-phases/ (lido 2026-12-15) |
| Precisão (⚠) | Durante o rollout as duas versões rodam juntas: o código novo precisa aceitar o dado do velho e o velho precisa aguentar o dado do novo. Migração de banco em duas fases (expandir, depois contrair), para o rollback não quebrar. Deploy ≠ lançamento: a feature flag separa os dois. O "Da prática" é **experiência nossa** (e das pesquisas DORA), marcado como tal. |
| Aplicação de referência | lançamento gradual de recurso em app grande (lojas de aplicativo com lançamento em fases), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (16 perguntas, com gabarito) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 15 perguntas em `banco-de-perguntas.md`; "Para aprofundar" A1–A6 (prontidão e saída limpa no rolling, conta do canário, expandir e contrair passo a passo com preenchimento em lotes, flag por porcentagem grudenta, as quatro métricas medidas, imagem única pelo digest e segredos fora do arquivo); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 8. Aprofundando (≈ 5 min 15 s)

**TELA:** o título "Aprofundando", com seis etiquetas: "A1 entrar pronto, sair limpo", "A2 a conta do canário", "A3 expandir e contrair", "A4 flag por porcentagem", "A5 as quatro métricas", "A6 o digest e os segredos".

**NARRAÇÃO:**
Até aqui, o básico. Agora, os detalhes que decidem se a troca é mesmo sem parar: as duas pontas do rolling, a conta do canário, a migração passo a passo, as flags, as métricas e a imagem que vai para produção.

#### A1 — Rolling sem derrubar ninguém: entrar pronto, sair limpo

**TELA:** o rolling da §3 com duas pontas ampliadas. Na entrada, uma instância nova com uma lista "configuração carregada ✓ banco conectado ✓ → pronta?" e só depois uma seta do balanceador chega até ela; nota "a checagem certa: aula 7.2 A6". Na saída, a instância velha: o balanceador corta os pedidos novos, os pedidos em curso terminam um a um, e só então ela apaga; rótulo "drenar". Um quadro "no Kubernetes": "`SIGTERM` → prazo de encerramento (30 s por padrão)" e "`maxUnavailable` · `maxSurge` (25% cada, por padrão)". Por fim, um app que morre na hora ao receber `SIGTERM`, com pedidos caindo na cor de alerta: "a cada deploy, mesmo com rolling".

**NARRAÇÃO:**
O rolling tem duas pontas.
**Na entrada**, a instância nova só recebe tráfego depois de passar na **checagem de prontidão**: "já carreguei a configuração, conectei ao banco, posso atender?". A checagem certa é a da aula sete ponto dois.
**Na saída**, a instância velha não pode simplesmente ser desligada: os pedidos que ela está atendendo cairiam. Ela é **drenada**. O balanceador para de mandar pedidos novos, ela termina os que estão em curso, e só então desliga.
No Kubernetes, isso aparece assim. O processo recebe o sinal de término, o SIGTERM, e tem um prazo de encerramento, de trinta segundos por padrão, para terminar. E o Deployment controla quantas instâncias podem ficar fora ou sobrar durante a troca, com dois ajustes de vinte e cinco por cento cada, por padrão.
Um app que ignora o SIGTERM e morre na hora derruba pedidos a cada deploy, mesmo com rolling.

#### A2 — A conta do canário

**TELA:** duas fórmulas: "pedidos na fatia = pedidos/s × fatia × segundos" e "erros esperados = pedidos na fatia × taxa de erro normal". O exemplo: "20/s × 0,05 × 900 s = 900 pedidos" · "900 × 0,5% ≈ 4,5 erros". Um dado rolando: "versão nova dobrou os erros: ~9 em vez de ~4,5 — o acaso também produz isso". Uma régua: "observe até acumular dezenas de erros esperados, ou aumente a fatia", com a nota "regra prática nossa, não é teste estatístico formal". Por fim, dois gráficos lado a lado no mesmo horário, "v1" e "v2", e um terceiro, "ontem", riscado.

**NARRAÇÃO:**
Antes de confiar no canário, conte quantos pedidos e quantos erros a fatia vai ver.
Os pedidos na fatia são os pedidos por segundo, vezes a fatia, vezes os segundos de observação. Os erros esperados são esses pedidos vezes a taxa de erro normal.
Com vinte pedidos por segundo, uma fatia de cinco por cento e quinze minutos de observação: novecentos pedidos. Com taxa de erro normal de meio por cento, espera-se uns quatro ou cinco erros.
Agora, se a versão nova dobrar os erros, você veria uns nove em vez de uns quatro e meio. É uma diferença que o acaso também produz.
A regra prática que a gente usa, e não é um teste estatístico formal: observe até a fatia acumular dezenas de erros esperados na taxa normal, ou aumente a fatia.
E compare a versão nova com a velha **no mesmo período**, lado a lado. Nunca com "ontem": o tráfego de ontem era outro.

#### A3 — Expandir e contrair, passo a passo

**TELA:** uma tabela com as colunas `nome` e `nome_completo` e uma escada de seis degraus, cada um com um ícone "deploy": "1 expandir: adicionar `nome_completo`, aceitando vazio" · "2 gravar nas duas" · "3 preencher as linhas antigas em lotes (ex.: mil por vez)" · "4 ler a nova (e seguir gravando nas duas)" · "5 parar de gravar na velha" · "6 contrair: remover `nome`". Uma faixa verde cobre os degraus 1 a 4: "voltar é seguro". No degrau 6, uma porta fechada: "sem volta para a v1 — só depois de dias estável".

**NARRAÇÃO:**
Renomear a coluna "nome" para "nome completo" sem quebrar nada leva seis passos, cada um com o próprio deploy.
Um: **expandir o banco**. Adicionar a coluna nova, aceitando vazio. A versão um nem sabe que ela existe.
Dois: **gravar nas duas**. Uma versão do código passa a gravar em "nome" e em "nome completo".
Três: **preencher**. Copiar o nome para a coluna nova nas linhas antigas, **em lotes**, por exemplo mil linhas por vez, para não travar a tabela inteira numa transação gigante.
Quatro: **ler a nova**. A versão dois passa a ler a coluna nova, e continua gravando nas duas.
Cinco: **parar de gravar na velha**. Só quando você não vai mais voltar para uma versão que lê "nome".
Seis: **contrair**. Remover a coluna velha.
Até o passo quatro, voltar para a versão anterior é seguro, porque as duas colunas estão cheias e certas. Depois do passo seis, não há mais volta para a versão um. Por isso ele vem por último, e só depois de dias estável.

#### A4 — Feature flag por porcentagem

**TELA:** um id de usuário entra numa máquina "hash" e sai um número fixo de 0 a 99. Uma régua com o limite em 5: quem cai abaixo vê o checkout novo. O mesmo usuário clica várias vezes e vê sempre o mesmo lado: "grudento". O limite sobe para 20: os que já viam continuam vendo, e entram mais. Três etiquetas presas na flag: "dono + data para apagar", "o código velho sai junto", "mudar o valor passa por registro e revisão (muda produção sem deploy — §7)".

**NARRAÇÃO:**
"Ligar para cinco por cento" precisa ser **grudento**: o mesmo usuário vê sempre o mesmo lado. Senão, o checkout muda de cara a cada clique.
O jeito comum é calcular, a partir do id do usuário, um número de zero a noventa e nove que nunca muda para aquele usuário. Isso se faz com um hash do id. E o recurso liga para quem cair abaixo de cinco.
Para subir para vinte por cento, basta trocar o limite. Quem já via continua vendo.
Três cuidados. A flag tem um dono e uma data para ser apagada. O código velho sai junto com ela. E a mudança do valor da flag passa por registro e revisão, porque ela muda produção sem deploy. O conselho sobre configuração, do "Da prática", vale para flags.

#### A5 — As quatro métricas, medidas

**TELA:** quatro mostradores com o rótulo "DORA (Forsgren, Humble e Kim, Accelerate, 2018)": "frequência de deploy", "tempo até produção (commit aprovado → rodando)", "taxa de mudanças com falha", "tempo para restaurar (início do incidente → normal)". O exemplo no terceiro: "6 deploys com rollback ou correção urgente ÷ 40 deploys no mês = 15%". Embaixo, duas fontes: "histórico do pipeline" e "registro de incidentes", com o rótulo "só precisa anotar".

**NARRAÇÃO:**
As pesquisas DORA, do livro Accelerate, de dois mil e dezoito, usam quatro números para medir como um time entrega.
A **frequência de deploy**: quantos por dia ou por semana. O **tempo até produção**: do commit aprovado até rodar em produção. A **taxa de mudanças com falha**: os deploys que causaram incidente, rollback ou correção urgente, divididos pelo total de deploys. E o **tempo para restaurar**: do início do incidente até o serviço normal.
Um exemplo da taxa: num mês, quarenta deploys, e seis causaram rollback ou correção urgente. Seis em quarenta: quinze por cento.
Os quatro saem do histórico do pipeline e do registro de incidentes. Não precisam de ferramenta nova. Só de anotar.

#### A6 — Como conferir que a imagem foi construída uma vez, e onde ficam os segredos

**TELA:** uma imagem com uma etiqueta móvel "v42 / latest" e uma impressão digital fixa "digest: sha256:…"; a etiqueta é arrancada e colada em outra imagem, o digest não sai do lugar. Um pipeline: "construir uma vez → etiquetar com o commit → promover o MESMO digest" passando por "teste" e "produção". Uma conferência: dois digests comparados lado a lado (o registro e `docker inspect` mostram); quando diferem, o carimbo "o que você testou não é o que está no ar". Por fim, um cofre "segredos do CI ou da nuvem" entregando variáveis na hora de rodar, e uma imagem e um arquivo de pipeline com um cadeado riscado: "nunca aqui (vão para o repositório)".

**NARRAÇÃO:**
Por fim, como conferir que a imagem foi mesmo construída uma vez.
Toda imagem tem um **digest**: a impressão digital do conteúdo, que começa com "sha256". Etiquetas como "v quarenta e dois" ou "latest" podem ser movidas para outra imagem. O digest, não.
O pipeline certo constrói a imagem uma vez, etiqueta com o commit e **promove o mesmo digest** de ambiente em ambiente.
Para conferir, compare o digest da imagem que roda no teste com o da que roda em produção. O registro de imagens e o comando docker inspect mostram. Se diferem, o que você testou não é o que está no ar.
E os **segredos**, como senhas de banco e chaves de API, nunca ficam dentro da imagem nem no arquivo do pipeline, que vão para o repositório. Eles ficam no cofre de segredos do serviço de CI ou da nuvem, e entram como variáveis na hora de rodar.

### 9. Com a IA (≈ 1 min 20 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve). O pedido: "Quero trocar o checkout por uma versão nova sem tirar o site do ar. Me proponha a estratégia de deploy e como voltar atrás se der errado." A resposta: "Use blue-green: suba a v2 inteira ao lado da v1 e vire todo o tráfego de uma vez. Se der errado, vire de volta. A migração do banco roda antes, renomeando a coluna `nome` para `nome_completo`." Ao lado, um cartão "confira": "blue-green: voltar é virar a chave ✓"; "virar 100% de uma vez: a v2 quebra todo mundo junto (modo comum) — por que não canário? ✗"; "renomear a coluna antes: a v1 que ainda roda quebra, e a volta também ✗". Carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo é o Claude Code, mas vale para qualquer assistente.
O básico: descreva a troca que você quer fazer e peça a estratégia de deploy e o plano para voltar atrás.
A resposta tem uma parte certa: no blue-green, voltar é virar a chave de volta. Mas leia com a aula. Virar todo o tráfego de uma vez faz a versão nova falhar para todo mundo junto; pergunte por que não um canário.
E olhe a migração. Renomear a coluna num passo só quebra a versão velha que ainda está rodando, e quebra o rollback. As duas versões precisam conviver.

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Escreva a migração em fases para renomear a coluna, e o pipeline que leva a imagem do teste à produção." A resposta mostra uma lista: "1 adicionar `nome_completo` · 2 `UPDATE clientes SET nome_completo = nome;` · 3 v2 lê a nova · 4 remover `nome`". O passo 2 ganha ✗: "uma transação na tabela inteira → em lotes de mil (A3)"; entre 3 e 4 aparece o degrau que faltou, "parar de gravar na velha, e só remover depois de dias estável". Depois, o pipeline: dois estágios, "teste: `docker build`" e "produção: `docker build`", com ✗ na cor de alerta: "construiu de novo"; ao lado, a versão da A6: "construir uma vez → promover o mesmo digest `sha256:…`". Uma linha do pipeline, `DB_SENHA: "s3nh4"`, ganha um cadeado riscado: "segredo no arquivo do pipeline".

**NARRAÇÃO:**
Agora, aprofundando. Peça a migração em fases da parte três e o pipeline da parte seis.
Na migração, confira os seis passos. A IA costuma juntar dois deles e pular um. Aqui, ela preenche a coluna nova com um comando só, na tabela inteira; peça em lotes, para não travar. E ela remove a coluna velha logo depois de a versão dois ler a nova, sem parar de gravar nela antes, e sem esperar dias estável.
No pipeline, o erro clássico: construir a imagem de novo para cada ambiente. Aí o que você testou não é o que vai para a produção. Peça para promover o mesmo digest, e confira comparando os dois.
E procure segredos escritos no arquivo do pipeline. Eles vão para o cofre, não para o repositório.

### 10. Fechamento (≈ 15 s)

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
