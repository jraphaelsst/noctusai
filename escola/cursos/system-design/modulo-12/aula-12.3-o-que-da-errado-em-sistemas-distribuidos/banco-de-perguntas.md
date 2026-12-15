# Banco de perguntas — Aula 12.3 — O que dá errado em sistemas distribuídos

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("listar rede, relógios e processos que param") e com a ficha do módulo (falha parcial; timeout pelo p99; relógios e cursor; pausas e token de cerca; failover que repete IDs; injetar a falha).

**1. Conceitos**
- falha parcial → §1
- as quatro possibilidades do silêncio; timeout não diz o que aconteceu → §2
- processo que morre entre dois efeitos → §2
- relógio de parede × monotônico → §3, A2
- cursor do servidor → §3, A3
- pausa de processo; trava com prazo; token de cerca → §4, A4
- failover com cópia assíncrona que reemite IDs → §4 · aula 11.3
- sequência durável, blocos de IDs, Snowflake, UUID → §4, A5
- injeção de falha → §6, A6

**2. Números e contas**
- prazo = p99 da dependência + folga → §2, A1 · aula 6.2 §3
- pedidos presos = vazão × tempo de espera (lento × caído) → A1 · aula 6.1 §3
- duração negativa quando o relógio de parede volta → A2
- deslocamento de relógio e o intervalo perdido na sincronização → §3
- capacidade do Snowflake (1.024 máquinas, 4.096 IDs/ms, ~69 anos) e idas ao banco com blocos → A5

**3. Como fazer**
- escolher o prazo a partir do p99 → §2, A1
- medir duração com o relógio monotônico (`time.monotonic()`, `performance.now()`) → A2
- desenhar o cursor de sincronização (`depois=` + cursor novo) → A3
- gravar com token de cerca (`… AND ultimo_token < 34`, `UPDATE 0` = perdeu a vez) → A4
- gerar IDs com sequência durável, blocos ou Snowflake → A5
- provocar falhas no teste: morrer entre efeitos, atrasar a dependência, `kill -STOP`/`-CONT` → §6, A6
- revisar linha por linha com as três perguntas → §6

**4. Julgamento**
- lento costuma doer mais que caído → §2, A1
- prazo curto demais repete trabalho; longo demais prende servidores → §2
- horário serve para humanos; para ordenar entre máquinas, número de um lugar só → §3, A2
- projetar para a falha custa código e teste; ignorar custa incidentes raros e caros → §5
- blocos de IDs deixam buracos, e buraco é aceitável; repetição não → A5

**5. Crenças erradas (e o que as refuta)**
- "timeout quer dizer que não foi feito" → a resposta perdida depois de o serviço fazer → §2
- "dá para sincronizar pelo horário do aparelho" → os arquivos que nunca chegam → §3
- "uma trava com prazo garante um dono só" → a pausa do coletor de lixo → §4
- "uma réplica torna o contador seguro" → o failover que reemite 1001 → §4
- "se o código parece certo e o teste passa, não há problema" → erros que só aparecem em produção, sem padrão → §6
- "um serviço caído é o pior caso" → o lento prende mais (Little) → §2, A1
- "o relógio monotônico serve para dizer a hora" → ele só mede duração → A2

**6. Casos reais**
- sincronização de arquivos pelo horário do aparelho (projeto de drive, genérico) → §3
- contador de IDs num cache com réplica (projeto de encurtador, genérico) → §4
- formato Snowflake (Twitter, 2010) → A5

**7. Ligações**
- vem de: 7.4 (timeout, anteparo), 7.5 (idempotência), 7.2 (cérebro dividido), 6.1 (Lei de Little), 6.2 (p99), 11.3 (cópia assíncrona), 12.1 (escrita atômica, agora com token) → §2, §4, A1, A4
- vai para: 12.4 (consistência) → §9; a aula do processo que morre entre dois efeitos (escrita dupla, mais adiante no módulo) → §2
- confunde-se com: idempotência (repetir) × token de cerca (dono velho) → §4; cursor × horário → §3

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar a falha parcial e por que o timeout não diz o que aconteceu do outro lado;
- **O2** calcular o efeito de uma dependência lenta (pedidos presos) e escolher um prazo a partir do p99;
- **O3** diferenciar relógio de parede, relógio monotônico e cursor, dizendo para que cada um serve;
- **O4** decidir a defesa de projeto para cada falha (idempotência, cursor, token de cerca, gerador de IDs que não repete);
- **O5** interpretar um log, uma tabela ou uma sequência de eventos e apontar a falha parcial;
- **O6** encontrar os pontos de falha de um fluxo e provocar a falha num teste;
- **O7** criticar código e sugestões de IA que ignoram essas falhas.

## Banco de perguntas

Tipos cobertos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**P1 · O1 · explicar · → §2**
Explique por que, do lado de quem chamou, "o serviço caiu" e "o serviço fez o trabalho e a resposta se perdeu" parecem iguais, e por que isso importa para um pedido de reembolso.
- *Gabarito:* nos dois casos, quem chamou só vê silêncio até o timeout; o timeout diz "desisti de esperar", não "não aconteceu". No reembolso, se o serviço já devolveu o dinheiro e a resposta se perdeu, repetir sem idempotência devolve duas vezes.
- *Erro típico:* "se deu timeout, o reembolso não foi feito, pode repetir". É exatamente o caso que paga em dobro.

**P2 · O2 · calcular · → A1 · aula 6.1 §3**
Sua API recebe 150 pedidos por segundo, e todos consultam o serviço de cotação. Normalmente ele responde em 0,2 s. Num incidente, passa a responder só no limite do prazo, que está configurado em 30 s. Quantos pedidos ficam em andamento em cada situação? Se os seus servidores têm 500 linhas de execução no total, o que acontece?
- *Gabarito:* normal: 150 × 0,2 = **30**. Incidente: 150 × 30 = **4.500**, nove vezes as 500 linhas disponíveis: os servidores param de atender tudo, até o que não usa a cotação.
- *Erro típico:* "4.500 é só o número de pedidos lentos, os outros passam". Cada pedido preso segura uma linha de execução; quando elas acabam, ninguém passa.

**P3 · O2 · decidir · → §2, A1 · aula 6.2 §3**
O serviço de cotação tem p50 de 120 ms e p99 de 700 ms. O prazo atual é 30 s. Um colega propõe 150 ms "para ficar rápido". O que você propõe e por quê?
- *Gabarito:* algo perto do p99 com folga, como ~1 s. Com 150 ms, todo pedido normal entre 150 e 700 ms estoura o prazo: menos da metade (o p50 é 120 ms), mas bem mais que 1% (o p99 é 700 ms), muitos a cada minuto: você desiste de pedidos que iam dar certo e repete trabalho. Com 30 s, um incidente prende milhares de pedidos (A1).
- *Erro típico:* escolher pelo p50 ou pela média. O prazo precisa cobrir os piores casos normais, não o caso típico.

**P4 · O3 · diferenciar · → §3, A2**
Para que serve o relógio de parede, para que serve o relógio monotônico e por que nenhum dos dois serve para ordenar mudanças feitas em máquinas diferentes?
- *Gabarito:* o de parede dá a hora do dia (mostrar a um humano, registrar quando); pode adiantar, atrasar e voltar. O monotônico só anda para frente e serve para medir duração (timeouts, latência). Para ordenar entre máquinas, cada relógio de parede discorda do outro, e o monotônico de uma máquina não tem relação com o de outra: use um número dado por um lugar só, como o cursor do servidor.
- *Erro típico:* "o monotônico resolve a ordenação porque nunca volta". Ele nunca volta **naquela máquina**; não compara máquinas.

**P5 · O3 · calcular · → A2**
Um worker mede o tempo de uma tarefa com `time.time()`. Ele marca o início às 10:20:30,800. Durante a tarefa, o NTP corrige o relógio 3 s para trás. No fim, a hora lida é 10:20:29,300. Que duração o código calcula, quanto a tarefa durou de fato, e o que trocar?
- *Gabarito:* calcula 29,3 − 30,8 = **−1,5 s**. De fato durou 3 − 1,5 = **1,5 s**. Trocar por `time.monotonic()`, que não sofre correção.
- *Erro típico:* "1,5 s, o sinal não importa". Um código que compara "duração > prazo" com valor negativo nunca dispara o timeout.

**P6 · O5 · interpretar · → §4, A5 · aula 11.3**
Um encurtador mostra no log:
```
03:12:41 principal  gerou id 58212 → link /aB3k
03:12:41 principal  caiu
03:12:44 réplica    promovida a principal (último valor copiado: 58211)
03:12:45 principal  gerou id 58212 → link /aB3k
```
O que aconteceu, por que a réplica não "sabia", e que gerador você poria no lugar?
- *Gabarito:* failover com cópia assíncrona: o principal entregou 58212 e caiu antes de copiar; a réplica assumiu em 58211 e entregou 58212 de novo, e dois links ganharam o mesmo código. Gerador: sequência durável no banco, blocos de IDs (o que se perde vira buraco, não repetição) ou estilo Snowflake com número de máquina único.
- *Erro típico:* "faltou mais uma réplica". Com cópia assíncrona, mais réplicas não impedem perder o último valor.

**P7 · O4 · calcular · → A5**
Um encurtador cria 12.000 links por segundo, usando blocos de 500 IDs por servidor. Quantas idas ao banco por segundo isso dá? E se um servidor morrer com 320 IDs do bloco ainda sem uso, o que acontece com eles?
- *Gabarito:* 12.000 ÷ 500 = **24** reservas por segundo. Os 320 viram buraco: nunca são usados, e nenhum número se repete.
- *Erro típico:* "os 320 voltam para a fila e outro servidor usa". Ninguém sabe ao certo até onde o servidor morto usou; devolver arriscaria repetir.

**P8 · O4 · decidir · → §4, A4**
Um job de fechamento de faturas pega uma trava de 60 s num cache. Às vezes duas instâncias do job aparecem processando a mesma fatura, e o valor final fica errado. O que está acontecendo e o que você muda no banco?
- *Gabarito:* uma instância pausa (coletor de lixo, máquina virtual congelada) mais que 60 s, a trava expira, a outra assume, e a primeira volta e grava achando que ainda é dona. Mudança: token de cerca. Quem entrega a trava entrega um número crescente que não repete; cada escrita é `UPDATE faturas … WHERE id = … AND ultimo_token < <meu token>`; `UPDATE 0` = perdeu a vez, para.
- *Erro típico:* "aumentar a trava para 10 minutos". Só torna a pausa necessária mais longa; não impede o dono velho de gravar.

**P9 · O3 · refutar · → §3, A3**
Um colega diz: "é só pedir para o app mandar o horário da última sincronização; os celulares hoje acertam a hora pela rede". Responda.
- *Gabarito:* mesmo corrigidos, os relógios discordam (às vezes por muito, quando o usuário muda a hora ou o aparelho fica sem rede), e a correção pode fazer o relógio pular. Qualquer diferença abre um intervalo cujas mudanças nunca chegam, sem erro. O servidor precisa numerar as mudanças e entregar um cursor que só cresce; o horário do aparelho não entra na conta.
- *Erro típico:* "então use o horário do servidor no cliente". Ainda é um horário: a transação que confirma atrasada (A3) e máquinas diferentes no servidor continuam sendo um problema; o cursor é um número dado por um lugar só.

**P10 · O5 · interpretar · → A3**
O servidor de sincronização numera cada mudança com uma sequência. Às 10:00:00,100 a transação T1 pega o número 880 e fica lenta. Às 10:00:00,150 a T2 pega o 881 e confirma. Às 10:00:00,200 um cliente pede `depois=879` e recebe o 881 e o cursor 881. Às 10:00:00,400 a T1 confirma. O que esse cliente vai ver?
- *Gabarito:* nunca vai ver a mudança 880: quando ela apareceu, o cliente já estava em 881 e pede só "depois de 881". É a transação que confirma atrasada. O servidor só deveria ter entregue o cursor até o ponto em que todas as transações anteriores tinham terminado (até 879, enquanto a T1 estava aberta).
- *Erro típico:* "a sequência garante a ordem, então está certo". A sequência numera na ordem em que as transações **começam a gravar**, não na ordem em que **confirmam**.

**P11 · O6 · achar · → §6, A6**
Fluxo de cadastro: (1) grava o usuário no banco; (2) cria o cliente no serviço de pagamento; (3) manda o e-mail de boas-vindas. Marque os pontos onde "e se morrer aqui?" e "e se a resposta não voltar?" deixam o sistema pela metade, e diga como provaria um deles num teste.
- *Gabarito:* morrer entre (1) e (2): usuário sem cliente de pagamento; entre (2) e (3): cliente criado, sem e-mail. Resposta que não volta em (2): o cliente pode ter sido criado; repetir sem chave cria dois. Prova: um ponto de falha só de teste que encerra o processo logo depois de (1) e conferir o estado (usuário existe, cliente não); ou uma versão falsa do pagamento que dorme mais que o prazo e conferir que o app não repete sem chave.
- *Erro típico:* testar só "o serviço de pagamento devolve erro 500". Erro rápido é o caso fácil; o difícil é o silêncio e a morte no meio.

**P12 · O6 · decidir · → A6**
Você quer provar, antes de ir para produção, que o token de cerca do job de faturas funciona. Descreva o teste.
- *Gabarito:* subir duas instâncias do job; deixar a primeira pegar a trava; congelá-la com `kill -STOP <pid>` por mais tempo que o prazo da trava; esperar a segunda assumir (token maior) e gravar; soltar a primeira com `kill -CONT <pid>`; conferir que a escrita dela recebe `UPDATE 0` e que o valor final é o da segunda.
- *Erro típico:* matar a primeira instância (`kill -9`). Processo morto não volta para gravar; o caso perigoso é o que pausa e volta.

**P13 · O7 · refutar · → §4, A4**
"Usamos uma trava com prazo no Redis, com réplica, então só um worker grava de cada vez." Aponte os dois furos.
- *Gabarito:* (1) a pausa: o dono pausa além do prazo, outro assume, e o primeiro volta e grava; trava com prazo não impede isso sem token de cerca conferido por quem guarda o dado. (2) a réplica assíncrona: se o principal do cache cair logo depois de entregar a trava, a réplica promovida pode não saber da trava e entregá-la de novo, o mesmo problema do contador de IDs.
- *Erro típico:* apontar só a pausa. A réplica assíncrona repete o defeito do contador do §4.

**P14 · O7 · decidir · → §8 · aula 7.5 · aula 7.4 §2**
A IA escreveu: "em caso de timeout na chamada de cobrança, repita até 3 vezes". O que você confere antes de aceitar?
- *Gabarito:* se a chamada leva uma chave de idempotência (a mesma nas três tentativas) e se o serviço de cobrança a respeita: sem isso, cada repetição depois de uma resposta perdida é uma cobrança nova. Também se o prazo de cada tentativa cabe no tempo que o usuário espera (prazo propagado, aula 7.4).
- *Erro típico:* aceitar porque "3 tentativas é pouco". Basta uma repetição sem chave para cobrar em dobro.

**P15 · O1 · explicar · → §1, §6**
Por que a aula diz que esse tipo de erro "não aparece lendo o código"?
- *Gabarito:* porque o código descreve o caminho em que tudo responde; a falha parcial acontece entre as linhas (o processo morre entre dois efeitos, a resposta não volta, o relógio pula, o processo pausa). Cada linha parece certa sozinha. Só a pergunta "e se falhar aqui?" e o teste que provoca a falha mostram o estado pela metade.
- *Erro típico:* "porque o código estava mal escrito". O código pode estar limpo e correto para o caminho feliz, e mesmo assim deixar o sistema pela metade.

**P16 · O7 · interpretar · → §8, A2, A4**
Você pediu à IA para proteger a cobrança. Ela devolveu:
```
inicio = time.time()
if cache.set("lider-cobranca", eu, nx=True, px=10000):
    cobra(pedido)            # repete 3x se der timeout
if time.time() - inicio > 10:
    alerta("cobrança lenta")
```
Aponte três problemas e a correção de cada um.
- *Gabarito:* (1) a duração é medida com o relógio de parede (`time.time()`), que pode pular para trás: use o monotônico (`time.monotonic()`) (A2); (2) a trava com prazo no cache não tem token de cerca: um processo que pausa mais de 10 s volta e cobra junto com o novo dono; o banco precisa recusar escrita com token velho (A4); (3) repetir a cobrança depois do timeout sem chave de idempotência pode cobrar duas vezes, porque o timeout não diz se o pagamento foi feito (§2, aula 7.5).
- *Erro típico:* "aumentar o prazo da trava para 60 s". A pausa pode durar mais que qualquer prazo; quem protege é o token, não o tamanho do prazo.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa feito; narração sem mudança (852 palavras). Lacunas fechadas na leitura: A1 (lento × caído pela Lei de Little; o prazo pelo p99 com conta), A2 (relógio de parede × monotônico, com as funções em Python e JavaScript e a duração negativa), A3 (como funciona o cursor e a armadilha da transação que confirma atrasada), A4 (token de cerca em SQL), A5 (sequência durável, blocos, Snowflake, UUID), A6 (como injetar falha: morrer, atrasar, `kill -STOP`; o exercício e o §6 pediam sem ensinar). Glossário: sequência durável, bloco de IDs, ID estilo Snowflake. Teste: a pergunta 2 virou interpretar (com dado novo); ponteiros em todas.
- **Precisão acrescentada:** o "cursor que só cresce" da narração é correto, mas um cursor ingênuo por sequência perde a transação que confirma atrasada (A3); a armadilha é a mesma da outbox (12.7), que a A3 cita sem apontar.
- **Lacunas que ficaram:** o valor típico de erro do NTP não foi dado (depende da rede; sem fonte firme aqui). Toxiproxy é citado como exemplo de ferramenta, não ensinado.
- **2026-12-15 (Aprofundando narrado):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro (§7, ≈ 6 min 45 s), em partes A1, A2… com os mesmos números; os ponteiros `→ An` continuam valendo. Decisão do dono: tudo narrado na aula, sem teto de tempo.
- 2026-12-15 — checagem de fatos: 1 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados) — layout do Snowflake
- **2026-12-15 (Com a IA como demonstração):** a ordem da aula passou a ser Da prática → Aprofundando → Com a IA; o Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da seção antiga mantidos em IA2. Os ponteiros `→ §8` continuam valendo. Nova P16 (interpretar a saída da IA, → §8).
