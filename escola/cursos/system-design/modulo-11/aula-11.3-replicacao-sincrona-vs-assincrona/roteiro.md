# Aula 11.3 — Replicação síncrona vs assíncrona

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Duração-alvo | ~10,7 min de narração (≈ 1.877 palavras a ~175 palavras/min; a seção "Aprofundando" tem ≈ 808 palavras; a seção "Com a IA" tem ≈ 302 palavras), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno escolhe entre replicação síncrona e assíncrona pela troca entre segurança do dado (durabilidade) e velocidade da escrita (latência), e sabe que a configuração usual é síncrona para uma réplica ou um quórum, assíncrona para o resto; traduz a escolha em RPO (quanto dado pode perder) e sabe que "gravou na réplica" não é "a réplica já mostra". |
| Pré-requisito | Aulas 1.7 (latência), 7.2 (redundância e failover), 11.2 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V28` [13:01–15:00] (síncrona durante uma falha de rede deixa a aplicação fora do ar; síncrona para muitas réplicas deixa tudo lento; assíncrona volta ao dado atrasado) · DDIA cap. 5 (síncrona, assíncrona e semissíncrona; perda de escritas confirmadas no failover assíncrono) · documentação do PostgreSQL (`synchronous_standby_names` com `ANY 1 (...)` e `FIRST n`; níveis de `synchronous_commit`, incluindo `remote_apply` e o ajuste por transação) · documentação do MySQL (replicação semissíncrona; `rpl_semi_sync_source_timeout`, padrão 10 s, depois volta a assíncrona) · S3 insight I2-55 (atualizar todas as cópias antes de confirmar falha se uma cópia cair) · documentação do PostgreSQL (`synchronous_commit`: `remote_write`, `on`, `remote_apply`; `synchronous_standby_names` com `ANY 1 (...)`) e do MySQL (`rpl_semi_sync_source_timeout`, padrão 10.000 ms) · **Checagem de fatos 2026-12-15:** caso do GitHub em 2012 conferido na fonte primária que o DDIA cita: "GitHub availability this week", 14/09/2012 (nó desatualizado assumiu como ativo; ids gerados pelo MySQL usados no Redis saíram de sincronia; eventos apareceram no painel de usuários errados), https://blog.github.com/news-insights/the-library/github-availability-this-week/ (lido 2026-12-15) · `rpl_semi_sync_source_timeout` padrão 10.000 ms e volta à replicação assíncrona; `rpl_semi_sync_source_wait_for_replica_count` padrão 1: https://dev.mysql.com/doc/refman/8.4/en/replication-options-source.html (lido 2026-12-15) |
| Aplicação de referência | banco (síncrona) × contador de curtidas (assíncrona), real (ver `../../APLICACOES-DE-REFERENCIA.md`). Comportamento observável e configurações públicas; nada sobre o desenho interno de um banco específico. |
| Precisão (METODOLOGIA §4) | A fonte mostra síncrona para **todas** as réplicas (vinte) e conclui que é lenta e frágil. Isso é verdade e é por isso que ninguém faz assim: a aula ensina síncrona para uma réplica ou um quórum, assíncrona para o resto. Também diz que síncrona garante que o dado existe em duas máquinas, não que toda réplica já o mostra. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (15 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): RPO e RTO nomeados (assíncrona = RPO do tamanho do atraso; síncrona = RPO zero para o confirmado); precisão "gravou no disco × aplicou" (níveis de `synchronous_commit`); bloco "Com a IA"; pergunta 2 virou cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; partes A1–A4 (configurar e conferir no PostgreSQL: `synchronous_standby_names` fixo, `FIRST` e `ANY`, os níveis de `synchronous_commit`, escolha por transação, `sync_state`; o semissíncrono do MySQL e o `Rpl_semi_sync_source_status` que cai para `OFF` em silêncio; contas de latência, escritas por segundo e perda em escritas; o que dá errado na troca de primária assíncrona, com o caso do GitHub de 2012 contado no DDIA); teste com ponteiros; narração sem mudança (836 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: carta registrada ou carta simples (≈ 30 s)

**TELA:** duas cartas lado a lado. À esquerda, "registrada": a pessoa espera no balcão até receber o comprovante ✓, com um relógio andando. À direita, "simples": a carta cai na caixa de correio e a pessoa já vai embora; o relógio quase não anda.

**NARRAÇÃO:**
Você pode mandar uma carta de dois jeitos. **Registrada**: você espera no balcão até ter o comprovante de que ela foi recebida. Demora, mas você tem certeza. **Simples**: você joga na caixa de correio e vai embora. É rápido, mas, se ela se perder, você nem fica sabendo na hora.
A primária tem essa mesma escolha toda vez que manda uma escrita para as réplicas.

### 2. O conceito: esperar ou não esperar a réplica (≈ 1 min 10 s)

**TELA:** linhas de vida (padrão P13): Servidor (API), primária e uma réplica, como três verticais. Primeiro, "síncrona": o ponto de dado vai à primária, segue para a réplica, volta um ✓ da réplica, e só então o ✓ chega ao servidor. Um relógio soma "+ 1 ida e volta". Depois, "assíncrona": o ponto vai à primária, o ✓ volta logo ao servidor, e só depois o ponto segue, tracejado, para a réplica.

**NARRAÇÃO:**
Na replicação **síncrona**, a primária só confirma a escrita para a aplicação depois que a réplica avisa que recebeu. O dado já existe em duas máquinas quando o usuário vê o "pronto".
Na replicação **assíncrona**, a primária grava no próprio disco, confirma na hora e manda para a réplica logo depois, sem esperar resposta.
A troca é direta. A síncrona é mais **segura**: se a primária pegar fogo um segundo depois, a escrita confirmada continua viva na réplica. A assíncrona é mais **rápida**: a escrita não paga a ida e volta até a outra máquina.
Esse custo é pequeno quando a réplica está perto: menos de um milissegundo no mesmo data center, uns um ou dois numa zona vizinha. Fica grande quando ela está em outra região: de dezenas a centenas de milissegundos em toda escrita.

### 3. O que dá errado em cada uma (≈ 1 min 20 s)

**TELA:** dois quadros. Embaixo deles, uma régua de tempo com duas marcas: "RPO: quanto dado posso perder" e "RTO: quanto tempo posso ficar fora". À esquerda, "assíncrona": a primária confirma três escritas ✓✓✓, e cai (✗ grande, padrão P14) antes de enviar as duas últimas. A réplica é promovida a primária, e as duas escritas confirmadas aparecem riscadas com o rótulo "perdidas". À direita, "síncrona": a réplica cai, e a seta de escrita fica parada na primária com um relógio girando e o rótulo "esperando…".

**NARRAÇÃO:**
Cada uma falha de um jeito.
Na assíncrona, imagine que a primária confirmou três escritas e caiu antes de enviar as duas últimas. Uma réplica é promovida para ocupar o lugar dela, como você viu na aula sete ponto dois. Só que as duas últimas escritas não estão lá. O usuário recebeu "pronto", e o dado sumiu. **Na assíncrona, a última janela de escritas pode se perder numa troca de primária.**
Na síncrona, o problema é o contrário. Se a réplica cair, ou se a rede até ela falhar, a primária fica esperando uma confirmação que não chega. Toda escrita trava. Você trocou perda de dado por sistema parado. Alguns bancos desistem de esperar: a replicação semissíncrona do MySQL, depois de dez segundos por padrão, volta a ser assíncrona. Troca a parada por uma perda silenciosa.
Essa troca tem os dois números que você cronometrou na aula sete ponto oito, restaurando o backup: o **RPO**, quanto dado você aceita perder, medido em tempo, e o **RTO**, quanto tempo o sistema pode ficar fora. Assíncrona dá um RPO do tamanho do atraso. Síncrona dá RPO zero para o que foi confirmado, e paga com latência e com o risco de parar.

### 4. A versão que se usa de verdade (≈ 1 min 10 s)

**TELA:** a primária com cinco réplicas. Primeiro, todas com setas sólidas e o rótulo "síncrona para todas", com um relógio enorme e um ✗: "a mais lenta manda; qualquer falha trava". O quadro muda: uma réplica fica com seta sólida e o rótulo "síncrona", as outras com setas tracejadas, "assíncronas". Por fim, três réplicas com o rótulo "qualquer 1 destas confirma" e uma delas caindo sem travar nada. Um cartão final, em três degraus: "recebeu" · "gravou no disco (padrão)" · "aplicou e já mostra (mais lento)".

**NARRAÇÃO:**
Uma ideia comum é "então faz síncrona para todas as réplicas e fica tudo consistente". Com vinte réplicas, cada escrita espera a mais lenta das vinte, e qualquer uma que caia trava tudo. É por isso que quase ninguém faz assim.
O que se usa na prática é o meio-termo: **síncrona para uma réplica, assíncrona para as outras.** Alguns bancos chamam isso de semissíncrona. Melhor ainda, você diz "qualquer uma destas três réplicas serve": a primeira que confirmar libera a escrita, e uma réplica caída não trava nada.
E um detalhe de precisão. Síncrona garante que o dado **existe** em duas máquinas. Ela não garante que todas as réplicas já **mostram** esse dado. Na configuração padrão do PostgreSQL, a confirmação chega quando a réplica gravou a mudança no disco, não quando a aplicou. Existe um nível que espera a réplica aplicar, mais lento. E as réplicas assíncronas continuam atrasadas. A regra da aula passada continua valendo: decisão lê da primária.

### 5. Exemplo real e o que você abre mão (≈ 45 s)

**TELA:** dois cartões. "Transferência no banco": seta sólida para uma réplica em outra zona, rótulo "perder = inaceitável". "Curtida": seta tracejada, rótulo "perder uma = aceitável, dá para recontar". Embaixo, uma régua: "segurança" de um lado, "velocidade" do outro, e cada cartão se posiciona nela.

**NARRAÇÃO:**
Agora pense em dois dados. Uma transferência num banco não pode sumir depois de confirmada: vale pagar a espera e manter uma réplica síncrona, de preferência em outra zona. Uma curtida pode se perder na rara queda da primária sem que ninguém sofra: assíncrona, e a escrita fica rápida.
Alguns bancos até deixam escolher **por transação**. Assim a mesma base trata a transferência de um jeito e a curtida de outro. O que você abre mão é sempre um dos lados: ou latência em toda escrita, ou a última janela de dados numa falha.

### 6. Da prática (≈ 40 s)

**TELA:** três portas, cada uma com um ✗: "síncrona e a rede caiu: fora do ar" · "síncrona para muitas: lento" · "assíncrona: dado atrasado". Uma quarta porta se abre com o rótulo "escolher por dado".

**NARRAÇÃO:**
Quem trabalha com isso costuma mostrar as três portas fechadas: síncrona com a rede caída deixa o sistema fora do ar, síncrona para muitas réplicas deixa tudo lento, assíncrona volta ao dado atrasado. **Não existe a configuração perfeita.**
A saída não é achar a porta mágica. É decidir **por dado**: quanto custa perder esta escrita, e quanto custa esperar por ela? Responda com números, e a configuração sai sozinha.

### 7. Aprofundando (≈ 4 min 35 s)

**TELA:** a carta registrada e a carta simples da abertura recuam. Na frente, o título **Aprofundando** e quatro marcadores: "A1 · configurar no PostgreSQL", "A2 · o semissíncrono do MySQL", "A3 · contas de latência e de perda", "A4 · a troca de primária que dá errado".

**NARRAÇÃO:**
Até aqui, o básico: esperar ou não esperar a réplica, o que dá errado em cada escolha e a versão que se usa de verdade. Agora, vamos aprofundar em quatro partes. Como se configura no PostgreSQL, o modo semissíncrono do MySQL, as contas de latência e de perda, e o que pode dar errado na troca de primária.

#### A1 — Como se configura no PostgreSQL (e como conferir)

**TELA:** a primeira configuração, na primária: `synchronous_standby_names`.
- `'r1'` → uma réplica fixa · se `r1` cair, as escritas travam (§3)
- `'FIRST 1 (r1, r2)'` → por prioridade: espera `r1`; se cair, espera `r2`
- `'ANY 1 (r1, r2, r3)'` → quórum: a primeira que confirmar libera (§4)
- vazio → nenhuma síncrona

**NARRAÇÃO:**
Duas configurações fazem todo o trabalho das seções quatro e cinco.
A primeira diz quem conta como réplica síncrona. Ela fica na primária, e tem quatro formas.
Uma réplica fixa, pelo nome. Se ela cair, as escritas travam, o problema da seção três.
"First 1", por prioridade: espera a primeira da lista; se ela cair, passa a esperar a segunda.
"Any 1", o **quórum**: a primeira das três que confirmar libera a escrita. É o "qualquer uma destas três" da seção quatro.
E vazio: nenhuma síncrona, tudo assíncrono.

**TELA:** a segunda configuração, `synchronous_commit`, como uma régua do mais rápido ao mais seguro:
`off` (nem o disco da primária) → `local` (disco da primária) → `remote_write` (réplica recebeu e entregou ao sistema operacional dela) → **`on` (padrão: disco da réplica)** → `remote_apply` (réplica aplicou; aparece para quem lê dela)

**NARRAÇÃO:**
A segunda diz o que "confirmou" quer dizer. Vá do mais rápido ao mais seguro.
Off: não espera nem o disco da própria primária. Uma queda dela pode perder as últimas transações, mesmo sem réplica nenhuma. O banco não fica corrompido; só perde o final.
Local: espera o disco da primária, e não espera réplica.
Remote write: espera a réplica receber e entregar ao sistema operacional dela.
On, que é o padrão: espera a réplica síncrona gravar no disco dela.
E remote apply: espera a réplica aplicar. Só aí a escrita aparece para quem lê dela. É o nível mais lento da seção quatro.

**TELA:** duas transações lado a lado. Curtida: `SET LOCAL synchronous_commit = off;` (ou `local`). Pagamento: sem nada, fica no padrão. Embaixo, a conferência:

```sql
SELECT application_name, sync_state FROM pg_stat_replication;
```

e quatro etiquetas possíveis: `sync` · `quorum` (grupo `ANY`) · `potential` (reserva de um `FIRST`) · `async`.

**NARRAÇÃO:**
E dá para escolher por transação, como pede a seção cinco. Na transação da curtida, você desliga a espera só para ela, com o comando da tela. A do pagamento fica no padrão.
Para conferir, a consulta da tela mostra, por réplica, o papel dela. Sync é síncrona. Quorum faz parte do grupo "any". Potential é a reserva de um "first". E async é assíncrona.

#### A2 — O semissíncrono do MySQL e o aviso que ninguém olha

**TELA:** a primária MySQL espera a confirmação de **recebimento** de N réplicas (`rpl_semi_sync_source_wait_for_replica_count`). Um cronômetro, `rpl_semi_sync_source_timeout = 10000` ms, chega a 10 s, e a primária passa para **assíncrona** sem parar. Nota: "versões antigas: 'master' e 'slave' no lugar de 'source' e 'replica'".

**NARRAÇÃO:**
No MySQL, existe a replicação **semissíncrona**. A primária espera que uma ou mais réplicas confirmem o recebimento, não a gravação. Uma variável diz quantas.
Outra variável diz quanto esperar. O padrão é dez mil milissegundos, os dez segundos da seção três. Passado esse tempo, a primária volta a ser assíncrona, sem parar o sistema.
Nas versões mais antigas, os nomes dessas variáveis usam "master" e "slave" no lugar de "source" e "replica".

**TELA:** a variável de estado `Rpl_semi_sync_source_status` trocando de `ON` para `OFF`, sem nenhum alarme tocar. Ao lado, o time com o cartaz "RPO zero"; atrás, a realidade: "RPO = tamanho do atraso".

**NARRAÇÃO:**
O perigo é que essa volta é silenciosa.
Uma variável de estado mostra "on" enquanto está semissíncrona e "off" quando caiu para assíncrona.
Se ninguém põe alarme nesse "off", o time acredita ter **RPO**, a perda máxima aceitável, igual a zero. E está, na prática, com uma perda do tamanho do atraso.

#### A3 — Contas de latência e de perda (valores de exemplo)

**TELA:** as fórmulas, com o selo "valores de exemplo".
- latência com uma síncrona ≈ tempo local + uma ida e volta até a réplica
- escritas em sequência por segundo, numa conexão ≈ 1.000 ÷ latência em ms (× conexões, até outro gargalo)

Três barras, com escrita local de 4 ms:
- assíncrona: 4 ms → **250/s**
- síncrona na zona vizinha (0,5 ms): 4,5 ms → **≈ 222/s**
- síncrona noutra região (80 ms): 84 ms → **≈ 12/s**

**NARRAÇÃO:**
Agora, as contas. Com uma réplica síncrona, a latência de cada escrita é, mais ou menos, o tempo local mais uma ida e volta até a réplica.
E quantas escritas em sequência cabem por segundo, numa conexão? Mil dividido pela latência em milissegundos. Com várias conexões em paralelo, multiplique pelo número de conexões, até outro gargalo aparecer.
Exemplo, com escrita local de quatro milissegundos. Assíncrona: quatro milissegundos, duzentas e cinquenta escritas por segundo numa conexão.
Réplica síncrona na zona vizinha, com meio milissegundo de ida e volta: quatro e meio. Cerca de duzentas e vinte e duas por segundo. Quase nada muda.
Réplica síncrona noutra região, com oitenta milissegundos de ida e volta: oitenta e quatro. Cerca de doze por segundo. Aí muda tudo.

**TELA:** a conta da perda: "perda ≈ atraso × taxa de escrita = 0,3 s × 2.000/s = **600 escritas** confirmadas → o RPO, em escritas → alarme de atraso (aula 11.2)".

**NARRAÇÃO:**
E quanto se perde na assíncrona? Mais ou menos o atraso vezes a taxa de escrita.
Com atraso de trezentos milissegundos e duas mil escritas por segundo, uma queda da primária pode levar até seiscentas escritas que o cliente já viu confirmadas.
Esse é o RPO, contado em escritas. E é por isso que o atraso precisa de alarme, como na aula onze ponto dois.

#### A4 — O que pode dar errado na troca de primária assíncrona

**TELA:** a primária antiga cai com três escritas que a réplica não recebeu. A réplica é promovida. A antiga volta ao ar: duas linhas do tempo diferentes para o mesmo banco. As três escritas da antiga vão para uma lixeira rotulada "descartar = a perda de §3, agora visível".

**NARRAÇÃO:**
Por fim, o que pode dar errado na troca de primária, quando a replicação é assíncrona.
Uma réplica atrasada é promovida, como na seção três. As escritas que a primária antiga tinha, e a nova não tem, não somem sozinhas. Elas ficam na primária antiga.
Se ela volta ao ar, há duas histórias diferentes para o mesmo banco. O caminho comum é descartar o que só a antiga tinha. E isso é a perda de dado da seção três, agora visível.

**TELA:** o selo "*Designing Data-Intensive Applications*, cap. 5 · GitHub, 2012". Uma réplica MySQL promovida entrega ids (números ilustrativos: 501, 502, 503) que a primária antiga já tinha usado. Um cache Redis, ao lado, ainda guarda dados ligados a esses ids; os dados de um usuário aparecem para outro. Rodapé: "ids sem o contador do banco → aula 11.5".

**NARRAÇÃO:**
Um caso real ajuda a ver o tamanho disso. O livro *Designing Data-Intensive Applications*, no capítulo cinco, conta um caso do GitHub, em 2012.
Uma réplica MySQL atrasada foi promovida. O contador automático de identificadores dela voltou a entregar números que a primária antiga já tinha usado.
Esses números também eram usados num outro sistema, um cache Redis. Resultado: dados de uns usuários apareceram para outros.
A lição: identificador gerado por contador e troca de primária assíncrona combinam mal. É um motivo a mais para a aula onze ponto cinco discutir identificadores que não dependem do contador do banco.

### 8. Com a IA (≈ 1 min 45 s)

**TELA:** a carta registrada e a carta simples recuam. Na frente, o título **Com a IA** e dois marcadores: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". Embaixo, um terminal do Claude Code, com dois selos: "exemplo: Claude Code · vale o assistente que você usa" e "respostas da IA: exemplos ilustrativos".

**NARRAÇÃO:**
Por último, a aula de novo, agora com um assistente de IA. O curso mostra o Claude Code; serve o que você usa. Primeiro o básico, depois o aprofundado. A IA executa. Quem julga é você.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto:

> Temos um banco com uma primária e três réplicas. Uma transferência confirmada não pode sumir nunca (RPO zero). Uma curtida pode se perder numa queda rara. Replicação síncrona ou assíncrona? Para qual dado?

**TELA:** a resposta da IA:

```
para não perder dados, ative a replicação síncrona para as três réplicas:
assim todas ficam sempre atualizadas e nada se perde
```

As duas linhas ficam na cor de alerta. Ao lado, três cartões: "síncrona para todas → qualquer queda trava as escritas (§3, §4)" · "síncrona garante que o dado **existe** em duas máquinas, não que todas o **mostram** (§4)" · "decidir por dado: transferência síncrona, curtida assíncrona (§5)", com ✓ no último.

**NARRAÇÃO:**
Comece pelo básico: diga à IA quanto custa perder cada dado. É o RPO de cada um.
A resposta traz os dois erros típicos dela.
O primeiro: síncrona exigindo as três réplicas. Cada escrita espera a mais lenta, e qualquer réplica que caia trava todas as escritas, o problema da seção três. O que se usa é a versão da seção quatro: síncrona para qualquer uma de um grupo, assíncrona para as outras.
O segundo: a promessa de que síncrona deixa todas as réplicas atualizadas. Não deixa. Síncrona garante que o dado existe em duas máquinas, não que toda réplica já o mostra. Decisão continua lendo da primária.
E a resposta não decidiu por dado. A transferência paga a espera; a curtida, não.

#### IA2 — aprofundando com a IA

**TELA:** o segundo pedido:

> Escreva a configuração do PostgreSQL para: a transferência só confirma quando qualquer uma das três réplicas gravou no disco; a curtida não espera réplica. Inclua a consulta que confere o papel de cada réplica, e o link da documentação oficial da versão 16. Com 4 ms de tempo local e uma réplica noutra região a 80 ms de ida e volta, quantas escritas em sequência por segundo cabem numa conexão?

**TELA:** a resposta:

```
synchronous_standby_names = 'FIRST 3 (r1, r2, r3)'
synchronous_commit = remote_apply
curtida: SET LOCAL synchronous_commit = off;
conferir: SELECT application_name, sync_state FROM pg_stat_replication;
noutra região: 1.000 ÷ 80 = 12,5 escritas/s
documentação: postgresql.org/docs/16/runtime-config-replication.html
```

A curtida, a consulta e o link ganham ✓ ("A1"). Três linhas ficam na cor de alerta, com a correção ao lado: "espera as três → `ANY 1 (r1, r2, r3)`" · "`remote_apply` espera a réplica aplicar: mais lento do que o pedido → `on`, o padrão" · "1.000 ÷ (4 + 80) ≈ **12/s** (A3)".

**NARRAÇÃO:**
No aprofundado, peça o que A1 e A3 ensinaram: a configuração, a conferência e a conta. E peça o link da documentação oficial da sua versão, para conferir antes de aplicar.
A curtida desligando a espera só para ela, e a consulta que mostra o papel de cada réplica: conferem com A1.
A lista de réplicas, não. First três espera as três, e é o primeiro erro de novo, com outra roupa. O pedido era "qualquer uma": any um.
O nível de confirmação também passou do pedido. Remote apply espera a réplica aplicar. O pedido era o disco da réplica, que é o padrão, on.
E a conta esqueceu o tempo local. São quatro mais oitenta, oitenta e quatro milissegundos: perto de doze escritas por segundo, como em A3.
A IA escreveu a configuração em segundos. Você leu cada palavra dela na documentação.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: síncrona protege o dado e custa latência; assíncrona é rápida e pode perder a última janela. Na prática, síncrona para uma réplica ou um quórum, assíncrona para o resto.
Na próxima aula: e se mais de uma máquina puder receber escritas?

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (15 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Com replicação assíncrona, a primária cai e uma réplica é promovida. O que pode acontecer com as escritas que o usuário já viu confirmadas? (→ §3, A4)
2. O negócio exige: pagamento confirmado nunca se perde (RPO zero); curtidas podem perder até um minuto. Você tem uma primária e três réplicas, duas delas em outra zona. Como configura a replicação, e o que acontece se uma réplica cair? (→ §4, §5, A1)
3. Se a replicação é síncrona para uma réplica, é seguro conferir o saldo em qualquer réplica? Por quê? (→ §4)

<details><summary>Respostas</summary>

1. As últimas escritas confirmadas que ainda não tinham chegado à réplica se perdem (§3). Se a primária antiga voltar, o que só ela tinha costuma ser descartado (A4).
2. Síncrona para "qualquer uma" das réplicas da outra zona e assíncrona para o resto; se o banco deixa escolher por transação, o pagamento usa a confirmação síncrona e a curtida não espera (§4, §5; no PostgreSQL, `ANY 1 (…)` e `SET LOCAL synchronous_commit`, A1). Se uma réplica cai, a outra do grupo confirma e nada trava. Síncrona para todas seria pior: cada escrita esperaria a mais lenta, e qualquer queda travaria tudo.
3. Não. A síncrona garante que o dado existe em duas máquinas, não que todas as réplicas já o mostram; as assíncronas continuam atrasadas. Decisão lê da primária, dentro da transação (§4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Para cada dado abaixo, escolha **síncrona** ou **assíncrona** e justifique com uma frase sobre o custo de perder a escrita e o custo de esperar: pagamento confirmado · mensagem de chat · contador de visualizações · alteração de senha · item adicionado ao carrinho.
2. Conta de guardanapo (valores de exemplo): cada escrita leva 2 ms na primária. Quanto passa a levar com uma réplica síncrona numa zona vizinha (ida e volta de 1 ms)? E numa região a 40 ms de ida e volta? Quantas escritas em sequência por segundo uma única conexão consegue em cada caso?
3. Opcional, com a IA que você usa: pergunte como configurar, no banco que você usa, "síncrona para qualquer uma de três réplicas". Peça o link da documentação oficial e confira se a resposta bate com ela antes de aceitar.

## Frase-resumo

> **Síncrona protege o dado e custa latência; assíncrona é rápida e pode perder a última janela numa falha. Na prática: síncrona para uma réplica ou um quórum, assíncrona para o resto, escolhendo por dado.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Replicação síncrona | a primária só confirma a escrita depois que uma réplica avisa que recebeu |
| Replicação assíncrona | a primária confirma na hora e envia para as réplicas depois, sem esperar |
| Semissíncrona | síncrona para uma réplica (ou qualquer uma de um grupo), assíncrona para as demais |
| Durabilidade | garantia de que uma escrita confirmada não se perde |
| Failover (troca de primária) | promover uma réplica a primária quando a primária cai |
| Data center / zona | um prédio (ou grupo de prédios) de servidores; zonas diferentes falham de forma independente |
| RPO (*recovery point objective*) | quanto dado se aceita perder numa falha, medido em tempo (assíncrona: o tamanho do atraso) |
| RTO (*recovery time objective*) | quanto tempo o sistema pode ficar fora até voltar |
