# Aula 11.2 — Réplicas de leitura e atraso de replicação

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Duração-alvo | ~5,4 min de narração (≈ 940 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica como funcionam a primária e as réplicas de leitura, de onde vem o dado "velho" (atraso de replicação) e separa **leitura de decisão** (vai à primária, dentro da transação) de **leitura de exibição** (pode ir à réplica); aplica "ler as próprias escritas" pela posição no log e mantém na primária a requisição que acabou de escrever. |
| Pré-requisito | Aulas 3.3 (transações), 6.6 (cache) e 11.1 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V04` [13:30–16:31] (réplica de leitura separa escrita e leitura no nível do banco; não é CQRS) · `E1:V28` [09:31–12:00] (saldo antigo numa réplica deixa transferir de novo) · `E1:V32` [14:00–18:32] (separar escrita e leitura é só configuração no ORM; o problema é a consistência) · `E1:V26` [05:01] (réplica escala leitura) · DDIA cap. 5 (log de replicação, atraso, ler as próprias escritas, leituras monotônicas) · S3-P2 §3 #2 · S3 insights I2-52 (a janela do atraso é a consistência eventual) e I2-54 (separar conexões é fácil; o raciocínio de consistência é o difícil) · DDIA cap. 5 (ler as próprias escritas lembrando a posição da última escrita no log) · documentação do PostgreSQL (`pg_current_wal_lsn`, `pg_last_wal_replay_lsn`) e do MySQL (`WAIT_FOR_EXECUTED_GTID_SET`) |
| Aplicação de referência | "postei e não apareceu no meu perfil" no Instagram, real (ver `../../APLICACOES-DE-REFERENCIA.md`). Só comportamento observável; nada sobre o banco interno do app. |
| Precisão (METODOLOGIA §4) | (1) primária e réplica, não os nomes antigos master/slave; (2) atraso normal é de milissegundos a poucos segundos, e cresce sob carga ou falha (a fonte fala em "horas ou dias", que é sintoma de problema, não o normal); (3) réplica escala leitura na horizontal, não escrita nem armazenamento; (4) a regra que falta na fonte: **nunca confira saldo numa réplica nem num cache**, decisão lê da primária dentro da transação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (14 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): "ler as próprias escritas" pela posição no log (não por tempo); seção "a armadilha da mesma requisição" (criar e buscar cai na réplica; a requisição que escreveu fica na primária); bloco "Com a IA"; pergunta 2 virou cenário · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (medir o atraso no PostgreSQL e no MySQL, com a armadilha da primária sem escrita e o `NULL` que não é zero; ler as próprias escritas pela posição no log, passo a passo; contas de dívida, tempo para alcançar e leitura somada; prender o usuário a uma réplica e réplica não é backup); teste com ponteiros; narração sem mudança (939 palavras) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** um Cliente (celular genérico) publica uma foto: um ponto de dado sai rumo ao servidor. A tela do celular abre o perfil, e a grade de fotos aparece **sem** a foto nova. Um gesto de "puxar para atualizar", e a foto aparece. Rótulo: "o post sumiu por 1 segundo" (valores de exemplo).

**NARRAÇÃO:**
Você publica uma foto, abre o seu perfil e ela não está lá. Puxa para atualizar, e ela aparece.
Não foi o seu celular, e não foi a internet. O mais provável é que você tenha lido de uma **cópia** do banco que ainda não tinha recebido o seu post.
Essa cópia se chama réplica de leitura, e o tempo que ela leva para receber o dado tem nome: **atraso de replicação**.

### 2. O conceito: primária, réplicas e o atraso (≈ 1 min 20 s)

**TELA:** um Banco de dados com o rótulo "primária". Três réplicas penduradas nele: cilindros do banco com contorno tracejado e o cinza "derivado". Toda seta de escrita (verde) entra só na primária. Da primária sai uma fita numerada, o "log de mudanças", que corre até cada réplica. As setas de leitura se espalham pelas réplicas. Sobre a terceira réplica, um cronômetro marca o atraso: "0,05 s" … "0,8 s" … e, quando a Rede fica congestionada, "40 s" com o halo de alerta (valores de exemplo).

**NARRAÇÃO:**
O desenho é simples. Um banco recebe **todas** as escritas: ele é a **primária**. Você ainda vai ouvir os nomes antigos, mestre e escravo; o curso usa primária e réplica.
Cada mudança que a primária grava entra num registro em ordem, um log de mudanças. As réplicas leem esse log e aplicam as mesmas mudanças, na mesma ordem. Assim cada uma vira uma cópia completa da primária.
E as leituras? Elas se espalham pelas réplicas. Como a maioria dos apps lê muito mais do que escreve, você ganha vazão de leitura adicionando cópias.
Só que copiar leva tempo. Entre a primária confirmar uma escrita e a réplica mostrar essa escrita existe uma janela: o atraso de replicação. Num sistema saudável, ele fica entre milissegundos e poucos segundos. Com a réplica sobrecarregada, ou com a rede com problemas, ele pode chegar a minutos.
Durante essa janela, a réplica responde com confiança um dado velho. **É isso que se chama consistência eventual: a cópia chega lá, mas não agora.**

### 3. A regra: leitura de decisão × leitura de exibição (≈ 1 min 10 s)

**TELA:** o quadro se divide em duas colunas. À esquerda, "exibição": feed, contagem de curtidas, catálogo, relatório, cada um com uma seta para uma réplica. À direita, "decisão": saldo antes de transferir, estoque antes de vender, permissão antes de liberar, cada um com uma seta para a primária, envolvida por uma moldura tracejada com o rótulo "transação" (padrão P20). Um cartão de saldo aparece na réplica com "R$ 1.000" e um ✗ grande na cor de alerta, com o rótulo "nunca aqui".

**NARRAÇÃO:**
Então toda leitura pode ir para a réplica? Não. A pergunta que decide é: **o que acontece se esta leitura vier alguns segundos atrasada?**
Se ela só **exibe** alguma coisa, como o feed, a contagem de curtidas ou o catálogo de produtos, alguns segundos de atraso não fazem mal. Essa é a leitura de exibição, e ela vai para a réplica.
Se ela serve para **decidir** alguma coisa, como "tem saldo para esta transferência?", "tem estoque para esta venda?" ou "este usuário pode fazer isto?", o atraso vira erro. Essa é a leitura de decisão.
Imagine um saldo de mil reais. Você transfere quinhentos. A primária já mostra quinhentos, mas a réplica ainda mostra mil. Se o sistema conferir o saldo na réplica, ele deixa você transferir de novo.
A regra fica assim: **nunca confira saldo numa réplica nem num cache. Leitura de decisão vai à primária, dentro da mesma transação da escrita.** Melhor ainda, a regra mora no próprio banco, como uma restrição que recusa saldo negativo.

### 4. Exemplo real: o post que some do perfil (≈ 1 min 10 s)

**TELA:** o celular do autor e o celular de um amigo, lado a lado. Sobre a seta do autor, uma etiqueta "minha última escrita: posição 1.042 do log"; cada réplica mostra até onde já aplicou ("1.040", "1.045"), e a leitura escolhe a que passou de 1.042. A seta de leitura do perfil do autor vai para a primária por "10 s" (um anel de contagem regressiva em volta da seta, padrão P21) e depois volta para as réplicas. O amigo lê da réplica e vê o post um instante depois. Num segundo quadro, um usuário alterna entre duas réplicas e o post aparece, some e aparece; depois ele fica preso a uma réplica só e o vai-e-volta para.

**NARRAÇÃO:**
Voltando ao perfil. Para quem **escreveu**, ver o próprio post é quase uma decisão: se ele sumir, a pessoa acha que perdeu e posta de novo.
A correção mais comum se chama **ler as próprias escritas**. Logo depois de escrever, as leituras do próprio autor vão para a primária por alguns segundos. Os outros usuários continuam lendo das réplicas, e para eles um segundo de atraso não faz diferença.
Os "alguns segundos" são um chute. A versão precisa guarda a **posição no log** da última escrita do usuário, um número que o banco devolve. A leitura dele só vai a uma réplica que já aplicou até aquela posição; se nenhuma chegou lá, vai à primária. Funciona com qualquer atraso, até com o de minutos.
Tem um segundo efeito estranho: o usuário atualiza, vê o post, atualiza de novo e ele some. Ele caiu numa réplica mais atrasada. A correção é prender cada usuário a uma mesma réplica, para que o tempo nunca ande para trás.

### 5. O que você abre mão (≈ 35 s)

**TELA:** a primária com uma pilha alta de escritas e as três réplicas, cada uma recebendo a mesma pilha inteira. Rótulo: "cada réplica guarda tudo e aplica tudo". Ao lado, um painel com "atraso por réplica" e um alarme.

**NARRAÇÃO:**
O preço das réplicas. Primeiro, o código precisa saber quais leituras aceitam atraso, e isso é decisão de produto, não de configuração.
Segundo, réplica não divide a escrita nem o espaço: cada réplica guarda tudo e aplica todas as escritas.
Terceiro, o atraso precisa ser medido o tempo todo, com alarme. Uma réplica atrasada em minutos deveria sair do rodízio de leitura.

### 6. A armadilha da mesma requisição (≈ 50 s)

**TELA:** linhas de vida (padrão P13): Servidor (API), primária e réplica. Uma requisição "criar pedido" faz a escrita na primária e, na linha seguinte do mesmo código, lê "buscar pedido criado"; um roteador automático manda essa leitura à réplica, que responde "não encontrado" com ✗ na cor de alerta. Depois, a mesma requisição com uma etiqueta "esta requisição escreveu: fica na primária até o fim", e a leitura volta com ✓.

**NARRAÇÃO:**
Um erro que pega muita gente vem do roteamento automático. Você liga uma opção que manda toda leitura para as réplicas. Uma requisição cria um pedido na primária e, na linha seguinte, busca esse mesmo pedido para devolver na resposta. A busca cai na réplica, que ainda não tem o pedido, e a tela mostra "não encontrado" para algo que acabou de ser criado.
A regra que evita isso: **depois que uma requisição escreve, o resto dela fica na primária.** E qualquer leitura feita dentro de uma transação vai junto com ela, para a primária.

### 7. Da prática (≈ 45 s)

**TELA:** um arquivo de configuração genérico com duas listas, "escrita: 1 endereço" e "leitura: 3 endereços", aparece em dois segundos. Ao lado, uma balança: "configurar: fácil" num prato leve e "decidir que leitura aceita atraso: difícil" num prato pesado. Por fim, um cartão "réplica ≠ CQRS (aula 13.6)".

**NARRAÇÃO:**
Duas coisas de quem trabalha com isso.
Separar escrita e leitura é fácil: a maioria dos frameworks aceita uma conexão de escrita e uma lista de conexões de leitura, e pronto. O difícil é o raciocínio que vem depois: qual leitura pode chegar atrasada. É aí que nascem os erros de saldo.
E não confunda réplica com CQRS. Réplica é o mesmo modelo de dados copiado. CQRS separa modelos diferentes para escrever e para ler, e você vai ver isso no módulo treze. A réplica é só a porta de entrada.

### 8. Com a IA (≈ 30 s)

**TELA:** uma janela de conversa genérica gera a configuração de "escrita: primária; leitura: réplicas" e um trecho de código. Duas linhas acendem na cor de alerta: "conferir saldo → conexão de leitura" e "criar e depois buscar → conexão de leitura". Um cartão de conferência ao lado: "esta leitura decide algo?" e "esta requisição já escreveu?".

**NARRAÇÃO:**
A IA monta a separação entre escrita e leitura em minutos. O que ela não sabe é qual leitura decide alguma coisa no seu negócio.
Revise dois pontos. Ela costuma mandar para a réplica toda consulta de leitura, inclusive a que confere saldo, estoque ou permissão. E ela não prende na primária a requisição que acabou de escrever. Dê a ela a sua lista de leituras de decisão, e peça um teste que simule um segundo de atraso.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a primária recebe as escritas e as réplicas copiam com atraso. Exibição pode ler da réplica. Decisão lê da primária, dentro da transação.
Na próxima aula: esperar ou não esperar a réplica confirmar, a escolha entre replicação síncrona e assíncrona.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um e-commerce confere o estoque numa réplica antes de confirmar a venda. Qual o risco? (→ §3)
2. O painel mostra uma réplica com três minutos de atraso, e chegam reclamações de "meu pedido sumiu" logo depois de comprar. O que você faz agora, e o que muda para isso não voltar? (→ §2, §4, §5, A1, A2)
3. O autor de um post não vê o próprio post logo depois de publicar. Que técnica corrige isso sem mandar todas as leituras para a primária? (→ §4, A2)

<details><summary>Respostas</summary>

1. A réplica pode estar atrasada e mostrar estoque que já foi vendido: o sistema vende o que não tem. Leitura de decisão vai à primária, dentro da transação (e, se possível, com uma restrição no banco) (§3).
2. Agora: tirar a réplica atrasada do rodízio de leitura (o normal é de milissegundos a poucos segundos; minutos é problema, §2) e investigar a causa (carga, rede, consulta longa na réplica). Para não voltar: alarme de atraso medido de verdade (A1) com retirada automática do rodízio (§5), e "ler as próprias escritas" pela posição no log, para o comprador ver o próprio pedido mesmo com uma réplica atrasada (§4, A2).
3. Ler as próprias escritas: logo depois de escrever, as leituras do próprio autor vão para a primária, ou para uma réplica que já aplicou até a posição da escrita dele no log; os outros usuários continuam lendo das réplicas (§4, A2).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Use um app que você conhece bem (ou a loja do aluno, o projeto-espinha padrão do curso).

1. Liste dez leituras que esse app faz. Para cada uma, marque **decisão** ou **exibição** e escreva, em uma linha, o que aconteceria se ela viesse cinco segundos atrasada.
2. Para as leituras de decisão, diga onde a regra deveria morar: na consulta à primária dentro da transação, numa restrição do banco, ou nas duas.
3. Escolha uma leitura de exibição em que o atraso incomoda o próprio autor (como o post no perfil) e descreva como aplicaria "ler as próprias escritas".
4. Opcional, com a IA que você usa: peça uma simulação pequena, em qualquer linguagem, com uma "primária" e uma "réplica" que recebe as escritas com um segundo de atraso. Faça a simulação conferir o saldo na réplica e veja a transferência dupla acontecer; depois corrija para conferir na primária. Explique a diferença com suas palavras antes de aceitar o código.

## Frase-resumo

> **A primária recebe as escritas e as réplicas copiam com atraso. Exibição pode ler da réplica; decisão lê da primária, dentro da transação. Nunca confira saldo numa réplica nem num cache.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Primária (líder) | o banco que recebe todas as escritas e as envia para as réplicas |
| Réplica de leitura (seguidora) | cópia da primária que aplica as mesmas mudanças e responde leituras |
| Log de mudanças (de replicação) | o registro em ordem das escritas da primária, que as réplicas leem e aplicam |
| Atraso de replicação (*replication lag*) | o tempo entre a primária confirmar uma escrita e a réplica mostrá-la |
| Consistência eventual | a garantia de que as cópias chegam ao mesmo valor, mas não de quando |
| Leitura de decisão | leitura que serve para permitir ou recusar uma ação; vai à primária, na transação |
| Leitura de exibição | leitura que só mostra algo ao usuário; tolera atraso e pode ir à réplica |
| Ler as próprias escritas (*read-your-writes*) | garantia de que quem escreveu vê a própria escrita logo em seguida |
| Leituras monotônicas | garantia de que o usuário nunca vê o dado "voltar no tempo" entre duas leituras |
| Posição no log | o número que marca até onde uma escrita está no log de mudanças; diz se uma réplica já a aplicou |
| Roteamento automático de leitura | opção do framework ou de um proxy que manda as leituras para as réplicas sem o código pedir |
| LSN (*log sequence number*) | o nome, no PostgreSQL, da posição no log (ex.: `3/A1B2C3D8`) |
| Batida (*heartbeat*) | linha atualizada na primária a cada poucos segundos, para o atraso da réplica poder ser medido mesmo sem outras escritas |

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional, para depois do vídeo. Também é conteúdo da aula: o banco de perguntas pode apontar para estes itens (A1 a A4).

### A1 · Medir o atraso de verdade (e a armadilha da madrugada)

O alarme de atraso (§5) precisa de um número. Onde ele está:

**PostgreSQL, na primária:**
```sql
SELECT client_addr, state, write_lag, flush_lag, replay_lag,
       pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS bytes_atras
FROM pg_stat_replication;
```
Uma linha por réplica. `replay_lag` é o tempo até a réplica **aplicar** (é o que importa para quem lê dela); `bytes_atras` é quanto log falta aplicar, em bytes.

**PostgreSQL, na réplica:**
```sql
SELECT now() - pg_last_xact_replay_timestamp() AS atraso;
```
É o tempo desde a última transação aplicada. **Armadilha:** se a primária não recebe nenhuma escrita (madrugada, sistema parado), esse número cresce sem parar, mesmo com a réplica em dia, porque não há nada novo para aplicar. Para não gerar alarme falso, compare também as posições no log (A2) ou grave uma "batida" periódica na primária (uma linha atualizada a cada poucos segundos).

**MySQL, na réplica:** `SHOW REPLICA STATUS\G` (nas versões anteriores à 8.0.22, `SHOW SLAVE STATUS\G`) e leia `Seconds_Behind_Source` (antes, `Seconds_Behind_Master`). Atenção: o valor **vazio** (`NULL`) não quer dizer zero: quer dizer que a replicação está parada. É o pior caso, não o melhor.

### A2 · "Ler as próprias escritas" pela posição no log, no PostgreSQL

A versão precisa de §4, passo a passo:

1. Depois de gravar, a aplicação pergunta à primária a posição atual do log: `SELECT pg_current_wal_lsn();` devolve algo como `3/A1B2C3D8` (a posição no log é chamada de **LSN**).
2. Guarda esse valor junto com a sessão do usuário (num cookie ou no cache), por alguns minutos.
3. Na próxima leitura desse usuário, pergunta à réplica até onde ela já aplicou e compara: `SELECT pg_last_wal_replay_lsn() >= '3/A1B2C3D8'::pg_lsn;`
4. Se a resposta for verdadeira, lê da réplica. Se não, tenta outra réplica ou vai à primária.

Outros bancos têm o mesmo mecanismo com outro nome (no MySQL, os identificadores globais de transação, os GTIDs). O princípio é sempre o mesmo: comparar posições, nunca chutar um tempo.

### A3 · Contas de réplica: quanto falta e quanto demora para alcançar

Três contas, com **valores de exemplo**:

- **Quantas mudanças a réplica está devendo:** atraso × taxa de escrita. Atraso de 3 s com 500 escritas por segundo = **1.500 mudanças** que quem lê da réplica não vê.
- **Quanto demora para a réplica alcançar:** se ela aplica mais rápido do que a primária escreve, a fila diminui na diferença. Atraso de 120 s, primária escrevendo 1.000 por segundo: a fila é de 120.000 mudanças. Se a réplica aplica 1.500 por segundo, ela recupera 1.500 − 1.000 = 500 por segundo, e leva 120.000 ÷ 500 = **240 s** (4 minutos) para zerar. Se ela aplica **menos** do que a primária escreve, o atraso só cresce: tire do rodízio e investigue.
- **Quanta leitura as réplicas somam:** cada réplica aguenta algumas milhares de consultas de exibição por segundo (meça a sua). Três réplicas de 4.000 = **12.000 por segundo** de exibição, com a primária livre para escritas e decisões. Lembre: cada réplica também gasta parte da máquina aplicando todas as escritas (§5).

### A4 · Prender o usuário a uma réplica, e o que a réplica não é

**Leituras monotônicas, na prática (§4):** escolha a réplica de cada usuário por uma conta fixa, por exemplo o resto da divisão do identificador do usuário pelo número de réplicas. O usuário 1.042 com três réplicas cai sempre na réplica 1.042 % 3 = 1. Se essa réplica sair do rodízio, ele passa para outra, e a conferência pela posição no log (A2) evita que o tempo ande para trás nessa troca.

**Réplica não é backup.** Um `DELETE` errado na primária chega às réplicas em milissegundos, como qualquer outra escrita. A réplica protege contra a máquina que cai; contra o erro de quem escreve, só o backup e a restauração que você cronometrou na aula 7.8.
