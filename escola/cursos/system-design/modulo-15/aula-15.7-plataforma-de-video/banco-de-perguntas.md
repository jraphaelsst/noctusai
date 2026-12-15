# Banco de perguntas — Aula 15.7 — Projeto: plataforma de vídeo (YouTube)

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte An da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**Conceitos**
- dois sistemas que compartilham arquivos: upload (poucos arquivos gigantes) × reprodução (pedacinhos para milhões) → §1
- metadado × bytes (a separação que permite o resto) → §3, §6; aula 15.1 §2
- upload em partes, URL pré-assinada, retomada, conclusão pelo app e confirmação pelo servidor (evento) → §3, A2
- envio incompleto e regra de ciclo de vida → §3, A2
- conversão (transcoding), escada de resoluções, segmento, manifesto → §4, A3
- bitrate adaptativo (ABR) → §4, A3
- CDN obrigatória pela banda; cauda longa e taxa de acerto → §2, §4, A4
- URL pré-assinada como credencial → §5, A5

**Números e contas**
- 500 milhões de views/dia ≈ 5.800/s → §2
- teto de pior caso (1 milhão × 256 GB = 256 PB/dia) × estimativa pela média (≈ 1 PB/dia, ≈ 365 PB/ano) → §2
- espectadores simultâneos = views/dia × duração ÷ 86.400; banda = simultâneos × bitrate (≈ 5 Tbps) → §2, A1
- tamanho = bitrate × duração ÷ 8; escada = soma dos bitrates → A1
- parte mínima = maior entre 5 MiB e tamanho ÷ 10.000; até 10.000 partes; parte até 5 GiB → §3, A2
- base64 aumenta o tamanho em um terço → §8
- segmentos de 2 a 6 s → §4
- banda na origem = banda total × (1 − taxa de acerto) → A4
- URL pré-assinada do S3 (SigV4) vale no máximo 7 dias → A2

**Como fazer**
- fluxo multipart chamada por chamada (`CreateMultipartUpload` → `UploadPart` + ETag → `CompleteMultipartUpload`; `ListParts` para retomar; `AbortMultipartUpload`) → A2
- achar envios pendurados: `aws s3api list-multipart-uploads --bucket <nome>` (ler chave, UploadId, `Initiated`) e `list-parts` → A2
- configurar a regra `AbortIncompleteMultipartUpload` com `DaysAfterInitiation` → A2
- ler um manifesto HLS (mestre com `BANDWIDTH`/`RESOLUTION`; playlist com `#EXTINF`, `#EXT-X-TARGETDURATION`, `#EXT-X-ENDLIST`) e vê-lo na aba Rede filtrando `m3u8` → A3; aula 1.6 A1
- escolher o caminho do objeto no servidor e dar prazo de minutos à URL → §5, A5

**Julgamento**
- estimar pela média; pior caso só como teto → §2, §6
- metadados (5.800 leituras/s) cabem num banco relacional com cache e réplicas → §2
- converter já o barato, o caro quando houver audiência (cauda longa) → §5
- quem confirma o recebimento é o servidor, não o app → §3, §8
- o evento "recebido" pode chegar duas vezes: o consumidor é idempotente → aula 6.8 §4; aula 7.5 §4

**Crenças erradas (e o caso que refuta)**
- "mandar o arquivo pela minha API funciona" → 256 GB esbarra em 413, 408, 504 → §3; aula 1.6 §4
- "a estimativa é o máximo × a quantidade" → 256 PB/dia é teto, a média dá ≈ 1 PB/dia → §2
- "CDN é otimização opcional" → ≈ 5 Tbps, nenhum data center sozinho entrega → §2
- "base64 no JSON resolve o envio" → +33% e ainda passa pela API → §8
- "o app disse que terminou, então está recebido" → confirmação por evento ou lista de partes → §3, §8
- "partes de 5 MB servem para qualquer arquivo" → 256 GB ÷ 5 MB > 50 mil partes → §3
- "URL de 7 dias é o padrão seguro" → 7 dias é o máximo do S3, não a recomendação → A2, A5
- "a imagem borrada é defeito" → é o ABR descendo de degrau → §4

**Casos reais**
- YouTube: envio de até 256 GB (limite público do YouTube) → §1
- limites públicos do multipart do Amazon S3 (10.000 partes, 5 MiB a 5 GiB) e regra de ciclo de vida → §3, A2
- HLS (RFC 8216) e MPEG-DASH → A3
- exercício: Google Drive / Dropbox → Exercício

**Ligações**
- vem de: 15.1 (roteiro, metadado × bytes, cadeia de estimativa A1), 1.6 (413/408/504; aba Rede), 5.5 (média, pico, tráfego de fundo), 6.7 (CDN), 6.8 e 7.5 (fila e consumidor idempotente), 4.1 (autorização antes de gerar a URL)
- vai para: 15.8 (limitar quem inicia envios), 16.2 (projeto final)
- confunde-se com: bits × bytes; teto × estimativa; envio em partes × segmentos de reprodução (as partes do upload não são os segmentos)

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar por que upload e reprodução são dois sistemas e por que os bytes não passam pela API.
- **O2** calcular armazenamento (média e teto, com a escada), espectadores simultâneos, banda e banda na origem com a CDN.
- **O3** calcular o tamanho da parte e desenhar o envio em partes com retomada e confirmação pelo servidor.
- **O4** encontrar envios incompletos e ler um manifesto HLS.
- **O5** diferenciar teto × média, segmentos com ABR × arquivo único, URL pré-assinada × endereço fixo.
- **O6** decidir custos: conversão por popularidade e limpeza de envios abandonados.
- **O7** criticar um fluxo de upload gerado por IA (base64, caminho do cliente, prazo, confirmação).

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · explicar · → §1, §3; aula 1.6 §4**
Explique por que, num envio de 100 GB, o desenho certo tira os bytes do caminho da sua API. Cite o que dá errado se não tirar.
- *Gabarito:* a requisição esbarra no limite de tamanho (413), a conexão fica aberta por horas e cai por tempo (408) ou o intermediário desiste (504), e cada oscilação perde tudo. Com partes enviadas direto ao armazenamento por URL pré-assinada, a API só cuida do metadado e das permissões, e uma queda perde só a parte em curso.
- *Erro típico:* "basta aumentar o limite de tamanho do servidor". Resolve o 413 e deixa a conexão de horas, os timeouts e a falta de retomada.

**B2 · O2 · calcular · → §2, A1**
Uma plataforma de cursos recebe 400 mil vídeos por dia, média de 600 MB, máximo de 128 GB. As conversões somam 1,5 vez o tamanho do original. Calcule o teto diário, a estimativa diária dos originais e o armazenamento de um ano com as conversões.
- *Gabarito:* teto = 400 mil × 128 GB = **51,2 PB/dia** (limite, não estimativa). Média = 400 mil × 0,6 GB = **240 TB/dia**; × 365 ≈ **87,6 PB/ano** de originais; conversões = 1,5 × 87,6 ≈ 131,4 PB; total ≈ **219 PB/ano**.
- *Erro típico:* apresentar 51,2 PB/dia como estimativa, ou somar as conversões só uma vez (87,6 × 1,5 ≈ 131 PB) esquecendo que os originais também ficam.

**B3 · O2 · calcular · → §2, A1; aula 5.5 §4**
200 milhões de visualizações por dia, duração média de 8 minutos, bitrate médio entregue de 2,5 Mbps, pico 2 vezes a média. Quantos espectadores simultâneos e quanta banda no pico?
- *Gabarito:* simultâneos = 200 M × 480 s ÷ 86.400 ≈ **1,1 milhão**. Banda média ≈ 1,1 M × 2,5 Mbps ≈ **2,8 Tbps**; no pico ≈ **5,6 Tbps**. CDN obrigatória.
- *Erro típico:* multiplicar as visualizações por segundo (≈ 2.300/s) pelo bitrate, como se cada visualização durasse um segundo: dá ≈ 5,8 Gbps, mil vezes menos.

**B4 · O3 · calcular · → §3, A2**
Qual o tamanho mínimo de parte para (a) um arquivo de 40 GiB e (b) um de 120 GiB, no serviço com até 10.000 partes e parte mínima de 5 MiB (exceto a última)? Quantas partes de 5 MiB tem o de 40 GiB?
- *Gabarito:* (a) 40 GiB ÷ 10.000 ≈ 4,1 MiB, abaixo do mínimo: a parte é **5 MiB**, e são 40 × 1.024 ÷ 5 = **8.192 partes** (cabe em 10.000). (b) 120 GiB ÷ 10.000 ≈ **12,3 MiB**: acima do mínimo, então a parte precisa ter pelo menos ~12,3 MiB (na prática, arredonda-se para cima, por exemplo 16 MiB).
- *Erro típico:* responder 4,1 MiB em (a), esquecendo o mínimo de 5 MiB; a regra é o **maior** dos dois.

**B5 · O3 · decidir · → §3, A2**
O app enviou 812 de 3.000 partes e o celular perdeu a rede por 10 minutos. Quando a rede volta, o que o app faz, e quem decide que o vídeo foi recebido no fim?
- *Gabarito:* o app (via backend) pergunta quais partes já chegaram (`ListParts` com o UploadId), pede URLs novas para as que faltam (as antigas podem ter expirado) e continua da primeira que falta. No fim, pede a conclusão com a lista de partes e ETags; quem marca "recebido" é o backend, pelo evento do armazenamento ou conferindo as partes.
- *Erro típico:* recomeçar do zero, ou marcar "recebido" quando o app avisa que terminou.

**B6 · O4 · achar · → A2**
A conta do armazenamento subiu 15% e a lista de arquivos não mudou. Onde você procura, com qual comando, e o que lê na saída? Como evita que volte a acontecer?
- *Gabarito:* suspeito de envios incompletos, que não aparecem na lista de arquivos. Rodo `aws s3api list-multipart-uploads --bucket <nome>` e leio, em cada envio, a chave, o UploadId e `Initiated` (há quanto tempo está pendurado); `list-parts` mostra as partes de um deles. Aborto os antigos (`AbortMultipartUpload`) e crio a regra `AbortIncompleteMultipartUpload` com `DaysAfterInitiation` (por exemplo, 7).
- *Erro típico:* procurar arquivos duplicados na listagem normal; as partes de envios incompletos não aparecem ali.

**B7 · O4 · interpretar · → A3, §4**
O manifesto mestre de um vídeo traz: `BANDWIDTH=600000,RESOLUTION=640x360` · `BANDWIDTH=1800000,RESOLUTION=1280x720` · `BANDWIDTH=4500000,RESOLUTION=1920x1080`. O player mediu 3 Mbps. Que degrau ele pede, e o que muda se a medição cair para 1 Mbps? A playlist do degrau termina com `#EXT-X-ENDLIST`: o que isso diz?
- *Gabarito:* `BANDWIDTH` está em bits por segundo: 0,6, 1,8 e 4,5 Mbps. Com 3 Mbps, pede **720p** (1,8 cabe com folga; 4,5 não cabe). Com 1 Mbps, desce para **360p** a partir do próximo segmento. `#EXT-X-ENDLIST` diz que a lista está completa: vídeo sob demanda, não transmissão ao vivo.
- *Erro típico:* ler `BANDWIDTH` como bytes por segundo (e achar que 1080p cabe), ou achar que a troca exige recomeçar o vídeo.

**B8 · O5 · diferenciar · → §2, §6**
Diferencie teto de pior caso e estimativa pela média. Para que serve cada um? Dê um exemplo de cada no caso de vídeo.
- *Gabarito:* a estimativa pela média dimensiona o que você compra e opera (≈ 1 PB/dia na aula). O teto, com tudo no máximo (256 PB/dia), serve de limite: diz até onde a conta poderia ir e ajuda a desenhar defesas (limite por usuário, tamanho máximo), mas não é o volume esperado.
- *Erro típico:* tratar o teto como "estimativa conservadora". Ele erra por ordens de grandeza e leva a desenhos e custos absurdos.

**B9 · O5 · diferenciar · → §4, A3**
Qual a diferença entre entregar o vídeo como um arquivo único e como segmentos com manifesto e escada de resoluções? Que comportamento do player só o segundo permite?
- *Gabarito:* com arquivo único, a qualidade é uma só e a troca exige outro arquivo; a rede fraca trava a reprodução. Com segmentos curtos em vários degraus, o player começa rápido (só os primeiros segmentos) e escolhe o degrau a cada segmento: é o bitrate adaptativo. Os segmentos também são ótimos para a CDN (iguais para todos e imutáveis).
- *Erro típico:* confundir as partes do envio com os segmentos de reprodução. As partes são do upload e somem na conclusão; os segmentos são gerados pela conversão.

**B10 · O6 · decidir · → §5, A1**
Numa plataforma nova, 80% dos vídeos têm menos de 50 visualizações no primeiro mês. Converter a escada inteira (até 4K) custa 3 vezes mais processamento que converter até 720p. O que você converte na hora e o que espera? Que número faria você mudar?
- *Gabarito:* converto na hora os degraus baratos (até 720p), que atendem quase todos; 1080p e 4K só quando o vídeo passa de um limiar de audiência (por exemplo, algumas centenas de visualizações, valor a medir). Pago um atraso na alta qualidade para vídeos que viralizam. Mudaria se o público assistisse majoritariamente em TV grande (o 1080p virando o degrau mais pedido) ou se o custo de processamento caísse.
- *Erro típico:* converter tudo em todos os degraus "para garantir qualidade", multiplicando o custo pela cauda longa que ninguém assiste.

**B11 · O2 · calcular · → A4**
A banda total no pico é de 4 Tbps e a CDN tem taxa de acerto de 97%. Quanto sai da sua origem? E se a taxa cair para 90% depois de uma mudança que deixou os endereços dos segmentos diferentes a cada pedido?
- *Gabarito:* 4 × 0,03 = **120 Gbps**. Com 90%: 4 × 0,10 = **400 Gbps**, mais de 3 vezes. Endereços que mudam a cada pedido viram chaves novas na CDN: cada pedido é uma falta.
- *Erro típico:* calcular 4 × 0,97 (o que a CDN entrega) como se fosse a carga na origem.

**B12 · O1 · refutar · → §2**
Um colega diz: "CDN é otimização; no começo a gente serve o vídeo direto do armazenamento e depois vê". Responda com a conta da aula.
- *Gabarito:* com 500 milhões de views/dia e 5 minutos cada, são ≈ 1,7 milhão de pessoas assistindo ao mesmo tempo; a 3 Mbps, ≈ 5 Tbps. Nenhum data center sozinho entrega isso, e a latência para quem está longe faria o vídeo travar. Num serviço desse tamanho, a CDN é parte do desenho, não enfeite. (Num produto pequeno, a conta pode dar outro resultado: decida pelo número.)
- *Erro típico:* responder só "CDN deixa mais rápido". A refutação é a banda, com o número.

**B13 · O7 · refutar · → §8**
Uma IA sugere: "mande o vídeo em base64 dentro do JSON do `POST /videos`, é mais simples e seguro". O que está errado?
- *Gabarito:* base64 aumenta o tamanho em cerca de um terço, e o arquivo continua passando pela sua API, com os mesmos 413, 408 e 504. Não acrescenta segurança nenhuma (base64 não é criptografia). O certo é enviar só o metadado à API e as partes direto ao armazenamento.
- *Erro típico:* aceitar porque "base64 evita problema de encoding". Resolve um problema que o envio binário em partes não tem.

**B14 · O7 · interpretar · → §5, §8, A2, A5**
Trecho de código gerado por IA: `key = request.json["caminho"]` e `gerar_url_assinada(bucket, key, expira_em=604800)`, e depois `if request.json["terminou"]: video.status = "recebido"`. Aponte os três problemas e a correção de cada um.
- *Gabarito:* (1) o caminho vem do cliente: alguém grava por cima do arquivo de outro; o servidor decide o caminho (ex.: `uploads/<usuario>/<id>/original`). (2) 604.800 s = **7 dias**, o máximo do S3, não o recomendado; para uma parte, minutos. (3) "recebido" pela palavra do app; quem confirma é o servidor, pelo evento do armazenamento ou pela lista de partes.
- *Erro típico:* achar que 604.800 é um número qualquer de segundos e não reconhecer que são 7 dias.

**B15 · O3 · decidir · → aula 6.8 §4; aula 7.5 §4; §4**
O evento "upload concluído" às vezes chega duas vezes à fila, e o vídeo é convertido duas vezes, gerando custo e dois registros de segmentos. O que você muda no worker de conversão?
- *Gabarito:* o consumidor fica idempotente: antes de converter, registra o identificador do vídeo (ou do evento) com uma escrita condicional ("só converte se o status for 'recebido', e passa para 'convertendo' na mesma escrita"); a segunda entrega encontra o status já alterado e é descartada. Entregar "pelo menos uma vez" é o normal de filas.
- *Erro típico:* "configurar a fila para entregar exatamente uma vez". A garantia útil é tornar o efeito único no consumidor.

**B16 · O7 · interpretar · → §8 (IA2), A1, A5**
Para um vídeo de 20 minutos a 6 Mbps, a IA respondeu "7.200 MB" e gerou a URL de upload com o caminho `req.body.caminho` e prazo de 7 dias. Corrija a conta e os dois problemas da URL.
- *Gabarito:* 6 Mbps × 1.200 s = 7.200 Mb; ÷ 8 = 900 MB. A URL pré-assinada é uma credencial: caminho decidido pelo servidor (por exemplo uploads/usuário/id/original) e prazo de minutos; 7 dias é o máximo permitido, não o recomendado.
- *Erro típico:* esquecer o ÷ 8 (bitrate em bits, arquivo em bytes) ou achar que 7 dias é a recomendação do serviço.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar).** Narração sem mudança (863 palavras). Criado o "Para aprofundar": A1 (fórmulas de tamanho, escada, espectadores simultâneos e banda), A2 (multipart chamada por chamada no S3: UploadId, ETag, `ListParts`, `AbortMultipartUpload`, `list-multipart-uploads`, regra `AbortIncompleteMultipartUpload`, parte mínima = maior entre 5 MiB e tamanho ÷ 10.000, URL com prazo máximo de 7 dias), A3 (ler um manifesto HLS mestre e de mídia; vê-lo na aba Rede), A4 (banda na origem com a taxa de acerto da CDN; a cauda longa), A5 (URL pré-assinada como credencial; download com URL nova depois da autorização). Glossário: espectadores simultâneos, taxa de acerto da CDN, envio incompleto. Teste da aula mantido, agora com ponteiros.
- **Precisão:** a etiqueta do §3 ("parte ≥ tamanho ÷ 10.000") ganhou, no A2, a outra metade da regra (o mínimo de 5 MiB vale para arquivos menores que ~50 GiB). Nada errado no conteúdo existente.
- **Lacunas que ficaram:** o tamanho máximo de objeto do S3 foi conferido em 2026-12-15 e **corrigido** de 5 TB para 48,8 TiB (fonte na ficha); a banda (~5 Tbps) continua hipótese nossa; o limiar de audiência para converter o caro é ilustrativo. A sincronização do exercício segue ensinada só no próprio enunciado (opcional).
- **2026-12-15 (decisão do dono: tudo dentro da aula).** O "Para aprofundar" (leitura fora do vídeo) virou a seção narrada §7 "Aprofundando", com as mesmas partes A1… (TELA + NARRAÇÃO, nada de conteúdo perdido); os ponteiros `→ An` continuam valendo e agora apontam para partes narradas. Sem teto de tempo: narração total 1.977 palavras (≈ 11,3 min), dos quais 1.113 na seção "Aprofundando".
- **2026-12-15 — checagem de fatos:** 4 confirmados (10.000 partes, parte de 5 MiB a 5 GiB, última sem mínimo, URL pré-assinada até 7 dias), 1 corrigido (objeto máximo do S3: 5 TB → 48,8 TiB, na TELA e na narração do A2), 0 sem fonte. Nenhuma pergunta cobrava o valor.
- **2026-12-15 (ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração).** A §8 "Com a IA" passou a IA1 (o básico com a IA: o pedido, a resposta e o que conferir) e IA2 (aprofundando com a IA: partes A1, A5 e outras aplicadas com a IA, com os erros típicos de antes mantidos). Ponteiros `→ §8` continuam valendo. Nova pergunta B16 (interpretar a saída da IA, → §8 IA2). Narração total 2007 → 2180 palavras (264 na seção "Com a IA").
