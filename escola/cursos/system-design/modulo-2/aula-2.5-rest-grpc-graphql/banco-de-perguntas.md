# Banco de perguntas — Aula 2.5 — REST, gRPC, GraphQL: quando cada um

> Documentação interna do curso (procedimento: skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Nenhuma pergunta aponta para aula posterior.

## Mapa do assunto

### Conceitos
- Pontos fortes do REST: funciona em qualquer lugar, cache do HTTP, fácil de testar → §2
- Excesso de dados (*over-fetching*) e falta de dados (*under-fetching*) → §2
- GraphQL: uma porta, o cliente escolhe os campos; esquema tipado → §3, A1
- Preço do GraphQL: consulta pesada, N+1, cache do HTTP ajuda menos, 200 com falha parcial → §3, A1, A2, A3
- gRPC: chamada de procedimento remoto, Protocol Buffers, código gerado, binário, HTTP/2, fluxos → §4, A1
- Preço do gRPC: navegador precisa de tradução, binário não se lê a olho → §4
- O degrau do REST: incluir relacionados, endpoint sob medida para a tela → §5, A1
- Misturar estilos: REST/GraphQL na borda, gRPC por dentro → §5
- Cada estilo a mais custa ferramentas, aprendizado, monitoramento → §6

### Números e contas
- Pedidos em sequência somam: 12 × 100 ms = 1,2 s; endpoint sob medida = 1 viagem → §1, A4 · aula 1.7 §3
- N+1: 1 + N consultas; em lote: 2 → A2
- Limites públicos do GitHub GraphQL: `first`/`last` de 1 a 100; até 500 mil itens por consulta; custo em pontos → A3

### Como fazer
- Medir uma tela: aba Rede, contar pedidos, ler a cascata (sequência × ao mesmo tempo), simular rede lenta → A4
- Ler uma consulta GraphQL e a resposta com `data`, `errors`, `path` → A1
- Ler um `.proto`: serviço, função, mensagem, número do campo → A1
- Limitar GraphQL: profundidade, custo, listas com tamanho, consultas permitidas → A3
- Monitorar GraphQL pela lista de erros, não só pelo status → §3, A1

### Julgamento
- Escolher pelo problema medido: API pública → REST; telas variadas com time que controla os apps → GraphQL; serviço com serviço, volume → gRPC → §5, §7
- Tentar o degrau do REST antes de trocar → §5
- Quando o endpoint por tela vira trabalho sem fim (muitas telas que mudam) → Teste 1, §5
- "É o que as empresas grandes usam" não é problema medido → §7

### Crenças erradas
- "GraphQL é mais rápido que REST" — refutada por: o custo vai para o servidor; N+1 e consultas pesadas → §3, A2
- "Status 200 = deu certo" (no GraphQL) — refutada por: falha parcial com `errors` no corpo → §3, A1
- "gRPC serve para o navegador como qualquer API" — refutada por: precisa de camada de tradução → §4
- "Para resolver muitos pedidos é preciso trocar de estilo" — refutada por: `?incluir=posts` e o endpoint sob medida → §5
- "Usar o estilo das empresas grandes é seguro" — refutada por: cada estilo dobra ferramentas e monitoramento → §6, §7
- "No `.proto` o nome do campo é o que importa" — refutada por: o número identifica o campo no binário → A1

### Casos reais
- GitHub: API REST e API GraphQL lado a lado; limites públicos da API GraphQL → §3, A3
- GraphQL criado no Facebook e aberto em 2015; gRPC aberto pelo Google em 2015 → §3, §4
- DataLoader (Facebook) para buscar em lote → A2

### Ligações
- Vem de: aula 1.7 §3 e §8 (idas e voltas, consulta dentro de laço), aula 1.6 (status, cache HTTP), aula 2.1 (contrato), 2.2 (recursos), 2.3 (toda lista tem limite), 2.4 (mudar o contrato)
- Vai para: 3.5 (N+1 no banco), módulo 6 (desempenho), módulo 10 (serviços)
- Confunde-se com: REST × HTTP (gRPC também usa HTTP); GraphQL × banco de dados (é a API, não o banco) → §3, §4

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar excesso e falta de dados e os pontos fortes do REST (§2);
- **O2** diferenciar GraphQL e gRPC pelo que cada um resolve e pelo que cobra (§3, §4);
- **O3** calcular o custo em idas e voltas de uma tela e o efeito do degrau do REST e do N+1 (§1, §5, A2, A4);
- **O4** encontrar o problema medido numa tela (aba Rede, cascata) antes de propor um estilo (A4, §7);
- **O5** interpretar uma consulta e uma resposta GraphQL (com falha parcial) e um contrato `.proto` (A1);
- **O6** decidir o estilo para um caso e criticar uma escolha pela moda ou um GraphQL sem limites (§5, §6, §9, A3).

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números das perguntas são diferentes dos exemplos da aula.

**P1 · O1 · explicar · → §2**
Explique excesso de dados e falta de dados com um exemplo de uma tela de carrinho de compras.
- *Gabarito:* excesso: a API do produto devolve 40 campos (estoque por loja, dimensões, fornecedor) e o carrinho usa nome, foto e preço. Falta: para montar o carrinho, o app faz um pedido para o carrinho e mais um por produto, porque a resposta do carrinho só traz os identificadores.
- *Erro típico:* trocar os nomes: "falta de dados é quando falta campo na resposta". É quando um pedido não basta e a tela precisa de vários.

**P2 · O1 · refutar · → §2, §5**
"REST é coisa velha; o certo hoje é GraphQL para tudo." Responda com o que o REST tem de bom e com o degrau que ele oferece.
- *Gabarito:* o REST funciona em qualquer linguagem e ferramenta, aproveita o cache do HTTP e é fácil de testar; para uma API pública, com clientes que você não conhece, é o que todos sabem usar. E muito do problema de "vários pedidos" se resolve dentro dele: incluir relacionados ou um endpoint sob medida para a tela. GraphQL vale quando há um problema medido que esse degrau não resolve.
- *Erro típico:* responder com gosto pessoal. A escolha é pelo problema, não pela idade do estilo.

**P3 · O2 · diferenciar · → §3, §4**
Qual a diferença entre GraphQL e gRPC quanto a quem decide o formato da resposta, como a mensagem viaja e onde cada um costuma ficar?
- *Gabarito:* GraphQL: o cliente decide quais campos quer, a resposta é JSON, costuma ficar na borda, de frente para apps com telas variadas. gRPC: o formato é fixo no contrato `.proto` (funções e mensagens), a mensagem viaja em binário (Protocol Buffers) sobre HTTP/2, costuma ficar entre serviços internos.
- *Erro típico:* "os dois servem para a mesma coisa, o gRPC é só mais rápido". Resolvem problemas diferentes: um a forma da resposta para a tela, o outro chamadas rápidas e tipadas entre serviços.

**P4 · O2 · explicar · → §4**
Por que o gRPC exige uma camada de tradução para ser chamado do navegador, e por que isso raramente incomoda entre serviços internos?
- *Gabarito:* o navegador não fala gRPC diretamente; é preciso uma camada que traduza. Entre serviços internos, os dois lados usam o código gerado do mesmo `.proto`, os tipos são rígidos e as mensagens pequenas; o custo de não ler o binário a olho é aceito em troca de volume e velocidade.
- *Erro típico:* "o navegador não tem internet rápida o bastante". O motivo é de protocolo, não de velocidade.

**P5 · O3 · calcular · → §1, A4 · aula 1.7 §3**
Uma tela de pedido faz, em sequência, 1 pedido para o pedido, 1 para o cliente e 1 para cada um dos 8 itens. Cada ida e volta no celular custa 80 ms. Quanto tempo só de viagens? E com um endpoint sob medida que junta tudo no servidor, onde cada consulta interna custa 2 ms?
- *Gabarito:* 1 + 1 + 8 = **10 pedidos** × 80 ms = **800 ms**. Com o endpoint sob medida: **1 viagem** de 80 ms, mais as consultas internas (se fossem 10 em sequência, 10 × 2 = 20 ms) ≈ **100 ms**.
- *Erro típico:* somar só os 8 itens (640 ms), esquecendo os dois primeiros pedidos; ou achar que o endpoint sob medida "zera" o custo, quando as consultas internas continuam existindo, só que muito mais baratas.

**P6 · O3 · calcular · → A2**
Uma consulta GraphQL pede 25 pedidos e, de cada um, o cliente. Quantas consultas ao banco uma implementação ingênua faz? E com busca em lote? E se forem 250 pedidos?
- *Gabarito:* ingênua: 1 + 25 = **26**; em lote: **2**. Com 250: ingênua **251**, em lote continua **2**.
- *Erro típico:* responder 2 para a ingênua, achando que "o GraphQL junta tudo sozinho". Junta numa ida e volta do cliente, mas no servidor resolve campo a campo.

**P7 · O4 · achar · → A4**
O time diz que a tela de feed "está lenta". Onde você vai buscar o número que transforma isso num problema medido, e o que anota?
- *Gabarito:* nas ferramentas de desenvolvedor do navegador, aba Rede, recarregando a tela com a rede limitada a uma conexão de celular. Anota: quantos pedidos a tela faz à API, quais estão em sequência na cascata (cada um esperando o anterior), e o tempo até a tela ficar pronta.
- *Erro típico:* olhar só o tempo de resposta de cada endpoint no servidor. A soma das viagens em sequência só aparece do lado de quem usa.

**P8 · O4 · interpretar · → A4 · aula 1.7 §3**
Na cascata da aba Rede, você vê: `perfil` de 0 a 90 ms; `posts` de 90 a 190 ms; `seguidores` de 90 a 170 ms; `curtidas` de 190 a 300 ms. O que está em sequência, o que vai ao mesmo tempo, e qual o tempo total?
- *Gabarito:* `posts` e `seguidores` começam juntos, depois do `perfil` (dependem dele); vão ao mesmo tempo. `curtidas` começa quando `posts` termina (depende dele). Total: **300 ms** = 90 (perfil) + 100 (o mais lento entre posts e seguidores) + 110 (curtidas).
- *Erro típico:* somar as quatro durações (90 + 100 + 80 + 110 = 380 ms). Pedidos que correm ao mesmo tempo custam o do mais lento.

**P9 · O5 · interpretar · → A1, §3**
Leia a resposta e diga o que a tela consegue mostrar e o que o monitoramento deveria registrar:
```json
{"data": {"produto": {"nome": "Caneca", "preco": 3990, "avaliacoes": null}},
 "errors": [{"message": "tempo esgotado no serviço de avaliações",
             "path": ["produto", "avaliacoes"]}]}
```
O status HTTP foi 200.
- *Gabarito:* a tela mostra nome e preço; a parte de avaliações falhou (veio `null`) e `path` diz exatamente onde. O monitoramento deve contar essa resposta como falha parcial do campo `avaliacoes`, apesar do 200; se contar só o status, a falha fica invisível.
- *Erro típico:* "deu 200, então está tudo certo". No GraphQL, o status não conta a falha parcial.

**P10 · O5 · interpretar · → A1**
Leia o contrato e responda: que função o serviço oferece, o que ela recebe, e o que acontece se alguém mudar `int32 quantidade = 2;` para `string observacao = 2;`?
```proto
service Frete {
  rpc Cotar (PedidoDeCotacao) returns (Cotacao);
}
message PedidoDeCotacao {
  string cep = 1;
  int32 quantidade = 2;
}
```
- *Gabarito:* a função `Cotar` recebe um `PedidoDeCotacao` (CEP e quantidade) e devolve uma `Cotacao`. Reaproveitar o número 2 para outro campo é mudança de significado escondida: o binário identifica o campo pelo número, então clientes antigos mandam a quantidade no campo 2 e o serviço novo a lê como outra coisa (ou falha). Número de campo não se reaproveita.
- *Erro típico:* "trocou o nome, então os clientes antigos só ignoram". Quem identifica o campo no binário é o número, não o nome.

**P11 · O6 · decidir · → §5**
Para cada caso, escolha o estilo e diga o que paga: (a) o serviço de notas fiscais chamado pelo serviço de pedidos 2.000 vezes por segundo, dentro da empresa; (b) uma API de consulta de CEP aberta para qualquer desenvolvedor; (c) um app de e-commerce próprio com 40 telas que combinam produto, avaliações, vendedor e frete de formas diferentes, e que mudam toda semana.
- *Gabarito:* (a) gRPC: tipos rígidos, mensagens pequenas; paga a camada de tradução se um dia o navegador precisar, e a dificuldade de ler o binário. (b) REST: todo mundo sabe usar, cache do HTTP ajuda muito numa consulta que se repete; paga, no máximo, algum excesso de dados. (c) GraphQL pode valer (muitas telas variadas, time que controla os apps); paga limites de consulta, N+1, monitoramento da lista de erros e menos cache do HTTP. Antes, vale medir se o degrau do REST não basta.
- *Erro típico:* GraphQL para (b) "porque é flexível". Para quem você não conhece, flexibilidade no cliente é custo imprevisível no seu servidor.

**P12 · O6 · decidir · → §5, A4**
Uma startup com 2 telas no app e 300 usuários quer adotar GraphQL "para não ter de refazer depois". O que você recomenda?
- *Gabarito:* começar com REST bem feito e medir. Com 2 telas, um endpoint sob medida para cada uma resolve a falta de dados com nada novo para operar. Trocar quando houver um problema medido (muitas telas variadas que mudam, viagens demais no celular).
- *Erro típico:* aceitar o "para não refazer depois". É o construir para uma carga imaginada da aula 0.5: paga ferramentas, aprendizado e monitoramento sem problema que os justifique.

**P13 · O6 · refutar · → §7**
"As empresas grandes usam gRPC entre os serviços, então o nosso sistema de 3 serviços deve usar também." Responda.
- *Gabarito:* "as empresas grandes usam" não é um problema medido. A pergunta é: as chamadas entre os 3 serviços são lentas ou volumosas a ponto de o REST atrapalhar? Se não, gRPC traz ferramentas, aprendizado e um segundo jeito de monitorar sem ganho que pague.
- *Erro típico:* concordar porque "gRPC é mais rápido". Mais rápido que o necessário não é ganho; o custo de operar é real.

**P14 · O6 · decidir · → A3, §9**
Você revisa um servidor GraphQL que a IA escreveu. O esquema permite `usuario { seguidores { seguidores { seguidores { posts { comentarios } } } } }` sem nenhum limite. O que você exige antes de publicar?
- *Gabarito:* limite de profundidade (recusar consultas tão aninhadas), limite de custo calculado antes de executar, tamanho obrigatório em toda lista (como `first` de 1 a 100 no GitHub) e, se o time controla os apps, aceitar só consultas registradas. E conferir se os relacionados são buscados em lote, não um por item.
- *Erro típico:* "basta um tempo máximo de execução". O tempo máximo corta a consulta quando o banco já sofreu; o limite de custo recusa antes.

**P15 · O2 · diferenciar · → §3, §2**
Por que o cache do HTTP ajuda menos no GraphQL do que no REST?
- *Gabarito:* no REST, cada recurso tem o seu endereço e o GET pode ser guardado por endereço (aula 1.6). No GraphQL, os pedidos vão todos para o mesmo endereço, em geral por POST, com a consulta no corpo; o cache do HTTP não distingue uma consulta da outra.
- *Erro típico:* "GraphQL não tem cache". Tem, mas precisa ser feito de outro jeito (no cliente ou no servidor), não de graça pelo HTTP.

**P16 · O6 · interpretar · → §9, A2, A3**
Você pediu à IA o servidor GraphQL da tela de perfil. No registro de um teste com 50 posts, aparecem 51 consultas ao banco, e a consulta `usuario { seguidores { seguidores { seguidores { posts } } } }` é aceita sem erro. O que os dois sinais dizem, e o que você pede para ela corrigir?
- *Gabarito:* 51 consultas para 50 posts é o N+1: uma para os posts e uma por post para as curtidas; peça a junção em lote (DataLoader), que faz duas consultas qualquer que seja o número de posts. A consulta aninhada aceita mostra que não há limite de profundidade nem de custo; peça os limites de profundidade e de custo, tamanho em toda lista e, se o time controla os apps, consultas permitidas.
- *Erro típico:* achar que 51 consultas é normal "porque são 50 posts". O número de consultas não deveria crescer com a lista.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P2 |
| O2 | P3, P4, P15 |
| O3 | P5, P6 |
| O4 | P7, P8 |
| O5 | P9, P10 |
| O6 | P11, P12, P13, P14, P16 |

| Tipo | Perguntas |
|---|---|
| explicar | P1, P4 |
| calcular | P5, P6 |
| achar | P7 |
| diferenciar | P3, P15 |
| decidir | P11, P12, P14 |
| refutar | P2, P13 |
| interpretar | P8, P9, P10, P16 |

Teste da aula (no roteiro): T1 ≈ P12 (§5, A4); T2 ≈ P4 (§4); T3 ≈ P9 (§3, A1).

## Conferência nos dois sentidos

- Toda pergunta aponta uma seção que existe e ensina aquilo. O N+1 era citado com ponteiro para o módulo 3 (posterior): agora A2 o ensina, apoiado na aula 1.7 §8. A cascata (P8) usa A4 e a aula 1.7 §3 e §6. P12 cita a aula 0.5 só no erro típico. P15 usa o cache do HTTP da aula 1.6.
- Todo objetivo tem pergunta (tabela acima).
- Todo item do mapa tem seção.
- Exercícios: o fechamento do módulo pede códigos 404/409/422 (aula 2.2 §4), cursor e teto (2.3, A2 da 2.3), mudança aditiva (2.4, A2 da 2.4) e OpenAPI (2.1, A2 da 2.1): todos ensinados antes.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; 6 objetivos; 15 perguntas. Lacunas: a aula não mostrava uma consulta GraphQL, uma resposta com `errors` nem um `.proto`; o N+1 era cobrado na lista de erros da IA com ponteiro para o módulo 3; "problema medido" não dizia como medir; e os limites de GraphQL eram citados sem dizer quais. Fechadas com A1–A4; glossário ganhou "N+1" e "consultas permitidas". Narração sem mudança (904 palavras). Nenhum erro de precisão no conteúdo existente.
- Lacunas que ficaram: HTTP/2 em detalhe e fluxos do gRPC (o módulo 1 só apresenta HTTP/2 e HTTP/3 de passagem); cache no cliente GraphQL; nenhuma pergunta os cobra.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 4 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§9) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A2, A3 e A4); os ponteiros §9 continuam valendo; nova P16 (interpretar a saída da IA, → §9, A2, A3).
