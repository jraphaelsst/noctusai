# Banco de perguntas — Aula 1.6 — HTTP: ler uma requisição e uma resposta

> Documentação interna (procedimento: skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Nada aqui aponta para aula posterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

### Conceitos
- HTTP como pedido e resposta; requisição = método + caminho + cabeçalhos + corpo → §1, §2
- métodos GET, POST, PUT, PATCH, DELETE → §2
- método seguro (não muda nada) e idempotente (repetir deixa o mesmo estado; a resposta pode mudar) → §2
- resposta = status + cabeçalhos + corpo; famílias 2xx, 3xx, 4xx, 5xx → §3
- códigos que mudam o desenho: 201 + `Location`, 301 × 302 (307/308), 101, resposta em fluxo, 413/408/504 → §3, §4
- cache HTTP: validade (`max-age`), revalidação (`ETag`, `If-None-Match`, 304) → §5, A4
- `no-cache` × `no-store` × `private` × `public`; `Last-Modified` → §6, A4
- sem estado (*stateless*) → §6
- HTTP/1.1 em texto × HTTP/2 e /3 em binário, mesmas partes → A2

### Números e contas
- o primeiro dígito do status diz a família → §3
- `max-age=N`: N segundos sem perguntar; pedidos que chegam ao servidor por janela → A4
- `Retry-After: N` e espera crescente (1 s, 2 s, 4 s…) → A5
- cache compartilhado com `max-age` alto: por quanto tempo o dado errado circula → §6

### Como fazer
- abrir a aba Rede, ler status, método, tamanho, `(memory cache)`/`(disk cache)` × 304, e os cabeçalhos → A1, Exercício
- conferir o `Cache-Control` de uma página com dado pessoal → §6, A4, Exercício
- montar a tabela de rotas com status de sucesso e de erro → §9

### Julgamento
- 4xx: corrigir o pedido, não repetir igual; exceção 429 → §3, A5
- 5xx: pode tentar de novo, com calma; num POST, o "não sei" → §3, A5; aula 1.4 §5
- 301 × 302 no encurtador: controle (contar, expirar, derrubar) vence → §4
- arquivo grande não atravessa o seu servidor (413/408/504) → §4
- 403 × 404 para objeto de outra pessoa: as duas defensáveis, coerência obrigatória → A3
- dado pessoal: `private` ou `no-store` → §6, A4
- credencial no cabeçalho, nunca no endereço → §9

### Crenças erradas
- "GET busca e POST envia, é só isso" — refutada por: GET não muda nada, pode repetir e ir para cache; POST repetido pode duplicar → §7
- "idempotente = a mesma resposta" — refutada por: o segundo DELETE recebe "não existe", e o estado é o mesmo → §2
- "erro é erro, tente de novo" — refutada por: 4xx repetido falha igual; só o 429 pede espera → §3, A5
- "301 é melhor porque é mais rápido" — refutada por: o encurtador perde a contagem e o controle → §4
- "`no-cache` quer dizer não guardar" — refutada por: `no-cache` guarda e revalida; quem não guarda é o `no-store` → A4
- "200 com `{erro}` no corpo está ok" — refutada por: quem chama e o monitoramento contam como sucesso → §9
- "cache é só desempenho, não tem risco" — refutada por: a Steam, 2015, servindo páginas de conta de outras pessoas → §6
- "o 504 vem do meu servidor" — refutada por: o 504 é do intermediário que esperou e desistiu → §4

### Casos reais
- API de lista de vídeos de um canal (forma genérica, domínio de exemplo) → §1–§3
- encurtador de links com 302 → §4
- WebSocket com 101 → §4
- Steam, Natal de 2015: cache compartilhado servindo páginas de conta de outros usuários → §6

### Ligações
- vem da 1.5: o HTTP roda por cima de TCP/TLS (ou QUIC) → aula 1.5 §4
- vem da 1.4: quem pediu vem da credencial; os três resultados (certo, erro, não sei) → aula 1.4 §3, §5
- vem da 1.1: cache = cópia que pode ficar velha → aula 1.1 §4, §7
- vai para a 1.7 (custo de cada ida e volta), o módulo 2 (desenho de API REST) e a 7.5 (repetição segura de POST) — citados, nunca cobrados aqui
- confunde-se com: 401 × 403; `no-cache` × `no-store`; 304 × "veio do cache"

## Objetivos

Ao final, o aluno consegue:

- **O1** encontrar, numa requisição e numa resposta reais (texto ou aba Rede), método, caminho, cabeçalhos, corpo e status (→ §2, §3, A1, A2).
- **O2** explicar os métodos principais e as propriedades seguro e idempotente (→ §2, §7).
- **O3** diferenciar as famílias de status e 401 × 403 × 404 (→ §3, A3).
- **O4** decidir se um pedido que falhou deve ser repetido, e como (→ §3, A5; aula 1.4 §5).
- **O5** decidir entre 301 e 302 e explicar o que 101, 413, 408 e 504 dizem sobre o desenho (→ §4).
- **O6** explicar e calcular o efeito do cache HTTP (validade, revalidação com 304) e escolher o cabeçalho certo para dado pessoal (→ §5, §6, A4).
- **O7** explicar o que "sem estado" ganha e o que cobra (→ §6).
- **O8** criticar uma tabela de rotas ou um código gerado por IA nos três erros típicos (→ §9).

## Banco de perguntas

**P1 · O1 · achar · → §2, §3, A2**
Separe as partes desta troca e diga o que cada uma informa:
```
PATCH /enderecos/58 HTTP/1.1
Host: api.exemplo.com
Content-Type: application/json
Authorization: Bearer …

{"cep": "01310-100"}

HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
```
- *Gabarito:* requisição: método `PATCH` (mudar uma parte), caminho `/enderecos/58`, cabeçalhos (`Host`, `Content-Type` dizendo que o corpo é JSON, `Authorization` com a credencial), corpo `{"cep": …}`. Resposta: status `200` (deu certo), cabeçalhos `Content-Type` e `Cache-Control: no-store` (ninguém guarda: é dado pessoal).
- *Erro típico:* chamar `Authorization` de "corpo" porque leva dados. Cabeçalho é informação sobre o pedido; corpo é o dado que vai junto.

**P2 · O1 · achar · → A1**
Na aba Rede, você vê três linhas para `/logo.png`: uma com status `200` e tamanho `48 kB`, outra com `200` e `(memory cache)`, outra com `304` e `310 B`. O que aconteceu em cada uma?
- *Gabarito:* 1ª: baixou a imagem inteira do servidor. 2ª: veio do cache dentro do prazo e **nem saiu do aparelho**. 3ª: o prazo tinha vencido, o navegador **perguntou** ("ainda é esta versão?") e o servidor respondeu "não mudou", sem corpo.
- *Erro típico:* achar que o 304 "veio do cache sem rede". Ele foi até o servidor; só não trouxe o corpo.

**P3 · O2 · explicar · → §2**
Explique por que `DELETE /comentarios/77` é idempotente, mesmo que a primeira chamada responda `200` e a segunda responda `404`.
- *Gabarito:* idempotência é sobre o **estado** do servidor: depois de uma ou de duas chamadas, o comentário 77 não existe. A resposta pode mudar; o estado final, não.
- *Erro típico:* "não é idempotente porque as respostas são diferentes". Confunde resposta com estado.

**P4 · O2 · diferenciar · → §2, §7**
Diferencie GET e POST nas três perguntas do quadro (muda o servidor? pode repetir? pode ir para o cache?) e dê um exemplo de cada num app de delivery.
- *Gabarito:* GET: não muda nada, pode repetir, pode ir para o cache. Ex.: `GET /restaurantes?bairro=centro`. POST: muda o estado, repetir pode duplicar, em geral não vai para cache. Ex.: `POST /pedidos`.
- *Erro típico:* "GET busca e POST envia". Correto e insuficiente: não diz o que pode ser repetido nem guardado.

**P5 · O3 · diferenciar · → §3, A3**
Para cada situação, qual status? (a) a credencial venceu; (b) a pessoa é cliente, mas tenta abrir o painel de administração; (c) o produto 4.410 foi apagado ontem; (d) o corpo veio com JSON quebrado.
- *Gabarito:* (a) **401** (não sei quem você é: credencial inválida ou vencida); (b) **403** (sei quem é, não pode); (c) **404**; (d) **400** (pedido mal formado).
- *Erro típico:* 403 para a credencial vencida. Credencial vencida não identifica ninguém: é 401, e o cliente deve se identificar de novo.

**P6 · O3 · decidir · → A3**
A pessoa A, logada, chama `GET /faturas/3301`, que é da pessoa B. Sua colega quer responder 403 e você, 404. Decidam, dizendo o que cada escolha ganha, e o que não pode acontecer em nenhuma das duas.
- *Gabarito:* 403 é a resposta literal ("existe, não é seu"); 404 esconde de quem está fuçando que a fatura 3301 existe. As duas são defensáveis; escolham uma e usem em todas as rotas parecidas. O que não pode: devolver a fatura (200), ou responder diferente em rotas parecidas, o que vira pista para quem testa números em sequência.
- *Erro típico:* responder 401. A pessoa está identificada; o problema é a permissão sobre aquele objeto.

**P7 · O4 · decidir · → §3, A5; aula 1.4 §5**
Seu app recebeu, em momentos diferentes: (a) `429` com `Retry-After: 20` num GET; (b) `400` num POST; (c) tempo esgotado, sem resposta, num `POST /transferencias`; (d) `503` num GET. O que o app faz em cada caso?
- *Gabarito:* (a) espera 20 s e repete. (b) não repete igual: o pedido está errado; corrige ou mostra o erro. (c) cuidado: é o "não sei"; a transferência pode ter sido feita, e repetir pode duplicar. Consulte o estado antes ou use um mecanismo de repetição segura (aula própria no módulo 7). (d) pode repetir, com espera crescente (1 s, 2 s, 4 s…) e um limite de tentativas.
- *Erro típico:* repetir tudo na hora, em laço. O 400 falha igual para sempre, e mil clientes repetindo juntos derrubam o servidor que estava voltando.

**P8 · O4 · calcular · → A5**
Um cliente usa espera crescente que dobra a cada tentativa, começando em 0,5 s, e desiste depois da 5ª tentativa (a original + 4 repetições). Quanto tempo ele espera, no total, entre a primeira e a última tentativa? (valores de exemplo)
- *Gabarito:* esperas de 0,5 + 1 + 2 + 4 = **7,5 s** (quatro esperas entre cinco tentativas).
- *Erro típico:* somar cinco esperas (0,5 + 1 + 2 + 4 + 8 = 15,5 s). Há uma espera a menos que o número de tentativas.

**P9 · O5 · decidir · → §4**
Você vai mudar o site da empresa de `empresa-antiga.exemplo` para `empresa.exemplo`, para sempre. E, separadamente, criar links curtos de campanha que você quer contar e desligar no fim do mês. Que redirecionamento usa em cada caso?
- *Gabarito:* mudança definitiva de domínio: **301** (o navegador pode guardar e ir direto ao novo). Links de campanha: **302**, para cada clique passar pelo seu servidor e você contar, expirar ou derrubar o link. Se o pedido original não é GET e o método precisa ser mantido, 308 (permanente) ou 307 (temporário).
- *Erro típico:* 301 nos links de campanha "porque é mais rápido". O navegador para de perguntar, e você perde a contagem e o poder de desligar.

**P10 · O5 · interpretar · → §4**
No upload de um vídeo de 6 GB, os registros mostram: o balanceador devolveu `504` depois de 60 s; o servidor da aplicação não registrou erro nenhum. O que isso diz, e qual é a mudança de desenho?
- *Gabarito:* o 504 é do intermediário: o balanceador esperou o servidor de trás e desistiu. O servidor não "errou", estava ocupado recebendo. Os códigos de arquivo grande (413, 408, 504) dizem a mesma coisa: arquivo enorme não deve atravessar o seu servidor. Basta dizer isso; para onde o envio vai (direto a um armazenamento de arquivos) é aula futura e não é cobrado aqui.
- *Erro típico:* "aumentar o tempo limite do balanceador para 10 minutos". Trata o sintoma e prende o servidor durante todo o envio.

**P11 · O6 · calcular · → §5, A4**
A lista de categorias de uma loja responde com `Cache-Control: max-age=120` e `ETag`. Uma pessoa deixa a página aberta e o app pede a lista a cada 30 s, durante 10 minutos. Quantos pedidos chegam ao servidor, e quantos deles devem voltar com o corpo inteiro se a lista não mudou? (valores de exemplo)
- *Gabarito:* 10 min = 600 s; com validade de 120 s, só um pedido a cada 2 minutos sai do aparelho: **5 pedidos** ao servidor (o primeiro, aos 0 s, e um a cada 120 s, os outros 15 saem do cache). O primeiro traz o corpo; os outros 4 voltam com **304**, sem corpo. Corpo inteiro: **1**.
- *Erro típico:* 20 pedidos ao servidor (600 ÷ 30). Dentro da validade, o pedido nem sai do aparelho.

**P12 · O6 · refutar · → A4**
Um colega diz: "coloquei `Cache-Control: no-cache` na página de extrato, então nada fica guardado". Responda.
- *Gabarito:* `no-cache` **guarda** e só obriga a perguntar ao servidor antes de usar. Para não guardar em lugar nenhum, o cabeçalho é `no-store`. Para deixar guardar só no aparelho da própria pessoa, `private`.
- *Erro típico:* aceitar pelo nome. O nome engana, e o extrato fica no disco do aparelho e, sem `private`, pode ficar num cache compartilhado.

**P13 · O6 · decidir · → §6, A4**
Três respostas de uma API atrás de uma CDN: (a) a lista pública de produtos; (b) "meus endereços de entrega"; (c) os dados de um cartão salvo. Qual `Cache-Control` vai em cada uma?
- *Gabarito:* (a) `public, max-age=…` (pode ir para a CDN, com prazo curto se o preço muda). (b) `private` (só o aparelho da pessoa guarda; a CDN não). (c) `no-store` (ninguém guarda).
- *Erro típico:* `public` em (b) "para ficar rápido". Foi o que levou páginas de conta de uma pessoa a outra na Steam, em 2015.

**P14 · O7 · explicar · → §6**
Explique por que o HTTP ser sem estado facilita ter 10 servidores iguais atrás de um balanceador, e qual o preço disso em cada requisição.
- *Gabarito:* o servidor não lembra da requisição anterior, então qualquer um dos 10 pode atender qualquer pedido: dá para acrescentar ou tirar servidores sem combinar nada entre eles. O preço: cada requisição precisa repetir quem você é (o cabeçalho de autorização vai em todas).
- *Erro típico:* "sem estado quer dizer que o sistema não guarda dados". O banco guarda; quem não guarda memória entre pedidos é o protocolo, o servidor de aplicação.

**P15 · O8 · interpretar · → §9**
A IA gerou esta tabela de rotas. Aponte os problemas:

| Rota | Sucesso | Erro |
|---|---|---|
| `GET /extrato?token=abc123` | 200 | 200 com `{"erro": "token inválido"}` |
| `GET /minha-conta` | 200, `Cache-Control: public, max-age=600` | 500 |

- *Gabarito:* (1) credencial no endereço: endereços ficam em histórico e registros de servidor; vai no cabeçalho `Authorization`. (2) erro com status 200: quem chama e o monitoramento contam como sucesso; token inválido é **401**. (3) dado pessoal com `public`: a CDN pode servir a conta de uma pessoa a outra por 10 minutos; `private` ou `no-store`.
- *Erro típico:* ver só o problema do cache e deixar passar o token no endereço "porque é HTTPS". A criptografia protege o caminho, mas o endereço fica gravado nas pontas.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P2 |
| O2 | P3, P4 |
| O3 | P5, P6 |
| O4 | P7, P8 |
| O5 | P9, P10 |
| O6 | P11, P12, P13 |
| O7 | P14 |
| O8 | P15 |

| Tipo | Perguntas |
|---|---|
| explicar | P3, P14 |
| calcular | P8, P11 |
| achar | P1, P2 |
| diferenciar | P4, P5 |
| decidir | P6, P7, P9, P13 |
| refutar | P12 |
| interpretar | P10, P15 |

Teste da aula (no roteiro): a pergunta 1 é a forma da P5/P6, a 2 a da P7, a 3 a da P13.

## Conferência nos dois sentidos

- A resposta da pergunta 1 do teste citava o 404 que esconde a existência, que a aula não ensinava: foi para A3. A pergunta 2 citava a repetição de POST sem a regra geral: foi para A5, com ponte para o "não sei" da aula 1.4 §5. O exercício pedia para ler a aba Rede e o `Cache-Control` sem ensinar onde: foi para A1 e A4.
- P8 (espera crescente) e P12 (`no-cache` × `no-store`) dependem de A5 e A4, escritos nesta revisão. P15 "token no endereço mesmo com HTTPS" usa §9 ("endereços ficam gravados em históricos e registros") e a aula 1.5 (TLS protege o caminho).
- Todo objetivo tem pergunta; todo item do mapa tem seção. Nenhum ponteiro para aula posterior; 7.5 e o módulo 2 só aparecem como "próximo passo".

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; "Para aprofundar" A1–A5 (aba Rede; texto × binário; 401 × 403 × 404; os cabeçalhos de cache um por um; repetir ou não); glossário ganha `no-cache`, `Retry-After`, aba Rede e versões do HTTP; teste com ponteiros e as respostas citando as seções; exercício aponta para A1. Precisão corrigida na narração: a abertura dizia que o app manda "um texto"; no HTTP/2 e /3 o pedido viaja em binário, então virou "um pedido parecido com este" (999 → 999 palavras).
- **Lacunas que ficaram:** os nomes das colunas da aba Rede mudam entre navegadores e versões (A1 descreve o Chrome e avisa); conferir na hora de gravar. CORS e cookies (`Set-Cookie`, `HttpOnly`) não são ensinados aqui; ficam para o módulo 4.
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 999 → 1.894 palavras (~5,7 → ~10,8 min).
- 2026-12-15 — checagem de fatos: 1 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §9 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §9 continuam valendo. Sem pergunta nova: o banco já tem uma pergunta de interpretar a saída da IA. Narração 1.894 → 2.048 palavras.
