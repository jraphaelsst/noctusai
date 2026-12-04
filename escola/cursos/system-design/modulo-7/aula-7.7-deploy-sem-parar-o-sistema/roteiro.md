# Aula 7.7 — Deploy sem parar o sistema

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~3,5 min de narração (≈ 611 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno entrega uma versão nova sem parar o sistema: artefato construído uma vez (container), pipeline de CI/CD, rollout gradual (rolling, blue-green, canário, feature flag) e rollback rápido, com o código e o banco compatíveis entre a versão velha e a nova. |
| Pré-requisito | Aula 7.2 (balanceador e checagem de saúde) · Aula 7.3 (orçamento de erro) · Aula 7.6 (métricas) |
| Fontes (internas, não narradas) | **Sem material do Renato** (mapa v2 §1: 7.6, hoje 7.7, segue com fonte nossa; o vídeo `9g7twJrXqoY` só cita CI/CD). Google, *Site Reliability Engineering* (2016), cap. 1 (cerca de 70% das quedas vêm de mudanças num sistema em produção; rollout gradual, detectar rápido, voltar atrás com segurança) e cap. 8 (engenharia de release) · Forsgren, Humble e Kim, *Accelerate* (2018): as quatro métricas DORA · documentação do Kubernetes: Deployment com rolling update e readiness probe · documentação da Apple (App Store Connect, lançamento em fases de 7 dias para atualizações automáticas) e do Google Play (lançamento gradual por porcentagem) · S3 insights I1-88 (container acaba com o "funciona na minha máquina"), I1-93 (CI/CD: push → teste → build → imagem → registro → deploy), I2-64 (deploy consome o orçamento de disponibilidade) · lacuna G4 |
| Precisão (⚠) | Durante o rollout as duas versões rodam juntas: o código novo precisa aceitar o dado do velho e o velho precisa aguentar o dado do novo. Migração de banco em duas fases (expandir, depois contrair), para o rollback não quebrar. Deploy ≠ lançamento: a feature flag separa os dois. O "Da prática" é **experiência nossa** (e das pesquisas DORA), marcado como tal. |
| Aplicação de referência | lançamento gradual de recurso em app grande (lojas de aplicativo com lançamento em fases), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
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

### 4. Para voltar atrás, as duas versões precisam conviver (≈ 1 min 10 s)

**TELA:** duas caixas lado a lado, "v1" e "v2", ligadas ao mesmo **Banco de dados**. Uma tabela ganha uma coluna nova em três passos: "1. expandir: adicionar a coluna (v1 ignora)" → "2. v2 passa a usar" → "3. contrair: remover o que sobrou, só depois". Depois, um interruptor com o rótulo "nova tela de checkout: 5%" (valor de exemplo), separado da esteira de deploy.

**NARRAÇÃO:**
Tem um detalhe que quase todo mundo descobre do jeito difícil. Durante o rollout, a versão velha e a nova **rodam ao mesmo tempo**, e usam o mesmo banco.
Então a versão nova precisa entender o dado que a velha grava, e a velha precisa aguentar o dado que a nova grava. Senão, o rollback quebra.
Para o banco, a regra é mudar em duas fases. Primeiro **expandir**: adicionar a coluna nova, de um jeito que a versão velha ignora. Depois que todo mundo está na versão nova e você não vai mais voltar, **contrair**: remover o que ficou sobrando.
E mais uma ferramenta: a **feature flag**. Ela separa o **deploy**, que é colocar o código no ar, do **lançamento**, que é ligar o recurso para as pessoas. O código novo vai para produção desligado, e você liga para cinco por cento, depois para todos. Se der errado, desliga, sem deploy nenhum.

### 5. O que você abre mão (≈ 20 s)

**TELA:** uma balança. Num prato, "entregar sem parar"; no outro, "esteira para manter · duas versões compatíveis · migrações em fases · flags velhas para limpar".

**NARRAÇÃO:**
O preço: uma esteira para construir e manter, disciplina para deixar duas versões convivendo, migrações em fases, e flags antigas que precisam ser apagadas antes de virarem dívida.

### 6. Da prática (≈ 40 s)

**TELA:** dois caminhões. Um enorme, "1 entrega por trimestre", com um ✗ na cor de alerta; outro pequeno, fazendo várias viagens, "várias entregas por dia". Embaixo, quatro medidores: "frequência de deploy · tempo até produção · taxa de mudanças com falha · tempo para restaurar".

**NARRAÇÃO:**
Um conselho da nossa experiência, que as pesquisas com milhares de times confirmam: entregas pequenas e frequentes são mais seguras que entregas grandes e raras. Quando algo quebra, a mudança é pequena e você sabe onde olhar.
Meça quatro coisas: quantas vezes você entrega, quanto tempo uma mudança leva até a produção, que fração das entregas dá problema, e quanto tempo você leva para se recuperar.
E pratique o rollback. Se voltar atrás exige uma reunião, ele não é rápido.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: construa uma vez, entregue aos poucos, mantenha as versões compatíveis e saiba voltar atrás em minutos.
Na próxima aula: quebrar o sistema de propósito, para confiar nele.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Qual a diferença entre um deploy canário e um blue-green?
2. Por que, durante um rollout, a versão nova precisa entender o dado gravado pela velha, e vice-versa?
3. Qual a diferença entre deploy e lançamento, e que ferramenta separa os dois?

<details><summary>Respostas</summary>

1. No canário, a versão nova recebe primeiro uma fatia pequena dos usuários, que cresce se as métricas estiverem boas. No blue-green, existe um segundo ambiente completo e o tráfego vira de uma vez de um para o outro (e volta, se precisar).
2. Porque as duas rodam ao mesmo tempo, no mesmo banco. Se uma não entender o dado da outra, o rollout ou o rollback quebra.
3. Deploy é colocar o código em produção; lançamento é ligar o recurso para as pessoas. A feature flag separa os dois.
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
