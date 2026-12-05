# Aula 12.2 — Níveis de isolamento

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~4,9 min de narração (≈ 859 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno escolhe o isolamento certo para cada caso: sabe o que o nível padrão deixa passar (leitura torta, atualização perdida, *write skew*) e quando subir o nível de uma transação, aceitando refazê-la. |
| Pré-requisito | Aula 12.1 (condição de corrida) · Aula 3.3 (transações e ACID) |
| Fontes (internas, não narradas) | **Lacuna do especialista** (ele só nomeia as letras do ACID); gancho: E1, vídeo `E1:V17` [11:01] (a confusão entre o "C" e o "I"). Núcleo: DDIA cap. 7 (read committed, snapshot isolation, atualização perdida, *write skew*, o caso dos médicos de plantão, fantasmas e materializar o conflito, SSI vs. 2PL) · docs do Postgres, *Transaction Isolation* (padrão READ COMMITTED; REPEATABLE READ implementado como snapshot; SERIALIZABLE com SSI e erro de serialização) · Berenson et al., *A Critique of ANSI SQL Isolation Levels*, 1995 (os nomes do padrão são ambíguos) · docs do Postgres, *Appendix A. PostgreSQL Error Codes* (40001 serialization_failure, 40P01 deadlock_detected) e a recomendação de refazer a transação inteira |
| Precisão ensinada (⚠) | o nome do nível não diz o comportamento: o mesmo nome significa coisas diferentes em bancos diferentes (o REPEATABLE READ do Postgres é snapshot; o "serializable" de alguns bancos também é); o *write skew* passa até pelo snapshot, porque cada transação escreve numa linha diferente |
| Aplicação de referência | carteira digital com duas contas (simulada) · escala de plantão médico, o *write skew* (simulada) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): o laço de nova tentativa com regras (transação inteira, poucas tentativas, só erro de serialização ou impasse, nada externo dentro); bloco novo "Com a IA"; teste 3 vira cenário |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o "I" que todo mundo pula (≈ 30 s)

**TELA:** as quatro letras A, C, I, D em fila. O "C" está aceso por engano; uma mão risca e acende o "I". Embaixo do "I": "o que uma transação enxerga das outras que estão rodando ao mesmo tempo".

**NARRAÇÃO:**
Na aula anterior, a venda dupla foi impedida pelo **isolamento**, a letra "I" do ACID. É a letra que mais gente pula.
Isolamento responde a uma pergunta: **enquanto a minha transação roda, o quanto ela enxerga das outras que estão rodando ao mesmo tempo?**
O ideal seria cada transação rodar como se estivesse sozinha. Isso existe e se chama **serializável**. Só que custa caro. Por isso os bancos oferecem níveis mais fracos, e, nos bancos tradicionais, o padrão quase nunca é o mais forte.

### 2. A escada de níveis (≈ 1 min 15 s)

**TELA:** uma escada de três degraus (padrão P19). Cada degrau tem o nome do nível e, ao lado, a anomalia que ele bloqueia, com um ✓.
- Degrau 1, "read committed (padrão no Postgres)": ✓ "não lê o que ainda não foi confirmado".
- Degrau 2, "snapshot (no Postgres: repeatable read)": ✓ "lê uma foto tirada no começo".
- Degrau 3, "serializável": ✓ "como se fosse uma de cada vez".
Ao lado da escada, uma seta "mais forte = mais transações refeitas".

**NARRAÇÃO:**
Pense numa escada de três degraus.
**Degrau um, read committed**, o padrão no Postgres. A sua transação nunca lê um dado que outra ainda não confirmou. Parece suficiente, mas deixa passar duas anomalias que você vai ver já já.
**Degrau dois, snapshot.** A sua transação lê o banco como numa **foto tirada no começo dela**. O que os outros confirmarem depois não aparece. No Postgres, esse nível se chama *repeatable read*.
**Degrau três, serializável.** O banco garante que o resultado é o mesmo de rodar as transações uma de cada vez. Quando ele percebe que isso não vai dar, cancela uma delas ou faz uma esperar, e a cancelada **tenta de novo**.
Quanto mais alto o degrau, menos anomalias e mais transações refeitas.

### 3. O que o padrão deixa passar: a carteira (≈ 1 min)

**TELA:** uma carteira digital simulada com duas contas: "corrente R$ 500" e "poupança R$ 500" (valores de exemplo). Linha do tempo: um relatório lê a corrente (500). Uma transferência de R$ 100 da poupança para a corrente é confirmada (corrente 600, poupança 400). O relatório lê a poupança (400). Total no relatório: "R$ 900", em alerta. Ao lado, um segundo quadro: duas transações leem o saldo 500, cada uma soma 50 e grava 550; resultado 550 em vez de 600, em alerta.

**NARRAÇÃO:**
Uma carteira digital com duas contas, quinhentos reais em cada.
Um relatório começa e lê a conta corrente: quinhentos. Nesse instante, uma transferência de cem reais da poupança para a corrente é confirmada. O relatório segue e lê a poupança: quatrocentos. Total no relatório: novecentos reais. Cem reais sumiram.
Isso é a **leitura torta**. No read committed ela passa, porque cada leitura viu um dado confirmado, só que de momentos diferentes. O snapshot resolve: o relatório inteiro lê a mesma foto.
A outra anomalia você já conhece: dois depósitos leem o mesmo saldo e cada um grava a sua soma. Um apaga o outro. É a **atualização perdida**. Em bancos como o Postgres, o snapshot detecta e cancela uma das duas. Mas nem todo banco faz isso, mesmo com o mesmo nome de nível.

### 4. O caso que passa até pelo snapshot: o plantão (≈ 1 min)

**TELA:** uma escala de plantão simulada: "Dra. Carla: de plantão" e "Dr. Davi: de plantão". Regra no topo: "pelo menos 1 de plantão". Duas linhas do tempo paralelas: cada um checa "quantos de plantão? 2" e grava "eu saio". Cada um muda uma linha diferente. Resultado: "0 de plantão", em alerta. No fim, só o degrau "serializável" da escada acende.

**NARRAÇÃO:**
Agora um hospital. A regra é: **pelo menos um médico de plantão**. Dois estão escalados, a doutora Carla e o doutor Davi. Os dois passam mal e clicam em "sair do plantão" ao mesmo tempo.
Cada transação pergunta: quantos estão de plantão? Dois. Então posso sair. Cada uma grava a própria saída. Resultado: **ninguém de plantão**.
Repare que nenhuma linha foi escrita duas vezes. Cada um mudou a própria linha. Por isso o snapshot não percebe nada. Isso se chama ***write skew***: duas transações leem a mesma situação e escrevem em lugares diferentes, quebrando juntas uma regra que vale para o conjunto.
Só o **serializável** pega esse caso. A alternativa é travar de propósito as linhas que você leu antes de decidir. Mas isso só funciona se as linhas já existem: se a regra conta linhas que ainda vão nascer, trave uma linha de contador criada para isso, ou use uma restrição.

### 5. O que você abre mão (≈ 50 s)

**TELA:** a balança. Prato "nível mais alto": "menos anomalias". Prato oposto: "transações canceladas, laço de nova tentativa, mais espera na disputa". Depois, o laço desenhado como um anel com três etiquetas: "refaz a transação inteira" · "até 3 vezes, com espera curta e sorteada" (valores de exemplo) · "só para erro de serialização (no Postgres, código 40001) ou impasse". Um envelope "e-mail" tenta sair de dentro do anel e é barrado: "efeito externo só depois do commit".

**NARRAÇÃO:**
A troca: subir de nível compra correção e cobra em transações canceladas. Com serializável, a sua aplicação **precisa** de um laço que refaz a transação quando o banco a recusa. Sem esse laço, o usuário vê um erro que não é dele.
E o laço tem regras. Ele refaz a transação **inteira**, desde a primeira leitura, porque a decisão foi tomada sobre dados que mudaram. Tenta poucas vezes, com uma espera curta e sorteada entre as tentativas. E só reage ao erro de serialização ou de impasse, que o banco sinaliza com um código próprio, não a qualquer erro.
Um cuidado extra: nada que saia do banco, como um e-mail ou uma chamada a outro serviço, pode acontecer dentro de uma transação que pode ser refeita. Senão o e-mail sai duas vezes. Esse problema volta inteiro na aula sete deste módulo.

### 6. Da prática (≈ 40 s)

**TELA:** uma etiqueta "nome do nível" com um ponto de interrogação, e embaixo dois bancos genéricos com a mesma etiqueta e comportamentos diferentes. Depois, uma lista curta: "1. padrão + escrita atômica ou restrição · 2. subir o nível só na transação que precisa · 3. testar com duas sessões".

**NARRAÇÃO:**
Aqui o conselho é nosso, vindo da literatura e de quem opera banco. Primeiro: **o nome do nível não garante o comportamento**. O mesmo nome significa coisas diferentes em bancos diferentes. Leia a documentação do seu banco e teste.
Segundo, na nossa opinião: fique no padrão e feche os pontos críticos com escrita atômica ou restrição, como na aula anterior. Suba o nível só na transação que tem uma regra sobre o conjunto, como o plantão, e já com o laço de nova tentativa.

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "roteiro com duas sessões que reproduz o plantão no meu banco + o que cada nível faz nele". Ao lado, um cartão "confira", com dois itens: "isolamento serializável ligado para o banco inteiro? ✗ (só na transação da regra)" e "laço que refaz só o último comando, tenta para sempre ou pega qualquer erro? ✗".

**NARRAÇÃO:**
Com a IA, peça o roteiro das duas sessões e peça para ela explicar, antes, o que o **seu** banco faz em cada nível. Depois confira duas coisas.
Primeiro, se ela subiu o isolamento do banco inteiro para serializável, numa configuração global. A regra pede o nível alto só na transação que protege o conjunto.
Segundo, o laço de nova tentativa. É comum a IA refazer só o último comando, tentar para sempre ou capturar qualquer erro. O certo é refazer a transação inteira, poucas vezes, e só para o erro de serialização ou de impasse.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: cada nível de isolamento bloqueia algumas anomalias e deixa outras passar. Saiba o que o seu padrão deixa passar e suba só onde a regra pede.
Na próxima aula: saímos de uma máquina só. O que dá errado quando o sistema vira vários computadores.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um relatório soma as duas contas de um cliente e, às vezes, mostra cem reais a menos. Que anomalia é essa e qual nível a resolve?
2. Por que o caso do plantão passa até pelo snapshot?
3. Você subiu a transação "sair do plantão" para serializável. Agora, de vez em quando, um médico vê a mensagem "erro de serialização" na tela. O que falta no código, e que cuidados esse código precisa ter?

<details><summary>Respostas</summary>

1. Leitura torta (*read skew*): o relatório leu cada conta em um momento diferente. O snapshot resolve, porque o relatório inteiro lê a mesma foto.
2. Porque cada transação escreve numa linha diferente; nenhuma linha é escrita duas vezes. A regra quebrada vale para o conjunto ("pelo menos um de plantão"). Só o serializável, ou travar as linhas lidas, pega o caso. Travar as linhas lidas só serve porque elas existem; se a regra conta linhas que ainda vão ser inseridas, é preciso travar uma linha de contador, usar o serializável ou uma restrição.
3. Falta o laço de nova tentativa: quando não consegue garantir a ordem, o banco cancela uma transação (ou, em bancos que travam, faz uma esperar e às vezes cancela por impasse), e a aplicação precisa refazê-la. Cuidados: refazer a transação inteira, desde a primeira leitura; poucas tentativas, com espera curta e sorteada; reagir só ao erro de serialização ou de impasse; e não disparar nada fora do banco (e-mail, chamada a outro serviço) dentro da transação que pode ser refeita.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Descubra o nível de isolamento padrão do banco do seu projeto-espinha (ou da loja do aluno). Escreva o nome **e** o que ele significa naquele banco, pela documentação oficial.
2. Ache no seu projeto uma regra que vale para um **conjunto** de linhas ("no máximo 10 pedidos por horário de retirada", "pelo menos um administrador por loja"). Ela corre risco de *write skew*? Atenção ao "no máximo 10 pedidos": o 11º pedido é uma linha que ainda não existe, então travar as linhas lidas (`FOR UPDATE`) não adianta. Escolha uma saída: uma linha de contador por horário que toda transação trava, o nível serializável ou uma restrição no banco.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, um roteiro com **duas sessões de banco abertas ao mesmo tempo** que reproduza o caso do plantão no seu banco. Rode no padrão e no serializável. Antes de rodar, escreva o que você espera ver; depois, compare.

## Frase-resumo

> **Cada nível de isolamento bloqueia algumas anomalias e deixa outras passar. Saiba o que o seu padrão deixa passar e suba só onde a regra pede.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Isolamento | o quanto uma transação enxerga das outras que rodam ao mesmo tempo |
| Serializável | o resultado é o mesmo de rodar as transações uma de cada vez |
| Read committed | nunca lê dado ainda não confirmado; é o padrão do Postgres |
| Snapshot (*snapshot isolation*) | a transação lê o banco como uma foto tirada no começo dela; no Postgres, chama-se *repeatable read* |
| Leitura torta (*read skew*) | ler partes de um conjunto em momentos diferentes e ver um total que nunca existiu |
| Atualização perdida (*lost update*) | duas escritas sobre a mesma leitura; uma apaga a outra |
| *Write skew* | duas transações leem a mesma situação e escrevem em linhas diferentes, quebrando juntas uma regra do conjunto |
| Laço de nova tentativa | código que refaz a transação inteira quando o banco a cancela por conflito; poucas tentativas, só para erro de serialização ou impasse |
| Erro de serialização | aviso do banco de que não conseguiu garantir o resultado serializável e cancelou a transação (no Postgres, código `40001`) |
| Impasse (*deadlock*) | duas transações esperando uma pela outra; o banco cancela uma delas |
