# Aula 15.7 — Projeto: plataforma de vídeo (YouTube)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~3,8 min de narração (≈ 672 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno estima armazenamento e banda pela média (com o pior caso como teto) e separa o upload da reprodução: envio em partes direto ao armazenamento de arquivos com URLs pré-assinadas, conversão em segmentos e resoluções, bitrate adaptativo e CDN. Exercício: o caso do armazenamento de arquivos (multipart e retomada); sincronização como aprofundamento opcional. |
| Pré-requisito | Aula 15.1 · 1.6 (413, 408, 504) · 1.7 (latência e CDN) · 5.5 (estimativas) · 6.7 (CDN) · 6.8 (trabalho assíncrono) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `JBivKeZVex0` (inteiro; em especial [02:00–05:31] requisitos e estimativas, [05:31–08:00] metadado × bytes, [14:30–20:30] as intuições que falham: base64, 413, 408 e 504, [21:31–29:00] multipart pré-assinado, [31:30–44:30] conversão, segmentos de 2 a 6 s, manifesto, ABR) · `qMPfjCH3qQU` [04:30–07:30] (estimativas do caso de arquivos), [22:00–25:00] (multipart e retomada), [26:31–27:31] (download por URL pré-assinada com prazo), [28:01–41:00] (sincronização; o exercício corrige o cursor) · documentação do Amazon S3: limites do multipart (até 10.000 partes, parte de 5 MiB a 5 GiB), `CompleteMultipartUpload` com a lista de partes e ETags, `ListParts`, notificações de evento · especificações MPEG-DASH e HLS (RFC 8216) · mapa v2, decisões #7, #32, #55 e flags da 15.7 · banda: conta nossa, como hipótese |
| Aplicação de referência | YouTube (real); exercício: Google Drive / Dropbox (reais); na tela, player e pastas genéricos (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 20 s)

**TELA:** duas esteiras paralelas. A de cima, "upload", leva um arquivo enorme rotulado "até 256 GB" da esquerda para a direita, devagar. A de baixo, "reprodução", leva milhares de pedacinhos pequenos da direita para a esquerda, rápido, até muitos players.

**NARRAÇÃO:**
Uma plataforma de vídeo são **dois sistemas** que compartilham os arquivos.
Um recebe poucos arquivos gigantes, de até duzentos e cinquenta e seis gigabytes. O outro entrega pedacinhos pequenos para milhões de pessoas ao mesmo tempo. O erro mais comum é desenhar os dois como se fossem um.

### 2. As contas: média, teto e banda (≈ 1 min)

**TELA:** guardanapo (valores de exemplo): "100 milhões de usuários/dia × 5 vídeos = 500 milhões de views/dia ≈ 5.800/s" · "1 milhão de uploads/dia × 256 GB = 256 PB/dia → teto, não estimativa" · "média de 1 GB por upload (hipótese) ≈ 1 PB/dia de originais" · "banda (hipótese nossa): 5 min por view → ~1,7 milhão assistindo ao mesmo tempo × 3 Mbps ≈ 5 Tbps". A última linha ganha o halo de alerta e a etiqueta "CDN obrigatória". Ao lado, "metadados: 5.800 leituras/s → banco relacional + cache + réplicas".

**NARRAÇÃO:**
Com cem milhões de pessoas por dia vendo cinco vídeos cada, são quinhentos milhões de visualizações: umas **cinco mil e oitocentas por segundo**, antes do fator de pico.
No armazenamento, a tentação é multiplicar um milhão de uploads pelo tamanho máximo. Dá duzentos e cinquenta e seis petabytes por dia. Isso é um **teto de pior caso**, não uma estimativa. Estime pela média: com um gigabyte por upload, em torno de um petabyte por dia de originais.
E a conta que quase sempre falta: **banda**. Se cada visualização dura cinco minutos em média, são perto de um milhão e setecentas mil pessoas assistindo ao mesmo tempo. A três megabits por segundo cada, uns **cinco terabits por segundo**. Nenhum data center sozinho entrega isso. A CDN não é enfeite: é obrigatória.
E os metadados? Cinco mil e oitocentas leituras por segundo cabem num banco relacional com cache e réplicas.

### 3. O upload: partes, direto ao armazenamento (≈ 1 min 25 s)

**TELA:** primeiro, a intuição: o **Cliente** manda o arquivo inteiro numa seta só para o **Servidor (API)**; três ✗ aparecem na seta, um por vez (P14): "413 grande demais", "408 tempo esgotado", "504 gateway esgotou". Depois, o fluxo certo em linhas de vida: 1) o cliente envia só o metadado; o **Banco de dados** grava "vídeo 9, pendente"; 2) o servidor pede ao **Armazenamento de arquivos** URLs pré-assinadas, uma por parte, com o caminho decidido pelo servidor; 3) o cliente envia as partes numeradas **direto** ao armazenamento, várias em paralelo; 4) o cliente pede para concluir, com a lista de partes; 5) o armazenamento avisa o backend por um evento, e o status vira "recebido". Etiqueta: "parte ≥ tamanho ÷ 10.000 → 256 GB pede partes de ~26 MB". No fim, a rede cai na parte 1.499; ao voltar, o cliente pergunta quais partes chegaram e continua da 1.500.

**NARRAÇÃO:**
A intuição é mandar o arquivo para a sua API. Com um arquivo de dez megabytes, até funciona. Com duzentos e cinquenta e seis gigabytes, ele esbarra no limite de tamanho da requisição, a conexão fica aberta por horas, e qualquer oscilação derruba tudo.
O desenho certo tira os bytes do caminho da sua API.
Primeiro, o app envia só o **metadado**: título, nome, tamanho. O banco grava o vídeo como pendente.
Depois, o servidor pede ao armazenamento de arquivos **URLs pré-assinadas**, uma para cada parte. Cada URL dá permissão para gravar uma parte, num caminho que o servidor escolheu, por um tempo curto.
O app corta o arquivo e envia as partes **direto ao armazenamento**, várias em paralelo. No fim, o próprio app pede a conclusão, com a lista das partes. O armazenamento junta as partes, e o backend confirma por um evento do armazenamento, não pela palavra do cliente.
Um número que muda o desenho: o serviço mais usado aceita no máximo **dez mil partes**. Para duzentos e cinquenta e seis gigabytes, cada parte precisa ter pelo menos uns vinte e seis megabytes.
E a retomada sai de graça: se a rede cai, o app pergunta quais partes já chegaram e continua dali.

### 4. A reprodução: segmentos, escada de resoluções e CDN (≈ 1 min)

**TELA:** o evento "recebido" entra numa **Fila**; **workers** de conversão pegam o original e produzem uma escada de resoluções (240p, 480p, 720p, 1080p, 4K), cada uma cortada em segmentos de 2 a 6 s, mais um arquivo "manifesto". O status vira "pronto". Depois, um player lê o manifesto, pede os primeiros segmentos em 1080p; a banda cai (um medidor desce) e o player passa a pedir 480p; a banda volta e ele sobe de novo. Os segmentos saem de pontos de **CDN** (pastas tracejadas) perto de cada player.

**NARRAÇÃO:**
O original não serve para assistir. Um evento avisa a fila, e workers convertem o vídeo numa **escada de resoluções**, cada uma cortada em segmentos de dois a seis segundos. Junto, um **manifesto**: o índice de todos os segmentos.
O player lê o manifesto e pede os primeiros segmentos. Por isso a imagem aparece rápido: ele não espera o arquivo inteiro.
E a cada segmento, ele mede a sua conexão. Se a internet piora, o próximo segmento vem numa resolução menor. Se melhora, sobe de novo. É o **bitrate adaptativo**.
Esses segmentos saem da CDN, perto de quem assiste. É ela que entrega os terabits por segundo da conta.

### 5. O que você abre mão (≈ 25 s)

**TELA:** um vídeo original de 1 GB vira cinco pilhas de resoluções; o total cresce. Ao lado, uma URL pré-assinada com o anel de contagem regressiva (P21) "expira em 15 min".

**NARRAÇÃO:**
Cada resolução é mais armazenamento e mais processamento: você guarda o mesmo vídeo várias vezes.
E a URL pré-assinada é uma credencial temporária. Ela precisa de prazo curto e de um caminho escolhido pelo servidor, nunca pelo cliente.

### 6. Da prática (≈ 40 s)

**TELA:** a entidade "vídeo" se dividindo em "metadado" (**Banco de dados**) e "bytes" (**Armazenamento de arquivos**), como na 15.1. Depois, a palavra "multipart" escrita à mão no centro.

**NARRAÇÃO:**
Quem resolve esse caso em entrevista insiste em dois pontos.
O primeiro é a separação entre metadado e bytes. É ela que permite desenhar o resto.
O segundo: usar o tamanho máximo de propósito. Com um arquivo pequeno, a intuição de mandar tudo pela API parece funcionar. Com duzentos e cinquenta e seis gigabytes, o erro fica visível, e o envio em partes aparece como a resposta.
Onde a gente vai além: os números. Estime pela média, use o pior caso só como teto, e nunca esqueça a banda.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: separe metadado de bytes, envie em partes direto ao armazenamento, converta em segmentos e resoluções, e entregue pela CDN.
Na próxima aula: o rate limiter, que protege tudo isso de abuso e de picos.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que "1 milhão de uploads × 256 GB" não é uma boa estimativa de armazenamento?
2. Num envio de 256 GB em partes, por que partes de 5 MB não funcionam no serviço que aceita até 10.000 partes?
3. O que é bitrate adaptativo, e por que ele precisa dos vídeos cortados em segmentos?

<details><summary>Respostas</summary>

1. Porque é o pior caso (todo mundo no tamanho máximo). Serve de teto; a estimativa usa a média.
2. 256 GB ÷ 5 MB dá mais de 50 mil partes. Com o limite de 10.000, cada parte precisa de pelo menos ~26 MB (tamanho ÷ 10.000).
3. O player troca de resolução conforme a conexão, segmento a segmento. Sem segmentos curtos, ele teria de baixar o arquivo inteiro numa resolução só.
</details>

---

## Exercício (≈ 35 min, fora do vídeo): o caso do armazenamento de arquivos

Projete um serviço de arquivos na nuvem (no estilo Google Drive ou Dropbox) com o roteiro da 15.1. Requisitos (valores de exemplo): 20 milhões de usuários, 3 milhões de envios por dia, média de 50 MB, arquivo de até 50 GB.

1. **O que testa?** Escreva em uma frase. (Dica: não é escala.)
2. **Estimativas:** volume por dia e escritas de metadado por segundo. O resultado pede um banco distribuído ou um banco relacional comum resolve?
3. **Upload:** desenhe o envio em partes com URLs pré-assinadas. Qual o tamanho mínimo da parte para 50 GB? Como fica a retomada?
4. **Download:** por que devolver uma URL pré-assinada com prazo, e não o endereço fixo do arquivo?
5. **Aprofundamento opcional, sincronização:** um aplicativo no computador mantém uma pasta igual à da nuvem.
   - Some o tráfego de fundo: 10 milhões de aplicativos perguntando "mudou algo?" a cada 30 s. Quantas requisições por segundo isso dá?
   - Uma versão comum pergunta "o que mudou desde o horário X", com o horário do computador. Por que isso perde mudanças? Troque por um **cursor dado pelo servidor**, que só cresce, e inclua os arquivos apagados (marcas de exclusão).
   - O que acontece quando o mesmo arquivo é editado nos dois lados? Proponha uma regra.
6. Peça à IA que você usa (no piloto, o Claude Code) para revisar o seu desenho. Para cada sugestão que você aceitar, explique por que ela está certa.

## Frase-resumo

> **Separe metadado de bytes, envie em partes direto ao armazenamento, converta em segmentos e entregue pela CDN; estime pela média e nunca esqueça a banda.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Upload em partes (*multipart*) | dividir um arquivo grande em partes numeradas, enviadas separadamente e juntadas no fim |
| URL pré-assinada | endereço com permissão temporária para gravar ou ler um objeto específico |
| Retomada | continuar um envio interrompido a partir das partes que já chegaram |
| Conversão (*transcoding*) | gerar outras resoluções e formatos a partir do vídeo original |
| Segmento | pedaço de 2 a 6 s de vídeo, a unidade que o player busca |
| Manifesto | o índice dos segmentos e das resoluções de um vídeo (DASH ou HLS) |
| Bitrate adaptativo (ABR) | o player troca de resolução conforme a conexão, segmento a segmento |
| Banda | quantos bits por segundo o sistema precisa entregar |
| Teto de pior caso | a conta com tudo no máximo; limite, não estimativa |
