# Aula 15.7 — Projeto: plataforma de vídeo (YouTube)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~4,9 min de narração (≈ 864 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno estima armazenamento e banda pela média (com o pior caso como teto) e separa o upload da reprodução: envio em partes direto ao armazenamento de arquivos com URLs pré-assinadas, conversão em segmentos e resoluções, bitrate adaptativo e CDN; limpa envios incompletos com regra de ciclo de vida. Exercício: o caso do armazenamento de arquivos (multipart e retomada); sincronização como aprofundamento opcional. |
| Pré-requisito | Aula 15.1 · 1.6 (413, 408, 504) · 1.7 (latência e CDN) · 5.5 (estimativas) · 6.7 (CDN) · 6.8 (trabalho assíncrono) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V20` (inteiro; em especial [02:00–05:31] requisitos e estimativas, [05:31–08:00] metadado × bytes, [14:30–20:30] as intuições que falham: base64, 413, 408 e 504, [21:31–29:00] multipart pré-assinado, [31:30–44:30] conversão, segmentos de 2 a 6 s, manifesto, ABR) · `E1:V15` [04:30–07:30] (estimativas do caso de arquivos), [22:00–25:00] (multipart e retomada), [26:31–27:31] (download por URL pré-assinada com prazo), [28:01–41:00] (sincronização; o exercício corrige o cursor) · documentação do Amazon S3: limites do multipart (até 10.000 partes, parte de 5 MiB a 5 GiB), `CompleteMultipartUpload` com a lista de partes e ETags, `ListParts`, notificações de evento · especificações MPEG-DASH e HLS (RFC 8216) · mapa v2, decisões #7, #32, #55 e flags da 15.7 · banda: conta nossa, como hipótese · revisão 2026-12-05: caixa de ferramentas #20 (multipart pré-assinado por parte); docs do Amazon S3 (regra de ciclo de vida `AbortIncompleteMultipartUpload`); conversão por popularidade como otimização comum de mercado |
| Aplicação de referência | YouTube (real); exercício: Google Drive / Dropbox (reais); na tela, player e pastas genéricos (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" A1–A5 (fórmulas de tamanho, escada, simultâneos e banda; multipart chamada por chamada no S3, com `list-multipart-uploads`, limite de 5 MiB e prazo máximo de 7 dias da URL; ler um manifesto HLS; banda na origem com a taxa de acerto da CDN; URL pré-assinada como credencial); glossário +3; teste com ponteiros; narração sem mudança |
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

### 2. As contas: média, teto e banda (≈ 1 min 5 s)

**TELA:** guardanapo (valores de exemplo): "100 milhões de usuários/dia × 5 vídeos = 500 milhões de views/dia ≈ 5.800/s" · "1 milhão de uploads/dia × 256 GB = 256 PB/dia → teto, não estimativa" · "média de 1 GB por upload (hipótese) ≈ 1 PB/dia de originais ≈ 365 PB/ano" · "banda (hipótese nossa): 5 min por view → ~1,7 milhão assistindo ao mesmo tempo × 3 Mbps ≈ 5 Tbps". A última linha ganha o halo de alerta e a etiqueta "CDN obrigatória". Ao lado, "metadados: 5.800 leituras/s → banco relacional + cache + réplicas".

**NARRAÇÃO:**
Com cem milhões de pessoas por dia vendo cinco vídeos cada, são quinhentos milhões de visualizações: umas **cinco mil e oitocentas por segundo**, antes do fator de pico.
No armazenamento, a tentação é multiplicar um milhão de uploads pelo tamanho máximo. Dá duzentos e cinquenta e seis petabytes por dia. Isso é um **teto de pior caso**, não uma estimativa. Estime pela média: com um gigabyte por upload, em torno de um petabyte por dia de originais. Num ano, uns trezentos e sessenta e cinco petabytes, antes das outras resoluções.
E a conta que quase sempre falta: **banda**. Se cada visualização dura cinco minutos em média, são perto de um milhão e setecentas mil pessoas assistindo ao mesmo tempo. A três megabits por segundo cada, uns **cinco terabits por segundo**. Nenhum data center sozinho entrega isso. A CDN não é enfeite: é obrigatória.
E os metadados? Cinco mil e oitocentas leituras por segundo cabem num banco relacional com cache e réplicas.

### 3. O upload: partes, direto ao armazenamento (≈ 1 min 40 s)

**TELA:** primeiro, a intuição: o **Cliente** manda o arquivo inteiro numa seta só para o **Servidor (API)**; três ✗ aparecem na seta, um por vez (P14): "413 grande demais", "408 tempo esgotado", "504 gateway esgotou". Depois, o fluxo certo em linhas de vida: 1) o cliente envia só o metadado; o **Banco de dados** grava "vídeo 9, pendente"; 2) o servidor pede ao **Armazenamento de arquivos** URLs pré-assinadas, uma por parte, com o caminho decidido pelo servidor; 3) o cliente envia as partes numeradas **direto** ao armazenamento, várias em paralelo; 4) o cliente pede para concluir, com a lista de partes; 5) o armazenamento avisa o backend por um evento, e o status vira "recebido". Etiqueta: "parte ≥ tamanho ÷ 10.000 → 256 GB pede partes de ~26 MB". No fim, a rede cai na parte 1.499; ao voltar, o cliente pergunta quais partes chegaram e continua da 1.500. Por último, um envio abandonado na parte 300: as 300 partes ficam no armazenamento com um medidor de custo subindo, até uma etiqueta "regra de ciclo de vida: abortar envios incompletos após 7 dias" limpar tudo.

**NARRAÇÃO:**
A intuição é mandar o arquivo para a sua API. Com um arquivo de dez megabytes, até funciona. Com duzentos e cinquenta e seis gigabytes, ele esbarra no limite de tamanho da requisição, a conexão fica aberta por horas, e qualquer oscilação derruba tudo.
O desenho certo tira os bytes do caminho da sua API.
Primeiro, o app envia só o **metadado**: título, nome, tamanho. O banco grava o vídeo como pendente.
Depois, o servidor pede ao armazenamento de arquivos **URLs pré-assinadas**, uma para cada parte. Cada URL dá permissão para gravar uma parte, num caminho que o servidor escolheu, por um tempo curto.
O app corta o arquivo e envia as partes **direto ao armazenamento**, várias em paralelo. No fim, o próprio app pede a conclusão, com a lista das partes. O armazenamento junta as partes, e o backend confirma por um evento do armazenamento, não pela palavra do cliente.
Um número que muda o desenho: o serviço mais usado aceita no máximo **dez mil partes**. Para duzentos e cinquenta e seis gigabytes, cada parte precisa ter pelo menos uns vinte e seis megabytes.
E a retomada sai de graça: se a rede cai, o app pergunta quais partes já chegaram e continua dali.
Um custo que pega muita gente: o envio abandonado no meio. As partes já enviadas ficam guardadas, e cobradas, até alguém abortar o envio, e elas não aparecem na lista de arquivos. Uma **regra de ciclo de vida** no armazenamento aborta os envios incompletos depois de alguns dias.

### 4. A reprodução: segmentos, escada de resoluções e CDN (≈ 1 min)

**TELA:** o evento "recebido" entra numa **Fila**; **workers** de conversão pegam o original e produzem uma escada de resoluções (240p, 480p, 720p, 1080p, 4K), cada uma cortada em segmentos de 2 a 6 s, mais um arquivo "manifesto". O status vira "pronto". Depois, um player lê o manifesto, pede os primeiros segmentos em 1080p; a banda cai (um medidor desce) e o player passa a pedir 480p; a banda volta e ele sobe de novo. Os segmentos saem de pontos de **CDN** (pastas tracejadas) perto de cada player.

**NARRAÇÃO:**
O original não serve para assistir. Um evento avisa a fila, e workers convertem o vídeo numa **escada de resoluções**, cada uma cortada em segmentos de dois a seis segundos. Junto, um **manifesto**: o índice de todos os segmentos.
O player lê o manifesto e pede os primeiros segmentos. Por isso a imagem aparece rápido: ele não espera o arquivo inteiro.
E a cada segmento, ele mede a sua conexão. Se a internet piora, o próximo segmento vem numa resolução menor. Se melhora, sobe de novo. É o **bitrate adaptativo**.
Esses segmentos saem da CDN, perto de quem assiste. É ela que entrega os terabits por segundo da conta.

### 5. O que você abre mão (≈ 40 s)

**TELA:** um vídeo original de 1 GB vira cinco pilhas de resoluções; o total cresce. Ao lado, uma URL pré-assinada com o anel de contagem regressiva (P21) "expira em 15 min". Embaixo, uma curva de visualizações por vídeo: poucos vídeos com muitas views à esquerda e uma cauda longa de vídeos com quase nenhuma; só os da esquerda ganham as pilhas 1080p e 4K (etiqueta "converter o caro quando houver audiência").

**NARRAÇÃO:**
Cada resolução é mais armazenamento e mais processamento: você guarda o mesmo vídeo várias vezes.
E com dez vezes mais uploads, esse custo domina. Uma otimização comum parte de um fato: a maioria dos vídeos tem poucas visualizações. Converta já as resoluções baratas, e deixe as mais caras para quando o vídeo ganhar audiência.
E a URL pré-assinada é uma credencial temporária. Ela precisa de prazo curto e de um caminho escolhido pelo servidor, nunca pelo cliente.

### 6. Da prática (≈ 40 s)

**TELA:** a entidade "vídeo" se dividindo em "metadado" (**Banco de dados**) e "bytes" (**Armazenamento de arquivos**), como na 15.1. Depois, a palavra "multipart" escrita à mão no centro.

**NARRAÇÃO:**
Quem resolve esse caso em entrevista insiste em dois pontos.
O primeiro é a separação entre metadado e bytes. É ela que permite desenhar o resto.
O segundo: usar o tamanho máximo de propósito. Com um arquivo pequeno, a intuição de mandar tudo pela API parece funcionar. Com duzentos e cinquenta e seis gigabytes, o erro fica visível, e o envio em partes aparece como a resposta.
Onde a gente vai além: os números. Estime pela média, use o pior caso só como teto, e nunca esqueça a banda.

### 7. Com a IA (≈ 35 s)

**TELA:** uma janela de chat genérica, sem marca, devolve o código do upload. Três pontos ganham marca de falha (P14), um por vez: "arquivo em base64 no corpo do POST" · "caminho do objeto vindo do cliente; URL válida por 7 dias" · "status 'recebido' quando o app avisa". Ao lado, as correções: "partes direto ao armazenamento" · "caminho decidido pelo servidor; prazo de minutos" · "o servidor confere as partes ou o evento".

**NARRAÇÃO:**
Peça à IA que você usa o fluxo de upload, e revise três pontos.
Ela costuma mandar o arquivo pela sua API, às vezes em base64, que ainda aumenta o tamanho em um terço.
Ela costuma deixar o app escolher o caminho do objeto e dar à URL um prazo de dias. Com isso, alguém sobrescreve o arquivo de outra pessoa, ou reaproveita a URL.
E ela costuma marcar o vídeo como recebido porque o app disse que terminou. Quem confirma é o servidor, pelo evento ou pela lista de partes.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: separe metadado de bytes, envie em partes direto ao armazenamento, converta em segmentos e resoluções, e entregue pela CDN.
Na próxima aula: o rate limiter, que protege tudo isso de abuso e de picos.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que "1 milhão de uploads × 256 GB" não é uma boa estimativa de armazenamento? (→ §2)
2. Num envio de 256 GB em partes, por que partes de 5 MB não funcionam no serviço que aceita até 10.000 partes? (→ §3, A2)
3. Alguém assiste no metrô e diz: "a imagem fica borrada por uns segundos e depois volta a ficar nítida, mas o vídeo não trava". O que está acontecendo, e que decisão do desenho permite isso? (→ §4, A3)

<details><summary>Respostas</summary>

1. (§2) Porque é o pior caso (todo mundo no tamanho máximo). Serve de teto; a estimativa usa a média.
2. (§3, A2) 256 GB ÷ 5 MB dá mais de 50 mil partes. Com o limite de 10.000, cada parte precisa de pelo menos ~26 MB (tamanho ÷ 10.000).
3. (§4, A3) É o bitrate adaptativo: quando a conexão piora, o player pede os próximos segmentos numa resolução menor, e sobe de novo quando ela melhora. Isso só é possível porque o vídeo foi convertido numa escada de resoluções e cortado em segmentos curtos; com um arquivo único, ele teria de parar e esperar.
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
| Regra de ciclo de vida | regra do armazenamento que apaga ou move objetos sozinha, por idade (por exemplo, envios incompletos) |
| Espectadores simultâneos | quantas pessoas assistem no mesmo instante: visualizações por dia × duração média (s) ÷ 86.400 |
| Taxa de acerto da CDN | a fração das requisições que a CDN responde sem ir à origem; o resto (a falta) chega ao seu armazenamento |
| Envio incompleto | um multipart iniciado e nunca concluído nem abortado; as partes ficam guardadas e cobradas, fora da lista de arquivos |

## Para aprofundar (leitura, fora do vídeo)

**A1. As três contas de um serviço de vídeo, com fórmula.** A narração fez as contas de cabeça; aqui estão as fórmulas, para você refazer com outros números.
- **Tamanho de um vídeo** = bitrate × duração ÷ 8. Bitrate é a quantidade de bits por segundo do vídeo convertido. Exemplo (valores de exemplo): 10 minutos a 4 Mbps → 4 × 600 = 2.400 megabits ÷ 8 = **300 MB**.
- **A escada de resoluções multiplica o armazenamento.** Some os bitrates de todos os degraus. Exemplo (valores de exemplo): 0,4 + 1 + 2,5 + 5 Mbps = 8,9 Mbps; guardar os quatro degraus custa 8,9 ÷ 5 ≈ 1,8 vez o degrau mais alto sozinho. O original ainda fica guardado à parte.
- **Espectadores simultâneos** = visualizações por dia × duração média em segundos ÷ 86.400. É a mesma ideia de "quantos estão dentro da loja agora": quem chega por segundo × quanto tempo cada um fica. Na aula: 500 milhões × 300 s ÷ 86.400 ≈ 1,7 milhão.
- **Banda** = simultâneos × bitrate médio entregue. Na aula: 1,7 milhão × 3 Mbps ≈ 5 Tbps. Depois, × fator de pico (aula 5.5 §4).
- **Unidades:** bitrate e banda em **bits** por segundo; arquivo e armazenamento em **bytes**. Do bitrate para o tamanho, divida por 8 (aula 15.1, A1).

**A2. O envio em partes, chamada por chamada (no Amazon S3, o serviço mais usado).** Outros serviços de armazenamento têm equivalentes com nomes parecidos.
1. O backend inicia o envio (`CreateMultipartUpload`) e recebe um **UploadId**, o número daquele envio.
2. Para cada parte, o backend gera uma URL pré-assinada da operação `UploadPart`, com o número da parte (de 1 a 10.000). O app envia a parte para essa URL; o armazenamento devolve um **ETag**, uma impressão digital daquela parte.
3. Limites: cada parte tem de **5 MiB a 5 GiB**, menos a última, que pode ser menor; no máximo **10.000 partes**. Por isso a parte mínima é o **maior** entre 5 MiB e tamanho ÷ 10.000. (O tamanho máximo de um objeto é documentado como 5 TB; confira o valor vigente na documentação [não verificado se mudou].)
4. Para concluir (`CompleteMultipartUpload`), envia-se a lista de pares número da parte + ETag. Só aí o arquivo passa a existir. O armazenamento pode publicar um evento (`s3:ObjectCreated:CompleteMultipartUpload`); é esse evento que o backend usa para marcar "recebido".
5. **Retomada:** `ListParts` com o UploadId devolve as partes que já chegaram; o app envia só as que faltam.
6. **Envios abandonados:** `AbortMultipartUpload` apaga as partes de um envio. Para achar os que estão pendurados, rode `aws s3api list-multipart-uploads --bucket <nome>`: cada linha traz a chave, o UploadId e a data de início (`Initiated`). Para ver as partes de um deles: `aws s3api list-parts --bucket <nome> --key <chave> --upload-id <id>`. A regra de ciclo de vida que limpa sozinha chama-se `AbortIncompleteMultipartUpload`, com o campo `DaysAfterInitiation` (por exemplo, 7).
7. **Prazo da URL:** com a assinatura atual do S3 (SigV4), uma URL pré-assinada vale no máximo **7 dias**. É por isso que a IA costuma sugerir 7 dias: é o máximo permitido, não o recomendado. Para envio de uma parte, minutos bastam.

**A3. O manifesto por dentro: como ler um HLS.** HLS (RFC 8216) é um dos dois formatos comuns de manifesto; o outro é o MPEG-DASH, cujo manifesto é um arquivo XML com extensão `.mpd`. No HLS, há dois níveis de arquivo texto `.m3u8`:
- o **manifesto mestre** lista os degraus da escada, um por linha `#EXT-X-STREAM-INF`, com `BANDWIDTH` (bits por segundo que aquele degrau pede) e `RESOLUTION`, seguido do endereço da playlist daquele degrau:
  ```
  #EXTM3U
  #EXT-X-STREAM-INF:BANDWIDTH=800000,RESOLUTION=640x360
  360p/playlist.m3u8
  #EXT-X-STREAM-INF:BANDWIDTH=2800000,RESOLUTION=1280x720
  720p/playlist.m3u8
  ```
- a **playlist de mídia** de cada degrau lista os segmentos, cada um com a duração em `#EXTINF`; `#EXT-X-TARGETDURATION` diz a duração máxima de um segmento, e `#EXT-X-ENDLIST` no fim diz que o vídeo terminou (vídeo sob demanda; numa transmissão ao vivo, essa linha não aparece e o player volta a ler a lista).
  ```
  #EXTM3U
  #EXT-X-TARGETDURATION:6
  #EXTINF:6.0,
  seg-0001.ts
  #EXTINF:6.0,
  seg-0002.ts
  #EXT-X-ENDLIST
  ```
O player escolhe o degrau cujo `BANDWIDTH` cabe na banda que ele mediu, com folga. **Onde olhar:** num site que usa HLS, abra as ferramentas do navegador, aba Rede (aula 1.6, A1), e filtre por `m3u8`: você vê o mestre, depois a playlist do degrau, depois os segmentos (`.ts` ou `.m4s`) chegando um a um, e a troca de degrau quando a rede muda. O YouTube usa um formato próprio na página, então pratique num player de demonstração de HLS.

**A4. CDN e a cauda longa: quanto chega na sua origem.** A CDN guarda cópias dos segmentos perto de quem assiste. Segmentos de vídeo pronto são ótimos para cache: nunca mudam e são iguais para todo mundo. O que a CDN não tem (a falta) vem da sua **origem**, o seu armazenamento.
- **Banda na origem** = banda total × (1 − taxa de acerto). Exemplo (valores de exemplo): 5 Tbps com 98% de acerto → 5 × 0,02 = **100 Gbps** saindo da origem, ainda muito, mas 50 vezes menos.
- A cauda longa pesa ao contrário aqui: os poucos vídeos populares ficam na CDN quase sempre; os milhões de vídeos com poucas visualizações quase nunca estão lá, e cada visualização deles vai à origem. É por isso que a taxa de acerto não chega a 100%.

**A5. A URL pré-assinada é uma credencial.** Quem tem a URL tem a permissão, sem login: ela é como uma chave emprestada. Por isso: prazo curto (minutos para enviar uma parte; minutos ou poucas horas para baixar); caminho decidido pelo servidor (por exemplo, `uploads/<usuario>/<id-do-video>/original`), nunca vindo do app, senão um usuário grava por cima do arquivo de outro; não gravar a URL completa em log; e, para baixar, gerar uma URL nova a cada pedido, depois de conferir no backend que aquela pessoa pode ver o arquivo (a autorização da aula 4.1). Um endereço fixo e público serviria a qualquer pessoa, para sempre.
