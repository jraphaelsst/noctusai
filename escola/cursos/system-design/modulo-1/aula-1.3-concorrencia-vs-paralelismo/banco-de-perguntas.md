# Banco de perguntas — Aula 1.3 — Concorrência vs paralelismo

> Documentação do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

### Conceitos
- Concorrência: várias tarefas no mesmo período, alternando (organizar) → §2
- Paralelismo: várias tarefas no mesmo instante, em núcleos diferentes (executar) → §2
- Concorrência sem paralelismo (um núcleo) e as duas combinadas → §2
- Esperar não ocupa o processador → §3
- Duas montagens: várias threads × laço de eventos → §3
- Chamada bloqueante: trava o laço de eventos → §3, §8
- Condição de corrida: ler, decidir e gravar em três passos → §5, A3
- Gravação condicional: um passo só → §5, A3
- Lei de Amdahl: a parte que não se divide limita o ganho → §5, A2
- Processos leves do Erlang → §4
- Fila de trabalhos; thread de trabalho; GIL do Python → A4

### Números e contas
- Requisição típica: poucos ms de processador, dezenas de ms de espera → §3
- Ganho da concorrência: 1.000 ÷ tempo de processador × 1.000 ÷ tempo total → A1
- Sequencial ≈ soma; concorrente ≈ a mais lenta → A1
- Amdahl: teto = 1 ÷ s; ganho com N núcleos = 1 ÷ (s + (1 − s) ÷ N) → §5, A2
- Conta de 200 ms no laço congela todas as requisições por 200 ms → §3
- Processador comum 8–16 núcleos; placa de vídeo, milhares → §6

### Como fazer
- Classificar o trabalho: esperando ou calculando? → §6, Exercício
- Medir sequencial × concorrente e prever o resultado → A1, Exercício
- Escrever a gravação condicional e ler `UPDATE 0` / `UPDATE 1` (linhas afetadas) → A3
- Testar corrida disparando os pedidos ao mesmo tempo → §8, Exercício
- Tirar conta pesada do laço: `worker_threads`, outro processo, fila de trabalhos → §3, A4

### Julgamento
- Espera → concorrência; cálculo → paralelismo; errar a leitura gasta máquina → §6
- Nunca segurar o laço de eventos → §3
- A proteção contra corrida quase não custa com pouca disputa → §5
- Antes de comprar núcleos, encolher a parte sequencial → A2
- Limitar quantos pedidos concorrentes ficam abertos contra o mesmo destino → A1

### Crenças erradas
- "Concorrência e paralelismo são a mesma coisa" — refutada por: um núcleo só alternando é concorrente sem ser paralelo → §2
- "Mais núcleos resolvem um servidor lento" — refutada por: a requisição passa a maior parte do tempo esperando → §3, A1
- "Mil núcleos = mil vezes mais rápido" — refutada por: Amdahl, 10% sequencial ⇒ ≤ 10× → §5, A2
- "O teste com dois cliques em sequência prova que não há corrida" — refutada por: em sequência o segundo já lê o estoque zerado → §8
- "Threads no Python deixam a conta mais rápida" — refutada por: o GIL deixa uma thread por vez executar código Python → A4
- "Código assíncrono nunca trava" — refutada por: uma chamada bloqueante dentro dele congela o laço → §3, §8

### Casos reais
- WhatsApp (2012): mais de 2 milhões de conexões TCP abertas num servidor, com Erlang (relato público da equipe) → §4
- Quebra de senhas vazadas com núcleos e placa de vídeo; funções lentas que exigem memória (Argon2id, OWASP) → §6
- Node.js: laço de eventos, "não bloqueie o laço" (documentação oficial) → §3

### Ligações
- Vem de: thread, escalonador e troca de contexto → aula 1.2 §2; conexões abertas custam recursos → aula 1.2 §3
- Vai para: cliente e servidor (1.4), condições de corrida em profundidade (módulo 12), senhas (módulo 4)
- Confunde-se com: concorrência × paralelismo; thread × processo (→ aula 1.2 §6); conexão aberta × requisição em andamento (§4)

## Objetivos

Ao final, o aluno consegue:

- **O1** explicar e diferenciar concorrência e paralelismo, com um exemplo de cada;
- **O2** classificar um trabalho como espera ou cálculo e decidir o que ajuda (concorrência ou núcleos);
- **O3** calcular o ganho da concorrência numa requisição e o ganho do paralelismo pela lei de Amdahl;
- **O4** explicar a regra do laço de eventos e decidir para onde vai uma conta pesada;
- **O5** reconhecer uma condição de corrida, corrigi-la com gravação condicional e interpretar a resposta do banco;
- **O6** criticar um teste de corrida e medir sequencial × concorrente;
- **O7** explicar por que o paralelismo favorece quem quebra senhas e o que a defesa faz.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, com um exemplo fora da computação, como existe concorrência sem paralelismo.
- *Gabarito:* uma pessoa só atendendo três ligações no mesmo período, colocando uma em espera enquanto fala com outra: todas andam, mas a cada instante ela fala com uma. No computador: um núcleo alternando entre tarefas.
- *Erro típico:* dar um exemplo com várias pessoas trabalhando juntas. Isso é paralelismo.

**P2 · O1 · diferenciar · → §2, §4**
No caso do WhatsApp, o que é concorrência e o que é paralelismo?
- *Gabarito:* concorrência: milhões de conexões abertas, quase todas esperando, atendidas por processos leves do Erlang que se alternam. Paralelismo: a máquina virtual do Erlang espalha esses processos por todos os núcleos.
- *Erro típico:* "2 milhões de conexões = 2 milhões de coisas em paralelo". A máquina tem poucos núcleos; quase todas as conexões estão paradas.

**P3 · O2 · decidir · → §3, §6**
Para cada caso, diga se o gargalo é espera ou cálculo, e o que ajuda: (a) uma API que, a cada pedido, consulta o estoque em outro serviço que demora 150 ms; (b) gerar miniaturas de 50 mil fotos; (c) um servidor de notificações com 200 mil celulares conectados.
- *Gabarito:* (a) espera → concorrência. (b) cálculo → paralelismo (dividir as fotos entre núcleos). (c) espera (conexões quase sempre paradas) → concorrência com pouco custo por conexão.
- *Erro típico:* "(a) mais núcleos, porque está lento". Lento por espera não melhora com núcleos.

**P4 · O3 · calcular · → A1**
Uma requisição usa o processador por 4 ms e espera 96 ms. Quantas requisições por segundo um núcleo atende, em ordem de grandeza, sem concorrência e com concorrência?
- *Gabarito:* sem: 1.000 ÷ 100 = 10 por segundo. Com: 1.000 ÷ 4 = 250 por segundo (teto; na prática um pouco menos). Ganho de ~25×.
- *Erro típico:* dividir pelo tempo de espera (1.000 ÷ 96). O que limita o núcleo, com concorrência, é o tempo de processador.

**P5 · O3 · calcular · → §5, A2**
Um relatório tem 20% de trabalho que não se divide. Qual o ganho máximo com 8 núcleos, e qual o teto com núcleos infinitos?
- *Gabarito:* 1 ÷ (0,2 + 0,8 ÷ 8) = 1 ÷ 0,3 ≈ 3,3×. Teto: 1 ÷ 0,2 = 5×.
- *Erro típico:* "8 núcleos = 8×". Ignora a parte sequencial.

**P6 · O3 · refutar · → §5, A2**
Um colega diz: "o processamento noturno demora 2 horas; com uma máquina de 64 núcleos no lugar da de 16, cai para meia hora". Medindo, 25% do processamento não se divide. Responda com a conta.
- *Gabarito:* com 16 núcleos: 1 ÷ (0,25 + 0,75 ÷ 16) ≈ 3,4×; com 64: 1 ÷ (0,25 + 0,75 ÷ 64) ≈ 3,8×. Quadruplicar os núcleos ganha ~13%, não 4×; o teto é 4×. Melhor encolher a parte sequencial.
- *Erro típico:* aceitar a regra de três ("4× núcleos, 4× mais rápido").

**P7 · O4 · explicar · → §3**
Explique por que, num servidor com laço de eventos, uma rota lenta pode deixar lentas todas as outras rotas, inclusive as mais simples.
- *Gabarito:* uma única thread executa o código. Se uma rota faz conta pesada (ou uma chamada bloqueante), a thread fica presa nela e nenhuma outra requisição avança até terminar.
- *Erro típico:* "porque o banco ficou sobrecarregado". O banco nem foi chamado; quem parou foi a thread.

**P8 · O4 · decidir · → §3, A4**
Num servidor Node.js, a rota "exportar planilha" leva 8 segundos de cálculo. Para onde ela vai, e o que o usuário vê?
- *Gabarito:* para uma fila de trabalhos (ou outro processo): o servidor registra a tarefa, responde na hora "sua planilha está sendo gerada", e outro processo a executa. Uma thread de trabalho (`worker_threads`) também tira a conta do laço, mas para tarefas de segundos a fila é o mais comum.
- *Erro típico:* "tornar a função assíncrona". Marcar como assíncrona não tira a conta da thread; ela continua calculando ali.

**P9 · O4 · refutar · → A4**
Um colega diz: "meu script em Python que redimensiona fotos ficou lento; vou usar 8 threads e ele fica 8× mais rápido". Responda.
- *Gabarito:* no Python padrão, o GIL deixa só uma thread executar código Python por vez; threads ajudam em espera, não em conta. Para paralelizar a conta, use vários processos (`multiprocessing`).
- *Erro típico:* "threads sempre paralelizam". Depende da linguagem e de onde está o tempo.

**P10 · O5 · explicar · → §5, A3**
Explique por que "ler o estoque, decidir, gravar o novo estoque" falha com dois compradores ao mesmo tempo, e por que a gravação condicional não falha.
- *Gabarito:* os dois podem ler "1" antes de qualquer um gravar; os dois decidem vender. A gravação condicional faz a leitura, a condição e a gravação numa só ordem ao banco, que não deixa duas ordens se misturarem na mesma linha: a segunda encontra o estoque zero e não altera nada.
- *Erro típico:* "porque o computador é rápido demais". A falha é a janela entre ler e gravar, não a velocidade.

**P11 · O5 · interpretar · → A3**
Dez compras simultâneas do último item rodam `UPDATE produtos SET estoque = estoque - 1 WHERE id = 42 AND estoque > 0;`. O registro mostra um `UPDATE 1` e nove `UPDATE 0`. O que isso significa, e o que o programa faz com cada resposta?
- *Gabarito:* só uma ordem encontrou estoque > 0 e alterou a linha (vendeu); as nove encontraram zero e não mudaram nada. Com 1, o programa confirma a venda; com 0, responde "esgotado".
- *Erro típico:* tratar `UPDATE 0` como erro do banco e tentar de novo. É a resposta certa: não havia estoque.

**P12 · O6 · decidir · → §8, Exercício**
Você precisa provar que a rota de compra não vende o mesmo item duas vezes. Descreva o teste.
- *Gabarito:* estoque de 1 item; disparar vários pedidos de compra ao mesmo tempo (em paralelo, cada um com a sua conexão ao banco); conferir que exatamente uma venda entrou e o estoque terminou em 0, nunca negativo.
- *Erro típico:* mandar dois pedidos um depois do outro. Em sequência, o segundo já lê o estoque zerado e o teste passa mesmo com o código errado.

**P13 · O6 · interpretar · → A1, Exercício**
Saída do exercício (valores de exemplo): `sequencial: 12,4 s` · `concorrente: 0,9 s` · 20 páginas. Qual era o tempo médio por página, e o que os 0,9 s dizem?
- *Gabarito:* 12,4 ÷ 20 ≈ 0,62 s por página. No concorrente, as esperas se sobrepuseram e o total ficou perto da página mais lenta (≈ 0,9 s): o tempo foi espera de rede, não cálculo.
- *Erro típico:* "o concorrente usou 14 núcleos". Baixar páginas é espera; o ganho vem de sobrepor esperas.

**P14 · O7 · explicar · → §6**
Por que guardar senhas com uma função que exige muita memória por tentativa atrapalha quem usa uma placa de vídeo para quebrá-las?
- *Gabarito:* testar senhas é conta independente, perfeita para dividir entre os milhares de núcleos da placa. Se cada tentativa exige muita memória, a placa não tem memória para todos os núcleos tentarem ao mesmo tempo, e o paralelismo do atacante encolhe.
- *Erro típico:* "porque a função é secreta". A função é pública; o que pesa é o custo por tentativa.

**P15 · O4, O5 · interpretar · → §8; §3; A3**
A IA escreveu a reserva da última vaga de um curso, dentro de uma função assíncrona: (1) `vagas = ler_vagas_bloqueando(curso)`; (2) `se vagas > 0:`; (3) `gravar_vagas(curso, vagas - 1)`. Aponte os dois problemas e a correção de cada um.
- *Gabarito:* (a) uma chamada que bloqueia dentro do código assíncrono: segura o laço de eventos, e todas as requisições do processo esperam (§3); use a versão que não bloqueia. (b) ler, decidir e gravar em passos separados: dois alunos leem 1 e os dois reservam. Correção: um `UPDATE cursos SET vagas = vagas - 1 WHERE id = … AND vagas > 0` e ler as linhas afetadas: 1, reservou; 0, lotado (A3).
- *Erro típico:* "testei e funcionou". Com um usuário de cada vez, nenhum dos dois erros aparece.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P2 |
| O2 | P3 |
| O3 | P4, P5, P6 |
| O4 | P7, P8, P9, P15 |
| O5 | P10, P11, P15 |
| O6 | P12, P13 |
| O7 | P14 |

| Tipo | Perguntas |
|---|---|
| explicar | P1, P7, P10, P14 |
| calcular | P4, P5 |
| achar | P13 (medir no exercício e ler a saída) |
| diferenciar | P2 |
| decidir | P3, P8, P12 |
| refutar | P6, P9 |
| interpretar | P11, P13, P15 |

Teste da aula (no roteiro): Teste 1 ≈ P7/P8 (decidir), Teste 2 ≈ P3 (decidir), Teste 3 ≈ P12 (refutar um teste), mantidos e com ponteiros.

## Conferência nos dois sentidos

- P4 e P13 dependem de A1; P5 e P6 da fórmula de A2 (o vídeo só dá o teto); P11 de A3 (como ler `UPDATE 0`); P9 de A4.
- O tipo "achar" desta aula é medir: o aluno mede sequencial × concorrente no exercício e lê a saída (P13). Não há documento a localizar no tema.
- Todo objetivo tem pergunta; todo item do mapa tem seção.
- Ponteiros para outras aulas: só aula 1.2 (anterior). As menções a módulos 4 e 12 são "vai para", nunca ponteiro de pergunta.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa do assunto, 7 objetivos e 14 perguntas. Lacunas viraram leitura: A1 (a conta da espera; soma × a mais lenta; limitar pedidos abertos), A2 (Amdahl com N núcleos, com tabela), A3 (a corrida e a correção em SQL; `UPDATE 0`/`UPDATE 1`), A4 (fila de trabalhos, `worker_threads`, GIL do Python). Narração sem mudança (890 palavras). Exercício aponta para A1 e A3.
- **Lacunas que ficaram:** o GIL opcional nas versões recentes do Python é citado sem número de versão (variante "sem a trava", ainda opcional). O teste de corrida em paralelo é pedido à IA; a aula não ensina a escrever o teste à mão (fica para o módulo de concorrência).
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 891 → 1.580 palavras (~5,1 → ~9,0 min).
- 2026-12-15 — checagem de fatos: 1 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §8 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §8 continuam valendo. Nova P15 (interpretar, → §8): ler a saída da IA no nível do Aprofundando, com números diferentes dos da demonstração. Narração 1.578 → 1.758 palavras.
