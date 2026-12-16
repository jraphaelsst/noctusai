# Banco de perguntas — Aula 12.5 — CAP e PACELC (do jeito certo)

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("usar a versão precisa dos teoremas para justificar uma escolha, classificando configurações, por caminho de leitura, não produtos, e declarar a falha aberta ou fechada de cada componente") e com a ficha do módulo (fio "classificar configurações, não produtos", fechando 8.5 → 11.4).

**1. Conceitos**
- partição de rede (máquinas de pé que não conversam) → §1
- CAP na versão precisa: durante a partição, cada lado responde (A) ou recusa/espera (C) → §2
- não existe "CA" num sistema distribuído; uma máquina só não é distribuída → §2, §4
- C do CAP = linearizabilidade (aula 12.4), não o C do ACID → §2
- PACELC: senão (E), latência ou consistência; é quadro, não teorema → §3
- configuração = como replica + de onde lê; letras por caminho de leitura → §4
- troca automática com cópia assíncrona perde escritas confirmadas → §4, A2
- falha aberta × fechada; comportamento degradado declarado → §6, A5

**2. Números e contas**
- conjectura 2000, prova 2002 → §2
- custo de esperar a réplica: ida e volta (luz na fibra ≈ 200 km/ms) × escritas em sequência → A1
- perda na troca = escritas/s × atraso no momento da troca (RPO em pedidos) → A2 · aula 11.3 §3
- caso GitHub: partição de 43 s, ~24 h degradado → A4

**3. Como fazer**
- classificar uma configuração por caminho de leitura (tela × decisão) → §4
- ler a configuração real: `synchronous_standby_names`, `pg_stat_replication.sync_state`, `synchronous_commit` → A3
- procurar na documentação do banco como ajustar a consistência por operação (exercício) → §6, A3 · aula 12.4 A3
- escrever a falha aberta/fechada no código: erro específico, métrica, tabela por componente → A5
- montar a tabela dado · configuração · na partição · sem partição · se cair (pedido à IA) → §8

**4. Julgamento**
- escolher onde pagar, dado por dado (curtidas PA/EL, saldo PC/EC) → §4, §5
- réplica síncrona perto, assíncrona longe → A1
- ligar troca automática só sabendo quanto se perde → §4, A2
- limite de taxa: em geral falha aberta; permissão: sempre fechada → §6
- CAP serve para argumentar, não para decorar letras → §6

**5. Crenças erradas (e o que as refuta)**
- "escolha 2 de 3" → a escolha só é obrigatória na partição → §2
- "escolhemos CA, nossa rede é confiável" → partição não se escolhe → §2
- "o banco X é AP, o Y é CP" → o mesmo banco muda de letra pela configuração → §4
- "Postgres numa máquina é CA" → nem é distribuído; o CAP não fala dele → §4
- "bancos globais com relógios precisos derrotaram o CAP" → continuam CP; a partição fica rara pela rede redundante → §6
- "sem partição não há troca" → PACELC: latência × consistência → §3
- "troca automática não perde nada" → com cópia assíncrona, perde os últimos segundos confirmados → §4, A2, A4
- "capturar qualquer erro e seguir é tratamento robusto" → é falha aberta que ninguém decidiu → §8, A5

**6. Casos reais**
- WhatsApp sem rede (pendente) × app do banco (não deixa pagar) → §4
- banco global (Spanner) continua CP (Brewer, 2017) → §6
- GitHub, 21/10/2018: partição de 43 s, troca automática, escritas divergentes, ~24 h degradado → A4

**7. Ligações**
- vem de: 12.4 (consistência forte), 11.3 (síncrona × assíncrona, RPO), 11.4 (níveis por consulta), 8.5 (eixo PACELC), 7.2 (failover), 7.4 (plano B) → §2, §4, A1–A3, A5
- vai para: 12.6 (o D também depende da configuração) → §9
- confunde-se com: C do ACID → §2; "disponibilidade" do CAP × disponibilidade em noves (aula 7.3) → não cobrado aqui

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o CAP na versão precisa (só na partição, sem "CA", C = linearizabilidade);
- **O2** diferenciar CAP e PACELC e usar a troca latência × consistência do dia a dia;
- **O3** classificar uma configuração por caminho de leitura, e não um produto;
- **O4** calcular o custo de esperar a réplica (E-C) e a perda numa troca automática com cópia assíncrona;
- **O5** encontrar a configuração real de replicação do seu banco;
- **O6** decidir e declarar, componente por componente, a falha aberta ou fechada;
- **O7** criticar as versões erradas do CAP (2 de 3, CA, letra de produto, "relógios derrotaram o CAP").

## Banco de perguntas

Tipos cobertos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**P1 · O1 · explicar · → §1, §2**
Explique com suas palavras por que, durante uma partição, não existe uma configuração que responda sempre e sempre com o valor mais novo.
- *Gabarito:* na partição, um lado não consegue saber o que foi escrito do outro. Quem recebe uma leitura tem duas saídas: responder com o que tem (pode estar velho: disponibilidade) ou recusar/esperar até poder confirmar (consistência). Fazer as duas ao mesmo tempo exigiria saber o que não chegou. É um resultado provado (conjectura em 2000, prova em 2002).
- *Erro típico:* "dá, se a replicação for síncrona". Síncrona é escolher C: a escrita espera a réplica que não responde e o sistema fica indisponível (§1).

**P2 · O1 · explicar · → §2**
Por que a frase "na partição, cada **lado** escolhe" é mais precisa que "o sistema escolhe"?
- *Gabarito:* a partição divide as máquinas em grupos que continuam de pé. Cada grupo recebe pedidos e decide, sozinho, se responde com o que tem ou recusa. Um lado pode seguir respondendo (A) enquanto o outro recusa (C), conforme a configuração de cada caminho.
- *Erro típico:* "só a máquina isolada precisa escolher". Os dois lados ficaram sem informação do outro.

**P3 · O7 · refutar · → §2, §4**
Numa entrevista, o candidato diz: "nosso Postgres, numa máquina só, é CA". Responda.
- *Gabarito:* um banco numa máquina só não é sistema distribuído, então o CAP nem se aplica: não há cópias que possam divergir numa partição. E, num sistema distribuído, "CA" não é opção, porque partição não se escolhe. A pergunta útil é outra: o que acontece se essa máquina cair (aulas de redundância e failover).
- *Erro típico:* aceitar o "CA" como uma terceira categoria válida, como no diagrama dos três círculos.

**P4 · O7 · refutar · → §4 · aula 11.4 §3, §4**
Um colega afirma: "Cassandra é AP e ponto". Mostre por que a frase está incompleta.
- *Gabarito:* a letra é da configuração e da operação. Com leitura e escrita em `ONE`, o Cassandra responde com o que tem e continua de pé: PA/EL. Com `QUORUM` na leitura e na escrita (R + W > N), a leitura cruza com a escrita, e um lado sem maioria recusa: o comportamento se aproxima de C, pagando latência. O mesmo banco muda de letra conforme o nível escolhido por consulta.
- *Erro típico:* trocar uma etiqueta de produto por outra ("então é CP"). O erro é dar etiqueta ao produto.

**P5 · O2 · diferenciar · → §2, §3**
Diferencie CAP e PACELC: quando cada um se aplica, e qual deles descreve o que acontece na maior parte do tempo?
- *Gabarito:* o CAP só fala do momento da partição: A ou C. O PACELC acrescenta o resto do tempo ("else"): sem partição, latência ou consistência. Como partição é rara, o PACELC descreve o dia a dia: esperar as cópias (EC) custa espera; responder logo (EL) abre a janela do dado velho. O PACELC é um quadro de análise, não um teorema.
- *Erro típico:* "PACELC é o CAP corrigido, também provado". É uma forma de fazer a pergunta, proposta em 2012.

**P6 · O4 · calcular · → A1**
O time quer pôr a réplica síncrona num data center a 3.000 km. Um pedido faz 5 escritas em sequência, cada uma esperando a réplica. Qual o piso de latência que só a física acrescenta ao pedido? O que você sugere?
- *Gabarito:* ida e volta = 6.000 km ÷ 200 km/ms = **30 ms** por escrita; 5 × 30 = **150 ms** a mais por pedido, antes de qualquer equipamento. Sugestão: réplica síncrona perto (outra zona da mesma região) e a distante assíncrona; ou "qualquer uma de N" para esperar a mais rápida; ou juntar as escritas numa transação só, para esperar uma vez.
- *Erro típico:* contar só a ida (15 ms). A confirmação precisa voltar.

**P7 · O4 · calcular · → A2 · aula 11.3 §3**
Um e-commerce confirma 120 pedidos por segundo. A réplica assíncrona costuma estar 0,8 s atrás; no dia da queda da principal, estava 5 s atrás. Quantos pedidos confirmados a troca automática pode ter perdido? Qual dos dois atrasos entra na conta?
- *Gabarito:* 120 × 5 = **600** pedidos, usando o atraso **no momento da troca** (5 s), não a média (0,8 s, que daria 96). Esses clientes viram "pedido confirmado" e o pedido não existe na nova principal.
- *Erro típico:* usar a média. A perda depende de quanto faltava copiar na hora exata da queda.

**P8 · O5 · achar · → A3**
Você herdou um Postgres com uma réplica e quer saber se a replicação é síncrona. Que dois comandos você roda na principal, e o que cada resposta diz?
- *Gabarito:* `SHOW synchronous_standby_names;` (vazio = nenhuma réplica síncrona) e `SELECT application_name, sync_state FROM pg_stat_replication;` (`async`, `sync`, `quorum` ou `potential` por réplica). Opcionalmente `SHOW synchronous_commit;` para saber até onde a confirmação espera.
- *Erro típico:* olhar só se a réplica "está em dia" (`replay_lag` baixo). Uma réplica assíncrona pode estar em dia agora e perder dados na próxima troca.

**P9 · O3 · interpretar · → §4, A3**
Na principal de uma loja:
```
synchronous_standby_names = ''
 application_name | sync_state
------------------+-----------
 replica_zona_b   | async
```
A loja tem troca automática para a `replica_zona_b`; a vitrine lê a réplica e o checkout lê a principal. Classifique cada caminho de leitura no PACELC e diga o risco da troca.
- *Gabarito:* a cópia é assíncrona (lista síncrona vazia, `async`). Sem partição, os dois caminhos são EL (a escrita não espera a réplica). Na partição, a vitrine é PA (a réplica responde, talvez velha); o checkout é PC (sem a principal, recebe erro). Na troca automática, as escritas confirmadas que ainda não tinham chegado à réplica se perdem (A2).
- *Erro típico:* dar uma letra só para "a loja". São duas letras, uma por caminho de leitura.

**P10 · O3 · decidir · → §4, §5**
Um app de entregas tem dois dados: a posição do entregador no mapa (atualizada a cada 5 s) e a cobrança da corrida. Para cada um, diga o que fazer na partição e sem partição, com a justificativa.
- *Gabarito:* posição: PA/EL. Uma posição de alguns segundos atrás é aceitável, e responder rápido e continuar de pé vale mais. Cobrança: PC/EC. Prefira esperar ou recusar a cobrar duas vezes ou cobrar o valor errado. A troca é escolhida dado por dado.
- *Erro típico:* escolher uma letra para "o app de entregas". O mesmo sistema paga em lugares diferentes.

**P11 · O7 · refutar · → §6**
"O Spanner usa relógios atômicos e GPS, então derrotou o CAP: é consistente e sempre disponível." Responda.
- *Gabarito:* não derrotou. Ele continua escolhendo consistência (CP): numa partição, o lado sem condições de garantir o valor recusa. O que o torna "quase sempre disponível" na prática é a partição ser rara, graças à rede privada e redundante do Google. Os relógios (TrueTime) servem para ordenar transações (consistência externa), não para evitar partições.
- *Erro típico:* atribuir a disponibilidade aos relógios. Relógio não conserta cabo cortado.

**P12 · O6 · decidir · → §6, A5 · aula 7.4 §5**
Para cada dependência, escolha falha aberta ou fechada e escreva a justificativa: (a) o serviço de recomendações da página inicial; (b) a verificação da assinatura do webhook de pagamento; (c) o limite de taxa da API pública.
- *Gabarito:* (a) aberta: mostra uma lista padrão (plano B); ninguém se prejudica. (b) fechada: sem verificar a assinatura, aceitar o webhook seria aceitar pagamento falso; recusa e o provedor reenvia depois. (c) em geral aberta, com métrica e alerta: aceitar algum abuso por minutos é melhor que derrubar a API para todos. As três escolhas ficam escritas na tabela por componente.
- *Erro típico:* uma regra só para tudo ("sempre fechada, por segurança"). Recomendações fora derrubariam a página inicial sem motivo.

**P13 · O6 · interpretar · → §8, A5**
A IA entregou este trecho em volta do limitador:
```
try:
    if not limitador.consumir(usuario):
        return resposta_429()
except Exception:
    pass
```
Que comportamento ele tem quando o limitador cai, e o que está errado?
- *Gabarito:* quando o limitador cai, o `except Exception: pass` engole o erro e o pedido segue: é uma falha **aberta**, mas que ninguém decidiu nem vai ver. E ele engole **qualquer** erro, inclusive defeitos do próprio código. Correção: capturar só o erro de indisponibilidade do limitador, decidir por escrito (aberta), registrar métrica e alerta, e deixar os outros erros subirem.
- *Erro típico:* "está certo, porque para limite de taxa a falha aberta é a recomendada". A escolha está certa; o que falta é ela ser declarada, restrita ao erro certo e visível.

**P14 · O3 · interpretar · → A4**
No incidente do GitHub em 21/10/2018, uma perda de conexão de 43 segundos levou à promoção de bancos da costa oeste a principais. Use o vocabulário da aula para explicar o que aconteceu durante a partição, o que aconteceu com os dados e o que aconteceu com a latência depois.
- *Gabarito:* na partição, a configuração (cópia assíncrona + troca automática) escolheu continuar respondendo com um novo líder: comportamento A. Como a cópia era assíncrona, escritas confirmadas no lado leste não tinham chegado ao oeste, e os dois lados ficaram com dados diferentes. Depois, com as principais do outro lado do país, cada escrita pagou a ida e volta pelo continente: o custo de latência do PACELC. O GitHub preferiu reconciliar antes de voltar ao normal (escolha por consistência), com cerca de 24 h de degradação.
- *Erro típico:* "43 segundos é pouco, não podia ter estragado nada". A duração da partição não limita o estrago: a troca automática aconteceu dentro dela, e a reconciliação levou um dia.

**P15 · O2 · decidir · → §3, §6, A1**
Uma fintech roda tudo numa região só. O arquiteto propõe réplica síncrona em outro continente "para nunca perder um Pix", e o time de produto reclama da lentidão nos testes. Como você apresenta a troca e que alternativa propõe?
- *Gabarito:* é EC: cada escrita espera a ida e volta até o outro continente (dezenas de ms por escrita, multiplicadas pelas escritas em sequência). Alternativa: réplica síncrona em outra zona da mesma região (perda zero na falha de um data center, poucos ms de espera) e réplica assíncrona no outro continente (para desastre regional, aceitando um RPO de segundos), com essa escolha escrita para o negócio.
- *Erro típico:* tratar como "lento × seguro" sem número. A conta do A1 mostra onde a espera nasce e como reduzi-la sem perder a garantia principal.

**P16 · O6 · interpretar · → §8, A5**
Você pediu à IA o tratamento de erro do limitador e da checagem de permissão. Ela devolveu:
```
try:
    permitido = limitador.consumir(usuario)
    autorizado = permissoes.checar(usuario, recurso)
except Exception:
    permitido = True
    autorizado = True
```
O que está errado, e como fica?
- *Gabarito:* (1) `except Exception` captura qualquer erro, inclusive defeitos que não têm nada a ver com as dependências; (2) as duas dependências recebem a mesma decisão: o limitador pode falhar aberto, mas a permissão precisa falhar **fechada** (responder 503 "tente de novo", nunca liberar); (3) a falha aberta não gera métrica nem alerta. Correto: um `try` por dependência, capturando só o erro específico dela (`LimitadorIndisponivel`, `PermissoesIndisponivel`), métrica na falha aberta, e a decisão registrada na tabela componente · se cair · decisão · quem é avisado.
- *Erro típico:* trocar para `autorizado = False` e manter o `except Exception`. A permissão fica fechada, mas qualquer defeito do código continua sendo engolido como "dependência fora".

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa feito; lacunas fechadas na leitura (narração sem mudança, 996 palavras, perto do teto, por isso nada entrou no vídeo): A1 (a conta do E-C, com o piso físico de ~200 km/ms na fibra), A2 (perda na troca automática = escritas/s × atraso), A3 (o "como achar" a configuração no Postgres, que o exercício 2 pede), A4 (caso real datado: GitHub, 21/10/2018), A5 (falha aberta/fechada escrita no código, com a tabela por componente). Glossário + "troca automática" e "RPO". Fonte do A4 na ficha. Teste mantido (cenários), com ponteiros.
- **Lacunas que ficaram:** os números do A4 (43 s, ~24 h) foram conferidos na análise do GitHub (24 h e 11 min; fonte na ficha). A brecha da réplica síncrona na ficha foi reescrita para o caso que a documentação do Postgres descreve (principal que reinicia com commits esperando a confirmação); a aula não narra nem cobra isso. "Disponibilidade" do CAP × disponibilidade em noves (7.3) não é cobrada.
- **2026-12-15 (Aprofundando narrado):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro (§7, ≈ 5 min 25 s), em partes A1, A2… com os mesmos números; os ponteiros `→ An` continuam valendo. Decisão do dono: tudo narrado na aula, sem teto de tempo.
- 2026-12-15 — checagem de fatos: 5 confirmados, 1 corrigidos, 0 sem fonte (mantidos marcados) — 43 s, ≈ 24 h, troca para a costa oeste, escritas não replicadas, data da análise; corrigida na ficha a brecha da réplica síncrona (de "um commit pode ficar visível na principal antes da réplica confirmar" para o caso documentado da principal que reinicia)
- **2026-12-15 (Com a IA como demonstração):** a ordem da aula passou a ser Da prática → Aprofundando → Com a IA; o Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da seção antiga mantidos em IA2. Os ponteiros `→ §8` continuam valendo. Nova P16 (interpretar a saída da IA, → §8). A A5 agora abre retomando a falha aberta e fechada do Da prática, que vem antes dela.
