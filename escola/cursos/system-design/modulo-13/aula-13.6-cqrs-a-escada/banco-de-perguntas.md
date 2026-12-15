# Banco de perguntas — Aula 13.6 — CQRS: a escada

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- assimetria: muito mais leitura, leitura muito mais cara → §1, §2
- crescer a máquina, índices, réplica: o que cada um resolve e não resolve → §2
- comando × consulta; modelo de escrita × de leitura; desnormalizar → §3
- CQRS exige só modelos separados → §3
- escada: código separado → tabela/visão no mesmo banco → loja de leitura por CDC → §4
- visão materializada (não se atualiza sozinha) → §4, A2
- consistência eventual → §4, §6
- réplica fora da escada (capacidade, não forma) → §5
- feed de mudanças, cursor no banco, transação aberta, marca de exclusão → §5, A4
- decisões leem o modelo de escrita → §6
- CQRS ≠ event sourcing → §7

**2. Números e contas**
- gatilhos: p95 da tela × orçamento; leituras por escrita; outro motor ou outro time → §5, A1
- leituras por escrita = leituras ÷ mudanças → A1
- uma escrita vira N atualizações de leitura (fan-out) → A3

**3. Como fazer**
- medir: p95 (6.2), `EXPLAIN ANALYZE` (3.4), `pg_stat_statements` (6.9 A3) → A1
- tabela de leitura atualizada na mesma transação → A2
- visão materializada + `REFRESH … CONCURRENTLY` + índice único → A2
- cursor seguro: janela de segurança ou `pg_snapshot_xmin` → A4
- ler as próprias escritas na loja de leitura → A5 (vem da 11.2)

**4. Julgamento**
- subir só com o número medido; a maioria resolve no degrau 1 ou 2 → §5, §7
- forma (degrau 2) × capacidade (réplica/cache) → §5, A1
- dado repetido em muitas linhas: atualizar fora da transação ou buscar à parte → A3
- lojas de leitura defensáveis: busca, chave-valor, documento → §4

**5. Crenças erradas (e o que as refuta)**
- "réplica de leitura é CQRS" → refuta: o mesmo modelo, copiado; a consulta de dez junções continua (§2, §7)
- "CQRS exige dois bancos" → refuta: exige só modelos separados (§3)
- "CQRS exige event sourcing" → refuta: são independentes (§7)
- "visão materializada se atualiza sozinha" → refuta: só com `REFRESH` (§4, A2)
- "cursor por id maior que o último é seguro" → refuta: id dado na inserção, transação que termina tarde é pulada (§5)
- "o botão pode ler da página já montada" → refuta: decisões leem a escrita (§6)
- "desnormalizar é de graça" → refuta: uma escrita vira 50 mil (A3)

**6. Casos reais**
- página de produto de um grande marketplace: mais de dez blocos, cada um de uma tabela → §1
- desenho do especialista (dois serviços, roteador, dois bancos, CDC) como último degrau → §7
- tabela de resumo da aula 8.4 como degrau dois → §4

**7. Ligações**
- vem de: 3.4 (índices, `EXPLAIN ANALYZE`), 6.2 (p95), 6.4 (escalar), 6.9 (`pg_stat_statements`), 8.4 (tabela de resumo), 11.2 (réplica, ler as próprias escritas), 12.7 (id na inserção ≠ ordem de commit), 13.1 (CDC, marca de exclusão, decisões leem a fonte), 13.3 (refresh como lote)
- vai para: 13.7 (event sourcing), 14.5 (o gateway de verdade)
- confunde-se com: réplica de leitura; cache (cópia por chave × modelo de leitura desenhado para a tela)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar CQRS pela definição mínima (modelos separados) e diferenciá-lo de réplica e de event sourcing.
- **O2** encontrar e medir o gatilho de cada degrau (p95, leituras por escrita, outro motor ou time).
- **O3** decidir o degrau de um caso, separando problema de forma de problema de capacidade.
- **O4** escrever ou revisar o degrau dois (tabela na mesma transação, visão materializada) e calcular o custo de desnormalizar.
- **O5** alimentar a leitura com um feed de mudanças sem pular eventos e sem esquecer exclusões.
- **O6** decidir de onde cada leitura vem (decisão × exibição; quem acabou de escrever) e criticar o que a IA chama de CQRS.

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §3**
Explique com suas palavras o que é o mínimo para um sistema "ter CQRS". Dê um exemplo que tem CQRS com um banco só.
- *Gabarito:* modelo de escrita e modelo de leitura separados: comandos validam e gravam num modelo; consultas leem outro, no formato da tela. Exemplo: uma camada de comandos gravando tabelas normalizadas e uma camada de consultas lendo uma tabela `painel_pedidos` no mesmo banco.
- *Erro típico:* "precisa de dois bancos". Banco separado é o degrau três, não a definição.

**P2 · O1 · diferenciar · → §2, §5**
Diferencie réplica de leitura de modelo de leitura. Que problema cada um resolve?
- *Gabarito:* a réplica é o mesmo modelo, copiado em outra máquina: resolve falta de capacidade para a mesma consulta. O modelo de leitura é outra forma do dado, montada para a tela: resolve a consulta cara (muitas junções).
- *Erro típico:* "os dois tiram leitura do banco principal, então são a mesma coisa". O efeito na carga se parece; a forma da consulta só muda no segundo.

**P3 · O2 · calcular · → A1**
O painel de uma loja é aberto 360 mil vezes por dia; os dados que ele mostra mudam 4.500 vezes por dia. Quantas leituras por escrita? O p95 do painel é 1,4 s e o orçamento é 400 ms. O que os números sugerem?
- *Gabarito:* 360.000 ÷ 4.500 = 80 leituras por escrita; p95 3,5 vezes acima do orçamento. Se o tempo vem das junções, o degrau dois compensa: o trabalho pago uma vez na escrita é lido 80 vezes.
- *Erro típico:* olhar só o p95 e pedir uma máquina maior. A consulta lenta continua lenta (§2).

**P4 · O2 · achar · → A1**
Onde, no PostgreSQL, você encontra quais consultas mais somam tempo, e que colunas lê?
- *Gabarito:* na visão `pg_stat_statements`: `calls` (quantas vezes rodou) e `mean_exec_time` (tempo médio em ms); a soma das duas, ou `total_exec_time`, mostra o maior peso.
- *Erro típico:* procurar no log de erros. Consulta lenta não é erro.

**P5 · O3 · decidir · → §5, A1**
Uma consulta de busca de produtos leva 30 ms, mas o banco está com o processador a 95%, com milhares de buscas iguais por segundo. Degrau dois?
- *Gabarito:* não: a consulta já é rápida; falta capacidade. A resposta é réplica (ou cache), fora da escada. Degrau dois resolve forma, e a forma aqui está boa.
- *Erro típico:* "CQRS resolve tudo que é leitura". Cada ferramenta resolve um problema.

**P6 · O3 · decidir · → §5**
Uma tela de produtos precisa de busca por texto com erros de digitação ("celulr") e filtros por faixa de preço, e o banco relacional não faz isso bem. Que degrau, e por quê?
- *Gabarito:* degrau três: a leitura precisa de outro motor (um motor de busca), alimentado a partir do banco de escrita por CDC ou feed de mudanças. Esse é um dos gatilhos do terceiro degrau.
- *Erro típico:* tentar com visão materializada. Ela muda a forma, mas não dá ao banco a capacidade de busca tolerante a erro.

**P7 · O4 · interpretar · → A2**
Criaram `pagina_produto_mv` e, uma semana depois, os preços na página estão errados. Ninguém criou agendamento. O que aconteceu? E por que o `REFRESH … CONCURRENTLY` deu erro?
- *Gabarito:* visão materializada não se atualiza sozinha; sem `REFRESH`, ela mostra a foto de uma semana atrás. O `CONCURRENTLY` exige um índice único na visão; sem ele, o banco recusa.
- *Erro típico:* "o banco atualiza a visão quando a tabela muda". Isso é visão comum (que roda a consulta a cada leitura), não materializada.

**P8 · O4 · calcular · → A3**
O nome da categoria está repetido em cada linha da tabela de leitura de produtos. A categoria "Eletrônicos" tem 120 mil produtos e é renomeada. Quantas linhas de leitura mudam, e como você faz essa atualização?
- *Gabarito:* 120 mil linhas. Fora da transação do comando: um worker atualiza em lotes, aceitando atraso; ou o nome da categoria sai da tabela de leitura e é buscado à parte, por chave.
- *Erro típico:* atualizar as 120 mil na mesma transação da renomeação. Trava muitas linhas e deixa o comando lento.

**P9 · O4 · decidir · → A2, §4**
Para a página "meus pedidos" (cada cliente vê os seus; um pedido novo precisa aparecer na hora), tabela de leitura na mesma transação ou visão materializada recalculada a cada 10 minutos?
- *Gabarito:* tabela na mesma transação: atraso zero, e só a linha do cliente muda. A visão a cada 10 min deixaria o pedido recém-feito invisível e recalcularia a base inteira a cada vez.
- *Erro típico:* visão materializada "porque é menos código". O requisito "na hora" a exclui.

**P10 · O5 · interpretar · → §5, A4**
Eventos 501, 502 e 503 foram inseridos por transações diferentes. A do 502 ainda está aberta; 501 e 503 já confirmaram. O worker lê "id > 500", recebe 501 e 503 e grava o cursor em 503. O que acontece com o 502? Qual a correção com `pg_snapshot_xmin`?
- *Gabarito:* quando o 502 confirmar, o worker já está em 503 e nunca mais o lê: mudança perdida. Correção: cada evento guarda `pg_current_xact_id()`; o worker só lê eventos com número de transação menor que `pg_snapshot_xmin(pg_current_snapshot())`; enquanto a transação do 502 estiver aberta, o worker não passa dela.
- *Erro típico:* "o worker lê o 502 na próxima volta". Não lê: o cursor já passou.

**P11 · O5 · decidir · → A4**
Seu time não tem PostgreSQL 13 e as transações da aplicação nunca passam de 5 s. Como você protege o cursor?
- *Gabarito:* janela de segurança: a cada volta, reler os eventos dos últimos, digamos, 30 s além do cursor (folga sobre os 5 s), com consumidor idempotente para os repetidos.
- *Erro típico:* janela de 5 s exatos. Sem folga, a transação que leva 5,2 s é pulada.

**P12 · O5 · interpretar · → §5; aula 13.1 §5**
Produtos removidos pelo vendedor continuam aparecendo na página de busca, alimentada pelo feed de mudanças. O feed só tem eventos "produto criado" e "produto alterado". O que falta?
- *Gabarito:* a marca de exclusão: apagar também é um evento ("produto removido"), e o worker precisa tratá-lo, apagando da leitura.
- *Erro típico:* rodar uma limpeza noturna que compara as duas bases. Remenda o sintoma; o feed continua sem exclusões.

**P13 · O6 · decidir · → §6**
A página mostra "frete grátis acima de R$ 200" lendo a loja de leitura, que atrasa até 20 s. O cálculo do frete no fechamento do pedido pode usar essa mesma loja?
- *Gabarito:* não: o fechamento é decisão (cobra o cliente) e lê o modelo de escrita, dentro da transação. A página pode mostrar a regra com atraso.
- *Erro típico:* "20 s é pouco". Uma regra mudada nesse intervalo faz cobrar errado.

**P14 · O6 · decidir · → A5; aula 11.2**
Depois de publicar uma avaliação, o cliente recarrega a página e não a vê; os outros visitantes podem ver com atraso. Como você resolve sem tirar a loja de leitura?
- *Gabarito:* ler as próprias escritas: para quem acabou de escrever, a tela lê do modelo de escrita por alguns segundos (ou espera a leitura alcançar a posição da escrita); os outros continuam na loja de leitura.
- *Erro típico:* fazer todo mundo ler do modelo de escrita. Desfaz o ganho do degrau três.

**P15 · O6 · refutar · → §7, §9**
A IA diz: "implementei CQRS: as consultas agora usam uma segunda conexão, apontada para a réplica". Responda.
- *Gabarito:* é o mesmo modelo, copiado: a consulta continua igual, só em outra máquina. Isso é separar o acesso, não o modelo. CQRS seria uma consulta lendo um modelo de leitura com a forma da tela.
- *Erro típico:* aceitar porque "leitura e escrita estão separadas". Estão separadas as máquinas, não os modelos.

**P16 · O5 · interpretar · → §9, §5, A4**
O worker que a IA escreveu roda `SELECT * FROM eventos WHERE id > :cursor ORDER BY id`, atualiza a tabela de leitura e grava o novo cursor. Ele trata `produto_criado` e `preco_alterado`. Quais são as duas falhas, e o que o usuário vê por causa de cada uma?
- *Gabarito:* (1) o número do evento é dado na inserção, e uma transação que pegou um número menor pode terminar depois: o worker já passou, e aquele evento nunca chega à leitura (o preço fica errado na página); a defesa é a janela de segurança com consumidor idempotente, ou ler só eventos anteriores à transação aberta mais antiga (§5, A4). (2) não há tratamento de exclusão: o produto removido continua aparecendo na página; falta a marca de exclusão (§5). Revisar o worker gerado é o passo da §9.
- *Erro típico:* achar que `ORDER BY id` garante a ordem de chegada. Ele garante a ordem dos números, não a ordem em que as transações terminaram.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5, P6 · O4: P7, P8, P9 · O5: P10, P11, P12, P16 · O6: P13, P14, P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** onde medir em A1 (com 6.2, 3.4, 6.9); SQL do degrau dois e `CONCURRENTLY` em A2; fan-out em A3; as duas técnicas de cursor em A4; ler as próprias escritas em A5 (com a 11.2).
- **Exercício:** o passo 3 pede o degrau dois; agora tem o modelo em A2 e o custo em A3.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 2 (P3, P8) · achar 1 (P4) · diferenciar 1 (P2) · decidir 6 (P5, P6, P9, P11, P13, P14) · refutar 1 (P15) · interpretar 4 (P7, P10, P12, P16). **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 15 perguntas. "Para aprofundar" novo: A1 (achar a tela pelos números; forma × capacidade), A2 (degrau dois em SQL: tabela na mesma transação, visão materializada, `REFRESH CONCURRENTLY` e o índice único), A3 (uma escrita vira muitas), A4 (cursor que não pula transações: janela de segurança e `pg_snapshot_xmin`), A5 (ler as próprias escritas na loja de leitura). Glossário: leituras por escrita, `REFRESH … CONCURRENTLY`, janela de segurança. Teste com ponteiros. Narração inalterada (934 palavras). Nenhum erro de precisão encontrado.
- **Lacunas que ficaram:** nenhum caso real datado de CQRS em produção (o marketplace segue genérico).
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1690 palavras, 756 delas na seção nova.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §9 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P16 acrescentada (interpretar a saída da IA, → §9, §5, A4); total 16. Ponteiros `→ §9` existentes continuam válidos. Narração: 1.871 palavras (251 no Com a IA, antes 70).
