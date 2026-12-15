# Banco de perguntas — Aula 11.6 — Hot spots e rebalanceamento

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("prever o que acontece quando uma partição recebe tudo, incluindo o cliente gigante de um SaaS") e com a ficha do módulo 11.

**1. Conceitos**
- ponto quente; distribuição desigual (*skew*); chave quente → §1, §2
- três origens: chave famosa, faixa por tempo, faixa por id de usuário → §2
- alívios: partição dedicada, sufixo aleatório, cache e réplicas para leitura → §3
- cliente gigante; vizinho barulhento; chave composta; cota por cliente → §4, A4
- rebalanceamento; resto da divisão × anel de hashing consistente × nós virtuais × partições fixas → §5
- faixas que se dividem sozinhas → §7, A4
- efeito cascata do rebalanceamento automático → §7

**2. Números e contas**
- fator de desequilíbrio = carga do pedaço ÷ média → A1
- N do sufixo = escrita da chave ÷ capacidade do pedaço; custo de leitura × N → A2
- % 3 → % 5: 3 de 15 ficam (80% movem); N → N + 1: movem N/(N + 1) → §5, A3
- anel N → N + 1: move ≈ 1/(N + 1); partições fixas M → M + 1: move ≈ 1/(M + 1) em blocos → A3

**3. Como fazer**
- medir carga por pedaço e contar chaves no log (`cut | sort | uniq -c | sort -rn | head`) → A1
- escolher N do sufixo e listar as chaves quentes explicitamente → A2
- cota por cliente: contador por janela, resposta 429 → A4
- rebalancear aos poucos, fora do pico, medindo; pessoa aprova → §6, §7
- pedir à IA o diagnóstico com métricas por pedaço e por chave → §9

**4. Julgamento**
- leitura quente → cache e réplicas; escrita quente em poucas chaves → sufixo; gigante conhecido → pedaço dedicado → §3
- quantidade de dados não prevê a carga; o comportamento decide → §2
- alívio só onde a carga foi medida → §6, §9
- não implementar o anel na mão → §7

**5. Crenças erradas (e o que as refuta)**
- "hash por usuário elimina pontos quentes" → refuta: a celebridade continua numa chave só (§1)
- "o pedaço com menos dados é o menos carregado" → refuta: faixa por id, os mais novos são os mais ativos (§2)
- "sufixo aleatório em todas as chaves" → refuta: toda leitura junta N pedaços para resolver três chaves (§3, §9)
- "todo NoSQL usa consistent hashing" → refuta: faixas que se dividem e partições fixas (§7, A4)
- "rebalanceamento automático por CPU é seguro" → refuta: efeito cascata (§7)
- "o anel simples já distribui por igual" → refuta: arcos desiguais sem nós virtuais (§5)
- "mais partições sempre ajudam" → refuta: partições fixas limitam o número de máquinas ao número de partições (A3)

**6. Casos reais**
- celebridade (usuário-estrela genérico); produto da Black Friday → §1, §3
- SaaS com rede de milhares de lojas → §4
- Instagram e os pedaços lógicos (retomado da 11.1) → §5
- Cassandra (nós virtuais, `num_tokens`), Elasticsearch, Couchbase, MongoDB, HBase, DynamoDB → A4

**7. Ligações**
- vem de: 11.5 (chave, hash % N, multi-tenant), 11.1 (pedaços lógicos), 6.6 (cache), 11.2 (réplicas), 1.6 (código 429)
- vai para: módulo 12 (o que é o dado certo com tantas cópias), 15.8 (limitador de requisições)
- confunde-se com: carga × volume de dados; sufixo × chave composta; anel × partições fixas

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o que é um ponto quente e de onde ele vem.
- **O2** diferenciar os alívios e os esquemas de rebalanceamento.
- **O3** calcular desequilíbrio, o N do sufixo e quanto se move ao crescer.
- **O4** decidir o alívio certo para cada tipo de calor, inclusive o cliente gigante.
- **O5** encontrar o ponto quente com medidas por pedaço e por chave.
- **O6** criticar propostas (de colegas ou da IA) de sufixo em tudo e de rebalanceamento automático por CPU.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §2**
Um app de fotos partiu os usuários por faixa de id: P0 tem os ids 0 a 5 milhões, P1 de 5 a 10, P2 de 10 a 12 milhões. P2 tem menos usuários e é o pedaço mais carregado. Explique.
- *Gabarito:* os ids mais altos são os usuários mais novos, que costumam ser os mais ativos; muitos antigos já foram embora. O volume de dados não prevê a carga: o comportamento do usuário decide onde ela cai.
- *Erro típico:* "deve ser um erro de métrica, P2 tem menos gente". Menos gente não quer dizer menos atividade.

**P2 · O2 · diferenciar · → §3, §4**
Qual a diferença entre sufixo aleatório e chave composta (empresa + loja)? Para que serve cada um?
- *Gabarito:* o sufixo acrescenta um final sorteado a uma chave quente para espalhar as escritas dela; a leitura do total junta os N pedaços. A chave composta usa duas colunas com sentido no negócio, para que a tabela enorme de um cliente gigante se espalhe por loja; a leitura de uma loja continua num pedaço só.
- *Erro típico:* tratar os dois como a mesma técnica. O sufixo é sorteio (a leitura paga); a chave composta é uma divisão com sentido (a leitura por loja não paga).

**P3 · O4 · decidir · → §3**
Escolha o alívio para cada caso: (a) a página de um show é aberta 2 milhões de vezes na abertura das vendas; (b) a contagem de votos de um reality show recebe 30.000 votos por segundo numa única chave; (c) uma rede de farmácias, cliente do seu SaaS, gera 35% do tráfego.
- *Gabarito:* (a) leitura quente: cache e réplicas, sem mexer na partição. (b) escrita quente numa chave: sufixo aleatório (e o total em cache). (c) gigante conhecido: pedaço dedicado, mais chave composta nas tabelas enormes dele e cota por cliente.
- *Erro típico:* usar sufixo em (a). O calor é de leitura, e o sufixo encarece justamente a leitura.

**P4 · O3 · calcular · → A2**
Uma chave quente recebe 27.000 escritas por segundo, e cada pedaço aguenta 6.000 por segundo para uma chave. Qual o N mínimo do sufixo? Se o total é lido 1.500 vezes por segundo, quantas leituras chegam aos pedaços?
- *Gabarito:* 27.000 ÷ 6.000 = 4,5 → **N = 5** (com margem, 8). Com N = 5: 1.500 × 5 = **7.500 leituras por segundo**; com N = 8, 12.000. Se pesa, o total vai para um cache recalculado a cada poucos segundos.
- *Erro típico:* arredondar 4,5 para 4. Com 4, cada pedaço receberia 6.750 por segundo, acima do que aguenta.

**P5 · O3 · calcular · → A1**
Com 5 pedaços, as requisições num minuto foram: P0 12.000, P1 11.000, P2 31.000, P3 13.000, P4 13.000. Qual o fator de desequilíbrio de P2? O que você investiga primeiro?
- *Gabarito:* total 80.000, média 16.000; P2 = 31.000 ÷ 16.000 ≈ **1,9 vez** a parte dele. Primeiro: contar as chaves de P2 (há uma dominante?) e separar leitura de escrita.
- *Erro típico:* comparar P2 com o menor (31 ÷ 11). O fator é contra a média, que é a parte justa.

**P6 · O3 · calcular · → §5, A3**
Um sistema com `hash % 8` passa a usar `% 10`. Que fração das chaves muda de lugar? E se usasse um anel com nós virtuais e fosse de 8 para 10 servidores?
- *Gabarito:* `% 8 → % 10`: uma chave fica no lugar só se o resto por 8 for igual ao resto por 10, o que acontece para 8 de cada 40 chaves (as de resto 0 a 7 na divisão por 40): ficam 20%, **movem 80%**. No anel, os 2 servidores novos recebem a parte justa deles, 2 ÷ 10: movem **cerca de 20%**.
- *Erro típico:* achar que, por adicionar só 2 servidores, só 20% se movem também no `%`. Com o resto da divisão, quase tudo muda de lugar.

**P7 · O3 · calcular · → A3**
Um banco tem 512 partições fixas em 8 máquinas. Entram mais 8 máquinas. Quantas partições cada máquina passa a ter, quantas se movem, e qual o limite deste esquema?
- *Gabarito:* antes 512 ÷ 8 = 64 por máquina; depois 512 ÷ 16 = **32**. As 8 novas recebem 8 × 32 = **256 partições** (metade dos dados), em blocos inteiros, sem nenhuma chave mudar de partição. Limite: no máximo 512 máquinas, uma partição cada.
- *Erro típico:* "move-se tudo, porque o número de máquinas dobrou". Move metade, e em blocos inteiros, não chave a chave.

**P8 · O5 · achar · → A1**
O log de acesso tem, na terceira coluna (separada por espaços), o id do produto de cada requisição. Que comando mostra os dez produtos mais acessados, e como você lê o resultado?
- *Gabarito:* `cut -d' ' -f3 acesso.log | sort | uniq -c | sort -rn | head`. A primeira coluna da saída é a contagem; se um produto tem uma contagem muito acima dos outros, é uma chave quente. Depois, separar se o acesso é leitura ou escrita.
- *Erro típico:* esquecer o primeiro `sort`. O `uniq -c` só junta linhas iguais **vizinhas**; sem ordenar, conta errado.

**P9 · O5 · interpretar · → A1, §3**
O pedaço P3 está em 2,2 vezes a média. Nele, nenhuma chave passa de 2% das requisições, e as chaves são datas do mês corrente. O que isso diz, e qual o caminho?
- *Gabarito:* não é chave quente (nenhuma domina); é faixa por tempo: o pedaço do período atual recebe quase tudo. Caminho: rever a chave de partição (hash de outra coluna combinado com o tempo, como canal + janela) ou dividir o pedaço do período atual; se o calor for de leitura, cache e réplicas antes.
- *Erro típico:* aplicar sufixo numa chave. Não há uma chave quente para espalhar.

**P10 · O4 · decidir · → §4, A4**
No seu SaaS, uma cliente pequena roda uma integração com erro que dispara 800 requisições por segundo, e os outros clientes do pedaço ficam lentos. Ela não é gigante; é um erro. O que resolve agora e o que impede que se repita?
- *Gabarito:* agora: a cota por cliente, respondendo 429 acima do limite do plano dela, protege os vizinhos sem mexer na partição. Pedaço dedicado não faz sentido: o tráfego é um erro, não um cliente grande. Para não repetir: cota em todos os clientes desde o início, com alarme quando alguém bate no limite.
- *Erro típico:* mover a cliente para um pedaço dedicado. Gasta uma máquina para acomodar um erro.

**P11 · O2 · diferenciar · → §5, A3**
Compare o anel com nós virtuais e as partições fixas: o que acontece com as chaves quando entra uma máquina, e qual o limite de cada um?
- *Gabarito:* anel: o servidor novo assume arcos de vários vizinhos; as chaves desses arcos mudam de dono, e o resto fica. Sem limite fixo de servidores. Partições fixas: nenhuma chave muda de partição; partições inteiras mudam de máquina. Limite: o número de partições escolhido no começo é o máximo de máquinas.
- *Erro típico:* "nas partições fixas também se recalcula onde cada chave mora". A chave → partição nunca muda; só a partição → máquina.

**P12 · O6 · refutar · → §3, §9**
A IA sugere: "para evitar qualquer ponto quente futuro, acrescente um sufixo de 0 a 9 em todas as chaves de curtidas". Responda.
- *Gabarito:* toda leitura de curtidas passa a ler 10 pedaços e somar, para resolver um problema que talvez exista em três chaves. Alívio só onde a medida mostrou o calor: lista explícita das chaves quentes, sufixo só nelas.
- *Erro típico:* aceitar porque "previne". Prevenir assim multiplica por 10 a leitura de todo mundo.

**P13 · O6 · refutar · → §7**
Um colega propõe: "configuramos o rebalanceamento para disparar sozinho quando a CPU de uma máquina passar de 80%". Responda.
- *Gabarito:* mover dados ocupa rede e disco das máquinas envolvidas; a máquina que recebe pode ficar lenta e disparar outro rebalanceamento, e assim por diante: efeito cascata. Uma máquina "lenta" pode ser um problema passageiro. Muitos times deixam o sistema propor e uma pessoa aprovar, fora do pico, aos poucos.
- *Erro típico:* "automático é sempre melhor que manual". Automático rápido amplifica um problema que já estava acontecendo.

**P14 · O2 · refutar · → §7, A4**
Um colega diz: "todo banco NoSQL usa hashing consistente, então não precisamos pensar nisso". Responda com exemplos.
- *Gabarito:* nem todo. O Cassandra usa anel com nós virtuais; o Elasticsearch e o Couchbase usam número fixo de partições; o MongoDB, o HBase e o DynamoDB dividem faixas ou partições quando elas crescem. O esquema muda o custo de crescer e o que você precisa decidir no começo (por exemplo, o número de pedaços primários de um índice no Elasticsearch).
- *Erro típico:* concordar porque o anel é o desenho mais famoso. Famoso não é universal.

**P15 · O6 · interpretar · → §9, A1, A2, A3**
A IA leu as métricas e respondeu:

```
carga por pedaço: P0 30% · P1 25% · P2 25% · P3 20% → P0 está quente
ação 1: sufixo #0 a #15 em todas as chaves
ação 2: passar de 9 para 10 pedaços com o resto da divisão → move ~10% dos dados
```

Avalie cada linha.
- *Gabarito:* P0: 30 ÷ 25 = 1,2 vez a parte justa, abaixo da faixa de 1,5 a 2 vezes; não é ponto quente, e falta a contagem por chave (A1). Ação 1: sufixo em todas as chaves faz toda leitura juntar 16 pedaços; sufixo só nas chaves medidas como quentes, com o N saído da conta (A2). Ação 2: com o resto da divisão, de 9 para 10, movem cerca de **90%**; os 10% são do anel com nós virtuais (A3).
- *Erro típico:* aceitar o "P0 está quente" sem a conta. Diferença pequena entre pedaços é normal; o limite vem da medida.

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§2–§9, A1–A4); nenhuma aponta aula posterior.
- Objetivos cobertos: O1 (P1), O2 (P2, P11, P14), O3 (P4, P5, P6, P7), O4 (P3, P10), O5 (P8, P9), O6 (P12, P13, P15).
- Tipos: explicar (P1), calcular (P4, P5, P6, P7), achar (P8), diferenciar (P2, P11), decidir (P3, P10), refutar (P12, P13, P14), interpretar (P9, P15).
- Exercício: o passo 4 usa §3; o passo 5 (`% 3 → % 5` e anel de 3 para 4) agora tem os números esperados ensinados em A3, para o aluno comparar com o script.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 14 perguntas. A aula ganhou as partes A1 (fator de desequilíbrio; contar as chaves no log com `cut | sort | uniq -c | sort -rn | head`; ler as duas medidas juntas), A2 (N do sufixo e o custo da leitura), A3 (quanto se move: resto N → N + 1, anel, partições fixas, com o limite delas) e A4 (Cassandra com `num_tokens`, Elasticsearch, Couchbase, MongoDB, HBase, DynamoDB; a cota por cliente com 429). Glossário: fator de desequilíbrio. Teste com ponteiros. Narração sem mudança (968 palavras). Nenhum erro de precisão encontrado no conteúdo existente (a conta `% 3 → % 5`, 80%, foi conferida de novo).
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Lacunas que ficaram:** nenhuma de conteúdo; os detalhes de produto em A4 foram conferidos em 2026-12-15 (fontes na ficha). A documentação muda com a versão: reconferir perto da gravação.
- 2026-12-15 — checagem de fatos: 2 confirmados, 1 corrigidos, 0 sem fonte (mantidos marcados) — `num_tokens` 256 → 16 no Cassandra 4.0 e Contributor Insights confirmados; Couchbase corrigido de "1.024 vBuckets" para "número fixo escolhido na criação, em geral 1.024" (o Magma aceita 128; o macOS usa 64), na TELA e na NARRAÇÃO de A4
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§9) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P15 (interpretar a saída da IA no nível aprofundado). Banco com 15 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
