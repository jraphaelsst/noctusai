# Banco de perguntas — Aula 12.9 — Consenso (Raft) em linguagem simples

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("entender como máquinas concordam sobre um valor") e com a ficha (lacuna do especialista; núcleo em Ongaro e Ousterhout, 2014, e nas docs do etcd).

**1. Conceitos**
- consenso; cérebro dividido → §1 · aula 7.2 §2
- papéis: líder, seguidor, candidato; sinal de vida → §2
- mandato; um voto por mandato; tempo sorteado; empate → §2
- log replicado; escrita confirmada pela maioria → §3
- regra de voto (log pelo menos tão atualizado) → §3, A1
- partição: a minoria para; líder antigo volta e vira seguidor → §4
- leituras velhas; ReadIndex e *lease*; linearizável × serializável no etcd → §4, A4
- revisão do etcd como token de cerca → §6, A6 · aula 12.3 §4

**2. Números e contas**
- maioria = metade arredondada para baixo + 1; tolera N − maioria; ímpar → §4, A1
- duas maiorias se cruzam (3 + 3 > 5) → A1
- espera da eleição: ida e volta ≪ espera ≪ tempo entre falhas; 150–300 ms (artigo); 100/1.000 ms (etcd) → §2, A3
- tempo sem líder ≈ espera + rodada de votos → A3
- custo da escrita: ida e volta até a maioria + disco; mesma região × continentes (~100 ms ou mais) → §5, §6, A2

**3. Como fazer**
- ler o estado de um grupo com `etcdctl endpoint status` (líder, mandato, índice) → A5
- escolher a leitura (`--consistency=l` ou `s`) → A4
- usar a revisão da trava como token de cerca no banco → A6
- perguntar à IA quantas falhas o desenho tolera e o que acontece na partição → §8

**4. Julgamento**
- não implemente consenso; use um serviço pronto (etcd) → §6
- consenso para pouco dado e muito importante; 3 ou 5 máquinas, perto → §6
- espalhar por continentes só se a perda de uma região justificar a latência → §6, A2
- leitura de decisão passa pela maioria; exibição pode ser serializável → A4 · aula 12.4

**5. Crenças erradas (e o que as refuta)**
- "consenso é todo mundo concordar" → é a maioria → §2, §3
- "4 máquinas são mais seguras que 3" → toleram 1, como 3 → §4, A1
- "o líder isolado continua confirmando escritas" → sem maioria, nada é confirmado → §4
- "o lado minoritário nunca responde nada velho" → leituras podem ser velhas sem ReadIndex/*lease* → §4, A4
- "uma máquina lenta atrasa todas as escritas" → a maioria basta → §3
- "espalhar pelo mundo é sempre mais seguro" → cada escrita paga a viagem → §6, A2
- "uma chave com prazo no cache é uma eleição de líder" → sem token de cerca, dois donos → §8 · aula 12.3 §4
- "o Raft é o algoritmo mais usado" → é um dos mais usados (ficha: Paxos, ZAB) → §1
- "espera de eleição curta = recuperação rápida, sem custo" → eleições à toa → §2, A3

**6. Casos reais**
- etcd guardando o estado de um cluster Kubernetes → §6
- valores do artigo do Raft (150–300 ms) e padrões do etcd (100 ms / 1.000 ms) → §2, A3

**7. Ligações**
- vem de: 7.2 (failover e cérebro dividido), 12.3 (pausas, relógios, token de cerca), 12.5 (CAP: o Raft escolhe C), 11.4 (quórum, R + W > RF), 12.1 (escrita condicional), 12.4 (decisão × exibição) → §1, §4, §6, A1, A4, A6
- vai para: módulo 13 (dados derivados) → §9; exercício do projeto-espinha do módulo
- confunde-se com: quórum sem líder da 11.4 (lá, sem eleição nem log ordenado) → A1; trava com prazo no cache → §8

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar como o Raft elege um líder (papéis, mandatos, um voto por mandato, tempo sorteado);
- **O2** calcular a maioria e as falhas toleradas para N máquinas e justificar o número ímpar;
- **O3** explicar por que uma escrita confirmada pela maioria não se perde;
- **O4** decidir o que acontece com escritas e leituras dos dois lados de uma partição;
- **O5** calcular o custo de uma escrita pela posição das máquinas e o tempo sem líder pela espera da eleição;
- **O6** interpretar o estado de um grupo etcd (`endpoint status`);
- **O7** decidir quando usar consenso (serviço pronto, pouco dado) e criticar consenso inventado.

## Banco de perguntas

Tipos cobertos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**P1 · O1 · explicar · → §2**
Explique por que cada seguidor espera um tempo **sorteado**, e não um tempo fixo, antes de se candidatar.
- *Gabarito:* com tempo fixo, todos os seguidores perceberiam a falta do líder no mesmo instante, se candidatariam juntos, dividiriam os votos e ninguém teria maioria, mandato após mandato. Com o sorteio, quase sempre um acorda primeiro, pede votos e ganha antes de os outros se candidatarem. Se houver empate mesmo assim, o tempo acaba de novo e começa outro mandato.
- *Erro típico:* "para distribuir a carga entre as máquinas". O sorteio existe para evitar empates na eleição.

**P2 · O1 · diferenciar · → §2, §4**
Qual o papel do **mandato** (*term*)? O que acontece quando um líder recebe uma mensagem com mandato maior que o dele?
- *Gabarito:* o mandato é um número que cresce a cada eleição e diz "qual eleição é a mais nova". Cada máquina vota uma vez por mandato. Um líder que vê um mandato maior sabe que houve eleição sem ele: deixa de ser líder e vira seguidor.
- *Erro típico:* confundir o mandato com o índice do log. O mandato conta eleições; o índice conta escritas.

**P3 · O2 · calcular · → §4, A1**
Para grupos de 5, 6 e 7 máquinas, calcule a maioria e quantas falhas cada um tolera. Qual você descartaria, e por quê?
- *Gabarito:* 5: maioria 3, tolera 2. 6: maioria 4, tolera 2. 7: maioria 4, tolera 3. Descarte o de 6: tolera o mesmo que 5 e cada escrita espera uma resposta a mais.
- *Erro típico:* calcular a maioria de 6 como 3 ("metade"). Metade não é maioria: com 3 de cada lado de uma partição, os dois lados elegeriam líder.

**P4 · O3 · explicar · → §3, A1**
Num grupo de 5 máquinas, uma escrita foi confirmada pelas máquinas 1, 2 e 3. Depois o líder cai e as máquinas 3, 4 e 5 elegem um novo líder. Explique por que o novo líder tem essa escrita.
- *Gabarito:* duas maiorias de 5 sempre se cruzam (3 + 3 > 5); aqui a máquina 3 está nas duas. Ela guardou a escrita e só vota em quem tem o log pelo menos tão atualizado quanto o dela. Então quem ganhou com o voto dela tem a escrita.
- *Erro típico:* "porque o líder antigo envia a escrita ao novo quando volta". O líder antigo pode nunca voltar; a garantia vem da interseção e da regra de voto.

**P5 · O3 · refutar · → §3**
"No consenso, a escrita só vale quando todas as máquinas confirmam; por isso uma máquina lenta deixa o sistema inteiro lento." Responda.
- *Gabarito:* a escrita é confirmada quando a **maioria** guardou. Com 3 máquinas, o líder e um seguidor bastam; o seguidor lento alcança depois. Consenso não é "todos concordam", é "a maioria decide".
- *Erro típico:* aceitar e propor "tirar a máquina lenta para acelerar". Sem ela, um grupo de 3 vira 2 e passa a não tolerar falha nenhuma.

**P6 · O4 · decidir · → §4**
Um grupo de 7 máquinas se parte em 3 e 4. O líder estava no lado dos 3. O que acontece em cada lado durante a partição, e o que acontece quando a rede volta?
- *Gabarito:* lado dos 4 (maioria de 7 é 4): a espera acaba, sai uma eleição com mandato maior, e as escritas continuam sendo confirmadas. Lado dos 3: o líder antigo não junta maioria; nada do que recebe é confirmado. Quando a rede volta, ele vê o mandato maior, vira seguidor e descarta o que não foi confirmado.
- *Erro típico:* "os dois lados seguem com o seu líder e depois juntam os dados". Isso é o cérebro dividido que o Raft evita.

**P7 · O4 · refutar · → §4, A4**
"O líder antigo, isolado na minoria, não confirma nada, então quem o consulta nunca recebe dado errado." Responda.
- *Gabarito:* escritas, ele não confirma; mas leituras ele ainda pode responder com o que tem, e isso pode estar velho, porque do outro lado um novo líder já confirmou escritas. Só não é velho se a leitura conferir com a maioria antes (ReadIndex) ou se o líder usar um prazo de liderança. No etcd, a leitura padrão (`--consistency=l`) passa pela maioria; a serializável (`s`) pode vir velha.
- *Erro típico:* tratar "não confirma escrita" como "não responde nada".

**P8 · O4 · decidir · → A4 · aula 12.4**
Num painel interno, duas leituras do etcd: (a) mostrar a configuração atual na tela de administração; (b) antes de rodar um job, conferir quem é o dono da trava "job-noturno". Que tipo de leitura você usa em cada uma?
- *Gabarito:* (a) pode ser serializável (`--consistency=s`): é exibição; uma configuração alguns instantes velha na tela não quebra regra. (b) linearizável (`--consistency=l`), a padrão: é decisão; uma resposta velha pode deixar dois processos acharem que são donos.
- *Erro típico:* usar serializável nas duas "porque é mais rápido". Na decisão, rapidez com resposta velha é cérebro dividido.

**P9 · O5 · calcular · → A2**
Três máquinas de consenso: líder em São Paulo; seguidor A em São Paulo (ida e volta 2 ms); seguidor B na Europa (ida e volta 180 ms). Gravar no disco leva 3 ms. Estime o tempo de uma escrita normal e o tempo se o seguidor A cair.
- *Gabarito:* normal: a maioria é o líder mais A, então ≈ 2 ms de rede + disco ≈ **5 ms** (ordem de grandeza). Sem A: a maioria passa a precisar de B, então ≈ 180 ms + disco ≈ **185 ms** por escrita.
- *Erro típico:* somar as duas idas e voltas (2 + 180) para a escrita normal. O líder espera só a maioria, não todos.

**P10 · O5 · calcular · → §2, A3**
As máquinas de um grupo estão em regiões diferentes, com ida e volta de 80 ms. Usando a recomendação do etcd, espera de pelo menos 10 vezes a ida e volta, que espera da eleição você configura, e por quanto tempo, aproximadamente, o grupo fica sem confirmar escritas quando o líder cai?
- *Gabarito:* espera ≥ 10 × 80 ms = **800 ms** (o padrão do etcd, 1.000 ms, já cobre). Sem líder: cerca de uma espera (até alguém desconfiar) mais uma rodada de votos (~80 ms): algo como **0,9 a 1,1 s** sem escritas confirmadas.
- *Erro típico:* configurar 100 ms "para recuperar mais rápido". Atrasos comuns da rede passariam a disparar eleições à toa.

**P11 · O6 · interpretar · → A5**
`etcdctl endpoint status --cluster -w table` devolve (colunas encurtadas):
```
ENDPOINT    | IS LEADER | RAFT TERM | RAFT INDEX
10.1.0.11   | false     | 42        | 913577
10.1.0.12   | false     | 42        | 913577
10.1.0.13   | true      | 42        | 913577
```
Uma hora depois, o mesmo comando mostra `RAFT TERM = 57` em todas as linhas, e o líder mudou três vezes. O que a primeira saída diz, e o que a segunda sugere?
- *Gabarito:* primeira: grupo saudável, um líder só, mesmo mandato e mesmo índice nas três. Segunda: 15 mandatos novos em uma hora são eleições demais: a espera da eleição está curta para a rede ou as máquinas (disco, CPU) estão sobrecarregadas e atrasam os sinais de vida. Investigar a espera configurada e a latência de disco e rede.
- *Erro típico:* achar que o mandato alto é "sinal de que o grupo tem histórico longo". O mandato sobe a cada eleição; subir rápido é o alarme.

**P12 · O6 · achar · → A5**
Você suspeita que um dos 3 membros do etcd está ficando para trás. Que comando roda e que coluna compara?
- *Gabarito:* `etcdctl endpoint status --cluster -w table` e compare o `RAFT INDEX` (posição no log) entre os membros: um membro um pouco atrás está alcançando; um que fica cada vez mais para trás está lento ou isolado. `etcdctl endpoint health --cluster` confirma se cada um responde.
- *Erro típico:* olhar só `IS LEADER`. Um seguidor atrasado continua `false` como os outros.

**P13 · O7 · decidir · → §6**
Uma startup com uma loja online, um banco gerenciado com réplica e 3 servidores de API quer "colocar um Raft próprio para escolher quem roda o job de cobrança noturno". O que você recomenda?
- *Gabarito:* não implementar consenso: é fácil errar em casos raros. Para escolher quem roda o job, uma trava num serviço pronto (ou uma trava no próprio banco) com token de cerca resolve; o banco gerenciado já cuida da eleição da réplica. Consenso próprio só se a carga medida pedir, e mesmo assim por um serviço como o etcd.
- *Erro típico:* "o Raft é simples, a aula mostrou em 5 minutos". Entender a ideia não é o mesmo que acertar os casos raros em produção.

**P14 · O7 · refutar · → §8 · aula 12.3 §4**
A IA propôs eleger o líder dos workers com uma chave com prazo no cache ("quem gravar primeiro é o líder por 30 s"). Um colega diz que isso é consenso. Responda, e diga o que falta para ficar seguro.
- *Gabarito:* não é consenso: um worker que pausa (coleta de lixo, máquina lenta) pode voltar depois do prazo, achando que ainda é líder, enquanto outro já pegou a chave: dois líderes. Falta o **token de cerca**: um número que cresce a cada novo dono, conferido pelo recurso protegido, que recusa escrita com número velho. Um serviço como o etcd dá esse número pronto (a revisão).
- *Erro típico:* "basta diminuir o prazo para 5 s". Prazo menor só torna a janela mais curta; uma pausa maior que o prazo continua possível.

**P15 · O7 · interpretar · → A6 · aula 12.1 §4**
O worker antigo, que pegou a trava na revisão 2208, acorda de uma pausa e executa `UPDATE faturas SET emitida = true, ultima_revisao = 2208 WHERE lote = 12 AND ultima_revisao <= 2208`. Enquanto ele estava pausado, o novo dono gravou com a revisão 2215. Qual a resposta do banco e o que ela significa?
- *Gabarito:* `UPDATE 0`: a linha já tem `ultima_revisao = 2215`, maior que 2208, então a condição falha. O banco recusou a escrita do dono antigo: o token de cerca funcionou. O worker deve parar, não tentar de novo.
- *Erro típico:* tratar `UPDATE 0` como falha passageira e repetir. Repetir dá 0 de novo; o certo é reconhecer que perdeu a trava.

**P16 · O7 · interpretar · → §8, A4, A6**
Você pediu à IA que só um processo trabalhe numa fila por vez. Ela usou o etcd assim: para saber se é o dono, cada processo roda `etcdctl get /lider --consistency=s` e, se o valor for o próprio nome, grava direto no banco com `UPDATE agenda SET … WHERE id = 5`. "Está seguro, porque o etcd usa Raft." Está?
- *Gabarito:* não. (1) A leitura serializável deixa qualquer membro responder com o que tem, possivelmente velho: um processo pode se achar dono depois de perder a trava; para decidir, a leitura é a linearizável (o padrão) (A4). (2) A escrita no banco não leva a revisão: um dono antigo que acorda de uma pausa grava junto com o novo. O recurso precisa guardar a maior revisão vista e aceitar só `WHERE ultima_revisao <= :revisao` (A6, token de cerca da 12.3).
- *Erro típico:* "o etcd usa Raft, então é seguro". O Raft protege o etcd; o seu banco só fica protegido se a escrita carregar a revisão.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa feito; narração sem mudança (880 palavras). Lacunas fechadas na leitura: A1 (tabela maioria/tolerância e a interseção de maiorias, que o §3 cita mas não mostra), A2 (a conta da latência pela posição das máquinas e o disco), A3 (a régua da eleição em números, com os padrões do etcd e o tempo sem líder), A4 (ReadIndex e *lease*, citados na narração sem explicação, e a escolha `--consistency`), A5 (como ler `etcdctl endpoint status`), A6 (revisão como token de cerca em SQL). Glossário + 2 termos. Teste da aula: pergunta 3 passou a cobrar também as leituras do lado minoritário; ponteiros adicionados. Nenhum erro de precisão encontrado no conteúdo existente.
- **Lacunas que ficaram:** nenhuma de fato: o fator "pelo menos 10 vezes a ida e volta", os padrões de 100 ms e 1.000 ms e as colunas de `endpoint status` do etcd 3.5 foram conferidos em 2026-12-15 (fontes na ficha; no 3.6 a tabela ganha colunas, as da tela continuam lá).
- **2026-12-15 (Aprofundando narrado):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro (§7, ≈ 5 min 50 s), em partes A1, A2… com os mesmos números; os ponteiros `→ An` continuam valendo. Decisão do dono: tudo narrado na aula, sem teto de tempo.
- 2026-12-15 — checagem de fatos: 4 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados) — fator de 10 × a ida e volta (marca tirada de A3; "cerca de" virou "pelo menos" na narração e na P10), padrões 100 ms / 1.000 ms, colunas do `endpoint status` 3.5, intervalo 150–300 ms do Raft
- **2026-12-15 (Com a IA como demonstração):** a ordem da aula passou a ser Da prática → Aprofundando → Com a IA; o Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da seção antiga mantidos em IA2. Os ponteiros `→ §8` continuam valendo. Nova P16 (interpretar a saída da IA, → §8).
