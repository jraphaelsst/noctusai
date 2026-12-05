# Aula 6.7 — CDN

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~3,6 min de narração (≈ 625 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o que vai para a borda (arquivos iguais para todo mundo: imagens, scripts, estilos, pedaços de vídeo) e o que não vai (resposta pessoal), controla isso pelos cabeçalhos de cache do HTTP e troca um arquivo mudando o nome dele, não apagando a cópia. |
| Pré-requisito | Aula 6.6 (cache) · Aula 1.7 (latência e física) · Aula 1.6 (HTTP) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `JBivKeZVex0` [45:01–46:30] (CDN na frente do armazenamento de vídeo: primeiro pedido busca na origem, o seguinte sai da borda; trocar só o começo da URL) · RFC 9111 (cache HTTP: `Cache-Control`, `max-age`, `s-maxage`, `private`, `no-store`) · RFC 8246 (`immutable`) · docs públicas de CDN (nome versionado, purga) · página pública do Netflix Open Connect (servidores da Netflix dentro dos provedores e em pontos de troca de tráfego, IXPs) · S3 L04 (G6); insight I1-85 · conta de banda do mapa (flag de 5.5/15.7), refeita por nós como hipótese |
| Aplicação de referência | Netflix e YouTube, reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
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

### 3. O que vai para a borda, e como se controla (≈ 1 min 20 s)

**TELA:** duas colunas. "Vai para a borda": imagens, scripts, estilos, fontes, pedaços de vídeo. "Não vai": "meu carrinho", "meu saldo", "minhas mensagens". Embaixo, um cabeçalho HTTP se escreve: "Cache-Control: public, max-age=31536000, immutable" ao lado de "app.3f9c.js" e "Cache-Control: no-store" ao lado de "/minha-conta". Por fim, o arquivo muda: em vez de apagar a cópia em cada borda, o nome muda para "app.8b21.js" e a página passa a pedir o nome novo.

**NARRAÇÃO:**
A regra é simples: vai para a borda o que é **igual para todo mundo**. Imagens, os arquivos de código e de estilo do site, fontes, os pedaços de um vídeo.
O que é pessoal fica fora: o seu carrinho, o seu saldo, as suas mensagens.
Quem decide isso não é a CDN, é o seu servidor, pelos **cabeçalhos de cache** do HTTP. É o mesmo contrato da aula passada, escrito na resposta: quem pode guardar e por quanto tempo. Um arquivo público recebe um tempo de validade longo. Uma resposta pessoal é marcada como privada, ou como "não guarde". Se essa marcação falhar, a borda pode entregar a página de uma pessoa para outra.
E como trocar um arquivo que está copiado em centenas de bordas? Apagar cada cópia é lento e caro. O jeito comum é **mudar o nome do arquivo** a cada versão, com uma marca no nome. A página nova pede o nome novo, e as cópias antigas expiram sozinhas.

### 4. Da prática (≈ 1 min)

**TELA:** o desenho de um app de vídeo: **Cliente** → peça **Armazenamento de arquivos** com os pedaços do vídeo "1, 2, 3". Uma seta troca o começo do endereço, de "armazenamento.exemplo/…" para "cdn.exemplo/…", e a CDN entra no meio. Depois, uma conta em cartão: "1.700.000 assistindo × 3 Mbps ≈ 5 Tbps" (valores de exemplo, hipótese nossa). Por fim, uma caixa genérica "servidor da empresa de vídeo" desenhada dentro de uma caixa maior "provedor de internet".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: num app de vídeo, servir milhões de visualizações direto do armazenamento é caro e não é o uso para o qual ele foi feito. Coloque uma CDN na frente. Muitas vezes, a mudança no código é só trocar o começo do endereço dos arquivos.
E faça a conta da banda, porque é ela que obriga. Com valores de exemplo: um milhão e setecentas mil pessoas assistindo ao mesmo tempo, a três megabits por segundo cada, dão uns cinco terabits por segundo. Nenhuma origem entrega isso sozinha. Espalhado por centenas de bordas, vira possível.
A Netflix leva a ideia ao extremo: coloca os próprios servidores dentro dos provedores de internet e nos pontos de troca de tráfego entre eles, para o vídeo nem sair da rede de quem assiste.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma balança: "perto do usuário, origem aliviada" × "cópias espalhadas: trocar é lento · custo por gigabyte · dependência do fornecedor · risco de guardar o que é pessoal".

**NARRAÇÃO:**
A troca: o arquivo fica perto e a origem respira, mas agora existem cópias espalhadas pelo mundo. Trocar uma delas leva tempo, a CDN cobra por volume entregue, você passa a depender de um fornecedor, e uma marcação errada de cache pode vazar o que era pessoal.

### 6. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a CDN leva para perto do usuário o que é igual para todo mundo. O servidor decide o que vai pelos cabeçalhos, e um arquivo novo ganha um nome novo.
Na próxima aula: como tirar o trabalho lento de dentro da requisição.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A CDN melhora duas coisas ao mesmo tempo. Quais?
2. Qual destas respostas pode ir para a borda: o logotipo do site, a página "meus pedidos", o arquivo de estilos? Por quê?
3. Por que trocar o nome do arquivo a cada versão é melhor do que apagar a cópia em cada borda?

<details><summary>Respostas</summary>

1. A latência (o arquivo fica perto de quem pede) e a carga na origem (a maior parte dos pedidos para na borda).
2. O logotipo e o arquivo de estilos, porque são iguais para todo mundo. "Meus pedidos" é pessoal e deve ser marcada como privada.
3. Porque apagar em centenas de bordas é lento e caro, e durante a propagação usuários diferentes veem versões diferentes. Com nome novo, a página pede o arquivo novo na hora, e as cópias antigas expiram sozinhas.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Abra o clone (ou um site que você usa) com as ferramentas de desenvolvedor do navegador, na aba de rede. Para cinco arquivos, anote o cabeçalho `Cache-Control` e diga se ele poderia ir para a borda.
2. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para configurar o build do front-end do clone com nomes versionados nos arquivos e os cabeçalhos certos: longos para os arquivos com marca no nome, privados para as rotas da API com dados do usuário. Confira você mesmo, na aba de rede, se a configuração bateu.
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
| Purga | apagar uma cópia nas bordas antes do prazo; existe, mas é lenta e cara |
| DNS geográfico / *anycast* | dois jeitos de levar cada usuário à borda mais próxima: pela resposta do DNS ou pelo mesmo endereço anunciado em vários lugares |
