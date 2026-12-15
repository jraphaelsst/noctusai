# Aula 6.7 — CDN

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~10,8 min de narração (≈ 1.889 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação; por bloco: básico, Da prática e fechamento 797 · Aprofundando 823 · Com a IA 269 |
| Objetivo | Ao final, o aluno sabe o que vai para a borda (arquivos iguais para todo mundo: imagens, scripts, estilos, pedaços de vídeo) e o que não vai (resposta pessoal), controla isso pelos cabeçalhos de cache do HTTP e troca um arquivo mudando o nome dele, não apagando a cópia; marca a página de entrada como no-cache e evita o endereço assinado por pedido, que derrota a borda (nome com a marca do conteúdo para mídia pública; cookie ou token conferido na borda para mídia privada). |
| Pré-requisito | Aula 6.6 (cache) · Aula 1.7 (latência e física) · Aula 1.6 (HTTP) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V20` [45:01–46:30] (CDN na frente do armazenamento de vídeo: primeiro pedido busca na origem, o seguinte sai da borda; trocar só o começo da URL) · RFC 9111 (cache HTTP: `Cache-Control`, `max-age`, `s-maxage`, `private`, `no-store`) · RFC 8246 (`immutable`) · docs públicas de CDN (nome versionado, purga) · página pública do Netflix Open Connect (servidores da Netflix dentro dos provedores e em pontos de troca de tráfego, IXPs) · S3 L04 (G6); insight I1-85 · conta de banda do mapa (flag de 5.5/15.7), refeita por nós como hipótese · E1, vídeo `E1:V20` [45:01] (mídia quente e imutável na CDN; base da armadilha do endereço assinado por pedido) · RFC 9111 §5.2.2.4 (`no-cache`) · docs públicas de CDN (purga em segundos; URL e cookie assinados; chave de cache sem a assinatura) · **Checagem de fatos 2026-12-15:** Netflix Open Connect: aparelhos dentro da rede do provedor e em IXPs: https://openconnect.netflix.com/en/ (lido 2026-12-15) |
| Aplicação de referência | Netflix e YouTube, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; são as perguntas P8, P7 e P13 do banco `banco-de-perguntas.md`, que tem 15 perguntas com gabarito |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 15 perguntas; Para aprofundar A1 (ler os cabeçalhos e saber se veio da borda), A2 (taxa de acerto e banda da origem; quando a CDN não ajuda), A3 (chave de cache); glossário ganha taxa de acerto, chave de cache e `Age`; ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um mapa-múndi em traço simples. A peça **Armazenamento de arquivos** fica num canto, com o rótulo "origem". Uma peça **Cliente** no Brasil pede um vídeo; a linha de **Rede** cruza o oceano, e um relógio ao lado da linha soma "150 ms" (valor de exemplo) a cada ida e volta.

**NARRAÇÃO:**
O vídeo está guardado num armazenamento do outro lado do oceano. Cada pedaço dele que o seu celular pede faz a viagem inteira, de ida e de volta.
E não é só tempo. Quando milhões de pessoas pedem o mesmo vídeo, a origem recebe milhões de pedidos iguais.
Na aula de latência, você viu que distância custa tempo, e nenhum servidor mais rápido muda a velocidade da luz. A saída é outra: **chegar mais perto**.

### 2. A borda (≈ 1 min)

**TELA:** pontos de borda aparecem espalhados pelo mapa, cada um com a variante **CDN** (a pasta do Armazenamento de arquivos, tracejada, porque é cópia). Primeiro pedido em São Paulo: o ponto de borda não tem o arquivo ("miss"), busca na origem, guarda uma cópia e entrega. Segundo pedido, de outra pessoa na mesma cidade: a borda entrega direto ("hit"), e a linha até a origem fica apagada. Por fim, a peça **DNS** aparece entre o Cliente e as bordas, apontando cada Cliente para a borda mais próxima.

**NARRAÇÃO:**
Uma **CDN**, rede de distribuição de conteúdo, é um conjunto de servidores espalhados pelo mundo, perto de quem usa. Cada um desses lugares é chamado de **borda**.
O funcionamento lembra o cache da aula passada. O primeiro pedido de uma cidade chega à borda, que não tem o arquivo. A borda busca na origem, guarda uma cópia e entrega.
O segundo pedido, de outra pessoa ali perto, já encontra a cópia. A viagem cruza a cidade, não o oceano.
Duas coisas melhoram de uma vez. A latência cai, porque o arquivo está perto. E a origem quase não trabalha, porque a maior parte dos pedidos para na borda.
E como o celular acha a borda mais próxima? Em geral, pelo DNS da aula um ponto cinco: o mesmo nome responde com endereços diferentes conforme o lugar de onde vem a pergunta. Outra técnica anuncia o mesmo endereço em vários lugares, e a própria rede leva o pedido ao ponto mais perto.

### 3. O que vai para a borda, e como se controla (≈ 1 min 45 s)

**TELA:** duas colunas. "Vai para a borda": imagens, scripts, estilos, fontes, pedaços de vídeo. "Não vai": "meu carrinho", "meu saldo", "minhas mensagens". Embaixo, um cabeçalho HTTP se escreve: "Cache-Control: public, max-age=31536000, immutable" ao lado de "app.3f9c.js" e "Cache-Control: no-store" ao lado de "/minha-conta". Por fim, o arquivo muda: em vez de apagar a cópia em cada borda, o nome muda para "app.8b21.js" e a página passa a pedir o nome novo. A própria página, "index.html", ganha o cabeçalho "Cache-Control: no-cache" e uma seta curta "confere com a origem a cada visita"; ao lado, a mesma página com "max-age de 1 ano" ganha um ✗ (P14) com o nome "aponta para os nomes velhos por um ano".

**NARRAÇÃO:**
A regra é simples: vai para a borda o que é **igual para todo mundo**. Imagens, os arquivos de código e de estilo do site, fontes, os pedaços de um vídeo.
O que é pessoal fica fora: o seu carrinho, o seu saldo, as suas mensagens.
Quem decide isso não é a CDN, é o seu servidor, pelos **cabeçalhos de cache** do HTTP. É o mesmo contrato da aula passada, escrito na resposta: quem pode guardar e por quanto tempo. Um arquivo público recebe um tempo de validade longo. Uma resposta pessoal é marcada como privada, ou como "não guarde". Se essa marcação falhar, a borda pode entregar a página de uma pessoa para outra.
E como trocar um arquivo que está copiado em centenas de bordas? Muitas CDNs hoje apagam uma cópia em todas as bordas em segundos, com a **purga**. Mas a purga não alcança o cache do navegador de cada pessoa, nem outros caches no caminho. Por isso o jeito comum é **mudar o nome do arquivo** a cada versão, com uma marca no nome. A página nova pede o nome novo, e as cópias antigas expiram sozinhas. Um arquivo com marca no nome nunca muda, e pode ser guardado por um ano.
Só a página que aponta para esses nomes não pode ficar guardada por muito tempo. Ela leva uma marcação que obriga a conferir com a origem a cada visita. Se ela ficar guardada por um ano, o usuário continua pedindo os nomes velhos por um ano.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança: "perto do usuário, origem aliviada" × "cópias espalhadas: as que já estão nos navegadores não voltam · custo por gigabyte · dependência do fornecedor · risco de guardar o que é pessoal".

**NARRAÇÃO:**
A troca: o arquivo fica perto e a origem respira, mas agora existem cópias espalhadas pelo mundo, e as que já estão nos navegadores não voltam. A CDN cobra por volume entregue, você passa a depender de um fornecedor, e uma marcação errada de cache pode vazar o que era pessoal.

### 5. Da prática (≈ 1 min 30 s)

**TELA:** o desenho de um app de vídeo: **Cliente** → peça **Armazenamento de arquivos** com os pedaços do vídeo "1, 2, 3". Uma seta troca o começo do endereço, de "armazenamento.exemplo/…" para "cdn.exemplo/…", e a CDN entra no meio. Depois, uma conta em cartão: "1.700.000 assistindo × 3 Mbps ≈ 5 Tbps" (valores de exemplo, hipótese nossa). Por fim, uma caixa genérica "servidor da empresa de vídeo" desenhada dentro de uma caixa maior "provedor de internet". Depois, duas URLs da mesma foto lado a lado: "foto.jpg?assinatura=a81f…" e "foto.jpg?assinatura=93c2…", cada uma com um "miss" na borda e uma seta até a origem; elas se trocam por "fotos/3f9c….jpg" (o nome é a marca do conteúdo), com "hit".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: num app de vídeo, servir milhões de visualizações direto do armazenamento é caro e não é o uso para o qual ele foi feito. Coloque uma CDN na frente. Muitas vezes, a mudança no código é só trocar o começo do endereço dos arquivos.
E faça a conta da banda, porque é ela que obriga. Com valores de exemplo: um milhão e setecentas mil pessoas assistindo ao mesmo tempo, a três megabits por segundo cada, dão uns cinco terabits por segundo. Nenhuma origem entrega isso sozinha. Espalhado por centenas de bordas, vira possível.
A Netflix leva a ideia ao extremo: coloca os próprios servidores dentro dos provedores de internet e nos pontos de troca de tráfego entre eles, para o vídeo nem sair da rede de quem assiste.
E uma armadilha comum. Para proteger arquivos, muita gente gera um endereço assinado novo a cada pedido. Só que, para a borda, endereço diferente é arquivo diferente: cada pedido vira um "não tenho", e a CDN só repassa tudo para a origem. Para mídia pública, use um nome que é a marca do próprio conteúdo e nunca muda. Para mídia privada, faça a borda conferir um cookie ou um token assinado, e guarde a cópia sem a assinatura na chave.

### 6. Aprofundando (≈ 4 min 40 s)

**TELA:** o título "Aprofundando" entra, com três cartões numerados: "A1 · ler os cabeçalhos de cache", "A2 · a conta da borda", "A3 · a chave de cache".

**NARRAÇÃO:**
Até aqui, o básico. Agora, o como fazer e as contas.
Como ler os cabeçalhos de cache, e saber se a resposta veio da borda. Quanto sobra para a origem. E por que um endereço diferente é, para a borda, um arquivo diferente.

#### A1 — Como ler os cabeçalhos de cache, e como saber se a resposta veio da borda

**TELA:** as ferramentas de desenvolvedor do navegador, aba **Rede** (*Network*). Um clique numa requisição abre "cabeçalhos da resposta" (*Response Headers*), e a linha `Cache-Control: public, max-age=31536000, immutable` se acende. Depois, uma tabela se monta linha a linha:

| Instrução | O que diz | Exemplo de uso |
|---|---|---|
| `public` | qualquer cache pode guardar, inclusive os compartilhados, como a CDN | imagem do produto |
| `private` | só o navegador da própria pessoa pode guardar; a CDN não | página "minha conta", se você aceita que o navegador guarde |
| `no-store` | ninguém guarda, nem o navegador | extrato, dado sensível |
| `no-cache` | pode guardar, mas **precisa conferir com a origem antes de usar** (a pergunta com `ETag` e a resposta `304` da aula 1.6) | `index.html` |
| `max-age=N` | a cópia vale por N segundos (31536000 = um ano) | arquivo com marca no nome |
| `s-maxage=N` | igual ao `max-age`, mas só para os caches compartilhados (a CDN); o navegador ignora | a borda guarda 60 s, o navegador segue o `max-age` |
| `immutable` | o arquivo nunca muda enquanto valer; o navegador nem confere ao recarregar | `app.3f9c.js` |

**NARRAÇÃO:**
O exercício pede que você abra a aba Rede, das ferramentas de desenvolvedor, que você já usou na aula um ponto seis. Clique numa requisição e procure, nos cabeçalhos da resposta, o `Cache-Control`.
Ele é uma lista de instruções separadas por vírgula. As que mais aparecem estão na tela.
`public`: qualquer cache pode guardar, inclusive a CDN. Serve para a imagem do produto.
`private`: só o navegador da própria pessoa pode guardar. A CDN, não.
`no-store`: ninguém guarda, nem o navegador. É para o extrato, o dado sensível.
`no-cache`: pode guardar, mas **precisa conferir com a origem antes de usar**. É a pergunta com a etiqueta de versão e a resposta trezentos e quatro, da aula um ponto seis. É o que vai na página de entrada.
`max-age`: por quantos segundos a cópia vale. Trinta e um milhões e meio de segundos é um ano.
`s-maxage`: igual, mas só para os caches compartilhados, como a CDN. O navegador ignora.
E `immutable`: o arquivo nunca muda enquanto valer. O navegador nem confere ao recarregar.
Um cuidado com o nome: `no-cache` **não** quer dizer "não guarde". Quem diz "não guarde" é o `no-store`.

**TELA:** duas respostas lado a lado. Na primeira, `Age: 0` e `CF-Cache-Status: MISS`, com o rótulo "veio da origem agora". Na segunda, `Age: 37` e `CF-Cache-Status: HIT`, com o rótulo "cópia de 37 s, da borda". Embaixo, o exemplo da CloudFront: `X-Cache: Hit from cloudfront` / `Miss from cloudfront`. Por fim, a coluna "Tamanho" (*Size*) do Chrome mostrando "(disk cache)" e "(memory cache)", e a caixa "Desativar cache" (*Disable cache*) sendo marcada.

**NARRAÇÃO:**
E como saber se a resposta veio de uma cópia guardada na borda? Olhe dois cabeçalhos.
O primeiro é o `Age`, que é padrão do HTTP. Ele diz há quantos segundos aquela cópia saiu da origem. Zero, ou ausente, sugere que veio da origem agora. Trinta e sete diz que você recebeu uma cópia de trinta e sete segundos.
O segundo é o cabeçalho do fornecedor, e cada CDN escolhe o nome. Na Cloudflare, `CF-Cache-Status`, com `HIT` ou `MISS`. Na CloudFront, `X-Cache`. Em outras, procure a palavra "cache" na lista de cabeçalhos.
E lembre que o navegador tem o próprio cache. No Chrome, a coluna Tamanho mostra "*disk cache*" ou "*memory cache*" quando o arquivo nem saiu do aparelho.
Para ver o que a borda faz, marque "Desativar cache" na aba Rede e recarregue.

#### A2 — A conta da borda: taxa de acerto e o que sobra para a origem

**TELA:** a fórmula "pedidos na origem = pedidos totais × (1 − taxa de acerto)". Duas contas (valores de exemplo): "50.000/s × 0,05 = 2.500/s" e "50.000/s × 0,01 = 500/s". Uma barra "taxa de acerto: 95% → 99%" sobe só um pouco; a barra "carga na origem" cai para um quinto. Rótulo: "o que importa é o que falta para 100%".

**NARRAÇÃO:**
A **taxa de acerto** da borda é a fração dos pedidos que ela atende com a cópia. O que sobra vai à origem.
Com cinquenta mil pedidos de imagem por segundo e noventa e cinco por cento de acerto, a origem recebe cinco por cento: dois mil e quinhentos por segundo.
Se a taxa sobe para noventa e nove, a origem recebe quinhentos.
Repare: a taxa subiu só quatro pontos, mas a carga na origem caiu para um quinto. Na borda, o número que importa é **o que falta para cem por cento**.

**TELA:** a conta da banda, passo a passo (valores de exemplo): "200.000 pessoas × 4 Mbps = 800.000 Mbps = 800 Gbps" · "com 97% de acerto, origem = 3% × 800 Gbps = 24 Gbps". Um cartão de unidades ao lado: "1 Gbps = 1.000 Mbps · 1 Tbps = 1.000 Gbps".

**NARRAÇÃO:**
A mesma conta vale para a banda. Primeiro, a banda total: pessoas assistindo ao mesmo tempo, vezes a taxa do vídeo.
Cuidado com as unidades. Mil megabits por segundo são um gigabit. Mil gigabits são um terabit.
Duzentas mil pessoas a quatro megabits por segundo dão oitocentos mil megabits. Ou seja, oitocentos gigabits por segundo.
Com noventa e sete por cento de acerto, a origem entrega três por cento disso: vinte e quatro gigabits por segundo.

**TELA:** um mapa com bordas quase vazias. Em cada cidade, um arquivo raro pedido uma vez só, sempre com "não tenho". Um cartão: "painel interno · 20 pessoas · mesma cidade · dados pessoais → a CDN ganha pouco". Embaixo, a pergunta: "o mesmo arquivo é pedido muitas vezes, perto do mesmo lugar?".

**NARRAÇÃO:**
E quando a CDN quase não ajuda? Quando cada arquivo é pedido poucas vezes em cada borda.
Isso acontece com conteúdo pessoal, em que cada resposta é de uma pessoa só. E com uma cauda longa de arquivos raros, em que o primeiro pedido de cada cidade é sempre um "não tenho".
Um painel interno usado por vinte pessoas da mesma cidade, com dados pessoais, ganha pouco com uma CDN.
Antes de contratar, estime: o mesmo arquivo é pedido muitas vezes, perto do mesmo lugar?

#### A3 — A chave de cache: por que endereço diferente é arquivo diferente

**TELA:** a borda guarda cópias em gavetas, cada uma com uma etiqueta: a **chave de cache**. Dois pedidos chegam: `foto.jpg?assinatura=a81f…` e `foto.jpg?assinatura=93c2…`. Cada um ganha uma gaveta nova, ambas com "não tenho" na cor de alerta. Rótulo: "chave padrão em muitas CDNs = endereço completo, com o que vem depois do `?`".

**NARRAÇÃO:**
A borda guarda cada cópia com uma **chave de cache**: a etiqueta que ela usa para decidir se dois pedidos são o mesmo arquivo.
Em muitas CDNs, a chave padrão é o endereço completo, incluindo o que vem depois do ponto de interrogação. Em outras, você escolhe na configuração quais partes entram. Confira a da sua.
É por isso que o endereço assinado gerado a cada pedido derrota a borda. Dois endereços com assinaturas diferentes têm chaves diferentes, e cada um vira um "não tenho".

**TELA:** dois caminhos. "Mídia pública": um nome fixo que é a marca do próprio conteúdo, `fotos/3f9c….jpg`; todos os pedidos caem na mesma gaveta, com ✓. "Mídia privada": o pedido leva um **cookie assinado**; a borda confere a permissão na porta e entrega a mesma cópia guardada, cuja chave fica **sem** a assinatura.

**NARRAÇÃO:**
As saídas são duas.
Para mídia pública: um nome fixo, que é a marca do próprio conteúdo. Todo mundo pede o mesmo endereço, e a chave se repete.
Para mídia privada: a permissão vai num **cookie assinado**, ou num token que a própria borda confere. E a chave de cache fica **sem** a assinatura. A borda confere quem pode ver e, se pode, entrega a mesma cópia guardada.

**TELA:** o contrário. Uma página com dois idiomas, "pt" e "en", cai na mesma gaveta, porque a chave deixou o idioma de fora. A pessoa que pediu em português recebe a página em inglês, na cor de alerta. Rótulo final: "a chave contém tudo o que muda a resposta, e nada além disso".

**NARRAÇÃO:**
E o mesmo cuidado vale ao contrário. Se a chave deixar de fora algo que muda a resposta, como o idioma ou o cliente, a borda entrega a resposta de um para outro.
A chave tem de conter tudo o que muda a resposta. E nada além disso.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** o título "Com a IA" entra com dois cartões: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". No canto, um lembrete fixo: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula de novo, desta vez feita com um assistente de IA. Aqui, o Claude Code; serve o que você usa.
A IA executa. Quem julga o que ela devolve é você.

#### IA1 — o básico com a IA

**TELA:** o terminal do Claude Code. O pedido aparece digitado:

```
> Vou pôr uma CDN na frente do meu app. O que vai para ela?
> E como troco um arquivo que já está copiado nas bordas?
```

A resposta entra (exemplo plausível, resumido):

```
A CDN guarda cópias em servidores perto do usuário (a borda).
Coloque o site inteiro atrás dela, inclusive /api/minha-conta: tudo fica mais rápido.
Para trocar um arquivo, faça a purga: ela apaga a cópia em todas as bordas em segundos.
```

O cartão "confira" marca: a primeira linha com ✓; a segunda com ✗ na cor de alerta, "só o que é igual para todo mundo; o pessoal fica fora (§3)"; a terceira com "meio certo", "a purga não alcança o navegador: mude o nome do arquivo (§3)".

**NARRAÇÃO:**
Comece pelo básico. Pergunte o que vai para a CDN, e como trocar um arquivo.
A definição da borda está certa.
A segunda linha é perigosa. Vai para a borda o que é igual para todo mundo. A sua conta é pessoal: se ela for guardada na borda, a página de uma pessoa pode ser entregue a outra.
A terceira está meio certa. A purga hoje leva segundos, mas não alcança o cache do navegador de cada pessoa. O jeito comum é mudar o nome do arquivo a cada versão.

#### IA2 — aprofundando com a IA

**TELA:** um segundo pedido: "> Configure os cabeçalhos de cache do front-end e da API." A resposta (trecho):

```
# arquivos estáticos (dist/*, inclusive index.html)
Cache-Control: public, max-age=31536000, immutable

# toda rota GET da API
Cache-Control: public, max-age=60

# extrato
Cache-Control: no-cache      # não guarda nada
```

O cartão "confira" acende três itens, um de cada vez: "`index.html` com validade de um ano? ✗ → `no-cache` (§3, A1)"; "rota da API com dados do usuário marcada como pública? ✗ → `private` ou `no-store`, rota por rota (§3)"; "`no-cache` = não guarda? ✗ → quem não guarda é `no-store` (A1)". Depois, a aba Rede do navegador com `GET /api/minha-conta`: `Age: 12` e `CF-Cache-Status: HIT` acendem na cor de alerta, com o rótulo "pessoal, servida da borda".

**NARRAÇÃO:**
Agora, o Aprofundando. Peça a configuração dos cabeçalhos, e leia linha por linha.
Primeiro, a página de entrada. É comum a IA aplicar a validade longa a todos os arquivos estáticos, incluindo a página que aponta para os outros. Com um ano de validade, o usuário pede os nomes velhos por um ano. A página de entrada leva `no-cache`.
Segundo, as rotas da API. Uma regra genérica de "cachear tudo que é GET" marca como pública uma resposta pessoal.
Terceiro, o comentário do extrato está errado. `no-cache` guarda e confere. Quem não guarda é o `no-store`.
Depois, abra a aba Rede e confira rota por rota. Se a sua conta volta com `Age` maior que zero e o cabeçalho da CDN dizendo `HIT`, ela veio da borda: é o vazamento acontecendo.
A IA escreveu os cabeçalhos em segundos. Quem conferiu o que é pessoal foi você.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a CDN leva para perto do usuário o que é igual para todo mundo. O servidor decide o que vai pelos cabeçalhos, e um arquivo novo ganha um nome novo.
Na próxima aula: como tirar o trabalho lento de dentro da requisição.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você publicou uma versão nova do front-end, com nomes versionados nos arquivos. Horas depois, parte dos usuários ainda vê a versão antiga. Onde está o erro mais provável, e qual é a correção? (→ §3)
2. Qual destas respostas pode ir para a borda: o logotipo do site, a página "meus pedidos", o arquivo de estilos? Por quê? (→ §3)
3. As fotos públicas dos produtos são servidas por endereços assinados, gerados de novo a cada pedido. A CDN está ligada, mas a origem continua recebendo quase todos os pedidos. Por quê, e o que mudar? (→ §5, A3)

<details><summary>Respostas</summary>

1. Na página de entrada (`index.html`), guardada com validade longa: ela continua apontando para os nomes velhos. A página que aponta para os arquivos deve ser conferida com a origem a cada visita (`no-cache`); só os arquivos com marca no nome recebem validade longa (ver §3).
2. O logotipo e o arquivo de estilos, porque são iguais para todo mundo. "Meus pedidos" é pessoal e deve ser marcada como privada (ver §3).
3. Porque, para a borda, cada endereço diferente é um arquivo diferente: toda foto vira "não tenho" e o pedido vai à origem. Fotos públicas devem ter um endereço fixo, de preferência com a marca do conteúdo no nome; se forem privadas, a borda confere um cookie ou token assinado e guarda a cópia sem a assinatura na chave (ver §5 e A3).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Abra o clone (ou um site que você usa) com as ferramentas de desenvolvedor do navegador, na aba de rede. Para cinco arquivos, anote o cabeçalho `Cache-Control` e diga se ele poderia ir para a borda.
2. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para configurar o build do front-end do clone com nomes versionados nos arquivos e os cabeçalhos certos: longos para os arquivos com marca no nome, `no-cache` para a página de entrada, privados para as rotas da API com dados do usuário. Confira você mesmo, na aba de rede, se a configuração bateu.
3. Faça a conta de banda de um app de vídeo que você conhece, com valores de exemplo: pessoas assistindo ao mesmo tempo × taxa do vídeo. A origem aguentaria sozinha?

## Frase-resumo

> **A CDN leva para perto do usuário o que é igual para todo mundo. O servidor decide o que vai para a borda pelos cabeçalhos de cache, e um arquivo novo ganha um nome novo.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| CDN (rede de distribuição de conteúdo) | servidores espalhados perto dos usuários, com cópias dos arquivos da origem |
| Borda (*edge*) | cada ponto da CDN perto de quem usa |
| Origem | onde o arquivo original mora; a borda busca nela quando não tem a cópia |
| `Cache-Control` | cabeçalho HTTP que diz quem pode guardar a resposta e por quanto tempo |
| `private` / `no-store` | só o navegador pode guardar / ninguém guarda; para respostas pessoais, um dos dois basta (`no-store` sozinho já cobre tudo) |
| Nome versionado | marca de versão no nome do arquivo (`app.3f9c.js`); arquivo novo, nome novo |
| Purga | apagar uma cópia nas bordas antes do prazo; em muitas CDNs leva segundos, mas não alcança o cache do navegador |
| `no-cache` | pode guardar, mas precisa conferir com a origem antes de usar; o certo para a página de entrada |
| Endereço assinado (*signed URL*) | endereço com uma assinatura que vence; se muda a cada pedido, a borda nunca reaproveita a cópia |
| DNS geográfico / *anycast* | dois jeitos de levar cada usuário à borda mais próxima: pela resposta do DNS ou pelo mesmo endereço anunciado em vários lugares |
| Taxa de acerto (*hit ratio*) | a fração dos pedidos que a borda atende com a cópia, sem ir à origem |
| Chave de cache | o que a borda usa para decidir se dois pedidos são "o mesmo arquivo"; em geral, o endereço |
| `Age` | cabeçalho que diz há quantos segundos aquela cópia saiu da origem; maior que zero indica cópia guardada |
