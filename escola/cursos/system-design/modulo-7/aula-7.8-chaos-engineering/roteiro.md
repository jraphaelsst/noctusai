# Aula 7.8 — Chaos engineering

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~3,6 min de narração (≈ 625 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno quebra o sistema de propósito, com método, para confiar na recuperação: define o estado normal por uma métrica, escreve uma hipótese, injeta um defeito real com raio de impacto pequeno e condição de parada, observa e corrige. |
| Pré-requisito | Aulas 7.1 a 7.7 (fecha o módulo) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `7rRp9H3ynBY` [18:01–19:30] (o livro *Chaos Engineering*: hipótese → injetar → observar → medir → fortalecer → repetir; o que se descobre: redundância mal projetada só duplica o problema, testes automatizados não pegam comportamento emergente, latência num serviço derruba outros em cascata) · Renato Augusto, YouTube `EaD3st7Sdus` [17:00–18:10] (o projeto próprio como laboratório; gerar carga artificial para estudar o que não se tem em escala real) · *Principles of Chaos Engineering* (principlesofchaos.org) · Rosenthal e Jones, *Chaos Engineering* (O'Reilly, 2020) · blog de tecnologia da Netflix: Chaos Monkey e "The Netflix Simian Army" (2011) · DDIA cap. 1 (injetar defeitos de propósito exercita o caminho de recuperação) · S3 insight I2-67 |
| Precisão (⚠) | Chaos engineering não é "derrubar coisas aleatoriamente em produção": é experimento com hipótese, grupo de controle, raio de impacto pequeno e condição de parada, e pede observabilidade e rollback antes. Começa fora da produção. A frase "redundância mal projetada só duplica o problema" é ligada aqui ao modo comum da 7.2. |
| Fio entre módulos | **Projeto-espinha (G14):** o exercício desta aula fecha o módulo com a capacidade nova do projeto do aluno: "o projeto aguenta uma queda e prova com dados". |
| Aplicação de referência | Netflix (Chaos Monkey), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 35 s)

**TELA:** o quadro "arquitetura atual" do clone, com tudo o que o módulo colocou nele: **Balanceador**, três **Servidor (API)**, **Banco de dados** com **réplica**, **Cache**, **Fila** e **worker**, um disjuntor sobre a seta do pagamento. Cada peça tem um pequeno selo "deveria aguentar". Depois, um macaco genérico desenhado em traço simples entra pela borda e desliga um servidor com um clique.

**NARRAÇÃO:**
Neste módulo, o seu sistema ganhou réplica, failover, disjuntor, plano B e rollback. No papel, ele aguenta quedas.
Mas aguenta mesmo? Você só vai saber quando um defeito acontecer, de madrugada, ou quando você mesmo causar um, de dia, com o time olhando.
Quando a Netflix levou o serviço para a nuvem, por volta de dois mil e dez, ela fez a segunda opção. Criou uma ferramenta, o **Chaos Monkey**, que desligava servidores de produção ao acaso, em horário comercial. Quem escrevia um serviço sabia: uma máquina sua vai sumir, então o serviço precisa sobreviver a isso.

### 2. O método: um experimento, não uma bagunça (≈ 1 min 20 s)

**TELA:** um ciclo de cinco passos em volta do clone, um por vez: "1. estado normal: pedidos/min ≈ 1.200 (valor de exemplo)" → "2. hipótese: se o cache cair, os pedidos/min continuam" → "3. injetar: desligar o cache" → "4. observar: grupo de controle × grupo do experimento" → "5. corrigir e repetir". No passo 4, dois gráficos lado a lado; o do experimento cai um pouco e volta.

**NARRAÇÃO:**
Isso ganhou nome: **chaos engineering**, ou engenharia do caos. E o nome engana, porque o método é o oposto de bagunça. É o método científico aplicado ao seu sistema.
Primeiro, defina o **estado normal** por uma métrica que importa para o negócio, por exemplo pedidos concluídos por minuto.
Segundo, escreva uma **hipótese**: se o cache cair, os pedidos por minuto continuam no normal.
Terceiro, **injete** um defeito do mundo real: desligar uma máquina, atrasar uma dependência, encher um disco, cortar a rede entre duas peças.
Quarto, **observe**, comparando com um grupo que não sofreu o defeito.
Quinto, se a hipótese caiu, você achou um problema antes do usuário. Corrija, e repita. Depois, automatize, para o experimento rodar sempre.
Repare que o defeito injetado é sempre um que acontece de verdade. Não se trata de inventar catástrofes: o que você quer provar é que as defesas que você construiu funcionam.

### 3. Pequeno primeiro, com botão de parar (≈ 1 min)

**TELA:** um alvo com três anéis: "ambiente de teste", "1% da produção", "produção". Um ponto começa no anel de dentro e só vai para fora depois de um ✓. Ao lado, um botão grande "parar o experimento" ligado à linha do SLO: quando a linha do erro cruza o SLO, o botão se aperta sozinho. Embaixo, uma lista curta de pré-requisitos com ✓: "métricas e trace (7.6) · rollback (7.7) · time presente".

**NARRAÇÃO:**
Quebrar de propósito tem regras.
Comece **pequeno**. O primeiro experimento roda num ambiente de teste. Depois, numa fatia pequena da produção. Esse tamanho tem nome: o **raio de impacto**.
Tenha uma **condição de parada**: se o erro passar do SLO, o experimento para sozinho e o sistema volta ao normal.
E tenha os pré-requisitos. Sem métricas, você não vê o que aconteceu. Sem rollback rápido, um experimento vira um incidente. Por isso esta aula fecha o módulo, e não abre.
Muitos times começam com um **game day**: um dia marcado, com o time reunido, para derrubar uma peça e ver o que acontece. Um bom primeiro experimento é restaurar o backup do banco. Backup que nunca foi restaurado é uma esperança, não um backup.
E anote cada experimento: a hipótese, o resultado, o que foi corrigido. Esse caderno vira a lista dos defeitos que o seu sistema comprovadamente tolera, aquela lista que a primeira aula do módulo pediu para você escrever.

### 4. O que você abre mão (≈ 20 s)

**TELA:** uma balança. Num prato, "confiança que vem de prova"; no outro, "tempo do time · risco pequeno e controlado · maturidade antes".

**NARRAÇÃO:**
O preço: tempo do time, um risco pequeno de causar o problema que você queria evitar, e maturidade antes de começar. Não é coisa do primeiro dia de um projeto. É coisa do dia em que você precisa provar que ele aguenta. E a ferramenta não substitui o método: desligar coisas sem hipótese e sem métrica é só causar uma queda.

### 5. Da prática (≈ 1 min)

**TELA:** três cartões, um por vez: "redundância igual = problema em dobro" (duas caixas idênticas caindo juntas, o desenho da 7.2); "teste passou, sistema caiu" (um ✓ de teste ao lado de um ✗ de produção); "um serviço lento, vinte caídos" (a cascata da 7.4). Depois, o projeto do aluno em acento, com um gerador de carga genérico ao lado: "carga artificial".

**NARRAÇÃO:**
Quem pratica isso conta que os experimentos ensinam três coisas que o diagrama esconde.
Redundância mal projetada não aumenta a resistência: ela só duplica o problema. É o modo comum que você já viu.
Testes automatizados não pegam o comportamento que só aparece quando as peças conversam sob carga.
E latência num único serviço pode derrubar outros vinte em cascata, sem ninguém perceber de onde veio.
E um conselho para quem está estudando: você não precisa de milhões de usuários para aprender isso. O seu próprio projeto é o laboratório. Gere carga artificial, encha o banco com dados de teste, desligue peças de propósito e veja o que quebra.

### 6. Fechamento do módulo (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, um mapa de metrô com a estação "Módulo 7: aguenta quedas" acendendo no projeto do aluno.

**NARRAÇÃO:**
Resumindo: confiança na recuperação vem de prova, não de desenho. Quebre de propósito, pequeno, com hipótese e botão de parar.
Com isso, o seu sistema não só cai menos: ele cai sem levar tudo junto, e você sabe provar.
No próximo módulo: onde e como guardar os dados.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que chaos engineering não é "derrubar coisas ao acaso em produção"?
2. O que é o raio de impacto de um experimento, e por que ele começa pequeno?
3. Cite dois pré-requisitos antes de rodar um experimento de caos em produção.

<details><summary>Respostas</summary>

1. Porque é um experimento: tem estado normal medido, hipótese, defeito injetado de forma controlada, comparação com um grupo de controle e condição de parada.
2. É quanto do sistema e dos usuários o experimento pode afetar. Começa pequeno (ambiente de teste, depois uma fatia da produção) para que, se a hipótese cair, o estrago seja pequeno.
3. Observabilidade (métricas e traces para ver o que aconteceu) e rollback rápido. Também vale: um SLO para servir de condição de parada e o time presente.
</details>

---

## Exercício (≈ 45 min, fora do vídeo) · projeto-espinha

**Capacidade nova do projeto-espinha no Módulo 7: "o projeto aguenta uma queda e prova com dados".**

No seu projeto (o que você leva pelo curso inteiro), ou no clone se ainda não tiver um:

1. **SLO (7.3):** escreva o SLO de uma rota importante e o orçamento de erro por mês, em minutos.
2. **Observabilidade (7.6):** coloque as quatro métricas de ouro dessa rota num painel e um identificador de rastreio que aparece em todos os logs dela.
3. **Dependências (7.4):** escolha uma dependência da rota e dê a ela timeout, retry limitado com backoff e jitter (só se a operação for idempotente) e um plano B.
4. **Idempotência (7.5):** se a rota cria ou cobra algo, coloque uma chave de idempotência com restrição de unicidade no banco.
5. **Deploy (7.7):** faça um deploy e um rollback de propósito, e anote quanto tempo levou cada um.
6. **Caos (esta aula):** rode um primeiro experimento num ambiente de teste. Escreva o estado normal, a hipótese, o defeito injetado (por exemplo, desligar o cache ou atrasar a dependência em 2 s) e a condição de parada. Rode, observe no painel e anote se a hipótese se confirmou e o que você corrigiu.
7. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para propor três experimentos de caos para o seu projeto, do mais seguro ao mais arriscado. Para cada um, você mesmo decide: qual é o raio de impacto, e qual é a condição de parada? Descarte os que você não teria como observar.

Guarde as anotações: elas entram no redesenho do projeto final.

## Frase-resumo

> **Confiança na recuperação vem de prova, não de desenho. Quebre de propósito, pequeno, com hipótese e botão de parar.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Chaos engineering (engenharia do caos) | experimentos que injetam defeitos reais, de propósito, para provar que o sistema se recupera |
| Chaos Monkey | ferramenta da Netflix que desligava servidores de produção ao acaso, em horário comercial |
| Estado normal (*steady state*) | o comportamento do sistema medido por uma métrica de negócio, usado como referência |
| Hipótese | o que você espera que aconteça com o estado normal quando o defeito for injetado |
| Raio de impacto | quanto do sistema e dos usuários o experimento pode afetar |
| Condição de parada | a regra que encerra o experimento sozinha se o estrago passar do limite |
| Game day | um dia marcado, com o time reunido, para derrubar peças de propósito e treinar a recuperação |
