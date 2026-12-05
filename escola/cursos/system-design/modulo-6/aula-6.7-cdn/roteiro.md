# Aula 6.7 — CDN

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~5,0 min de narração (≈ 873 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o que vai para a borda (arquivos iguais para todo mundo: imagens, scripts, estilos, pedaços de vídeo) e o que não vai (resposta pessoal), controla isso pelos cabeçalhos de cache do HTTP e troca um arquivo mudando o nome dele, não apagando a cópia; marca a página de entrada como no-cache e evita o endereço assinado por pedido, que derrota a borda (nome com a marca do conteúdo para mídia pública; cookie ou token conferido na borda para mídia privada). |
| Pré-requisito | Aula 6.6 (cache) · Aula 1.7 (latência e física) · Aula 1.6 (HTTP) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V20` [45:01–46:30] (CDN na frente do armazenamento de vídeo: primeiro pedido busca na origem, o seguinte sai da borda; trocar só o começo da URL) · RFC 9111 (cache HTTP: `Cache-Control`, `max-age`, `s-maxage`, `private`, `no-store`) · RFC 8246 (`immutable`) · docs públicas de CDN (nome versionado, purga) · página pública do Netflix Open Connect (servidores da Netflix dentro dos provedores e em pontos de troca de tráfego, IXPs) · S3 L04 (G6); insight I1-85 · conta de banda do mapa (flag de 5.5/15.7), refeita por nós como hipótese · E1, vídeo `E1:V20` [45:01] (mídia quente e imutável na CDN; base da armadilha do endereço assinado por pedido) · RFC 9111 §5.2.2.4 (`no-cache`) · docs públicas de CDN (purga em segundos; URL e cookie assinados; chave de cache sem a assinatura) |
| Aplicação de referência | Netflix e YouTube, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) |
| Produção (vídeo) | não produzida |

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

### 4. Da prática (≈ 1 min 30 s)

**TELA:** o desenho de um app de vídeo: **Cliente** → peça **Armazenamento de arquivos** com os pedaços do vídeo "1, 2, 3". Uma seta troca o começo do endereço, de "armazenamento.exemplo/…" para "cdn.exemplo/…", e a CDN entra no meio. Depois, uma conta em cartão: "1.700.000 assistindo × 3 Mbps ≈ 5 Tbps" (valores de exemplo, hipótese nossa). Por fim, uma caixa genérica "servidor da empresa de vídeo" desenhada dentro de uma caixa maior "provedor de internet". Depois, duas URLs da mesma foto lado a lado: "foto.jpg?assinatura=a81f…" e "foto.jpg?assinatura=93c2…", cada uma com um "miss" na borda e uma seta até a origem; elas se trocam por "fotos/3f9c….jpg" (o nome é a marca do conteúdo), com "hit".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: num app de vídeo, servir milhões de visualizações direto do armazenamento é caro e não é o uso para o qual ele foi feito. Coloque uma CDN na frente. Muitas vezes, a mudança no código é só trocar o começo do endereço dos arquivos.
E faça a conta da banda, porque é ela que obriga. Com valores de exemplo: um milhão e setecentas mil pessoas assistindo ao mesmo tempo, a três megabits por segundo cada, dão uns cinco terabits por segundo. Nenhuma origem entrega isso sozinha. Espalhado por centenas de bordas, vira possível.
A Netflix leva a ideia ao extremo: coloca os próprios servidores dentro dos provedores de internet e nos pontos de troca de tráfego entre eles, para o vídeo nem sair da rede de quem assiste.
E uma armadilha comum. Para proteger arquivos, muita gente gera um endereço assinado novo a cada pedido. Só que, para a borda, endereço diferente é arquivo diferente: cada pedido vira um "não tenho", e a CDN só repassa tudo para a origem. Para mídia pública, use um nome que é a marca do próprio conteúdo e nunca muda. Para mídia privada, faça a borda conferir um cookie ou um token assinado, e guarde a cópia sem a assinatura na chave.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma balança: "perto do usuário, origem aliviada" × "cópias espalhadas: as que já estão nos navegadores não voltam · custo por gigabyte · dependência do fornecedor · risco de guardar o que é pessoal".

**NARRAÇÃO:**
A troca: o arquivo fica perto e a origem respira, mas agora existem cópias espalhadas pelo mundo, e as que já estão nos navegadores não voltam. A CDN cobra por volume entregue, você passa a depender de um fornecedor, e uma marcação errada de cache pode vazar o que era pessoal.

### 6. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA" com o pedido: "configure os cabeçalhos de cache do front-end e da API". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "index.html com validade de um ano? ✗" e "rota da API com dados do usuário marcada como pública? ✗".

**NARRAÇÃO:**
Com a IA, peça a configuração dos cabeçalhos de cache, do front-end e da API, e confira duas coisas.
Primeiro, a página de entrada. É comum a IA aplicar a validade longa a todos os arquivos estáticos, incluindo a página que aponta para os outros.
Segundo, as rotas da API. Uma regra genérica de "cachear tudo que é GET" pode marcar como pública uma resposta pessoal. Abra a aba de rede e confira rota por rota.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a CDN leva para perto do usuário o que é igual para todo mundo. O servidor decide o que vai pelos cabeçalhos, e um arquivo novo ganha um nome novo.
Na próxima aula: como tirar o trabalho lento de dentro da requisição.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você publicou uma versão nova do front-end, com nomes versionados nos arquivos. Horas depois, parte dos usuários ainda vê a versão antiga. Onde está o erro mais provável, e qual é a correção?
2. Qual destas respostas pode ir para a borda: o logotipo do site, a página "meus pedidos", o arquivo de estilos? Por quê?
3. As fotos públicas dos produtos são servidas por endereços assinados, gerados de novo a cada pedido. A CDN está ligada, mas a origem continua recebendo quase todos os pedidos. Por quê, e o que mudar?

<details><summary>Respostas</summary>

1. Na página de entrada (`index.html`), guardada com validade longa: ela continua apontando para os nomes velhos. A página que aponta para os arquivos deve ser conferida com a origem a cada visita (`no-cache`); só os arquivos com marca no nome recebem validade longa.
2. O logotipo e o arquivo de estilos, porque são iguais para todo mundo. "Meus pedidos" é pessoal e deve ser marcada como privada.
3. Porque, para a borda, cada endereço diferente é um arquivo diferente: toda foto vira "não tenho" e o pedido vai à origem. Fotos públicas devem ter um endereço fixo, de preferência com a marca do conteúdo no nome; se forem privadas, a borda confere um cookie ou token assinado e guarda a cópia sem a assinatura na chave.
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
