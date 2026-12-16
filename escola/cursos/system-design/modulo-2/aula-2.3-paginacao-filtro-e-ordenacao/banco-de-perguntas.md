# Banco de perguntas — Aula 2.3 — Paginação, filtro e ordenação

> Documentação interna do curso (procedimento: skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Nenhuma pergunta aponta para aula posterior.

## Mapa do assunto

### Conceitos
- Lista sem limite cobra em todo o caminho (banco, servidor, rede, celular) e piora com o crescimento da coleção → §2
- Toda lista tem limite; o servidor impõe o tamanho máximo → §2, A2
- Paginação por deslocamento (*offset*): "pule N, me dê M" → §3, A1
- Paginação por cursor: "os próximos depois deste item" → §4, A1
- Índice (de passagem): estrutura para achar sem ler tudo → §4
- Ordem única: desempate pelo identificador → §4, A1
- Cursor fechado (opaco) → §4, A2
- Filtro e ordenação no servidor; cada filtro publicado é promessa de desempenho → §5
- Cursor emitido pelo servidor na ordem de confirmação, nunca o relógio do cliente → §7

### Números e contas
- Custo do deslocamento: (p − 1) × t linhas descartadas + t entregues → §3, A1
- Total de páginas = itens ÷ tamanho da página (arredondado para cima) → §3, A1
- Tamanho da resposta sem limite = itens × tamanho de cada item → §2
- Contar o total exato custa: "mais de 1.000" → §6, A3

### Como fazer
- Ler os dois pedidos ao banco (LIMIT/OFFSET × WHERE pelo par data+id) → A1
- Desenhar a resposta paginada no contrato: próximo cursor, fim da lista, padrão e máximo → A2
- Decidir o que fazer com um pedido acima do teto (entregar o máximo ou 400, escrito no contrato) → A2
- Defender o deslocamento fundo: limite de profundidade, filtros, índice, total aproximado → A3

### Julgamento
- A tela decide: saltar páginas → deslocamento; só rolar para frente → cursor → §4, §10
- Não publicar filtro/ordem que o banco não atende rápido → §5
- Limite e paginação desde o primeiro dia (depois é mudança de contrato) → §7
- Número automático da tabela não serve de cursor de mudanças (confirma fora de ordem) → §9

### Crenças erradas
- "A lista é pequena, não precisa de limite" — refutada por: o endpoint que funciona com dez registros e derruba produção com um milhão → §2, §7
- "Cursor só por data basta" — refutada por: dois posts com a mesma hora, um some → §4
- "O limite que o cliente pede é o limite" — refutada por: `?limite=100000` → §9, A2
- "O horário do último arquivo é um bom cursor de sincronização" — refutada por: relógios divergem, empates, gravação confirmada tarde fica invisível → §7
- "Cursor é sempre melhor que deslocamento" — refutada por: o painel que precisa de "página 3 de 40" → §3, A3
- "Cursor em base64 é seguro/secreto" — refutada por: qualquer um decodifica → A2
- "Filtrar no celular poupa o servidor" — refutada por: é a lista sem limite com outro nome → §5

### Casos reais
- Mercado Livre (páginas numeradas, filtro, ordenação), Instagram (feed infinito) → §1, §3, §4
- Stripe (`limit` 1–100, `starting_after`, `has_more`) e GitHub (`per_page` até 100, cabeçalho `Link`; busca limitada aos primeiros 1.000 resultados) → A2, A3
- Sincronização de arquivos por horário do cliente (simulado, corrigido) → §7

### Ligações
- Vem de: aula 2.1 (o contrato), aula 1.7 (cada pedido é uma ida e volta), aula 1.1 (memória do celular)
- Vai para: 3.4 (índices), módulo 13 (log de mudanças), 2.4 (mudar a lista depois é quebra de contrato)
- Confunde-se com: tamanho de página × teto; cursor × identificador da tabela; deslocamento × página → §2, §9, A2

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que toda lista tem limite e por que o problema aparece meses depois (§2, §7);
- **O2** calcular o custo do deslocamento e o tamanho de uma resposta sem limite (§2, §3, A1);
- **O3** diferenciar deslocamento e cursor e decidir pelo tipo de tela, inclusive defender o deslocamento fundo (§3, §4, A3);
- **O4** desenhar um cursor correto: ordem única, fechado, emitido pelo servidor (§4, §7, A2);
- **O5** interpretar um pedido ao banco e uma resposta paginada (A1, A2);
- **O6** criticar filtros, ordenações e tetos de uma API, inclusive código gerado por IA (§5, §9, A2).

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números das perguntas são diferentes dos exemplos da aula.

**P1 · O1 · explicar · → §2**
Explique, peça por peça, o que uma lista sem limite custa ao banco, ao servidor, à rede e ao celular.
- *Gabarito:* o banco lê todas as linhas; o servidor monta uma resposta enorme em memória; a rede carrega megabytes; o celular gasta memória e bateria para montar uma tela onde cabem poucos itens. E piora sozinho, porque a coleção cresce com o mesmo código.
- *Erro típico:* citar só a rede. O custo está em todo o caminho, e o banco e a memória do servidor costumam cair primeiro.

**P2 · O2 · calcular · → §3, A1**
Uma lista de clientes usa deslocamento com 25 itens por página. Quantas linhas o banco percorre para entregar a página 1, a 40 e a 4.000?
- *Gabarito:* página *p* = (p − 1) × 25 descartadas + 25 entregues. Página 1: **25**; página 40: 975 + 25 = **1.000**; página 4.000: 99.975 + 25 = **100.000**. Mesmos 25 itens na tela, custo 4.000 vezes maior.
- *Erro típico:* achar que toda página custa 25 linhas porque "o banco pula". Ele não pula de graça: percorre e descarta.

**P3 · O2 · calcular · → §2**
Um endpoint sem limite devolve 80.000 produtos, cada um com cerca de 1,5 KB em JSON. Qual o tamanho da resposta? E com teto de 50 por página?
- *Gabarito:* 80.000 × 1,5 KB = 120.000 KB ≈ **120 MB** por chamada. Com teto de 50: 50 × 1,5 KB = **75 KB**.
- *Erro típico:* responder em itens ("80 mil não é tanto"). O custo que derruba é em bytes e memória, multiplicado por cada pessoa que chama.

**P4 · O1 · refutar · → §2, §7**
"Hoje a loja tem 300 pedidos; ponho paginação quando crescer." Refute.
- *Gabarito:* paginar depois é mudar o contrato: todo cliente que espera a lista inteira quebra. Agora custa quase nada; depois custa uma quebra. E o dia em que a lista fica grande demais costuma ser descoberto em produção, quando o endpoint derruba o servidor.
- *Erro típico:* concordar porque "YAGNI". Não construir o que não precisa (aula 0.5) vale para funcionalidade, não para um limite que protege o servidor e é barato no início.

**P5 · O3 · diferenciar · → §3, §4**
Qual a diferença entre paginação por deslocamento e por cursor? Dê uma tela em que cada uma é a escolha certa.
- *Gabarito:* deslocamento: "pule N, me dê M"; permite saltar páginas e mostrar "página 3 de 40", mas fica lento no fundo e itens escorregam quando entram novos. Cursor: "os próximos depois deste"; custo estável e sem escorregar, mas não salta páginas. Busca de produtos com números embaixo → deslocamento; feed infinito → cursor.
- *Erro típico:* "cursor é a versão moderna e substitui o deslocamento". Cada uma serve a um tipo de tela.

**P6 · O3 · decidir · → §3, A3**
O painel administrativo de uma escola lista 600 mil matrículas com páginas numeradas, e a página 10.000 demora vários segundos. A equipe precisa saltar páginas e ver o total. O que você faz?
- *Gabarito:* manter o deslocamento (a tela salta páginas) e defendê-lo: limitar a profundidade (ex.: 100 páginas), oferecer filtros que estreitam (ano, turma, situação), ter índice na ordem usada e mostrar total aproximado ("mais de 10.000") em vez de contar tudo a cada pedido.
- *Erro típico:* trocar para cursor e perder o "saltar para a página 12" que a equipe usa.

**P7 · O4 · decidir · → §4, A1**
Uma lista de pedidos é ordenada por `valor` (do maior para o menor) e o cursor guarda só o valor do último item. Muitos pedidos têm o mesmo valor (R$ 99,90). O que dá errado e qual é o cursor certo?
- *Gabarito:* "os depois de R$ 99,90" pula todos os outros pedidos de R$ 99,90 que ainda não foram entregues (ou repete, dependendo da comparação). A ordem precisa ser única: `valor` e `id`, com o `id` desempatando; o cursor guarda os dois, e o pedido ao banco compara o par.
- *Erro típico:* trocar a ordem para `id` só. Resolve o empate mas perde a ordem que a tela pediu.

**P8 · O4 · refutar · → §7**
Num app de anotações que sincroniza com o celular, um colega propõe: "o celular manda a hora da última anotação que ele tem, e o servidor devolve tudo o que mudou depois." Aponte os três problemas e a correção.
- *Gabarito:* (1) o relógio do celular pode estar adiantado ou atrasado em relação ao servidor; (2) duas mudanças com o mesmo horário: uma fica para trás; (3) uma gravação que começou antes e foi confirmada depois recebe um horário que o celular já passou e nunca é vista. Correção: o servidor numera cada mudança na ordem de confirmação, inclusive exclusões, e devolve esse número como cursor; o celular só repete o que recebeu.
- *Erro típico:* "basta sincronizar o relógio do celular". Resolve só o primeiro problema.

**P9 · O4 · explicar · → §4, A2**
Por que entregar o cursor como um código fechado, e não como `?depois_de_data=...&depois_de_id=...`? Fechado quer dizer secreto?
- *Gabarito:* fechado, o cliente só guarda e devolve; o formato de dentro não é contrato, e o servidor pode mudá-lo (trocar a ordem, acrescentar um campo) sem quebrar ninguém. Não é secreto: em base64 qualquer um decodifica. Se precisar impedir adulteração, o servidor assina o cursor.
- *Erro típico:* "fechado é por segurança". O motivo é a liberdade de mudar sem quebrar o contrato.

**P10 · O5 · interpretar · → A1**
Leia o pedido ao banco e responda: que paginação é, quantas linhas ele percorre e o que falta para a ordem ser confiável?
```sql
SELECT id, nome FROM produtos
ORDER BY preco
LIMIT 30 OFFSET 2970;
```
- *Gabarito:* deslocamento; percorre 2.970 + 30 = **3.000** linhas para entregar 30 (é a página 100 com 30 por página). Falta desempate: `ORDER BY preco, id`; com preços iguais a ordem entre eles não é garantida e itens podem repetir ou sumir entre páginas.
- *Erro típico:* dizer que percorre 30. O `OFFSET` é percorrido e descartado.

**P11 · O5 · interpretar · → A2**
A API respondeu `{"itens": [ …12 itens… ], "proximo_cursor": null, "tem_mais": false}` para um pedido com `limite=20`. O que o app faz? E se tivesse vindo 20 itens com `tem_mais: true`?
- *Gabarito:* a lista acabou: o app para de pedir (e pode mostrar "fim"). Com `tem_mais: true`, ele guarda o `proximo_cursor` e, quando a pessoa rolar, pede `?cursor=<valor>` sem abrir nem alterar o código.
- *Erro típico:* pedir de novo porque "vieram menos de 20". O sinal do fim é o que o contrato diz (`tem_mais`/cursor vazio), não a contagem.

**P12 · O6 · achar · → §9, A2**
Você revisa o código de um endpoint de listagem escrito pela IA. Onde procura, e o que procura, para saber se o limite existe de verdade?
- *Gabarito:* no ponto em que o parâmetro de limite é lido: se há um padrão quando o cliente não manda e um máximo aplicado quando ele pede mais (ex.: `min(limite, 100)` ou recusa com 400). No pedido ao banco: se o `LIMIT` usa o valor já com teto. E na ordem: se há desempate pelo identificador.
- *Erro típico:* ver que o endpoint aceita `?limite=` e concluir que há limite. Sem teto no servidor, quem pede 100.000 recebe 100.000.

**P13 · O6 · decidir · → §5**
O time de produto quer publicar o filtro `?cor_do_cadarco=` e a ordenação `?ordem=mais_comentado` na busca de tênis. O banco não tem índice para nenhum dos dois e a coleção tem milhões de itens. O que você responde?
- *Gabarito:* cada filtro e ordem publicados são uma promessa de desempenho no contrato. Sem índice que atenda, cada busca lê milhões de linhas. Ou se cria o índice (com o custo de escrita e espaço) e mede antes de publicar, ou não se publica. Publicar e tirar depois é quebra de contrato.
- *Erro típico:* "publica e otimiza depois". Depois, a remoção quebra clientes, e enquanto isso o banco sofre.

**P14 · O3 · decidir · → §4, §6**
Um feed de notícias usa cursor. O produto pede: "mostre quantas notícias há no total e deixe pular para a página 30". O que você explica?
- *Gabarito:* o cursor não salta páginas: é o custo da escolha. Se o feed só rola para frente, o pedido muda a natureza da tela; vale perguntar se "página 30" é necessidade real. O total exato também custa (contar milhões a cada pedido): se for preciso, mostrar aproximado ("mais de 1.000").
- *Erro típico:* tentar simular "página 30" pedindo 29 cursores em sequência. São 29 idas e voltas para chegar lá.

**P15 · O6 · interpretar · → §9, A1, A2**
A IA entregou a paginação por cursor com `WHERE criado_em < :ultimo ORDER BY criado_em DESC, id DESC LIMIT :limite`, onde `:limite` vem direto do pedido do cliente. O que você aponta nesse trecho?
- *Gabarito:* duas coisas. O `WHERE` compara só a data, mas a ordem usa o par data e `id`: com dois posts na mesma hora, um deles é pulado; o `WHERE` tem que comparar o par `(criado_em, id)`, na mesma ordem do `ORDER BY`. E o limite não tem teto: falta um padrão e um máximo (por exemplo, 20 e 100), com o servidor entregando o máximo ou recusando com 400.
- *Erro típico:* olhar só o `ORDER BY`, que está certo, e não ver que o `WHERE` diverge dele.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P4 |
| O2 | P2, P3 |
| O3 | P5, P6, P14 |
| O4 | P7, P8, P9 |
| O5 | P10, P11 |
| O6 | P12, P13, P15 |

| Tipo | Perguntas |
|---|---|
| explicar | P1, P9 |
| calcular | P2, P3 |
| achar | P12 |
| diferenciar | P5 |
| decidir | P6, P7, P13, P14 |
| refutar | P4, P8 |
| interpretar | P10, P11, P15 |

Teste da aula (no roteiro): T1 ≈ P6 (§3, §4, A3); T2 ≈ P7 (§4, A1); T3 ≈ P1/P12 (§2, §7, A2).

## Conferência nos dois sentidos

- Toda pergunta aponta uma seção que existe e ensina aquilo. O teste 1 cobrava "limite de profundidade" sem a aula ensinar: agora está em A3. P4 cita a aula 0.5 (anterior) só no erro típico.
- Todo objetivo tem pergunta (tabela acima).
- Todo item do mapa tem seção; os itens de "como fazer" (ler o pedido ao banco, o contrato da resposta paginada, as defesas do deslocamento) ganharam A1–A3.
- Exercício: o bônus pede à IA "o pedido ao banco das duas paginações"; agora A1 ensina a ler os dois e a conferir o desempate.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; 6 objetivos; 14 perguntas. Lacunas: o teste cobrava limite de profundidade e o exercício pedia SQL das duas paginações sem a aula ensinar; faltava como o contrato sinaliza o fim da lista e o teto. Fechadas com A1 (SQL das duas paginações e a conta), A2 (resposta paginada no contrato; Stripe e GitHub; base64 não é segredo) e A3 (defesas do deslocamento fundo). Glossário ganhou "limite de profundidade" e "base64". Narração sem mudança (940 palavras). Nenhum erro de precisão no conteúdo existente.
- Lacunas que ficaram: índices em profundidade (3.4) e log de mudanças/números confirmados fora de ordem (módulo 13); nenhuma pergunta os cobra além do que esta aula diz.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 2 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§9) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A1 e A2); os ponteiros §9 continuam valendo; nova P15 (interpretar a saída da IA, → §9, A1, A2).
