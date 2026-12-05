# Aula 12.5 — CAP e PACELC (do jeito certo)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~3,9 min de narração (≈ 683 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno usa a versão precisa dos teoremas para justificar uma escolha, classificando **configurações**, não produtos: durante uma partição, disponibilidade ou consistência; sem partição, latência ou consistência. |
| Pré-requisito | Aula 12.4 (consistência forte e eventual) · Aula 11.3 (replicação síncrona × assíncrona) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `bhw4-Kq_RPs` [09:31–17:31] (o arco: saldo velho numa réplica → replicação síncrona derruba a disponibilidade → CAP → PACELC), [18:30–22:00] (curtidas × banco), [40:01–41:00] (consistência por operação) · Brewer, palestra na PODC, 2000 (a conjectura) · Gilbert e Lynch, *Brewer's Conjecture and the Feasibility of Consistent, Available, Partition-Tolerant Web Services*, 2002 (a prova; C = linearizabilidade) · Abadi, *Consistency Tradeoffs in Modern Distributed Database System Design*, IEEE Computer, 2012 (PACELC) · Brewer, *Spanner, TrueTime and the CAP Theorem*, 2017 · DDIA cap. 9 |
| Precisão ensinada (⚠) | nada de "escolha 2 de 3": o CAP só obriga a escolher **durante** uma partição; "CA" não é uma opção num sistema distribuído; Postgres numa máquina só não é sistema distribuído; o C do CAP é linearizabilidade, não o C do ACID; foi conjectura em 2000 e prova em 2002; PACELC é um quadro de análise, não um teorema; rótulos valem para **configurações** (o mesmo banco muda de letra conforme a replicação e o nível de leitura); "réplica síncrona + leitura na principal" **tende** a PC/EC, com brechas (um commit pode ficar visível na principal antes da réplica confirmar; uma ex-principal atrasada pode servir leituras depois de uma troca); quando há partição, cada lado escolhe, não "a máquina isolada"; um banco global como o Spanner continua CP, e a partição é rara pela rede privada redundante do Google, não pelo TrueTime (que dá consistência externa) |
| Aplicação de referência | WhatsApp sem rede (mensagens ficam pendentes e chegam depois) · saldo bancário (prefere recusar a mostrar errado) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra. **Nunca** desenhar o diagrama de três círculos "escolha 2 de 3".

### 1. Abertura: o saldo velho e a saída que não funciona (≈ 1 min)

**TELA:** a peça **Banco de dados** principal com três réplicas tracejadas, ligadas por linhas de **Rede**. Um Pix muda o saldo de "R$ 1.000" para "R$ 500" na principal; a cópia chega a duas réplicas. A linha para a terceira se rompe (um corte na Rede, rótulo "partição"). Uma leitura cai na terceira e mostra "R$ 1.000", em alerta. Quadro seguinte: a replicação vira síncrona; a escrita espera a terceira réplica, que não responde; um relógio gira e a escrita falha com "indisponível", em alerta.

**NARRAÇÃO:**
Um banco de dados com uma máquina principal e três réplicas. A pessoa faz um Pix, e o saldo cai de mil para quinhentos reais. A cópia chega a duas réplicas. A terceira está do outro lado de um cabo que acabou de falhar. Isso é uma **partição de rede**: as máquinas estão de pé, mas não conseguem conversar.
Uma leitura cai justo na terceira e mostra mil reais.
A primeira ideia é: só confirma o Pix quando **todas** as réplicas tiverem a cópia. Mas a terceira não responde. Então o Pix não é confirmado. O sistema ficou **indisponível**.
Não existe saída que dê as duas coisas. E isso não é falta de criatividade. É um resultado provado.

### 2. O CAP, do jeito certo (≈ 1 min 10 s)

**TELA:** uma árvore de decisão desenhada em linha (padrão P18 na forma de árvore): no topo, "há partição?". Ramo "sim": "responder com o que tem (A)" ou "recusar ou esperar (C)". Ramo "não" fica apagado por enquanto. Ao lado, uma linha do tempo: "2000: conjectura · 2002: prova". Um selo: "C do CAP = consistência forte (aula 12.4), não o C do ACID".

**NARRAÇÃO:**
O **teorema CAP** fala de três coisas: consistência, disponibilidade e tolerância a partição. Você talvez já tenha ouvido "escolha duas das três". Essa versão engana.
A versão precisa é esta: **quando acontece uma partição**, o sistema tem que escolher, de cada lado da divisão. Ou **responde** com o que tem, mesmo que esteja velho: isso é disponibilidade. Ou **recusa**, ou espera, até poder garantir o valor certo: isso é consistência.
Repare em duas coisas. Primeiro, a escolha só é obrigatória **durante a partição**. Segundo, não dá para escolher "consistência e disponibilidade, sem partição". Partição não é uma opção sua: a rede falha quando quer.
O "C" do CAP é a consistência forte da aula anterior, não o "C" do ACID. A ideia foi apresentada como conjectura em dois mil e provada em dois mil e dois.

### 3. PACELC: o que acontece no resto do tempo (≈ 1 min)

**TELA:** o ramo "não" da árvore acende: "sem partição: responder rápido (L) ou esperar as cópias (C)". Uma escrita é replicada para uma, cinco, dez réplicas; um cronômetro de latência cresce a cada uma. O nome completo aparece: "P → A ou C; senão (E) → L ou C".

**NARRAÇÃO:**
Partição é rara. E no resto do tempo? Aí entra o **PACELC**, um quadro proposto por Daniel Abadi para completar o CAP.
Ele diz: se há partição, escolha entre disponibilidade e consistência. **Senão**, que é o "E" do nome, escolha entre **latência e consistência**.
Mesmo com a rede perfeita, garantir que todas as cópias têm o valor novo antes de responder custa espera. Quanto mais cópias, mais espera. Responder logo, e copiar depois, é rápido, mas abre a janela do dado velho.
O PACELC não é um teorema. É uma forma de fazer a pergunta certa sobre o dia a dia, que é onde o sistema passa quase todo o tempo.

### 4. Classifique configurações, não produtos (≈ 1 min)

**TELA:** o mesmo banco genérico aparece duas vezes, com etiquetas diferentes. Configuração 1: "réplicas assíncronas, leitura em qualquer réplica" → "PA/EL". Configuração 2: "réplica síncrona, leitura na principal" → "tende a PC/EC". Embaixo, um cartão "uma máquina só" com o rótulo "não é distribuído: CAP não se aplica". No fim, dois exemplos: "curtidas: PA/EL" e "saldo: PC/EC".

**NARRAÇÃO:**
Aqui está o erro mais comum: dar uma letra para um **produto**. "Esse banco é AP, aquele é CP."
A letra é da **configuração**. O mesmo banco, com réplicas assíncronas e leitura em qualquer réplica, responde rápido e continua de pé numa partição: P-A, E-L. Com uma réplica síncrona e leitura só na principal, ele tende a esperar ou recusar: P-C, E-C. Tende, porque ainda sobram brechas, como uma principal antiga que segue respondendo depois de uma troca. E um banco numa máquina só nem é sistema distribuído. O CAP não fala dele.
Agora aplique por dado, como na aula anterior. Curtidas: responda rápido e copie depois. Ninguém se prejudica com uma curtida que aparece dois segundos atrasada. Saldo: prefira esperar ou recusar a mostrar errado.
O WhatsApp sem rede mostra isso no seu celular: a mensagem fica pendente e chega depois. O aplicativo do banco, sem rede, simplesmente não deixa pagar.

### 5. O que você abre mão (≈ 20 s)

**TELA:** a balança. Prato "consistência": "espera e, na partição, recusa". Prato "disponibilidade e latência": "rápido e de pé, mas pode mostrar o passado".

**NARRAÇÃO:**
A troca, então: consistência custa espera no dia a dia e recusa durante a partição. Disponibilidade e latência baixa custam a chance de mostrar o passado. Você não escapa da troca. Você escolhe **onde** pagar, dado por dado.

### 6. Da prática (≈ 40 s)

**TELA:** uma lista que se monta: "1. qual dado? · 2. o que acontece na partição? · 3. e sem partição? · 4. dá para ajustar por operação?". No fim, um globo genérico ligado por uma rede privada com caminhos duplicados e o rótulo "banco global: continua CP; a rede redundante torna a partição rara".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: o CAP serve para **argumentar uma escolha**, não para decorar letras. Em entrevista e na vida real, a pergunta boa é: para este dado, o que acontece na partição? E sem partição?
E pergunte sempre: **dá para ajustar a consistência por operação?** Muitos bancos deixam. Aí uma configuração não precisa servir para tudo.
Um último cuidado: bancos globais com relógios muito precisos não "derrotam" o CAP. Eles continuam escolhendo consistência. A partição fica rara por causa da rede privada e redundante do dono, não dos relógios.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: na partição, disponibilidade ou consistência; no resto do tempo, latência ou consistência. E a letra é da configuração, não do produto.
Na próxima aula: ACID e BASE, e o que cada um realmente promete.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que "escolha duas das três" engana?
2. Sem nenhuma partição, que troca o PACELC diz que você ainda faz?
3. "O banco X é CP." O que está faltando nessa frase?

<details><summary>Respostas</summary>

1. Porque a escolha só é obrigatória durante uma partição, e "consistência e disponibilidade sem tolerar partição" não é uma opção num sistema distribuído: a rede falha quando quer.
2. Entre latência e consistência: esperar as cópias antes de responder (consistente, mais lento) ou responder logo e copiar depois (rápido, pode ler o passado).
3. A configuração: como ele replica (síncrono ou assíncrono) e de onde lê (principal, qualquer réplica, maioria). O mesmo banco muda de letra conforme isso.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha três dados do projeto-espinha (ou da loja do aluno): um da vitrine, um de estoque, um de pagamento. Para cada um, preencha: **na partição: A ou C? Sem partição: L ou C? Por quê?**
2. Pegue o banco que você usa (ou pretende usar). Pela documentação oficial, descubra **como ajustar** a consistência: replicação síncrona ou assíncrona, leitura na principal ou em réplica, nível de escrita ou de leitura por operação.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para classificar o seu banco no CAP. Se ela responder com uma letra para o **produto**, pergunte: "em qual configuração?". Anote se a resposta mudou.

## Frase-resumo

> **Na partição, disponibilidade ou consistência; no resto do tempo, latência ou consistência. A letra é da configuração, não do produto.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Partição de rede | as máquinas estão de pé, mas não conseguem conversar entre si |
| Teorema CAP | durante uma partição, um sistema distribuído escolhe entre responder (disponibilidade) e garantir o valor certo (consistência forte) |
| Disponibilidade (no CAP) | toda máquina que está de pé responde, mesmo isolada |
| Consistência (no CAP) | consistência forte, a linearizabilidade; não é o C do ACID |
| PACELC | quadro de análise: na partição, A ou C; senão (*else*), latência ou consistência |
| Configuração | como o banco replica e de onde lê; é ela, não o produto, que recebe as letras |
