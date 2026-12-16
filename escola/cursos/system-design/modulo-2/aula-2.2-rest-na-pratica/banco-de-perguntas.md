# Banco de perguntas — Aula 2.2 — REST na prática

> Documentação interna do curso (procedimento: skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Nenhuma pergunta aponta para aula posterior.

## Mapa do assunto

### Conceitos
- REST: estilo de arquitetura (Fielding, 2000) baseado em recursos com endereço → §2
- Recurso, coleção (`/posts`) e item (`/posts/42`); recurso aninhado (`/usuarios/7/seguidores`) → §2, A1
- Endereço com substantivos, nunca verbos → §2
- Método diz a ação: GET, POST, PUT, PATCH, DELETE → §3 · aula 1.6 §2
- Seguro × idempotente → §3, A2
- Código de status por família; 200, 201 (+ endereço do novo), 204, 400, 401, 403, 404, 409, 422, 500 → §4 · aula 1.6 §3
- Ação que não cabe em recurso vira recurso (repost, pagamento, cancelamento) → §5, A1
- HATEOAS e "link em vez de aninhar tudo" → §6
- Autorização por objeto (conferir o dono a cada pedido) → §8, A3
- Autenticação × autorização → A3, Glossário

### Números e contas
- Repetições: N POSTs iguais → N itens; N PUTs/DELETEs iguais → mesmo estado de 1 → §3, A2
- PATCH "somar 1" repetido N vezes → soma N; PATCH "definir X" → mesmo estado → A2
- Tela com K recursos separados → K idas e voltas → §5 · aula 1.7

### Como fazer
- Do caso de uso à tabela de endpoints em 7 passos (ações → substantivos → endereços → método → ação vira recurso → status → dono) → A1, Exercício
- Revisar uma tabela de endpoints com 4 perguntas (substantivos, método × efeito, status, dono) → Exercício, §8
- Conferir o dono: quem pede da credencial; busca filtrada pelo dono; 401/403/404 → A3 · aula 1.4 §3

### Julgamento
- 409 × 422 × 400: muitas APIs usam 400 para tudo; o que importa é coerência + código de erro fixo → §4
- DELETE × POST de cancelamento: depende de guardar o histórico → A1
- Aninhar tudo × devolver link: resposta menor × mais uma ida e volta → §6
- 403 × 404 para item de outra pessoa: defensáveis, escolher um e ser coerente → A3
- Seguir como PUT idempotente → §3

### Crenças erradas
- "Endereço é segredo; com códigos aleatórios ninguém acha o pedido dos outros" — refutada por: endereços vazam em histórico, print e registro; a troca 1001 → 1002 → §8, A3
- "Responder 200 com a palavra erro no corpo é suficiente" — refutada por: cliente não sabe se corrige ou repete, monitoramento não conta a falha → §4 · aula 1.6
- "POST serve para tudo" — refutada por: POST não é idempotente; repetir cria duplicado → §3, §8
- "PATCH é idempotente como o PUT" — refutada por: PATCH "some 1 à contagem" repetido soma duas vezes → A2
- "Toda API que se diz REST segue o REST completo" — refutada por: quase nenhuma aplica HATEOAS → §6
- "Erro de regra de negócio é 500" — refutada por: o servidor não falhou; é 409/422 (ou 400) → §4

### Casos reais
- Cartões de endpoint dos casos de entrevista: encurtador, ingressos, arquivos → §2
- OWASP API Security Top 10, edição 2023, API1 (autorização por objeto) → A3
- Clone de Twitter do curso (seguir como PUT) → §3

### Ligações
- Vem de: aula 1.4 §3 (quem pediu vem da credencial), aula 1.6 §2–§3 (métodos, idempotência, status), aula 2.1 (contrato, código de erro fixo)
- Vai para: 2.3 (listas), 2.5 (várias idas e voltas → alternativas), 4.1 (autorização), 7.5 (idempotência de negócio)
- Confunde-se com: seguro × idempotente; autenticação × autorização; 401 × 403; 409 × 422 → A2, A3, §4

## Objetivos

Ao final, o aluno consegue:
- **O1** modelar um caso de uso como recursos com endereços de substantivos, inclusive a ação que vira recurso (§2, §5, A1);
- **O2** escolher o método pelo efeito e explicar seguro × idempotente, com a consequência de repetir um pedido (§3, A2);
- **O3** escolher o status que diz ao cliente o que fazer, inclusive 409 × 422, e criticar o "200 com erro" (§4);
- **O4** interpretar uma troca de pedido e resposta REST (método, endereço, status, código de erro) (§3, §4, A1);
- **O5** decidir entre aninhar e devolver link, e entre DELETE e um recurso de cancelamento (§6, A1);
- **O6** encontrar e corrigir uma rota sem autorização por objeto, explicando por que identificador aleatório não basta (§8, A3).

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números e casos das perguntas são diferentes dos exemplos da aula.

**P1 · O1 · decidir · → §2, A1**
Um app de biblioteca precisa: listar livros, ver um livro, emprestar um livro, devolver, ver os empréstimos de quem está logado. Escreva método + endereço de cada ação.
- *Gabarito:* `GET /livros`; `GET /livros/{id}`; `POST /emprestimos` (corpo: o livro); devolver: `DELETE /emprestimos/{id}` ou, para guardar o histórico, `POST /emprestimos/{id}/devolucao` (ou `PATCH /emprestimos/{id}` marcando a devolução); `GET /emprestimos` (o "meus" vem da credencial). Recursos: livros e empréstimos, substantivos.
- *Erro típico:* `POST /emprestarLivro` e `POST /devolverLivro`: verbos no endereço. A ação é dita pelo método; "emprestar" vira o recurso "empréstimo".

**P2 · O1 · refutar · → §2**
Um colega defende: "`POST /enviarMensagem` é mais claro que `POST /mensagens`; quem lê já entende a ação." Responda.
- *Gabarito:* no REST o endereço nomeia coisas e o método diz a ação: `POST /mensagens` já lê como "criar mensagem". Com verbos no endereço, cada ação ganha um nome inventado (`enviarMensagem`, `apagarMensagem`, `editarMensagem`), e quem chega precisa do manual; com substantivos, `GET`, `DELETE` e `PATCH` em `/mensagens/{id}` saem sem pensar.
- *Erro típico:* aceitar porque "funciona". Funciona, mas foge do estilo que deixa a API previsível sem manual, que é o ponto da aula.

**P3 · O2 · explicar · → §3**
Explique por que "seguir alguém" pode ser um PUT em `/usuarios/7/seguindo/9`, e o que muda se a rede cair e o app repetir o pedido.
- *Gabarito:* PUT é idempotente: o efeito de "o 7 segue o 9" é o mesmo feito uma ou três vezes. Se o app repetir porque não recebeu a resposta, continua havendo um seguidor só. Com POST numa coleção de "seguidas", a repetição poderia criar duas linhas.
- *Erro típico:* "PUT é para atualizar, então não serve para seguir". PUT é "deixe este recurso neste estado"; seguir é exatamente isso.

**P4 · O2 · calcular · → §3, A2**
O app repete cada pedido abaixo 3 vezes por causa de uma rede ruim (todos chegam). Qual o estado final? (a) `POST /comentarios` com o texto "boa!"; (b) `PUT /posts/8` com o texto "v2"; (c) `DELETE /posts/8`; (d) `PATCH /posts/8` com "some 1 às visualizações", partindo de 10.
- *Gabarito:* (a) **3 comentários** iguais; (b) post 8 com texto "v2", igual a uma vez; (c) post 8 apagado (a 2ª e a 3ª respostas podem ser 404, o estado é o mesmo); (d) **13** visualizações: esse PATCH não é idempotente.
- *Erro típico:* responder 11 em (d) por achar que PATCH é idempotente como PUT. Depende do que o PATCH faz.

**P5 · O2 · diferenciar · → §3, A2**
Qual a diferença entre um método seguro e um idempotente? Dê um método que é os dois e um que é só idempotente.
- *Gabarito:* seguro não muda nada no servidor; idempotente pode mudar, mas repetir tem o mesmo efeito que fazer uma vez. GET é os dois. PUT e DELETE são só idempotentes: mudam o servidor, mas repetir não muda mais.
- *Erro típico:* "seguro = idempotente". Todo seguro é idempotente, mas o DELETE é idempotente e apaga coisas.

**P6 · O2 · diferenciar · → A2**
O post tem `texto` e `idioma`. Você manda `{"texto": "oi"}` uma vez com PUT e uma vez com PATCH. O que acontece com `idioma` em cada caso?
- *Gabarito:* PUT substitui o recurso inteiro: o `idioma` deixa de existir ou volta ao padrão. PATCH muda só os campos enviados: o `idioma` fica como estava.
- *Erro típico:* "os dois só mudam o texto". Esse é o efeito do PATCH; o PUT manda o recurso inteiro.

**P7 · O3 · decidir · → §4**
Para cada caso, escolha o status e diga o que o cliente faz: (a) cupom de desconto já usado por esta conta; (b) o corpo do pedido não é JSON válido; (c) quantidade pedida = −2; (d) o banco de dados caiu no meio do pedido.
- *Gabarito:* (a) **409**, conflita com o estado atual: mostrar "cupom já usado"; (b) **400**, malformado: corrigir o pedido (é bug do cliente); (c) **422** (formato certo, regra recusa) ou 400 se a API usa 400 para os dois, sempre com código de erro fixo: corrigir o valor; (d) **500** (ou outro 5xx): pode tentar de novo mais tarde.
- *Erro típico:* devolver 500 para (a) e (c) porque "deu erro". O servidor não falhou; o pedido é que não pode ser atendido.

**P8 · O3 · refutar · → §4 · aula 1.6 §3**
"A gente devolve sempre 200 e põe `\"sucesso\": false` no corpo; é mais simples para o app." Refute com as três consequências da aula.
- *Gabarito:* (1) o cliente não sabe pelo status se deve corrigir o pedido (4xx) ou tentar de novo (5xx); (2) qualquer intermediário e o próprio app tratam a resposta como sucesso; (3) o monitoramento não conta essas falhas como erros seus, então um problema real fica invisível.
- *Erro típico:* responder "é questão de gosto". É contrato: o status é a parte da resposta que todo cliente e toda ferramenta leem.

**P9 · O4 · interpretar · → §4, A1**
Leia a troca e diga o que aconteceu e o que o app deve fazer em seguida:
```
POST /reservas
{"quadra": 3, "inicio": "2026-12-20T18:00"}

HTTP/1.1 409 Conflict
{"codigo": "horario_ocupado", "mensagem": "Esse horário já foi reservado."}
```
- *Gabarito:* o pedido estava bem formado, mas conflita com o estado atual: alguém já reservou a quadra 3 às 18h. O app lê `codigo` = `horario_ocupado` e oferece outros horários (pode buscar `GET /quadras/3/horarios`). Não adianta repetir o mesmo pedido.
- *Erro típico:* "erro do servidor, tentar de novo". 409 é da família 4xx: repetir igual dá o mesmo conflito.

**P10 · O4 · interpretar · → §4 · aula 1.6 §3**
Depois de `POST /posts`, a resposta é `201 Created` com o cabeçalho `Location: /posts/913`. O que o app sabe agora, e o que ele faz para mostrar o post criado?
- *Gabarito:* o post foi criado e o endereço dele é `/posts/913`. Para mostrá-lo, o app usa o corpo da resposta, se vier, ou faz `GET /posts/913`.
- *Erro típico:* fazer `GET /posts` e procurar o último da lista. O 201 já diz o endereço; a lista pode ter mudado e a ordem pode não ser a esperada.

**P11 · O5 · decidir · → §6**
A tela de um curso mostra só o título e a contagem de aulas; a tela da aula mostra o conteúdo. A API hoje devolve o curso com as 120 aulas inteiras dentro. O que você muda, e o que perde?
- *Gabarito:* devolver o curso com a contagem e um link para as aulas (`/cursos/{id}/aulas`); a tela da aula busca só a aula. A resposta fica pequena e cada tela busca o que precisa. O custo: quem precisar das aulas faz mais uma ida e volta.
- *Erro típico:* tratar "nunca aninhe" como lei. É escolha: se toda tela usa o curso com as aulas, aninhar pode valer.

**P12 · O5 · decidir · → A1**
No app de reservas, o clube decide que precisa saber quantas reservas foram canceladas por mês. "Cancelar" deve ser `DELETE /reservas/{id}` ou `POST /reservas/{id}/cancelamento`? Por quê?
- *Gabarito:* `POST /reservas/{id}/cancelamento`: o cancelamento vira um recurso guardado, com data e quem cancelou, e o relatório consegue contá-los. O DELETE faz a reserva deixar de existir, e a informação some.
- *Erro típico:* "DELETE, porque cancelar é apagar". Na linguagem do usuário parece, mas a necessidade de histórico muda o desenho.

**P13 · O6 · achar · → §8, A3**
Você revisa estas rotas de um app de consultas médicas: `GET /consultas` (lista as do logado), `GET /consultas/{id}`, `GET /consultas/{id}/receita.pdf`, `DELETE /consultas/{id}`. Em quais você precisa encontrar a conferência do dono, e o que procura no código?
- *Gabarito:* em todas as que recebem `{id}`: ver, baixar a receita e apagar. No código, procure se a busca filtra pelo dono vindo da credencial (algo como `WHERE id = ? AND paciente_id = <pessoa da credencial>`), e não só pelo `id`. A lista também precisa filtrar pelo logado, nunca por um número enviado pelo cliente.
- *Erro típico:* conferir só o `GET /consultas/{id}` e esquecer o PDF ou o DELETE. Basta uma rota esquecida.

**P14 · O6 · refutar · → §8, A3**
"Nossos identificadores de pedido são códigos aleatórios de 32 caracteres; ninguém adivinha, então não precisamos conferir o dono." Responda.
- *Gabarito:* dificultar adivinhar não é proteger: endereços vazam em histórico do navegador, prints, registros e links compartilhados. Quem tiver o endereço abre o pedido. A proteção é o servidor conferir, a cada pedido, se o item é de quem está logado.
- *Erro típico:* "aleatório resolve, só número sequencial é problema". O aleatório só tira o atalho de trocar 1001 por 1002.

**P15 · O6 · decidir · → A3**
Uma pessoa logada pede `GET /pedidos/5521`, que é de outra pessoa. Outra pessoa, sem credencial, pede o mesmo endereço. Que status cada uma recebe, e qual cuidado vale para os dois casos?
- *Gabarito:* sem credencial: **401**. Logada, item de outra pessoa: **403** ou **404** (o 404 não confirma que o pedido existe); os dois são defensáveis. Cuidado: escolher um e ser coerente em todas as rotas, e nunca devolver o conteúdo.
- *Erro típico:* 401 para a pessoa logada. 401 é "não sei quem você é"; aqui o servidor sabe.

**P16 · O6 · interpretar · → §8, A3**
A IA escreveu a rota de "ver pedido" assim: busca o pedido pelo número; se não achar, responde 404; se achar, confere se o `usuario_id` do corpo do pedido é igual ao dono, e responde 403 se não for. O que está certo e o que está errado nesse trecho?
- *Gabarito:* a ideia de conferir o dono está certa, mas de dois jeitos errados. Quem pede vem do corpo, que o cliente escreve; tem que vir da credencial verificada (regra um). E a busca deveria já filtrar pelo dono (regra dois): buscar primeiro e responder 404 para um número e 403 para outro também conta a quem testa números quais pedidos existem.
- *Erro típico:* aprovar porque "tem conferência de dono". Conferir contra um dado que o cliente manda é o mesmo que não conferir.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P2 |
| O2 | P3, P4, P5, P6 |
| O3 | P7, P8 |
| O4 | P9, P10 |
| O5 | P11, P12 |
| O6 | P13, P14, P15, P16 |

| Tipo | Perguntas |
|---|---|
| explicar | P3 |
| calcular | P4 |
| achar | P13 |
| diferenciar | P5, P6 |
| decidir | P1, P7, P11, P12, P15 |
| refutar | P2, P8, P14 |
| interpretar | P9, P10, P16 |

Teste da aula (no roteiro): T1 ≈ P7 (§4); T2 ≈ P3 (§3, A2); T3 ≈ P14 (§8, A3).

## Conferência nos dois sentidos

- Toda pergunta aponta uma seção que existe e ensina aquilo: P4 (d), P6 e P12 só passaram a ter onde se apoiar com A1–A2; P13 e P15 com A3 (antes, a aula dizia "confira o dono" sem dizer como, e o 401 × 403 × 404 estava só no teste da 1.6).
- Todo objetivo tem pergunta (tabela acima); o tipo "explicar" tem uma só porque a aula é de aplicação.
- Todo item do mapa tem seção.
- Exercício: o "como fazer" (do caso à tabela, com a pergunta do dono) agora tem exemplo resolvido em A1; o enunciado dizia "três perguntas" e listava quatro (corrigido).

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; 6 objetivos; 15 perguntas. Lacunas: faltava um exemplo resolvido do caso à tabela de endpoints (o exercício pedia sem mostrar); PUT × PATCH e a não idempotência do PATCH; e o "como" da autorização por objeto. Fechadas com A1, A2 e A3; glossário ganhou "autenticação × autorização" e "OWASP". Precisões: 409 descrito como "conflita com o estado atual" (era "bate com", que em português pode ler como "coincide"); o exercício dizia três perguntas de revisão e listava quatro. Narração 953 → 953 palavras.
- Lacunas que ficaram: idempotência de negócio (o botão pagar) é da aula 7.5; autorização em profundidade (papéis, permissões) é da 4.1; nenhuma pergunta cobra esses dois.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 1 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§8) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A2 e A3); os ponteiros §8 continuam valendo; nova P16 (interpretar a saída da IA, → §8, A3).
