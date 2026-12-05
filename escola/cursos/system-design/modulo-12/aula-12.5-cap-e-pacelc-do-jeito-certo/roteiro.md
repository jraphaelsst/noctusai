# Aula 12.5 — CAP e PACELC (do jeito certo)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~5,7 min de narração (≈ 996 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno usa a versão precisa dos teoremas para justificar uma escolha, classificando **configurações**, não produtos: durante uma partição, disponibilidade ou consistência; sem partição, latência ou consistência; classifica uma configuração real por caminho de leitura e declara, componente por componente, a falha aberta ou fechada. |
| Pré-requisito | Aula 12.4 (consistência forte e eventual) · Aula 11.3 (replicação síncrona × assíncrona) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V28` [09:31–17:31] (o arco: saldo velho numa réplica → replicação síncrona derruba a disponibilidade → CAP → PACELC), [18:30–22:00] (curtidas × banco), [40:01–41:00] (consistência por operação) · Brewer, palestra na PODC, 2000 (a conjectura) · Gilbert e Lynch, *Brewer's Conjecture and the Feasibility of Consistent, Available, Partition-Tolerant Web Services*, 2002 (a prova; C = linearizabilidade) · Abadi, *Consistency Tradeoffs in Modern Distributed Database System Design*, IEEE Computer, 2012 (PACELC) · Brewer, *Spanner, TrueTime and the CAP Theorem*, 2017 · DDIA cap. 9 · E1, vídeo `E1:V28` [22:30] (classificar o próprio banco) · docs do Postgres, *High Availability, Load Balancing, and Replication* (réplica assíncrona: perda de transações confirmadas na troca) · caixa de ferramentas do estudo privado, item "mapa PACELC da nossa configuração + falha aberta × fechada" (síntese nossa) |
| Precisão ensinada (⚠) | nada de "escolha 2 de 3": o CAP só obriga a escolher **durante** uma partição; "CA" não é uma opção num sistema distribuído; Postgres numa máquina só não é sistema distribuído; o C do CAP é linearizabilidade, não o C do ACID; foi conjectura em 2000 e prova em 2002; PACELC é um quadro de análise, não um teorema; rótulos valem para **configurações** (o mesmo banco muda de letra conforme a replicação e o nível de leitura); "réplica síncrona + leitura na principal" **tende** a PC/EC, com brechas (um commit pode ficar visível na principal antes da réplica confirmar; uma ex-principal atrasada pode servir leituras depois de uma troca); quando há partição, cada lado escolhe, não "a máquina isolada"; um banco global como o Spanner continua CP, e a partição é rara pela rede privada redundante do Google, não pelo TrueTime (que dá consistência externa) |
| Aplicação de referência | WhatsApp sem rede (mensagens ficam pendentes e chegam depois) · saldo bancário (prefere recusar a mostrar errado) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): PACELC de uma configuração real (Postgres com réplica assíncrona e troca automática: letras por caminho de leitura, perda dos últimos segundos na troca); falha aberta × fechada declarada por componente; bloco novo "Com a IA"; teste reescrito com cenários; exercício ganha a coluna "se cair" |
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

### 4. Classifique configurações, não produtos (≈ 1 min 40 s)

**TELA:** o mesmo banco genérico aparece duas vezes, com etiquetas diferentes. Configuração 1: "réplicas assíncronas, leitura em qualquer réplica" → "PA/EL". Configuração 2: "réplica síncrona, leitura na principal" → "tende a PC/EC". Embaixo, um cartão "uma máquina só" com o rótulo "não é distribuído: CAP não se aplica". No fim, dois exemplos: "curtidas: PA/EL" e "saldo: PC/EC".
Depois, uma configuração real, desenhada inteira: a peça **Banco de dados** "principal" numa zona e uma réplica tracejada "assíncrona" em outra zona, com a seta "troca automática". Dois caminhos de leitura saem do **Servidor (API)**: "telas → réplica" e "decisões → principal". Etiquetas por caminho: "sem partição: EL" (as duas) · "na partição: telas PA, decisões PC". Um cartão pequeno em alerta: "troca automática com cópia assíncrona: os últimos segundos confirmados podem se perder".

**NARRAÇÃO:**
Aqui está o erro mais comum: dar uma letra para um **produto**. "Esse banco é AP, aquele é CP."
A letra é da **configuração**. O mesmo banco, com réplicas assíncronas e leitura em qualquer réplica, responde rápido e continua de pé numa partição: P-A, E-L. Com uma réplica síncrona e leitura só na principal, ele tende a esperar ou recusar: P-C, E-C. Tende, porque ainda sobram brechas, como uma principal antiga que segue respondendo depois de uma troca. E um banco numa máquina só nem é sistema distribuído. O CAP não fala dele.
Agora aplique por dado, como na aula anterior. Curtidas: responda rápido e copie depois. Ninguém se prejudica com uma curtida que aparece dois segundos atrasada. Saldo: prefira esperar ou recusar a mostrar errado.
O WhatsApp sem rede mostra isso no seu celular: a mensagem fica pendente e chega depois. O aplicativo do banco, sem rede, simplesmente não deixa pagar.
Agora uma configuração que você vai encontrar muito: um Postgres gerenciado, com uma principal e uma réplica assíncrona em outra zona, e troca automática se a principal cair. As telas leem a réplica; as decisões leem a principal.
Sem partição, a escrita não espera a réplica: E-L. Na partição, a réplica continua respondendo, com dado velho: para as telas, P-A. As decisões vão à principal, e quem não alcança a principal recebe erro, não um valor velho: para elas, P-C. Uma configuração, letras diferentes por caminho de leitura.
E um preço escondido: como a cópia é assíncrona, uma troca automática pode perder os últimos segundos de escritas que já tinham sido confirmadas. Saiba disso antes de prometer ao negócio que nada se perde.

### 5. O que você abre mão (≈ 20 s)

**TELA:** a balança. Prato "consistência": "espera e, na partição, recusa". Prato "disponibilidade e latência": "rápido e de pé, mas pode mostrar o passado".

**NARRAÇÃO:**
A troca, então: consistência custa espera no dia a dia e recusa durante a partição. Disponibilidade e latência baixa custam a chance de mostrar o passado. Você não escapa da troca. Você escolhe **onde** pagar, dado por dado.

### 6. Da prática (≈ 1 min 10 s)

**TELA:** uma lista que se monta: "1. qual dado? · 2. o que acontece na partição? · 3. e sem partição? · 4. dá para ajustar por operação?". No fim, um globo genérico ligado por uma rede privada com caminhos duplicados e o rótulo "banco global: continua CP; a rede redundante torna a partição rara". Depois, uma tabela curta de componentes com a coluna "se cair": "cache do limite de taxa → falha aberta (deixa passar)" · "checagem de permissão → falha fechada (recusa)" · "cache da vitrine → lê do banco, mais lento".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: o CAP serve para **argumentar uma escolha**, não para decorar letras. Em entrevista e na vida real, a pergunta boa é: para este dado, o que acontece na partição? E sem partição?
E pergunte sempre: **dá para ajustar a consistência por operação?** Muitos bancos deixam. Aí uma configuração não precisa servir para tudo.
Um último cuidado: bancos globais com relógios muito precisos não "derrotam" o CAP. Eles continuam escolhendo consistência. A partição fica rara por causa da rede privada e redundante do dono, não dos relógios.
E um conselho de operação: a mesma escolha aparece nas dependências pequenas. Quando o cache que guarda o limite de taxa cai, o sistema deixa passar, a **falha aberta**, ou bloqueia tudo, a **falha fechada**? Para o limite de taxa, quase sempre aberta: melhor aceitar um abuso por alguns minutos que derrubar o site. Para a checagem de permissão, sempre fechada. O erro não é escolher uma ou outra. É não escolher, e deixar o comportamento para o tratamento de erro que o código tiver por acaso. Escreva, componente por componente, como cada um se degrada.

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "tabela: dado · configuração · na partição · sem partição · se a dependência cair". Ao lado, um cartão "confira", com dois itens: "letra dada ao produto, não à configuração? ✗" e "capturar qualquer erro do cache e seguir (falha aberta que ninguém decidiu) ou deixar o erro derrubar a página (falha fechada por acaso)? ✗".

**NARRAÇÃO:**
Com a IA, peça uma tabela com o dado, a configuração, o comportamento na partição, sem partição, e quando cada dependência cai. Depois confira duas coisas.
Se ela deu a letra para o produto, e não para a configuração.
E o tratamento de erro do código que ela escreve em volta do cache e do limitador. "Capture qualquer erro e siga" é uma falha aberta que ninguém decidiu. Um erro que sobe sem tratamento é uma falha fechada que derruba o site junto com o cache. As duas precisam ser escolhas escritas, não acidentes.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: na partição, disponibilidade ou consistência; no resto do tempo, latência ou consistência. E a letra é da configuração, não do produto.
Na próxima aula: ACID e BASE, e o que cada um realmente promete.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Numa entrevista, alguém justifica: "escolhemos CA, porque a nossa rede é confiável". O que você responde?
2. A loja usa um Postgres com uma réplica assíncrona e troca automática; as telas leem a réplica e o checkout lê a principal. Classifique cada caminho de leitura no PACELC. E, se a principal cair, o que o negócio pode perder?
3. O cache que guarda o limite de taxa da API caiu às 3 horas da manhã. O que o sistema deveria fazer? E se fosse o serviço que confere permissões?

<details><summary>Respostas</summary>

1. Que "CA" não é uma opção num sistema distribuído: partição não se escolhe, a rede falha quando quer. A escolha (responder ou recusar) só é obrigatória durante a partição, e precisa ser feita mesmo assim. E, sem partição, ainda sobra a troca do PACELC: latência ou consistência. Por fim, a letra é da configuração, não do sistema inteiro.
2. Sem partição, os dois caminhos são EL (a escrita não espera a réplica). Na partição, as telas são PA (a réplica responde, velha) e o checkout é PC (sem a principal, recusa). Como a cópia é assíncrona, a troca automática pode perder os últimos segundos de escritas já confirmadas.
3. Para o limite de taxa, em geral falha aberta: deixa passar e avisa alguém, aceitando abuso por alguns minutos em vez de derrubar o site. Para permissões, falha fechada: recusa. O importante é que as duas escolhas estejam escritas, componente por componente, e não dependam do tratamento de erro que o código tiver por acaso.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha três dados do projeto-espinha (ou da loja do aluno): um da vitrine, um de estoque, um de pagamento. Para cada um, preencha: **na partição: A ou C? Sem partição: L ou C? Por quê?** E, para cada cópia ou dependência por onde esse dado passa (cache, réplica, limitador), escreva o comportamento quando ela cai: **falha aberta ou falha fechada**, e por quê.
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
| Falha aberta (*fail-open*) | quando uma dependência cai, o componente deixa passar (ex.: o limite de taxa para de limitar) |
| Falha fechada (*fail-closed*) | quando uma dependência cai, o componente recusa (ex.: sem checagem de permissão, nada é liberado) |
| Comportamento degradado declarado | a escolha escrita, por componente, do que ele faz quando uma dependência cai |
