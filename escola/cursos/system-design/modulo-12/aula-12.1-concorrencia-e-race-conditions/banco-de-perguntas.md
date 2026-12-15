# Banco de perguntas — Aula 12.1 — Concorrência e race conditions

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("reconhecer uma condição de corrida num fluxo real, do Therac-25 a dois compradores e um item, e impedi-la com isolamento + restrição ou escrita atômica") e com a ficha do módulo.

**1. Conceitos**
- concorrência; condição de corrida (o resultado depende da ordem) → §2
- ler, checar e escrever (a janela entre leitura e escrita) → §3
- atualização perdida → A3 (glossário)
- escrita atômica, com a condição dentro → §4, A2
- restrição (unicidade) e `CHECK` como segunda barreira → §4, A2
- trava pessimista (`FOR UPDATE`) e trava otimista (versão) → §4, §5, A2
- trava em memória do processo → §8
- isolamento (só nomeado; o detalhe é da 12.2) → §4

**2. Números e contas**
- Therac-25: 6 acidentes conhecidos, 3 mortes, 1985–1987, janela de ~8 s → §1
- frequência da corrida ≈ λ × w (pedidos por segundo no mesmo item × janela) → A1
- linhas afetadas: 1 = ganhou, 0 = alguém foi antes → §4, A2
- contador perdendo incrementos (N leituras iguais → N − 1 perdidos) → A3

**3. Como fazer**
- escrever a escrita atômica com a condição e conferir as linhas afetadas (`UPDATE 0/1`, `rowcount`, `RETURNING`) → A2
- criar a restrição de unicidade e o `CHECK`; reconhecer os códigos `23505` e `23514` → A2
- transformar "alguém foi antes" em resposta honesta (409, "esgotado") → §5, A2
- trava otimista com coluna de versão → A2
- teste em paralelo com barreira, conferindo banco e respostas → A4 · aula 7.1 §5

**4. Julgamento**
- regra de bolso: uma linha disputada → escrita atômica; "um de cada" → restrição; decisão sobre várias linhas → trava ou isolamento maior → §5
- trava enfileira (pesa com muita disputa); atômica/restrição devolvem erro que o app trata → §5
- trava otimista é barata com pouca disputa → §5
- reserva no cache é experiência; a barreira final é o banco → §6
- encurtar a janela não fecha a corrida → A1

**5. Crenças erradas (e o que as refuta)**
- "é o C do ACID que impede a venda dupla" → é isolamento + restrição ou escrita atômica → §4
- "pôr ler e gravar dentro de uma transação resolve" → no nível padrão do Postgres a corrida passa → §4, §8
- "uma trava no código resolve" → cada máquina tem a sua → §8
- "`UPDATE … SET qtd = qtd - 1` é atômico, logo seguro" → sem condição, o estoque vai a −1 → §4
- "passou nos testes, está certo" → a corrida espera uma janela; o Therac só falhou com operadoras rápidas → §1, §2
- "nunca deu problema em produção, então não tem corrida" → λ × w no pico → A1
- "a reserva no cache impede a venda dupla" → se o cache cair, só a restrição do banco segura → §6
- "erro 23505 é falha do sistema" → é o banco dizendo "alguém foi antes" → A2

**6. Casos reais**
- Therac-25, 1985–1987 (Leveson e Turner, 1993) → §1 · aula 7.1 §5
- último ingresso numa plataforma de ingressos (genérico) → §3, §6

**7. Ligações**
- vem de: 7.1 (Therac como defeito; teste em paralelo), 3.3 (transações), 1.3 (processos) → §1, §8
- vai para: 12.2 (níveis de isolamento; decisão que lê várias linhas) → §5, §9; reserva com prazo no projeto de ingressos (mais adiante) → §6
- confunde-se com: o "C" do ACID → §4; idempotência (repetir o mesmo pedido) ≠ corrida (dois pedidos diferentes) → não cobrado aqui

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o que é uma condição de corrida e por que o teste comum não a pega;
- **O2** encontrar o padrão ler, checar e escrever num fluxo, num código ou num log;
- **O3** diferenciar escrita atômica, restrição, trava pessimista e trava otimista, e escolher entre elas;
- **O4** decidir onde a barreira fica (banco, não memória do processo nem cache) e criticar "o C do ACID resolve";
- **O5** calcular a ordem de grandeza da frequência da corrida (λ × w) e o efeito da atualização perdida;
- **O6** interpretar a resposta do banco (linhas afetadas, `23505`, `23514`) e transformá-la na resposta certa ao usuário;
- **O7** desenhar um teste que prova a corrida.

## Banco de perguntas

Tipos cobertos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**P1 · O1 · explicar · → §1, §2**
Explique com suas palavras por que o defeito do Therac-25 só apareceu depois que as operadoras ganharam prática.
- *Gabarito:* era uma condição de corrida: a rotina que preparava a máquina já tinha lido o valor antigo e não olhava de novo durante uma janela de ~8 s. Só quem corrigia dentro dessa janela caía nela. No começo ninguém digitava tão rápido; com prática, as edições passaram a cair na janela.
- *Erro típico:* "as operadoras ficaram descuidadas". A operadora fez a coisa certa (corrigiu); quem errou foi o software, que mostrava na tela um estado diferente do da máquina.

**P2 · O2 · achar · → §3**
Um sistema de agenda faz: (1) `SELECT` para ver se o horário das 15h está livre; (2) se estiver, `INSERT` da consulta. Aponte a janela, diga qual o padrão e descreva o que acontece com dois pacientes.
- *Gabarito:* a janela fica entre o `SELECT` e o `INSERT`. É ler, checar e escrever. Se os dois leem "livre" antes de qualquer um gravar, os dois inserem e o horário fica com duas consultas.
- *Erro típico:* "o `INSERT` é atômico, então está seguro". Cada comando é atômico, mas a decisão foi tomada sobre uma leitura que ficou velha.

**P3 · O2 · interpretar · → §3, A2**
O log de um endpoint mostra:
```
14:02:07.301 req-81 SELECT status FROM cupons WHERE codigo='BLACK10' → 'nao_usado'
14:02:07.304 req-82 SELECT status FROM cupons WHERE codigo='BLACK10' → 'nao_usado'
14:02:07.318 req-81 UPDATE cupons SET status='usado' WHERE codigo='BLACK10' → UPDATE 1
14:02:07.320 req-82 UPDATE cupons SET status='usado' WHERE codigo='BLACK10' → UPDATE 1
```
O que aconteceu e o que muda no comando para isso não se repetir?
- *Gabarito:* corrida: as duas requisições leram "nao_usado" antes de qualquer gravação, e as duas usaram o cupom de uso único. O segundo `UPDATE` deu `UPDATE 1` porque o `WHERE` não tinha condição sobre o status. Correção: `UPDATE … SET status='usado' WHERE codigo='BLACK10' AND status='nao_usado'`; a segunda receberia `UPDATE 0` e a API responderia "cupom já usado".
- *Erro típico:* "o banco errou ao aceitar o segundo UPDATE". O banco fez exatamente o que foi pedido; o comando não carregava a regra.

**P4 · O3 · diferenciar · → §4, §5**
Qual a diferença entre uma escrita atômica e uma restrição? Dê um caso em que cada uma é a ferramenta natural.
- *Gabarito:* a escrita atômica é um comando que checa e muda de uma vez (`UPDATE … WHERE estoque >= 1`): natural quando a disputa é por **uma linha**, como o estoque. A restrição é uma regra guardada no banco que recusa o dado inválido, qualquer que seja o código: natural para "um de cada", como um assento por venda ou um voto por pessoa.
- *Erro típico:* "são a mesma coisa". A restrição vale para qualquer caminho de escrita, até o que esqueceu a condição; a escrita atômica só protege o comando que a carrega.

**P5 · O3 · diferenciar · → §5, A2**
Trava pessimista (`FOR UPDATE`) e trava otimista (versão): o que cada uma faz com quem chega depois, e quando cada uma é melhor?
- *Gabarito:* a pessimista faz quem chega depois **esperar** na leitura até o primeiro terminar; serve quando a disputa é alta e a decisão precisa ler antes de escrever. A otimista não trava nada; na gravação confere se a versão mudou e, se mudou, recusa (`UPDATE 0`), e o app relê e decide de novo; é barata com pouca disputa e cara com muita (muitas recusas e novas tentativas).
- *Erro típico:* "a otimista é sempre melhor porque não trava". Com muita disputa, quase toda tentativa é recusada e o trabalho se repete.

**P6 · O3 · decidir · → §5**
Três fluxos: (a) uma rifa em que cada CPF compra no máximo um número; (b) o saldo de créditos de um usuário, que não pode ficar negativo; (c) aprovar férias só se, olhando a escala inteira do mês, ao menos dois funcionários continuarem trabalhando. Qual ferramenta para cada?
- *Gabarito:* (a) restrição de unicidade (CPF, rifa): "um de cada". (b) escrita atômica com a condição dentro (`… SET creditos = creditos - 5 WHERE id = … AND creditos >= 5`), com `CHECK (creditos >= 0)` como segunda barreira. (c) a decisão lê várias linhas: trava ou isolamento maior, assunto da 12.2.
- *Erro típico:* usar `FOR UPDATE` em tudo "para garantir". Funciona, mas enfileira sem necessidade onde uma restrição ou uma escrita atômica fecha a janela sem fila.

**P7 · O4 · refutar · → §4, §8**
Um colega diz: "coloquei a leitura e a gravação do estoque dentro de uma transação, então a corrida acabou; é para isso que serve o ACID". Responda.
- *Gabarito:* no nível de isolamento padrão de bancos como o Postgres (read committed), ler, checar no código e depois atualizar dentro da mesma transação ainda deixa dois pedidos lerem o mesmo valor. Quem impede a venda dupla é o isolamento junto com uma restrição ou uma escrita atômica, não o "C" do ACID. Ou o `UPDATE` carrega a condição, ou existe uma restrição, ou a leitura trava a linha.
- *Erro típico:* aceitar o argumento porque "transação é tudo ou nada". Tudo ou nada fala de falha no meio, não de dois pedidos ao mesmo tempo.

**P8 · O4 · decidir · → §8**
A API de vendas roda em 4 máquinas atrás de um balanceador. A IA entregou o endpoint com uma trava em memória (`mutex`) em volta da compra, e o teste local com 50 pedidos passou. Você aprova?
- *Gabarito:* não. O teste local rodou num processo só, onde a trava funciona. Em produção, cada uma das 4 máquinas tem a sua trava: dois pedidos em máquinas diferentes passam juntos. A barreira precisa estar no lugar que todas compartilham, o banco (escrita atômica, restrição ou `FOR UPDATE`).
- *Erro típico:* "o teste com 50 pedidos passou, então está provado". O teste não reproduziu a condição de produção (várias máquinas).

**P9 · O4 · refutar · → §6**
"A gente já reserva o assento no cache por 7 minutos quando o cliente clica. Então não precisamos de restrição no banco." Responda.
- *Gabarito:* a reserva no cache é a **experiência** (o assento some do mapa dos outros). Se o cache cair, reiniciar ou a reserva expirar no meio do pagamento, nada impede duas vendas, a não ser a restrição do banco, que é a barreira final. Sem ela, a falha do cache vira venda dupla; com ela, vira só um "indisponível".
- *Erro típico:* tratar o cache como fonte da verdade. Cache pode sumir; a regra precisa estar onde o dado mora.

**P10 · O5 · calcular · → A1**
Um app de delivery tem um cupom "os 100 primeiros". No lançamento, chegam 400 pedidos por segundo tentando usar o mesmo cupom, e o código tem uma janela de 25 ms entre ler o contador e gravar. Calcule λ × w e diga o que esperar. Depois refaça para um dia normal, com 1 pedido a cada 20 segundos.
- *Gabarito:* lançamento: 400 × 0,025 = **10** outros pedidos dentro de cada janela: a corrida acontece em quase todo uso, e o cupom passa bem dos 100. Dia normal: 0,05 × 0,025 = **0,00125**: cerca de 1 em 800 usos cruza com outro. Raro, mas não zero; e o lançamento é justamente o dia que importa.
- *Erro típico:* concluir do dia normal que "não precisa se preocupar". A conta muda com λ, e o pico é quando a corrida aparece.

**P11 · O5 · calcular · → A3**
Um contador de visualizações vale 500. Quatro pedidos leem o valor ao mesmo tempo, cada um soma 1 no código e grava. Qual o valor final e quantas visualizações se perderam? Que comando evita isso?
- *Gabarito:* os quatro leem 500 e gravam 501: valor final **501**, **3** visualizações perdidas. `UPDATE … SET visualizacoes = visualizacoes + 1 WHERE id = …`: o banco lê e soma no mesmo comando, e cada pedido soma em cima do anterior (final 504). Aqui não precisa de condição, porque toda visualização vale.
- *Erro típico:* responder 504 "porque foram quatro somas". As somas foram feitas sobre a mesma leitura; é a atualização perdida.

**P12 · O6 · interpretar · → A2**
Seu endpoint de compra recebe do Postgres:
```
ERROR:  duplicate key value violates unique constraint "um_por_assento"
SQLSTATE: 23505
```
O log está marcando isso como erro 500 e o alerta de erros dispara na abertura de vendas. O que esse erro significa e o que o endpoint deveria fazer?
- *Gabarito:* é a restrição funcionando: outra pessoa comprou o assento antes. Não é falha do sistema. O endpoint deve tratar especificamente o código `23505` dessa restrição como "alguém foi mais rápido" (HTTP 409, mensagem honesta ao usuário) e não contar como erro. Qualquer outro erro continua sendo 500.
- *Erro típico:* tirar a restrição "porque está gerando erro". Ela é a barreira final; tirar é abrir a venda dupla.

**P13 · O6 · interpretar · → §4, A2**
Você roda no `psql`: `UPDATE produtos SET estoque = estoque - 1 WHERE id = 9 AND estoque >= 1;` e a resposta é `UPDATE 0`. O que isso diz, e o que a API responde?
- *Gabarito:* a condição não valia mais: o estoque já era 0 (alguém comprou antes, ou o produto esgotou). Nada foi alterado. A API responde "esgotado" (409), não "compra confirmada" e não erro interno.
- *Erro típico:* "o comando falhou, tente de novo". Repetir não muda nada: o resultado 0 é a resposta correta.

**P14 · O7 · decidir · → A4 · aula 7.1 §5**
Um colega escreveu um teste de concorrência: um laço que chama o endpoint de compra 20 vezes, uma depois da outra, com 1 item em estoque, e confere que só a primeira deu certo. O teste passa antes e depois da correção. Ele prova alguma coisa? Como você o reescreve?
- *Gabarito:* não prova a corrida: chamadas em sequência nunca caem na mesma janela, e um teste que passa antes e depois da correção não está testando o defeito. Reescrita: 20 tarefas seguras numa barreira e soltas juntas; conferir no banco 1 venda e estoque 0, e nas respostas 1 sucesso e 19 "esgotado", sem 500; rodar algumas vezes; ele precisa falhar no código antigo.
- *Erro típico:* aumentar de 20 para 2.000 chamadas em sequência. Mais chamadas em fila continuam sem se cruzar.

**P15 · O7 · interpretar · → §8, A2, A4**
Você pediu à IA o teste de concorrência e o tratamento de erro do endpoint de compra. Ela devolveu:
```
def test_ultimo_item():
    for i in range(50):
        comprar("A12")
    assert contar_vendas("A12") == 1

# no endpoint
except Exception:
    return 500
```
O teste está verde. O que você aponta antes de aceitar?
- *Gabarito:* dois problemas. O teste chama o endpoint em sequência, sem barreira: os pedidos nunca caem na mesma janela, e ele passaria também no código com corrida (um teste que passa antes e depois da correção não testa a corrida); o certo são tarefas soltas juntas por uma barreira, conferindo 1 venda, estoque 0, 1 sucesso e 49 "esgotado", sem 500. E o `except Exception` transforma o `23505` (alguém foi antes) em erro 500: ele deve virar 409 "alguém foi mais rápido", e só os outros erros continuam 500.
- *Erro típico:* aceitar porque o teste ficou verde. Verde num teste que não cruza os pedidos não prova nada.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa feito; lacunas fechadas na leitura (narração sem mudança, 907 palavras): A1 (frequência da corrida, λ × w), A2 (as ferramentas em SQL, linhas afetadas, `RETURNING`, SQLSTATE `23505`/`23514`, resposta 409), A3 (atualização perdida, que estava só no glossário), A4 (teste com barreira, o "como fazer" que o exercício pede). Glossário ganhou "linhas afetadas" e "SQLSTATE". Teste da aula mantido (são cenários), com ponteiros.
- **Lacunas que ficaram:** a confusão idempotência × corrida não é cobrada (a 7.5 ensina idempotência; a ligação não está escrita aqui). O código HTTP 409 é convenção comum, não regra.
- **2026-12-15 (Aprofundando narrado):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro (§7, ≈ 4 min 50 s), em partes A1, A2… com os mesmos números; os ponteiros `→ An` continuam valendo. Decisão do dono: tudo narrado na aula, sem teto de tempo.
- 2026-12-15 — checagem de fatos: 3 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados) — Therac-25: 6 acidentes (1985–1987), janela de ≈ 8 s, 3 mortes
- **2026-12-15 (Com a IA como demonstração):** a ordem da aula passou a ser Da prática → Aprofundando → Com a IA; o Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da seção antiga mantidos em IA2. Os ponteiros `→ §8` continuam valendo. Nova P15 (interpretar a saída da IA, → §8).
