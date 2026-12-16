# Banco de perguntas — Aula 6.9 — Anti-padrões de desempenho

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte "#### An" da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- anti-padrão; o catálogo tem dez, a aula escolhe seis → §1; os outros quatro → A4
- Busy Database (regra de negócio ou relatório pesado no banco do app) → §2
- No Caching → §2
- Chatty I/O (N+1; perguntar "tem novidade?" a cada segundo) → §3
- Improper Instantiation; compartilhar só o que não guarda estado de um pedido → §3
- Noisy Neighbor → §4
- Retry Storm; espera crescente com acaso; limite de tentativas → §4
- tentativa × nova tentativa; orçamento de tentativas → A1
- tempo-limite; cascata de falhas numa cadeia síncrona → §6, A2
- a lista como revisão antes de comprar máquina → §5

**2. Números e contas**
- N+1: 50 pedidos = 51 idas ao banco → §3
- multiplicação das tentativas: produto das tentativas de cada camada que tenta (3 × 3 × 3 = 27; com 4 tentativas, 64) → §4, A1 (origem: aula 5.4 §6)
- tempo-limite de baixo menor que o de quem espera; tentativas cabem no prazo de quem espera → A2

**3. Como fazer**
- achar cada anti-padrão: consultas que mais somam tempo e mais executam (`pg_stat_statements`), log de consultas por requisição, conexões abertas (`pg_stat_activity`, `INFO clients`), métrica por cliente, chamadas recebidas × pedidos → A3 (log de consultas: aula 3.5 §5)
- escrever o tempo-limite em toda chamada para fora → §6, A2
- configurar uma só camada para tentar de novo → §4, A1
- revisar código com a IA e conferir as consultas no log, não no código → §8
- orçamento de desempenho (exercício) com meta (aula 6.2 §6), medida (aula 6.1), tabela de utilização, saturação e erros (aula 6.3 §2)

**4. Julgamento**
- cada correção tem preço: réplica atrasa, cache envelhece, consulta maior, estado compartilhado, limite incomoda, falha demora a aparecer → §5
- relatório pesado: réplica ou cálculo prévio em lote → §2
- compartilhar instância é seguro se ela não guarda nada de um pedido → §3
- só uma camada tenta de novo → §4, A1
- a fila e o recibo cortam a cascata → §6 (fila: aula 6.8 §2)

**5. Crenças erradas**
- "está lento, compra máquina maior" — o painel lento tinha um erro conhecido; revisar antes → §5, §1
- "mais tentativas em toda camada deixa o sistema mais confiável" — 3 camadas × 3 = 27 chamadas no fundo, que já está lento → §4, A1
- "uma consulta de leitura não atrapalha as compras" — a consulta pesada disputa processador, disco e conexões com o app → §2
- "biblioteca HTTP já vem com tempo-limite" — a `requests` do Python espera para sempre sem `timeout` → §6, A2
- "o código não tem consulta no laço, então não tem N+1" — o ORM busca escondido; conte no log → §8
- "criar uma conexão nova por pedido é mais seguro, cada um com a sua" — esgota as conexões do cache ou do banco; compartilhar é seguro sem estado de pedido → §3
- "'tenta de novo 3 vezes' e 'até 3 tentativas' são a mesma coisa" — 4 × 4 × 4 = 64 contra 27 → A1

**6. Casos reais**
- painel administrativo lento: simulado, um anti-padrão por cena → §1–§4
- cadeia que cai quando o serviço da SEFAZ que autoriza a NF-e sai do ar: cenário ilustrativo, não incidente datado → §6
- comportamento documentado: `requests` sem tempo-limite padrão; orçamento de tentativas de ~10% descrito no livro de SRE do Google → A1, A2

**7. Ligações**
- vem de: aula 3.5 (N+1 e log de consultas), aula 5.4 §6 (tentativas se multiplicam), aulas 6.1–6.8 (cada correção)
- vai para: 7.4 (tentativas e disjuntor), módulo 7 (confiabilidade) — só nomear
- confunde-se com: Busy Database × Noisy Neighbor (um faz trabalho que não é do banco; o outro é um cliente que toma o recurso de todos); No Caching × Chatty I/O (mesma coisa muitas vezes × muitas coisas pequenas); Improper Instantiation × Chatty I/O

**Lacunas encontradas e o que foi feito:**
- **erro de precisão:** "três serviços tentam três vezes cada, o último recebe 27" só fecha se as três camadas que tentam ficam **acima** do serviço que recebe; o teste ainda dizia "tenta de novo até 3 vezes", que são 4 tentativas (64). Narração, TELA e teste corrigidos; A1 ensina a diferença;
- "com cem usuários, cem conexões, até o cache recusar" exagerava (cem conexões não costumam esgotar um cache) → "no pico, milhares";
- o exercício pede a revisão dos seis, mas a aula não dizia onde olhar para achar cada um → A3;
- tempo-limite "menor que o de quem espera" sem exemplo → A2;
- o catálogo "tem dez" sem dizer quais são os outros → A4.

## Objetivos

Ao final, o aluno consegue…
- **O1** · explicar cada um dos seis anti-padrões: o que é e por que deixa o sistema lento;
- **O2** · diferenciar anti-padrões parecidos (Busy Database × Noisy Neighbor; No Caching × Chatty I/O);
- **O3** · encontrar o sinal de cada um nos dados (consultas, log, conexões, métrica por cliente);
- **O4** · calcular a multiplicação das tentativas numa cadeia e montar os tempos-limite em cadeia;
- **O5** · decidir a correção de um caso e dizer o preço dela;
- **O6** · criticar um código ou um desenho (inclusive o escrito pela IA) usando a lista como revisão.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Um gerente diz: "o relatório só lê, não grava nada; como ele pode deixar o carrinho de compras lento?" Explique.
- *Gabarito:* a consulta pesada roda no mesmo banco que atende o app e disputa com ele processador, disco, memória e conexões. Enquanto ela trabalha, as consultas curtas do carrinho esperam a vez. Ler também gasta recurso. É o Busy Database; o relatório vai para uma réplica ou é calculado antes, em lote.
- *Erro típico:* "leitura não trava nada, então não atrapalha". Mesmo sem travar linhas, a consulta ocupa os recursos que todo mundo divide.

**P2 · O1 · explicar · → §3**
Por que compartilhar um único cliente de conexão com o cache entre todos os pedidos é seguro, mas compartilhar um objeto "carrinho atual" entre todos os pedidos não é?
- *Gabarito:* o cliente de conexão não guarda nada de um pedido específico: só sabe falar com o cache, então qualquer pedido pode usá-lo (é a correção do Improper Instantiation). O "carrinho atual" guarda dados de uma pessoa: compartilhado, um pedido veria o carrinho de outro.
- *Erro típico:* "compartilhar é sempre perigoso, cada pedido deve criar o seu". Recriar a conexão a cada pedido é exatamente o anti-padrão.

**P3 · O4 · calcular · → A1**
Uma cadeia tem quatro camadas que tentam (app → A → B → C → D), cada uma com **até 2 tentativas**. D fica lento. Quantas chamadas D pode receber para um pedido do usuário?
- *Gabarito:* 2 × 2 × 2 × 2 = **16**. As quatro camadas que tentam ficam acima de D; cada uma multiplica por 2.
- *Erro típico:* somar (2 + 2 + 2 + 2 = 8). As tentativas se multiplicam: cada chamada de cima vira várias embaixo.

**P4 · O4 · calcular · → A1**
A configuração de três camadas (app, A e B, acima de C) diz `tentar_de_novo = 2`, ou seja, "tenta de novo até 2 vezes". Um colega calcula 2 × 2 × 2 = 8 chamadas em C. Está certo?
- *Gabarito:* não. "Tenta de novo até 2 vezes" é a chamada original mais duas: **3 tentativas**. C pode receber até 3 × 3 × 3 = **27**.
- *Erro típico:* confundir novas tentativas com tentativas. A original também conta.

**P5 · O4 · decidir · → A2, §6**
O app desiste da tela de checkout depois de 8 s. A API, para montar essa tela, chama o serviço de frete com tempo-limite de 20 s e até 2 tentativas. O frete fica lento. O que acontece, e que valores você proporia?
- *Gabarito:* a API continua esperando o frete por até 40 s (mais as esperas) depois de o app já ter desistido, segurando conexão e processo por uma resposta que ninguém vai ler. O tempo-limite de baixo tem de ser menor que o de cima, e as tentativas têm de caber no prazo de quem espera: por exemplo, 3 s por tentativa, 2 tentativas e 1 s de espera = 7 s, dentro dos 8 s do app.
- *Erro típico:* "aumentar o tempo-limite do app para 40 s". Isso deixa o usuário esperando mais e não resolve o trabalho jogado fora.

**P6 · O3 · achar · → A3; aula 3.5 §5**
O painel de pedidos ficou lento. Você suspeita de Chatty I/O ou de Busy Database. Onde você olha para distinguir os dois, e o que cada um mostraria?
- *Gabarito:* no log de consultas de **uma** requisição do painel: Chatty I/O aparece como dezenas de consultas pequenas, a mesma repetida mudando só o identificador. Na lista das consultas que mais tempo somam (no Postgres, `pg_stat_statements`): Busy Database aparece como poucas consultas enormes, com o processador do banco alto e os servidores do app folgados.
- *Erro típico:* olhar só o tempo total da tela. Os dois deixam a tela lenta; o que os separa é o **formato** das consultas (muitas pequenas × poucas enormes).

**P7 · O2 · diferenciar · → §2, §3**
Qual a diferença entre No Caching e Chatty I/O? Dê um exemplo de cada no mesmo app de loja.
- *Gabarito:* No Caching é buscar **a mesma coisa** muitas vezes (ex.: a lista de categorias, igual para todos, consultada no banco mil vezes por minuto); correção: cache com contrato. Chatty I/O é fazer **muitas idas pequenas** onde poucas maiores bastariam (ex.: a página do pedido que busca cada item numa consulta separada); correção: uma consulta que traz tudo.
- *Erro típico:* "os dois se resolvem com cache". Pôr cache no N+1 esconde a repetição em vez de corrigir a forma da consulta.

**P8 · O2 · diferenciar · → §2, §4**
Qual a diferença entre Busy Database e Noisy Neighbor, se nos dois o banco fica sobrecarregado?
- *Gabarito:* no Busy Database, o próprio sistema põe no banco um trabalho que não é dele (regra de negócio, relatório pesado), e isso afeta todo mundo o tempo todo. No Noisy Neighbor, o recurso é dividido entre clientes e **um** deles consome demais (a exportação de um milhão de linhas), deixando os outros lentos. A correção do primeiro é tirar o trabalho do banco; a do segundo é limite por cliente e fila separada para o pesado.
- *Erro típico:* "é a mesma coisa, banco sobrecarregado". O diagnóstico muda a correção: limite por cliente não resolve uma regra de negócio dentro do banco.

**P9 · O5 · decidir · → §4, §5**
Um sistema atende 300 empresas no mesmo banco. Toda segunda de manhã, uma delas importa uma planilha de 2 milhões de linhas e todas as outras reclamam de lentidão. O que você faz, e qual o preço?
- *Gabarito:* é Noisy Neighbor. Limite por cliente (quantas linhas ou quanto trabalho por vez) e a importação numa fila separada, processada no ritmo que não disputa com o resto. O preço: o limite incomoda o cliente grande, cuja importação demora mais.
- *Erro típico:* "aumentar a máquina do banco". Funciona até a próxima planilha maior, e todo mundo paga pela máquina por causa de um cliente.

**P10 · O5 · decidir · → §2** *(teste da aula, pergunta 3)*
O relatório da diretoria roda no mesmo banco que atende as compras. Qual anti-padrão é esse, e para onde o relatório pode ir?
- *Gabarito:* Busy Database. O relatório vai para uma réplica de leitura ou é calculado antes, em lote, longe do banco que atende o app. Preço: a réplica atrasa; o lote mostra o dado de quando rodou.
- *Erro típico:* "No Caching: guardar o relatório no cache". O primeiro cálculo continuaria rodando no banco do app; o problema é **onde** ele roda.

**P11 · O6 · refutar · → §5, §1**
Na reunião, alguém diz: "O sistema está lento. Vamos dobrar a máquina do banco e pronto." O que você responde antes de aprovar?
- *Gabarito:* antes de comprar máquina, revise o desenho pelos seis anti-padrões: quase sempre a lentidão é um erro conhecido (N+1, relatório no banco do app, falta de cache, conexão nova por pedido). Uma máquina maior paga por esse erro todo mês e ele volta quando o volume crescer.
- *Erro típico:* "máquina maior sempre resolve". Pode aliviar por um tempo, mas não corrige um N+1, que cresce junto com os dados.

**P12 · O4 · refutar · → §4, A1**
Um colega diz: "Para o sistema ficar mais confiável, vamos colocar 3 tentativas em todas as camadas." Responda com a conta.
- *Gabarito:* as tentativas se multiplicam: com três camadas tentando 3 vezes cada, o serviço do fundo recebe até 27 chamadas para cada pedido, justamente quando já está lento. Isso transforma lentidão em queda (Retry Storm). Só uma camada tenta, com esperas que crescem com acaso e limite.
- *Erro típico:* "cada camada só tenta 3 vezes, é pouco". Pouco por camada vira muito na cadeia.

**P13 · O6 · interpretar · → §3, §4, §6, §8, A2**
A IA escreveu esta função para montar o painel. Que anti-padrões você encontra, e o que pede para corrigir?

```python
def montar_painel(pedidos):
    linhas = []
    for p in pedidos:
        while True:
            try:
                r = requests.get(f"https://clientes.interno/api/{p.cliente_id}")
                break
            except Exception:
                continue
        linhas.append((p, r.json()))
    return linhas
```

- *Gabarito:* (1) **Chatty I/O**: uma chamada por pedido; pedir os clientes de uma vez (uma chamada com todos os identificadores). (2) **sem tempo-limite**: a `requests` espera para sempre sem `timeout`. (3) **Retry Storm**: o `while True` tenta de novo na hora, sem espera e sem limite; se o serviço de clientes ficar lento, esta função o derruba. Pedir: `timeout`, limite de tentativas com espera crescente (ou nenhuma nova tentativa nesta camada), e uma chamada só.
- *Erro típico:* ver só o laço de chamadas (N+1) e não perceber que o `while True` com `except: continue` é uma tempestade pronta, que também esconde o erro.

**P14 · O1 · decidir · → §3** *(teste da aula, pergunta 1)*
Um painel lista 200 clientes e faz uma consulta separada para buscar a cidade de cada um. Qual anti-padrão é esse, e qual é a correção?
- *Gabarito:* Chatty I/O (o problema N+1): 201 idas ao banco. A correção é uma consulta só, que traz as cidades de todos de uma vez.
- *Erro típico:* "No Caching". Pôr cache nas cidades reduz idas ao banco, mas continua fazendo 200 idas ao cache; a forma da consulta é que está errada.

**P15 · O4 · calcular · → §4, A1** *(teste da aula, pergunta 2)*
O app do usuário chama o serviço A, que chama B, que chama C. O app, A e B fazem até 3 tentativas cada (a primeira e mais duas) quando o próximo não responde. C fica lento. Quantas chamadas C pode receber para cada pedido do usuário, e o que você muda?
- *Gabarito:* até 27 (3 × 3 × 3). Só uma camada deve tentar de novo; as tentativas esperam cada vez mais, com um pouco de acaso, e param depois de um limite. E toda chamada tem tempo-limite.
- *Erro típico:* responder 9 (contando só A e B) ou 3. Também o app tenta, e cada tentativa dele desce a cadeia inteira.

**P16 · O3 · interpretar · → §3, A3**
Você acompanha o Redis do sistema durante o dia com `INFO clients`:

| Hora | Usuários no site | `connected_clients` |
|---|---|---|
| 08:00 | 40 | 43 |
| 12:00 | 2.100 | 2.096 |
| 20:00 | 9.800 | 9.997 |

Às 20:05, o log do app mostra `ERR max number of clients reached`. O que os números dizem, e qual é a correção?
- *Gabarito:* o número de conexões acompanha o número de usuários: o app abre uma conexão nova por usuário ou por pedido, em vez de compartilhar. É o Improper Instantiation. No pico, as conexões batem no limite do Redis e as novas são recusadas. Correção: criar o cliente uma vez por processo e compartilhar (um grupo de conexões); aí o número de conexões acompanha o número de processos, não o de usuários.
- *Erro típico:* "aumentar o limite de conexões do Redis". Adia o erro para o próximo pico e cada conexão continua custando memória e a abertura.

**P17 · O6 · interpretar · → §8, A1, A2**
A IA corrigiu uma rota com `for p in pedidos: linhas.append(p.cliente.nome)` e uma chamada `requests.get(URL_FRETE)` dentro de `for tentativa in range(4)`, sem espera. Você pediu o tempo-limite e ela pôs `timeout=20`; o app desiste em 8 s. A rota está numa cadeia de três camadas que fazem o mesmo. O que você aponta?
- *Gabarito:* (1) N+1 escondido: a biblioteca do banco busca o cliente de cada pedido, um por um; conte as consultas no log, não no código. (2) Chamada sem tempo-limite (`requests` espera para sempre) e tentativas em laço, sem espera e sem limite de verdade: com 4 tentativas por camada numa cadeia de três, o fundo recebe até 4 × 4 × 4 = 64 chamadas por pedido; só uma camada deve tentar. (3) O tempo-limite de 20 s é maior que os 8 s de quem espera: tem de ser menor, com as tentativas cabendo dentro dele.
- *Erro típico:* aceitar o tempo-limite porque "agora tem um".

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1, P2, P14 · O2: P7, P8 · O3: P6, P16 · O4: P3, P4, P5, P12, P15 · O5: P9, P10 · O6: P11, P13, P17.
- Tipo → perguntas: explicar P1, P2 · calcular P3, P4, P15 · achar P6 · diferenciar P7, P8 · decidir P5, P9, P10, P14 · refutar P11, P12 · interpretar P13, P16, P17 · **Total: 17**.
- Ponteiros externos: aula 3.5 §5 (log de consultas). A multiplicação das tentativas nasce na aula 5.4 §6, mas as perguntas apontam para o §4 e o A1 desta aula. Nada aponta para a 7.4 (posterior). Seções conferidas.
- "Como fazer": onde olhar cada anti-padrão → A3; tempo-limite em cadeia → A2; contar tentativas → A1; revisão com a IA → §5.
- Teste da aula = P14, P15, P10 (P15 reescrita: a versão anterior dizia "tenta de novo até 3 vezes", que são 4 tentativas, e esperava 27).
- Releitura como aluno: P16 exige saber que `connected_clients` conta conexões (A3) e que conexão por usuário é o Improper Instantiation (§3); P13 exige saber que a `requests` não tem tempo-limite padrão (A2).

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): mapa em 7 camadas; objetivos O1–O6; banco de 16 perguntas. **Correções de precisão:** (1) a conta das tentativas (§4 narração e TELA, teste pergunta 2): as três camadas que tentam ficam acima do serviço que recebe as 27, e "até 3 tentativas" é a primeira mais duas; (2) Improper Instantiation: "com cem usuários, cem conexões, até o cache recusar" virou "com cem usuários, cem conexões; no pico, milhares, até o cache recusar novas". Narração 798 → 806 palavras. Roteiro ganhou "Para aprofundar" A1 (tentativa × nova tentativa; produto por camada; orçamento de tentativas), A2 (tempo-limite em cadeia), A3 (como achar cada anti-padrão: sinal e onde olhar), A4 (os outros quatro do catálogo). Glossário ganha tentativa × nova tentativa e orçamento de tentativas.
- Lacunas que ficaram: o caso da SEFAZ (§6) é cenário ilustrativo, não incidente datado; um incidente público de cascata por tentativas, com data e fonte, não foi pesquisado nesta revisão; destino: aula 7.4, quando ela for revisada. A frase da aula 5.4 §6 ("se cada camada faz até três tentativas, numa cadeia de três camadas…") tem a mesma ambiguidade de quem conta como camada; não foi editada (fora deste bloco).
- 2026-12-15 ("Aprofundando"): "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (sem teto de tempo, decisão do dono); os itens A1… viraram partes `#### An` com TELA e NARRAÇÃO, sem perder conteúdo; os ponteiros `→ An` continuam valendo. Narração da aula: 1.656 palavras (Aprofundando: 850).
- 2026-12-15 — checagem de fatos: 1 confirmado (orçamento de ~10% de novas tentativas), 1 corrigido na ficha (o 10% está no cap. 21, "Handling Overload", não no 22), 0 sem fonte
- 2026-12-15 (Com a IA como demonstração): a seção §8 (Com a IA) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos antigos mantidos; os ponteiros para §8 continuam valendo; +1 pergunta de interpretar a saída da IA (P17, → §8).
