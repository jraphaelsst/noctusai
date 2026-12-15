# Banco de perguntas — Aula 15.2 — Projeto: encurtador de URL

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte An da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**Conceitos**
- as três decisões escondidas: tamanho do código, gerar sem repetir, redirecionar → §1
- base 62 e por que 62 (requisito "só letras e números", não proibição da URL; existe base 64 segura para URL) → §3
- contador (curto, enumerável) × aleatório com insert condicional (seguro, sempre 7 caracteres) → §4, §6
- enumerável; ofuscação ≠ segurança (Hashids/Sqids) → §4; aula 4.1
- contador durável: sequência do banco, blocos de números → §4, A4
- 301 × 302 (e 307 × 308); `Cache-Control` → §5, A5; aula 1.6 §4, §5
- clique como evento, sem linha quente → §5, A6

**Números e contas**
- 100 M links/dia ≈ 1.160 escritas/s; × 10 ≈ 11.600 leituras/s; × pico → §2
- 365 bilhões de linhas × 100 B ≈ 36,5 TB em 10 anos → §2
- tabela 62ⁿ (6 → 56,8 bi; 7 → 3,52 tri; 8 → 218 tri) e o teste 10× → §3
- conversão de base por divisões sucessivas, e a volta por potências → §4, A1
- paradoxo do aniversário: 1ª colisão provável em ~1,18 × √N; tentativas médias = 1 ÷ (1 − ocupação) → §4, A2
- banda do redirecionamento, memória do cache dos links quentes, cliques agregados por minuto → A6

**Como fazer**
- converter número ↔ código e conferir pela volta → A1
- sortear com gerador criptográfico (`secrets.choice`, `crypto.getRandomValues`, sem "byte % 62") → §9, A3
- `INSERT … ON CONFLICT (codigo) DO NOTHING RETURNING codigo` + restrição de unicidade; zero linhas = colidiu → §9, A3
- sequência (`nextval`) e reserva de blocos → A4
- conferir o redirecionamento com `curl -I` / `curl -IL` (linhas de status, `location`, `cache-control`) → A5

**Julgamento**
- o motivo de particionar é o armazenamento, não a vazão (que o cache resolve) → §2
- regra: link privado → aleatório; público e curtíssimo → contador → §4, §7
- 302 quando o produto mede, expira ou derruba links; 301 só quando nada disso importa → §5
- quando ganhar um caractere (ocupação alta, ou o teste 10×) → §3, A2
- buraco na sequência é aceitável, repetição não → A4

**Crenças erradas (e o caso que refuta)**
- "embaralhar com chave secreta protege" → ofuscação reversível; a biblioteca sucessora avisa → §4
- "com trilhões de códigos, colisão não acontece" → com 7 caracteres, a 1ª colisão é provável em ~2,2 milhões de links → A2
- "ler antes e depois inserir resolve" → corrida entre as duas operações → §9, A3; aula 12.1
- "301 é melhor por desempenho" → perde a medição e o controle; link que vira golpe fica guardado → §5
- "contador em memória com réplica é durável" → failover reentrega números → §4, A4
- "precisa particionar por causa das leituras" → 11.600 leituras/s cabem com cache → §2
- "`random` comum serve" → previsível → §9, A3

**Casos reais**
- Bitly como aplicação de referência (encurtador comercial que mede cliques) → §5, §7
- o caso clássico de entrevista (100 M/dia, 10 anos, 100 B) → §2; aula 5.5 §3

**Ligações**
- vem de: 15.1 (roteiro), 5.5 (guardanapo), 1.6 (301 × 302, cache HTTP), 4.1 (link adivinhável), 6.6 (cache), 11.3 (réplica assíncrona), 11.5 (particionar), 12.1 (corrida e restrição), 13.2 (fila de eventos)
- vai para: 15.8 (rate limiter: o mesmo "contador sem linha quente"), 15.6 (o banco como barreira)
- confunde-se com: hash do destino (colisão e mesmo destino = mesmo código); "aleatório" × "criptográfico"

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que machuca no encurtador e por que o motivo de particionar é o armazenamento.
- **O2** calcular vazão, armazenamento e o número de caracteres pela tabela 62ⁿ, com dado novo e com 10× de volume.
- **O3** converter entre número e código em base 62 e calcular a chance de colisão e as tentativas médias.
- **O4** decidir entre contador e aleatório pela regra "link privado → aleatório", e diferenciar ofuscação de segurança.
- **O5** garantir que o contador não repete (sequência, blocos) e explicar o que dá errado no failover.
- **O6** criticar um gerador de código (gerador criptográfico, insert condicional numa operação só).
- **O7** decidir e conferir o redirecionamento (301, 302, 307, 308, `Cache-Control`) com `curl`.
- **O8** contar cliques sem linha quente e estimar a banda e a memória de cache do encurtador.

## Banco de perguntas

**B1 · O1 · explicar · → §2**
Explique por que, no encurtador da aula, as 11.600 leituras por segundo não justificam particionar o banco, mas os 36,5 TB justificam.
- *Gabarito:* as leituras repetem muito (os mesmos links quentes) e um cache na frente da API absorve quase todas; o banco quase não as vê. Já o armazenamento cresce sem parar (365 bilhões de linhas em 10 anos) e não há cache que o reduza: é ele que não cabe numa máquina. O motivo de particionar é o armazenamento.
- *Erro típico:* "11.600/s é muito para um banco, então particiona". Esquece que a leitura é servida pelo cache.

**B2 · O2 · calcular · → §2, §3; aula 5.5 §3, §4**
Um encurtador corporativo recebe 40 milhões de links por dia, 50 leituras por escrita, guardados por 7 anos, 120 bytes por link, pico 4×. Calcule escritas/s, leituras/s no pico, total de links, armazenamento e quantos caracteres o código precisa.
- *Gabarito:* 40 M ÷ 86.400 ≈ **463 escritas/s**; × 50 ≈ 23.150 leituras/s; × 4 ≈ **92.600 leituras/s** no pico. Links: 40 M × 365 × 7 ≈ **102,2 bilhões**; × 120 B ≈ **12,3 TB**. 62⁶ ≈ 56,8 bi não basta; **7 caracteres** (62⁷ ≈ 3,52 tri). Aqui a leitura de pico encosta nas ~100 mil operações/s de um cache (aula 15.1 §2): mais de um nó de cache, ou réplicas.
- *Erro típico:* escolher 6 caracteres comparando com os links de **um ano** (14,6 bi), esquecendo a retenção.

**B3 · O3 · calcular · → A1**
Alfabeto `0–9`, `A–Z`, `a–z`. (a) Que número é o código `3Bz`? (b) Converta 987.654 para base 62.
- *Gabarito:* (a) `3` = 3, `B` = 11, `z` = 61 → 3 × 3.844 + 11 × 62 + 61 = 11.532 + 682 + 61 = **12.275**. (b) 987.654 ÷ 62 = 15.929, resto 56 (`u`); 15.929 ÷ 62 = 256, resto 57 (`v`); 256 ÷ 62 = 4, resto 8 (`8`); 4 ÷ 62 = 0, resto 4 (`4`). De baixo para cima: **`48vu`**. Conferência: 4 × 238.328 + 8 × 3.844 + 57 × 62 + 56 = 987.654.
- *Erro típico:* ler os restos de cima para baixo (`uv84`) ou dar a `B` o valor 1 (esquecer que as maiúsculas começam em 10).

**B4 · O3 · calcular · → A2**
Um colega quer usar códigos aleatórios de **6** caracteres. (a) A partir de quantos links a primeira colisão fica provável? (b) Quando o espaço estiver 40% ocupado, quantas tentativas, em média, cada link novo precisa?
- *Gabarito:* (a) N = 62⁶ ≈ 56,8 bi; √N ≈ 238 mil; × 1,18 ≈ **280 mil links**. (b) 1 ÷ (1 − 0,4) ≈ **1,67 tentativa**. Colisão cedo é normal; o insert condicional a resolve. Com 40% ocupado, já é hora de pensar no 7º caractere.
- *Erro típico:* achar que a primeira colisão vem perto de 28 bilhões (metade do espaço). É a intuição que o paradoxo do aniversário desmente.

**B5 · O8 · calcular · → A6**
No pico, o seu encurtador serve 30.000 redirecionamentos por segundo, cada resposta com ~400 bytes. E 0,5% de 100 bilhões de links concentram quase todos os cliques, a 120 bytes cada. Quanto de banda de saída e quanta memória de cache?
- *Gabarito:* banda: 400 B × 30.000 = 12 MB/s × 8 = **96 Mbps**. Cache: 0,5% × 100 bi = 500 milhões × 120 B = **60 GB**. As duas contas dão pouco: no encurtador, nem a banda nem o cache machucam; o armazenamento é que machuca.
- *Erro típico:* esquecer o × 8 e dizer 12 Mbps; ou dimensionar o cache para os 100 bilhões de links (12 TB), em vez dos quentes.

**B6 · O4 · diferenciar · → §4, §6**
Qual a diferença entre gerar o código por contador em base 62 e por sorteio com insert condicional? Diga o que cada um ganha e o que paga.
- *Gabarito:* contador: nunca repete e começa curto (1, 2, 3 caracteres), mas é **enumerável** (vendo `2tx`, tenta-se `2ty`) e precisa de um contador durável. Aleatório: não dá para adivinhar o vizinho, mas tem 7 caracteres desde o primeiro link e precisa tratar colisão (barato, com insert condicional).
- *Erro típico:* "o aleatório é mais lento porque colide". A tentativa média fica perto de 1,1; o custo real é o tamanho fixo.

**B7 · O4 · decidir · → §4, §7; aula 4.1**
Uma clínica quer encurtar links que levam a laudos de exames, enviados por WhatsApp aos pacientes. Contador ou aleatório? E que gerador?
- *Gabarito:* **aleatório**, com gerador **criptográfico**: são links privados com dado sensível; um contador deixaria qualquer paciente achar o laudo de outro trocando um caractere (o link adivinhável da aula 4.1). Idealmente, o laudo ainda pede autenticação; o código aleatório não substitui o controle de acesso.
- *Erro típico:* "contador com Hashids, que embaralha". Ofuscação é reversível; não protege.

**B8 · O3 · refutar · → A2**
Um colega diz: "com 3,5 trilhões de códigos possíveis, a colisão é tão rara que nem precisa tratar". Responda com a conta.
- *Gabarito:* a primeira colisão fica provável por volta de 1,18 × √(3,52 tri) ≈ **2,2 milhões** de links, menos de um dia no caso da aula (100 M/dia). Sem tratamento, um link novo sobrescreveria um antigo ou daria erro. O tratamento é barato: insert condicional e novo sorteio.
- *Erro típico:* comparar o total de links com o espaço inteiro ("estamos a 0,1%, então não colide"), ignorando que basta **um par** coincidir.

**B9 · O5 · decidir · → §4, A4; aula 11.3**
O seu encurtador usa um contador num cache em memória com uma réplica assíncrona. Depois de uma troca de primário, aparecem reclamações: links levando ao destino errado. O que aconteceu e o que você muda?
- *Gabarito:* a réplica estava alguns números atrás do primário; ao assumir, reentregou números já usados, e links novos repetiram códigos de links antigos. Mudo para uma **sequência do banco** (`nextval`), ou para **blocos de números** reservados com um `UPDATE` no contador central; e ponho restrição de unicidade na coluna do código, para que uma repetição vire erro e não destino errado.
- *Erro típico:* "aumentar a frequência de cópia para a réplica". Diminui a janela, mas a réplica assíncrona continua podendo ficar atrás.

**B10 · O6 · interpretar · → §9, A3**
A IA entregou este trecho. Aponte os dois problemas e a correção de cada um.
```python
codigo = ''.join(random.choice(ALFABETO) for _ in range(7))
if not db.query("SELECT 1 FROM links WHERE codigo = %s", codigo):
    db.execute("INSERT INTO links (codigo, destino) VALUES (%s, %s)", codigo, destino)
```
- *Gabarito:* (1) `random.choice` usa o gerador comum, previsível → `secrets.choice`. (2) ler e depois inserir abre uma corrida: duas requisições leem "não existe" e gravam o mesmo código → uma operação só: `INSERT … ON CONFLICT (codigo) DO NOTHING RETURNING codigo`, com restrição de unicidade; se não voltar linha, sortear de novo.
- *Erro típico:* apontar só a corrida e achar o `random` "aleatório o bastante". Para link privado, previsível é inseguro.

**B11 · O6 · explicar · → A3; aula 12.1 §2, §4**
Explique por que o `INSERT … ON CONFLICT DO NOTHING` dispensa a leitura antes, e o que ele precisa na tabela para funcionar.
- *Gabarito:* o banco verifica e grava **na mesma operação**, sob a restrição de unicidade da coluna do código; não há intervalo entre "ver" e "gravar" em que outra requisição se encaixe. Precisa de chave primária ou `UNIQUE` em `codigo`; sem ela, o `ON CONFLICT` não tem conflito para detectar. O `RETURNING` diz se gravou (uma linha) ou colidiu (nenhuma).
- *Erro típico:* "porque o `ON CONFLICT` é mais rápido". O ponto é atomicidade, não velocidade.

**B12 · O7 · diferenciar · → §5, A5; aula 1.6 §4**
Diferencie 301, 302, 307 e 308. Para um link curto, qual par dá no mesmo, e por quê?
- *Gabarito:* 301 e 308 são permanentes (o navegador pode guardar); 302 e 307 são temporários (cada clique volta ao servidor). 307 e 308 proíbem trocar o método; 301 e 302 permitem, historicamente, que um `POST` vire `GET`. Link curto é sempre `GET`, então 302 ≈ 307 e 301 ≈ 308 no efeito.
- *Erro típico:* "307 é o temporário e 302 é o permanente". O que separa 302/307 é o método, não a permanência.

**B13 · O7 · refutar · → §5**
Um colega diz: "301 é sempre melhor, porque o navegador não volta ao servidor e o sistema fica mais rápido". Em que caso isso é um problema sério?
- *Gabarito:* quando o produto precisa **medir, expirar ou derrubar** links: com 301, os cliques seguintes nem chegam ao servidor, e se o link virar golpe, quem já clicou continua indo ao destino antigo, sem como corrigir. Por isso encurtadores comerciais preferem 302, com cache para aguentar a carga.
- *Erro típico:* "é só mudar o destino no banco". O navegador guardou a resposta e não pergunta de novo.

**B14 · O7 · interpretar · → A5; aula 1.6 §5**
`curl -I https://exe.mp/k9P` devolveu:
```
HTTP/2 301
location: https://loja.exemplo/promo-natal
cache-control: max-age=31536000
```
O que essas três linhas dizem, e qual o risco para uma campanha que termina em janeiro?
- *Gabarito:* redirecionamento **permanente** para `promo-natal`, que pode ser guardado por 31.536.000 s = **365 dias**. Quem clicou uma vez vai direto à página da promoção por até um ano, mesmo que o link seja editado ou expire em janeiro, e esses cliques não aparecem na contagem. Para campanha, 302 (ou um `max-age` curto).
- *Erro típico:* ler `max-age` como minutos, ou achar que a `location` muda sozinha quando o banco muda.

**B15 · O7 · achar · → A5**
Um link curto passa por dois encurtadores antes do destino final. Que comando mostra cada salto, e onde, na saída, você lê o destino de cada um?
- *Gabarito:* `curl -IL <link>`: o `-I` pede só os cabeçalhos e o `-L` segue os redirecionamentos. A saída traz um bloco por resposta; em cada bloco, a primeira linha dá o código (301, 302…) e a linha `location:` dá o próximo destino. O último bloco (200) é a página final.
- *Erro típico:* abrir no navegador. Ele segue tudo sozinho e mostra só o destino final, escondendo os saltos e os códigos.

**B16 · O8 · decidir · → §5, A6; aula 13.2**
Um link de um influenciador vai receber 8.000 cliques por segundo durante uma hora. O desenho atual faz `UPDATE links SET cliques = cliques + 1` a cada clique. O que acontece e o que você faz? Quantos `UPDATE` por minuto aquela linha recebe depois da correção?
- *Gabarito:* 8.000 atualizações por segundo na **mesma linha** (linha quente): cada uma espera a trava da anterior, o redirecionamento fica lento e a fila de conexões cresce. Correção: o redirecionamento só publica o evento "link clicado" numa fila, sem esperar; um worker soma por minuto e faz **1 `UPDATE` por minuto** (`+ 480.000`). O evento bruto fica para relatórios.
- *Erro típico:* "colocar a contagem no cache e pronto". Resolve a linha quente, mas sem o evento registrado perde-se o dado (e o cache pode perder a soma numa queda).

**B17 · O6 · interpretar · → §9 (IA2), A1, A3**
A IA devolveu, para o caminho aleatório: `codigo = ''.join(random.choice(ALFABETO) for _ in range(7))`, depois `SELECT 1 FROM links WHERE codigo = $1` e, se não veio nada, `INSERT`. E converteu 200.000 para `o1q`. Aponte os três problemas e a correção de cada um.
- *Gabarito:* (1) `random` é previsível: para link privado, `secrets.choice`. (2) Ler e depois inserir abre a condição de corrida: `INSERT … ON CONFLICT (codigo) DO NOTHING RETURNING codigo`, com `UNIQUE` na coluna; 0 linhas → sorteia outro. (3) `o1q` leu os restos de cima para baixo; a volta dá 50 × 3.844 + 62 + 52 = 192.314, não 200.000; o certo é `q1o`.
- *Erro típico:* corrigir só o gerador e manter o `SELECT` antes do `INSERT`, achando que "quase nunca colide".

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar).** Narração sem mudança (953 palavras). Criado o "Para aprofundar" A1–A6: conversão de base 62 ida e volta (o exercício 2 pedia e não havia o passo a passo); colisão com a conta do paradoxo do aniversário (a narração dizia "cedo" sem número) e a fórmula das tentativas; código do caminho aleatório (`secrets`, viés do "byte % 62", `ON CONFLICT … RETURNING` e a restrição de unicidade, que o exercício 3 pedia); contador durável (sequência, buracos × repetição, blocos, o que o failover faz); 301/302/307/308 e como conferir com `curl -I`/`-IL`; contas de banda, cache e cliques. Glossário +3 (sequência, bloco de números, 307 × 308). Teste mantido, com ponteiros.
- **Precisão:** nenhum erro no conteúdo existente; conferidos 62ⁿ, a conversão de 11.157 → `2tx`, 1 ÷ 0,9 ≈ 1,1 e 62⁸ (ocupação < 2% no 10×).
- **Lacunas que ficaram:** o tamanho de ~500 bytes de uma resposta 302 e a hipótese "1% dos links concentram os cliques" são valores de exemplo nossos, não medidos.
- **2026-12-15 (decisão do dono: tudo dentro da aula).** O "Para aprofundar" (leitura fora do vídeo) virou a seção narrada §8 "Aprofundando", com as mesmas partes A1… (TELA + NARRAÇÃO, nada de conteúdo perdido); os ponteiros `→ An` continuam valendo e agora apontam para partes narradas. Sem teto de tempo: narração total 2.336 palavras (≈ 13,3 min), dos quais 1.382 na seção "Aprofundando".
- **2026-12-15 (ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração).** A §9 "Com a IA" passou a IA1 (o básico com a IA: o pedido, a resposta e o que conferir) e IA2 (aprofundando com a IA: partes A1, A3 e outras aplicadas com a IA, com os erros típicos de antes mantidos). Ponteiros `→ §9` continuam valendo. Nova pergunta B17 (interpretar a saída da IA, → §9 IA2). Narração total 2336 → 2563 palavras (315 na seção "Com a IA").
