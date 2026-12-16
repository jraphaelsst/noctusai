# Aula 8.5 — Como escolher um banco

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~9,1 min de narração (≈ 1587 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno responde "qual banco?" pela consistência e pelo acesso de que precisa, não por "relacional ou não": percorre a árvore (padrão de acesso → consistência por operação → números com pico → operação), usa o eixo PACELC da **configuração** e decide por números, seja quem for que fala, contando o volume em disco com índices e cópias. |
| Pré-requisito | Aulas 8.1 a 8.4 · Aula 5.5 (estimativas de guardanapo) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V28` (núcleo: escolher pelo comportamento sob partição e sem partição; quórum e consistência ajustável por consulta no Cassandra [28:00–38:30]; opinião "Postgres é horrível para distribuído" [39:30]) · E1, vídeo `E1:V15` [05:01–09:00] (35 escritas/s e a regra de não escolher banco distribuído sem necessidade) · E1, vídeo `E1:V20` [04:01–09:31] (Cassandra escolhido por padrão para o YouTube) · E1, vídeo `E1:V27` [12:01–15:30] (estimativas e Cassandra no encurtador) · E1, vídeo `E1:V09` [32:31–34:30] (o banco resolve a busca antes do motor) · Abadi, "Consistency Tradeoffs in Modern Distributed Database System Design" (IEEE Computer, 2012: PACELC) · documentação do Cassandra (níveis de consistência ONE / QUORUM / ALL) · documentação do MongoDB (write concern e read concern) · blogs de engenharia públicos do Instagram (2012), Notion (2021) e Figma (2024) sobre Postgres particionado · caixa de ferramentas (privada) itens 15 e 35 (conta por segundo com pico; desempate pelo mais provado) · efeito Lindy como heurística (opinião marcada) · **Checagem de fatos 2026-12-15:** código `23505` = `unique_violation`: https://www.postgresql.org/docs/current/errcodes-appendix.html (lido 2026-12-15); Notion: 480 shards lógicos em 32 bancos PostgreSQL (06/10/2021): https://www.notion.com/blog/sharding-postgres-at-notion (lido 2026-12-15); Figma: particionamento horizontal sobre RDS Postgres, primeira tabela em set/2023 (14/03/2024): https://www.figma.com/blog/how-figmas-databases-team-lived-to-tell-the-scale/ (lido 2026-12-15); Instagram: blog de engenharia não respondeu nesta rodada |
| Aplicação de referência | armazenamento de arquivos (estilo Google Drive) · YouTube · encurtador de URL: três casos de entrevista, cada um decidido pelos números, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (15 perguntas, com gabarito) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A3 (quórum na conta, R + W > N, e o nível de consistência por consulta; o guardanapo do banco linha por linha, com a conferência dos 86.400; a garantia "um horário, uma reserva" com `UNIQUE` e o erro que ela devolve); ponteiros no teste; exercício passo 4 aponta para a receita em SQL da aula 8.2 (A1); narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: a resposta errada começa com um nome (≈ 20 s)

**TELA:** uma pergunta escrita à mão: "Qual banco você usaria?". Embaixo, três respostas aparecem e ganham ✗ na cor de alerta, uma por vez: "o que a empresa grande usa", "NoSQL, porque escala", "relacional, porque os dados se relacionam". Por último, uma quarta resposta ganha ✓: "depende destes números…".

**NARRAÇÃO:**
"Qual banco você usaria?" É uma das perguntas mais comuns em entrevista, e uma das decisões mais caras de errar.
A resposta errada quase sempre começa com um nome de tecnologia. A certa começa com perguntas.

### 2. A árvore de decisão (≈ 1 min 40 s)

**TELA:** uma árvore de decisão cresce de cima para baixo, um nível por vez. Nível 1, "Como o dado é lido?": por chave · com junções · busca de texto · agregação. Nível 2, "Que operação precisa do dado atual?": saldo e estoque ✓; curtidas e visualizações, "pode atrasar". Nível 3, "Quantos?": escritas/s, leituras/s, volume guardado, cada um com "× pico". Nível 4, "Quem opera?": time, serviço gerenciado, maturidade. Ao lado da árvore, um eixo horizontal: "PACELC da configuração".

**NARRAÇÃO:**
São quatro perguntas, nesta ordem.
**Primeira: como o dado é lido?** Por chave, com junções, por busca de texto, por agregação para relatório. Isso você já sabe mapear para tipos de banco.
**Segunda: que operação precisa do dado atual?** O saldo de uma conta e o estoque de um produto precisam. A contagem de curtidas pode atrasar alguns segundos. A consistência é decidida **por operação**, não pelo sistema inteiro.
**Terceira: quantos?** Escritas por segundo, leituras por segundo e volume guardado ao longo dos anos. Sempre com o fator de pico, nunca só a média.
**Quarta: quem vai operar?** Um banco que o time não conhece, sem serviço gerenciado, cobra em madrugadas.
E, quando o sistema é distribuído, entra um eixo a mais, chamado **PACELC**. Ele pergunta duas coisas. Se a rede se partir, o banco prefere responder ou prefere ficar correto? E, mesmo sem partição, ele prefere a resposta rápida ou a garantia de dado atual?
Um cuidado de precisão: esse rótulo descreve a **configuração**, não o produto. O mesmo Cassandra lendo de uma réplica só é rápido e pode devolver dado velho. Lendo da maioria das réplicas, fica mais consistente e mais lento. Então a pergunta certa é: **dá para ajustar a consistência, por operação?**

### 3. Decidir por números: três casos de entrevista (≈ 2 min)

**TELA:** três guardanapos lado a lado (P1 de conta), com valores de exemplo. Guardanapo "Armazenamento de arquivos": "3 mi uploads/dia ÷ 86.400 ≈ 35 escritas/s · pico ×3 ≈ 105/s" → peça **Banco de dados** "Postgres" ✓ e, ao lado, a peça **Armazenamento de arquivos** com os arquivos. Guardanapo "Vídeo": "500 mi visualizações/dia ÷ 86.400 ≈ 5.800 leituras/s · pico ×3 ≈ 17.000/s" → peça **Banco de dados** + peça **Cache** + uma réplica tracejada ✓; a peça **Armazenamento de arquivos** ganha o halo (P2): "o peso está aqui". Guardanapo "Encurtador": "100 mi links/dia × 365 × 10 anos ≈ 365 bilhões de linhas × ~100 bytes ≈ 36,5 TB" → peça **Banco de dados** na variante partição, P0 a P3 ✓, com o rótulo "o volume guardado justifica". Embaixo do guardanapo do encurtador, uma segunda conta aparece em tinta mais clara: "36,5 TB + índices (~+40%) ≈ 51 TB × 3 cópias ≈ 150 TB de disco" (valores típicos).

**NARRAÇÃO:**
Agora veja a regra funcionando em três casos clássicos.
**Armazenamento de arquivos, no estilo Google Drive.** Três milhões de uploads por dia dão uns trinta e cinco registros de metadados por segundo. Com pico de três vezes, pouco mais de cem. Qualquer banco relacional faz isso com folga. Os arquivos em si vão para o armazenamento de arquivos, não para o banco.
**Plataforma de vídeo, no estilo YouTube.** Meio bilhão de visualizações por dia dão uns cinco mil e oitocentos acessos aos metadados por segundo. No pico, uns dezessete mil. Parece muito, mas é leitura repetida dos mesmos vídeos populares: cache e réplicas resolvem. O peso de verdade está nos arquivos de vídeo, não no banco.
**Encurtador de links.** Aqui o número que assusta é outro: cem milhões de links por dia, guardados por dez anos, dão trezentos e sessenta e cinco bilhões de linhas, uns trinta e seis terabytes. É o **volume guardado** que torna o particionamento uma pergunta real.
E complete a conta, porque ela costuma parar na metade. Esses trinta e seis terabytes supõem uns cem bytes por linha. Some os índices, algo como quarenta por cento a mais, e multiplique pelas cópias que você mantém, digamos três. São uns cento e cinquenta terabytes de disco. O número que decide é o de disco, não o de dado.
Repare: nos três, quem decidiu foi um número, não o nome do banco.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança. Prato "começar com Postgres": "um banco, transações, JSONB, busca de texto", e um cartão pequeno "escalar a escrita além de uma máquina dá trabalho (módulo 11)". Prato "banco distribuído desde o dia 1": "escala horizontal pronta", "sem junção", "modelar por consulta", "mais um sistema para operar".

**NARRAÇÃO:**
Começar com um banco relacional, como o PostgreSQL, cobre documento, busca de texto e transação num lugar só. O preço aparece quando a escrita não cabe numa máquina: aí particionar dá trabalho, e esse é assunto do módulo onze.
Começar com um banco distribuído compra essa escala antes da hora, e você paga com junções perdidas, modelagem amarrada às consultas e mais operação.

### 5. Da prática (≈ 1 min 5 s)

**TELA:** os guardanapos "Armazenamento de arquivos" e "Vídeo" lado a lado. No primeiro, o carimbo "Postgres: 35/s não pede banco distribuído". No segundo, o carimbo "Cassandra por padrão", que ganha um ✗ na cor de alerta e é trocado por "5.800/s: cache + réplicas". Embaixo, a regra: "decida por números, seja quem for que fala". Por fim, duas caixas que passam nos mesmos números, "banco A: 25 anos em produção" e "banco B: 2 anos" (valores de exemplo), e uma balança que pende para o A com a etiqueta "desempate: o mais provado e o que o time já opera".

**NARRAÇÃO:**
Um arquiteto que ensina system design deu, sem querer, a melhor lição desta aula. No caso do armazenamento de arquivos, ele fez a conta, achou trinta e cinco escritas por segundo e disse: escolher um banco altamente distribuído aqui pode até reprovar você na entrevista.
Já nos casos do vídeo e do encurtador, ele escolheu o Cassandra quase por padrão. Pela regra dele mesmo, o vídeo não pede: os números cabem em relacional com cache. O encurtador pode pedir, mas pelo volume guardado, não pela vazão.
**A regra vale para todo mundo, inclusive para quem ensina: decida por números.**
E uma opinião dele que vale contrapor: "o Postgres não serve para sistemas distribuídos". Instagram, Notion e Figma rodam Postgres particionado em escala grande.
E um desempate, opinião nossa: quando dois bancos passam nos mesmos números, escolha o mais velho e mais provado, e o que o time já sabe operar. A tecnologia que sobreviveu vinte anos tende a sobreviver mais vinte, e os defeitos dela já estão documentados.

### 6. Aprofundando (≈ 3 min 30 s)

**TELA:** o título "Aprofundando", com três etiquetas: "A1 o quórum na conta", "A2 o guardanapo do banco", "A3 um horário, uma reserva".

**NARRAÇÃO:**
Até aqui, o básico. Agora, as três contas por trás da árvore: quando ler da maioria garante o dado atual, como fazer o guardanapo do banco sem errar uma casa, e onde mora a garantia de uma reserva por horário.

#### A1 — O quórum na conta: R + W > N

**TELA:** três réplicas de um mesmo dado, "N = 3". Uma escrita acende **W** réplicas; uma leitura acende **R** réplicas; quando os dois grupos se cruzam, a réplica em comum brilha: "R + W > N → a leitura vê a última escrita confirmada". Três cenários em fila: "W = 2, R = 2 → 4 > 3: atual, cada operação espera duas"; "W = 2, R = 1 → 3, não é > 3: rápido, talvez velho", com a leitura caindo justo na réplica sem a escrita; "W = 3, R = 1 → 4 > 3: leitura rápida e atual, mas a escrita falha com uma réplica fora". Depois, um terminal `cqlsh` com `CONSISTENCY QUORUM;` e as palavras `ONE`, `QUORUM`, `ALL`, rotuladas "por consulta". Nota: "'ler da maioria' só garante o atual se a escrita também foi para a maioria". Por fim, o PostgreSQL com "ler do primário (atual)" e "ler da réplica (pode estar atrasada — aula 8.4)".

**NARRAÇÃO:**
Pense num banco que guarda cada dado em N réplicas. Cada escrita espera a confirmação de W réplicas, e cada leitura espera a resposta de R réplicas.
Se R mais W é maior que N, o grupo que leu e o grupo que escreveu têm pelo menos uma réplica em comum. E a leitura vê a última escrita confirmada.
Com três réplicas, veja três configurações.
Escrita e leitura em quórum, duas e duas: dois mais dois é quatro, maior que três. A leitura vê a última escrita, e cada operação espera duas réplicas.
Escrita em quórum e leitura em uma: dois mais um é três, não é maior que três. A leitura pode cair justo na réplica que ainda não recebeu a escrita. Rápido, talvez velho.
Escrita em todas e leitura em uma: três mais um é quatro, maior que três. Leitura rápida e atual. Mas a escrita falha se uma réplica estiver fora. Você troca disponibilidade de escrita por leitura barata.
É por isso que a árvore manda classificar a **configuração**, não o nome do banco. O mesmo Cassandra muda de lado conforme R e W. Nele, o nível se escolhe **por consulta**, com nomes como "one", "quorum" e "all".
E repare: "ler da maioria" só garante o dado atual se a escrita também foi para a maioria.
No PostgreSQL com réplicas, o ajuste equivalente é **de onde** você lê: do primário, que é atual, ou da réplica, que pode estar atrasada, como na aula passada.

#### A2 — O guardanapo do banco, linha por linha

**TELA:** um guardanapo com quatro linhas: "1 média por segundo = eventos por dia ÷ 86.400"; "2 pico = média × fator de pico (o seu; 3 e 10 são exemplos)"; "3 volume guardado = itens por dia × dias de retenção × bytes por item"; "4 volume em disco = volume guardado × (1 + fração dos índices) × cópias". Nota: "método da aula 5.5". Depois, a conferência: "86.400 ≈ 100.000 → 'por dia ÷ 100.000' dá um pouco menos, mesma ordem". O exemplo: "2.000.000 ÷ 100.000 ≈ 20/s" ao lado de "2.000.000 ÷ 86.400 ≈ 23/s", e um carimbo "mesma ordem: passou". Um terceiro resultado, "230/s", aparece riscado: "uma casa escorregou".

**NARRAÇÃO:**
O guardanapo do banco usa o método da aula cinco ponto cinco, em quatro linhas.
Um: a média por segundo é o número de eventos por dia, dividido por oitenta e seis mil e quatrocentos, os segundos de um dia.
Dois: o pico é a média vezes o fator de pico. Use o seu, medido ou estimado; três e dez são só exemplos.
Três: o volume guardado é itens por dia, vezes dias de retenção, vezes bytes por item.
Quatro: o volume em disco é o volume guardado, vezes um mais a fração dos índices, vezes o número de cópias.
Agora, a conferência que pega o erro de dez vezes. Oitenta e seis mil e quatrocentos é quase cem mil. Então "por dia, dividido por cem mil" dá um número um pouco **menor** que o certo, mas da mesma ordem de grandeza. Se a sua conta exata deu dez vezes mais, ou dez vezes menos, uma casa decimal escorregou.
Exemplo: dois milhões de eventos por dia, dividido por cem mil, dá uns vinte por segundo. A conta exata dá uns vinte e três. Mesma ordem: a conta passou.

#### A3 — "Um horário, uma reserva": a garantia mora no banco

**TELA:** o código:
```sql
CREATE TABLE reservas (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  medico_id  bigint NOT NULL,
  horario    timestamptz NOT NULL,
  paciente_id bigint NOT NULL,
  UNIQUE (medico_id, horario)
);
```
A linha `UNIQUE (medico_id, horario)` acende, com a nota "restrição de unicidade, aula 3.2". Duas pessoas tocam no mesmo horário ao mesmo tempo; as duas inserções chegam ao banco; a primeira a confirmar ganha, a outra recebe `duplicate key value violates unique constraint` (código `23505`), e o app mostra "este horário acabou de ser ocupado, escolha outro". Ao lado, o jeito errado: "conferir 'está livre?' no código → inserir", com uma terceira pessoa entrando no vão entre as duas setas.

**NARRAÇÃO:**
Por fim, a regra do app de clínicas: um horário, uma reserva. Ela se escreve como restrição de unicidade, que você viu na aula três ponto dois.
Na tabela de reservas da tela, a última linha diz: o par médico e horário não pode se repetir.
Se duas pessoas tentam o mesmo horário ao mesmo tempo, as duas inserções chegam ao banco. A primeira a confirmar ganha. A outra recebe um erro de chave duplicada, com o código vinte e três mil quinhentos e cinco. E o app trata esse erro como "este horário acabou de ser ocupado, escolha outro".
Conferir antes no código, "o horário está livre?", e depois inserir não basta. Entre a conferência e a inserção, outra pessoa pode reservar.
É essa garantia, que precisa ler o dado atual, que a segunda pergunta da árvore manda proteger.

### 7. Com a IA (≈ 1 min 20 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve). O primeiro pedido: "Qual banco devo usar para o meu app de agendamento de clínicas?" A primeira resposta começa com um nome de banco, "MongoDB, por ser flexível e escalável", e ganha um ✗ na cor de alerta. O pedido é reescrito: "Antes de citar qualquer banco, responda às quatro perguntas da árvore para este app: como o dado é lido, que operação precisa do dado atual, quantos (com o pico) e quem vai operar." A nova resposta passa pelas quatro, e na segunda aparece "sim: um horário, uma reserva"; ao lado, um cartão "confira": "a regra que precisa do dado atual apareceu? ✓"; "o banco veio no fim, depois dos números? ✓". Carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo é o Claude Code, mas vale para qualquer assistente.
Se você perguntar à IA qual banco usar, ela tende a responder com um nome, e muitas vezes com o que está na moda. É a resposta errada que começa com um nome.
Mude o pedido: mande responder às quatro perguntas da árvore antes de citar qualquer banco. Agora a resposta passa pelo jeito de ler, pela operação que precisa do dado atual, pelos números e por quem opera. Confira se a garantia do app apareceu. Aqui apareceu: um horário, uma reserva. E se o nome do banco veio no fim, como consequência.

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Faça o guardanapo do banco para 2 milhões de agendamentos por dia, guardados por 5 anos, e escreva a tabela de reservas." A resposta mostra um guardanapo; a linha "2.000.000 ÷ 86.400 ≈ 230/s" ganha um círculo, "confira esta", e ao lado a conferência da A2: "÷ 100.000 ≈ 20/s → a conta certa dá ~23/s: uma casa escorregou". A linha do volume em disco, "itens × dias × bytes", ganha a etiqueta "e os índices? e as cópias?". Depois, a tabela de reservas sem `UNIQUE (medico_id, horario)` e, no código, "`if horario_livre(): inserir()`"; o vão entre as duas chamadas acende na cor de alerta, com uma terceira pessoa entrando nele, e a linha da A3 aparece no lugar. Por fim, a frase da IA "use Cassandra com leitura QUORUM, assim a leitura é sempre atual" ganha a pergunta "e a escrita, em quantas? R + W > N?".

**NARRAÇÃO:**
Agora, aprofundando. Peça à IA o guardanapo da parte dois e a tabela de reservas da parte três.
No guardanapo, confira duas coisas. A divisão por oitenta e seis mil e quatrocentos, que é onde os números saem dez vezes errados: divida por cem mil de cabeça e compare a ordem. E se o volume guardado inclui índices e cópias.
Na tabela, procure a restrição de unicidade de médico e horário. Se a IA conferir "está livre?" no código e depois inserir, falta a garantia: entre a conferência e a inserção, outra pessoa reserva.
E, se ela disser que ler em quórum garante o dado atual, pergunte em quantas réplicas a escrita foi. Só R mais W maior que N garante.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: escolha o banco pelo acesso, pela consistência por operação e pelos números com pico. Classifique a configuração, não o produto.
No próximo módulo: como mudar um sistema sem quebrar quem já usa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um app de agendamento para clínicas: 20 mil agendamentos por dia, pico de 10 vezes a média às 8h, nenhum horário pode ser reservado duas vezes, e cada clínica vê um relatório mensal. Percorra as quatro perguntas e diga onde mora cada dado (valores de exemplo). *(→ §2, A2, A3)*
2. "O banco X é AP." Por que essa frase, sozinha, é imprecisa? *(→ §2, A1)*
3. Um sistema recebe 40 escritas por segundo no pico e guarda poucos gigabytes por ano. Um colega propõe um banco distribuído "para escalar". Qual é a sua resposta, com números? *(→ §3, §4)*

<details><summary>Respostas</summary>

1. Lido por chave e com junções (clínica, médico, paciente, horário). A reserva precisa do dado atual: a garantia de "um horário, uma reserva" mora numa restrição de unicidade no banco, numa transação. Quantos: 20.000 ÷ 86.400 ≈ 0,23 por segundo; no pico, ≈ 2,3 por segundo; cabe com folga num relacional de uma máquina. Quem opera: um serviço gerenciado do banco que o time conhece. O relatório mensal lê uma tabela de resumo ou uma réplica, nunca a decisão de reserva (§2; a conta em A2; a restrição em A3).
2. Porque o comportamento depende da configuração: o mesmo banco pode ler de uma réplica (rápido, talvez desatualizado) ou da maioria (mais consistente, mais lento). Classifica-se a configuração, e a pergunta é se dá para ajustar a consistência por operação (§2; a conta do quórum em A1).
3. Quarenta escritas por segundo e poucos gigabytes cabem com folga num banco relacional de uma máquina. O banco distribuído traria custo de operação e perda de junções sem nenhum número que o peça (§3, §4).
</details>

---

## Exercício (≈ 30 min, fora do vídeo) · projeto-espinha

**Capacidade nova do seu projeto neste módulo: a decisão de dados registrada, com números, e a busca no degrau certo.**

1. Faça o guardanapo do seu projeto: escritas por segundo, leituras por segundo e volume guardado em três anos, todos com fator de pico. Use valores de exemplo se ainda não tiver tráfego real, e diga de onde veio cada número.
2. Percorra as quatro perguntas da árvore para cada dado principal do projeto. Para cada um, escreva: onde ele mora, que operação precisa dele atual, e se algum número pede outro tipo de banco.
3. Escreva o registro de decisão (o mesmo formato da aula 0.5): "escolhemos X porque estes números; mudaremos quando este número passar de Y".
4. Se o projeto tem busca de texto, suba para o segundo degrau da escada da aula 8.2: coluna gerada, índice e ordenação por relevância (o SQL está na parte A1 do "Aprofundando" da aula 8.2).
5. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para revisar o seu registro de decisão e apontar o número mais fraco. Antes de aceitar a crítica, refaça a conta você mesmo.

## Frase-resumo

> **Escolha o banco pelo acesso, pela consistência por operação e pelos números com pico. Classifique a configuração, não o produto.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Padrão de acesso | como o dado é lido e escrito: por chave, com junções, por busca, por agregação |
| Consistência por operação | decidir, para cada operação, se ela precisa do dado mais atual ou se pode ler um pouco atrasado |
| Fator de pico | quantas vezes o pico passa da média; toda estimativa usa o pico |
| Partição de rede | quando parte das máquinas deixa de conseguir falar com a outra parte |
| PACELC | eixo de decisão: na partição, disponibilidade ou consistência; sem partição, latência ou consistência |
| Consistência ajustável | escolher, por consulta, de quantas réplicas ler ou em quantas escrever (ex.: ONE, QUORUM, ALL no Cassandra) |
| Quórum | a maioria das réplicas; com 3 réplicas, o quórum é 2 |
| Metadado | dado sobre o arquivo (nome, dono, tamanho, onde está), guardado no banco; o arquivo vai para o armazenamento de arquivos |
| Registro de decisão | anotação curta da escolha, dos números que a justificam e do número que faria mudar |
| Volume em disco | o dado guardado mais os índices, vezes o número de cópias; é ele que decide o tamanho da máquina ou o particionamento |
| Fator de replicação (N) | quantas cópias de cada dado o sistema mantém |
| R e W | de quantas réplicas uma leitura espera resposta (R) e quantas precisam confirmar uma escrita (W) |
| Restrição de unicidade (`UNIQUE`) | regra do banco que recusa duas linhas com o mesmo valor numa coluna ou combinação de colunas |
