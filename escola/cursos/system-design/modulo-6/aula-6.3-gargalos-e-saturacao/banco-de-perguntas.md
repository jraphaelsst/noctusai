# Banco de perguntas — Aula 6.3 — Gargalos e saturação

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte "#### An" da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- gargalo: o recurso que limita a vazão de tudo → §2
- recursos esquecidos: conexões com o banco, processos, travas → §2
- utilização, saturação, erros (método USE); o recurso com fila é o gargalo → §2
- a média da máquina esconde o núcleo a 100% e o pico curto → §2
- a espera cresce muito antes de 100% → §3, A2
- cada correção move o gargalo (o halo que desce) → §4
- limite de conexões; subir o limite piora; intermediário de conexões → §4, A3
- consulta inofensiva que vira problema com a carga (`LIKE '%…%'`) → §4
- o banco como elo mais caro; leitura cara disputa recursos com escrita → §6
- fila de execução, troca com o disco → A1

**2. Números e contas**
- espera = u ÷ (1 − u) × atendimento; resposta = 1 ÷ (1 − u) × atendimento → §3, A2
- soma dos grupos de conexão (servidores × grupo) contra o limite do banco → §4, A3
- conexões em uso = consultas/s × duração (Little) → A3
- ponto de partida: núcleos × 2 + discos → A3
- `docker stats`: 100% = um núcleo → A1

**3. Como fazer**
- olhar cada recurso: `top`/`1`, `mpstat`, `vmstat` (`r`, `si`/`so`), `free`, `iostat -x` (`%util`, `aqu-sz`), `docker stats`, `pg_stat_activity`, `max_connections` → A1
- montar a tabela recurso × (utilização, saturação, erros) → §2, exercício
- medir a consulta suspeita com `EXPLAIN ANALYZE` → aula 3.4 §5

**4. Julgamento**
- quanto de folga manter é decisão de negócio (custo × cauda no pico) → §5
- olhar o banco primeiro, mas medir antes de concluir → §6
- receita pronta da IA ("aumente o limite") sem medida é chute → §8

**5. Crenças erradas**
- "CPU a 25% = sobra folga" — quatro núcleos, um processo, um núcleo a 100% → §2
- "o recurso a 95% é o gargalo" — CPU a 95% sem fila × conexões a 60% com fila → §2 (teste)
- "um recurso vai bem até 100%" — a 90%, cada pedido espera nove atendimentos → §3
- "mais servidores resolvem" — o halo desce para o banco → §4
- "faltam conexões? sobe o limite" — mais disputa pelos mesmos núcleos e disco → §4
- "a consulta era rápida nos testes" — `LIKE '%pizza%'` com mil buscas por segundo → §4

**6. Casos reais**
- o clone sob teste de carga, com a busca `LIKE '%…%'` (real, no clone do aluno) → §4
- limite padrão do PostgreSQL (100 conexões) e a mensagem `sorry, too many clients already` (documentação do PostgreSQL) → A1

**7. Ligações**
- vem de: aula 6.1 §3 (Little; teto de vazão do pool), aula 6.2 §3 (a cauda), aula 5.4 §3 (por que não planejar para 100%), aula 3.4 §5 (EXPLAIN ANALYZE)
- vai para: 6.4 (máquina maior ou mais máquinas), 6.9 (anti-padrões), módulo de modelos de dados (índice de texto)
- confunde-se com: utilização × saturação; espera na fila × tempo de resposta (5.4 mostra o segundo); limite do banco × tamanho do grupo no app

**Lacunas encontradas e o que foi feito:** o exercício pede olhar CPU por núcleo, memória, conexões abertas no banco, mas nenhuma aula ensinava os comandos nem o que ler na saída → A1; a 5.4 diz "50% → 2×" e esta aula "50% → 1×", sem explicar que são espera × tempo de resposta → A2; "grupos menores" não tinha conta → A3. Nenhum erro de precisão no conteúdo existente.

## Objetivos

Ao final, o aluno consegue…
- **O1** · explicar o que é o gargalo e diferenciar utilização, saturação e erros
- **O2** · encontrar, com os comandos certos, a utilização, a fila e os erros de cada recurso
- **O3** · calcular a espera e o tempo de resposta a partir da utilização, e explicar por que 100% é tarde demais
- **O4** · criticar a média da máquina (núcleos e picos curtos)
- **O5** · calcular quantas conexões o sistema usa e decidir a correção quando elas acabam
- **O6** · prever para onde o gargalo vai depois de uma correção
- **O7** · decidir quanto de folga manter, pesando custo e cauda no pico

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que é a saturação, e não a utilização, que marca o gargalo.
- *Gabarito:* utilização diz que o recurso está ocupado; saturação diz que já tem trabalho esperando por ele, ou seja, que ele não dá conta. Um recurso muito ocupado sem fila ainda acompanha a carga; o que tem fila crescendo é o que limita o resto.
- *Erro típico:* "o gargalo é o recurso com a maior porcentagem". Porcentagem alta sem fila não segura ninguém.

**P2 · O1 · diferenciar · → §2, A1**
Qual a diferença entre utilização e saturação de um disco? Diga onde você veria cada uma.
- *Gabarito:* utilização é quanto do tempo o disco está ocupado (`%util` no `iostat -x`); saturação é a fila de pedidos esperando o disco (`aqu-sz`) e a espera em milissegundos (`r_await`, `w_await`). Um disco pode estar 90% ocupado com fila quase zero, ou ter fila crescendo.
- *Erro típico:* tratar as duas como a mesma coisa ("disco a 90% é disco saturado").

**P3 · O2 · achar · → A1**
Numa máquina de 4 núcleos, onde você vê se há fila para o processador? Se o número que você achar fica em 12 durante o pico, o que isso diz?
- *Gabarito:* no `vmstat 1`, coluna `r`: processos prontos esperando um núcleo. Com 4 núcleos, `r` em 12 quer dizer uns 8 processos na fila o tempo todo: o processador está saturado.
- *Erro típico:* procurar no uso total da CPU. O uso não mostra a fila; a coluna `r` mostra.

**P4 · O2 · interpretar · → A1, §4**
No pico, o app registra `sorry, too many clients already`. No banco: `max_connections = 100` e `pg_stat_activity` agrupado por estado mostra `active 18 · idle 40 · idle in transaction 42`. O que estes números dizem, e o que você faz?
- *Gabarito:* o limite de 100 está cheio, mas só 18 conexões trabalham. 42 estão presas em `idle in transaction`: o app abre transações e não fecha (ou demora a fechar), segurando conexão sem trabalhar; outras 40 estão paradas nos grupos dos servidores. Corrigir: achar e fechar as transações abertas, diminuir os grupos (A3). Subir o limite só esconderia o problema.
- *Erro típico:* "faltam conexões: sobe para 300". O número de conexões trabalhando é pequeno.

**P5 · O3 · calcular · → A2, §3**
Um recurso atende cada pedido em 20 ms. Pelo modelo simples de fila, quanto cada pedido espera na fila e qual o tempo de resposta a 75% de utilização? E a 95%?
- *Gabarito:* 75%: espera = 0,75 ÷ 0,25 = 3× → **60 ms**; resposta = 60 + 20 = **80 ms**. 95%: espera = 0,95 ÷ 0,05 = 19× → **380 ms**; resposta **400 ms**. Do 75% para o 95%, o atendimento não mudou e a resposta ficou cinco vezes maior.
- *Erro típico:* achar que a 95% a resposta sobe 95%/75% ≈ 27%. A espera cresce muito mais rápido que a utilização.

**P6 · O6 · decidir · → §4** *(teste da aula, pergunta 2)*
Você colocou mais três servidores de app e o sistema continua caindo no pico. Qual é o próximo lugar para olhar, e por quê?
- *Gabarito:* o banco de dados (ou outro recurso compartilhado por todos os servidores, como as conexões com ele): mais servidores de app mandam mais consultas para o mesmo banco, e o gargalo desce para ele.
- *Erro típico:* "faltam ainda mais servidores". Se o gargalo desceu, mais servidores só aumentam a pressão nele.

**P7 · O4 · refutar · → §2, A1**
O painel mostra "CPU: 13%" numa máquina de 8 núcleos, e um colega diz "sobra muito processador". O app roda num processo só, que usa um núcleo. Responda.
- *Gabarito:* 1 núcleo de 8 é 12,5%. Os 13% são compatíveis com um núcleo a 100% e os outros quase parados: o app está no limite. Olhe por núcleo (`top` e `1`, `mpstat -P ALL 1`) e a fila. E a média de um minuto ainda esconde picos de segundos.
- *Erro típico:* ler a média da máquina como folga do app.

**P8 · O4 · interpretar · → A1**
Um contêiner limitado a 2 núcleos mostra, no `docker stats`, `CPU % 100%`. O app dentro dele usa um processo só. O que esse número diz?
- *Gabarito:* no `docker stats`, 100% é um núcleo inteiro; o máximo desse contêiner é 200%. Como o app usa um processo só, ele não passa de um núcleo: os 100% dizem que **ele está no teto**, mesmo com metade do contêiner ociosa. A correção é rodar mais processos (ou cópias) ou deixar o processo mais leve, não dar mais núcleos ao contêiner.
- *Erro típico:* "100% é o contêiner inteiro, então ele está no limite dos 2 núcleos" ou "100% de 200%, sobra metade".

**P9 · O1 · interpretar · → §2** *(teste da aula, pergunta 1)*
No teste de carga, a CPU do banco está em 95%, sem nenhum pedido esperando por ela. Já as conexões com o banco estão em 60%, na média do minuto, mas há pedidos esperando por uma conexão livre. Qual dos dois é o gargalo agora, e por que os 60% não tranquilizam?
- *Gabarito:* as conexões. Saturação é a fila, e a fila marca o gargalo. A CPU a 95% sem fila ainda dá conta. E a média de 60% num minuto pode esconder segundos inteiros a 100%, que é quando a fila se forma.
- *Erro típico:* escolher a CPU porque 95% > 60%.

**P10 · O5 · calcular · → A3, §4**
Quatro servidores do app, cada um com um grupo de 30 conexões. O banco aceita 100. O sistema faz 900 consultas por segundo, de 20 ms em média. Quantas conexões são pedidas, quantas ficam em uso em média, e o que isso diz sobre os grupos?
- *Gabarito:* pedidas: 4 × 30 = **120**, acima das 100. Em uso, pela Lei de Little: 900 × 0,02 = **18** em média. Os grupos estão superdimensionados: grupos de 8 a 10 por servidor (32 a 40 no total) cobrem a média com folga para pico, e cabem no limite.
- *Erro típico:* concluir que o banco precisa de pelo menos 120 conexões. O que precisa ser trabalhado é a soma dos grupos, não o limite.

**P11 · O5 · explicar · → §4**
Explique por que subir o limite de conexões do banco quase sempre piora o problema quando elas acabam.
- *Gabarito:* o banco não ganhou núcleos nem disco. Mais conexões ativas disputam os mesmos recursos, cada consulta fica mais lenta, e cada conexão fica presa por mais tempo, o que pede ainda mais conexões.
- *Erro típico:* "mais conexões = mais consultas ao mesmo tempo = mais vazão". O teto é o hardware do banco, não o número de conexões.

**P12 · O5 · decidir · → §4, A3** *(teste da aula, pergunta 3)*
Três servidores do app, cada um com um grupo de 50 conexões; o banco aceita 100. No pico, chegam erros de conexão recusada. Por que subir o limite do banco para 300 quase sempre não é a correção, e o que fazer?
- *Gabarito:* o banco não ganhou núcleos nem disco: 300 conexões disputando os mesmos recursos deixam cada consulta mais lenta. O caminho é diminuir os grupos, colocar um intermediário que compartilha poucas conexões entre os servidores e encurtar as consultas, para cada conexão voltar mais cedo.
- *Erro típico:* aceitar o aumento "porque o erro some". O erro some, e a latência sobe para todos.

**P13 · O6 · explicar · → §4**
Depois de trocar a busca `LIKE '%…%'` por um índice de texto, a CPU do banco caiu de 95% para 30% e a vazão subiu. No próximo teste, os servidores do app passam a ter fila de processador. Explique o que aconteceu.
- *Gabarito:* cada correção move o gargalo para a próxima peça. Com o banco liberado, passam mais pedidos por segundo, e o app, que antes esperava o banco, agora é o recurso com fila. Não é regressão: é o halo que se moveu.
- *Erro típico:* "o índice deixou o app mais lento". O app não ficou mais lento; ficou com mais trabalho.

**P14 · O7 · decidir · → §5, A2**
Você pode operar o banco a 85% de utilização no dia normal (mais barato) ou a 55% (uma máquina a mais). O atendimento médio é 10 ms, e na Black Friday a carga sobe 30%. O que acontece em cada opção, e qual você escolhe?
- *Gabarito:* dia normal: a 85%, espera ≈ 0,85 ÷ 0,15 ≈ 5,7× ≈ 57 ms; a 55%, ≈ 1,2× ≈ 12 ms. Na Black Friday, 85% × 1,3 ≈ 110%: entra mais do que sai, a fila cresce sem parar e o sistema cai. 55% × 1,3 ≈ 72%: espera ≈ 2,5× ≈ 26 ms. Se o pico importa para o negócio, a folga paga; a decisão é de custo × perda no pico, com esses números na mesa.
- *Erro típico:* "85% ainda tem 15% de sobra". Com 30% a mais de carga, a sobra vira falta.

**P15 · O2 · refutar · → §8, §2**
Você colou as métricas na IA, e ela respondeu: "aumente o grupo de conexões para 200 e coloque mais dois servidores". Como você responde antes de aplicar?
- *Gabarito:* pergunte qual medida mostra que esse é o gargalo: há fila de conexões? há fila de processador no app? Sem a tabela de utilização, saturação e erros por recurso, é receita pronta. E as duas mudanças podem piorar: mais conexões disputam o banco, e mais servidores pedem ainda mais conexões.
- *Erro típico:* aplicar porque "a IA leu as métricas". A IA propõe; a medida decide.

**P16 · O5 · interpretar · → §8, A1, A3**
A IA leu as saídas do teste de carga: `pg_stat_activity` com "active 8 · idle in transaction 60 · idle 2", `max_connections` = 70, e o erro `sorry, too many clients already` no registro do app. Ela concluiu: "o gargalo são as conexões; suba `max_connections` para 200". O app faz 800 consultas/s de 10 ms cada. O que está certo e o que você responde?
- *Gabarito:* o gargalo (conexões) está certo. A correção é a receita pronta: subir o limite costuma piorar (mais conexões disputando os mesmos núcleos e disco). A causa está na saída: 60 conexões paradas dentro de uma transação, presas por uma transação que o app abre e não fecha. Pela Lei de Little, 800/s × 0,01 s = 8 conexões em uso bastariam. Corrija o código que deixa a transação aberta.
- *Erro típico:* aumentar o limite porque "o erro diz que faltam conexões". O erro diz que acabaram, não por quê.

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1, P2, P9 · O2: P3, P4, P15 · O3: P5 · O4: P7, P8 · O5: P10, P11, P12, P16 · O6: P6, P13 · O7: P14
- Tipo → perguntas: explicar P1, P11, P13 · calcular P5, P10 · achar P3 · diferenciar P2 · decidir P6, P12, P14 · refutar P7, P15 · interpretar P4, P8, P9, P16 · **Total: 16**
- Ponteiros externos: nenhum na coluna de ponteiro; o `EXPLAIN ANALYZE` do exercício aponta para a aula 3.4 §5, que existe e ensina o comando.
- Teste da aula = P9, P6, P12.
- Releitura como aluno: P3, P4, P8 exigem A1; P5 e P14 exigem A2; P10 exige A3.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): "Para aprofundar" com A1 (onde olhar cada recurso: comandos do Linux, Docker e PostgreSQL e o que ler em cada saída), A2 (espera na fila × tempo de resposta, que reconcilia o "50% → 1×" desta aula com o "50% → 2×" da 5.4), A3 (conexões em uso pela Lei de Little, ponto de partida do PostgreSQL, intermediário); glossário +2 (fila de execução, troca com o disco); exercício aponta para A1; teste com ponteiros. Narração sem mudança (848 palavras). Lacuna que fica: nenhum caso real datado de empresa (a aula usa o clone); aceita.
- 2026-12-15 ("Aprofundando"): "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (sem teto de tempo, decisão do dono); os itens A1… viraram partes `#### An` com TELA e NARRAÇÃO, sem perder conteúdo; os ponteiros `→ An` continuam valendo. Narração da aula: 1.557 palavras (Aprofundando: 709).
- 2026-12-15 (Com a IA como demonstração): a seção §8 (Com a IA) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos antigos mantidos; os ponteiros para §8 continuam valendo; +1 pergunta de interpretar a saída da IA (P16, → §8).
