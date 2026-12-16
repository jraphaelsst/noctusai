# Aula 1.5 — Internet: IP, DNS, TCP e UDP

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~13,5 min de narração (≈ 2.364 palavras a ~175 palavras/min), sem teto, mais as pausas de interação |
| Objetivo | Ao final, o aluno explica o que acontece entre digitar um endereço e a página chegar: DNS, endereço IP, porta, conexão TCP (e quando UDP), criptografia e o pedido HTTP. |
| Pré-requisito | Aula 1.4 |
| Fontes (internas, não narradas) | S3 L03 (fase 1, tópico 11: internet, DNS, URL, portas, TCP/UDP) · S3 insights I1-30, I1-31, I1-33, I1-45 · RFC 791 (IP), RFC 9293 (TCP), RFC 768 (UDP), RFC 1034/1035 (DNS), RFC 9000 (QUIC), RFC 9114 (HTTP/3), RFC 8446 (TLS 1.3) · MDN, "How the web works". Endereços IP de exemplo tirados das faixas reservadas para documentação (RFC 5737). · E1, vídeo `E1:V13` [13:30–16:01] (camadas 4 e 7 aplicadas ao balanceador) · versão precisa: o TLS fica acima do TCP (não na camada 4, como o vídeo agrupa); o ganho do L4 é não abrir o conteúdo, e o L7 precisa terminar o TLS para ler o HTTP · documentação do nginx e do HAProxy (modos TCP e HTTP) · RFC 1035 e RFC 2181 (TTL do DNS) e prática de migração (baixar a validade antes da troca) · RFC 9000 §2 (fluxos independentes; fim do bloqueio de cabeça de fila entre fluxos) · RFC 6125 / RFC 9525 (verificação do nome do certificado) · checagem de fatos 2026-12-15: formato do `curl -v` conferido no código-fonte do curl (master, lido 2026-12-15): `Host %s:%u was resolved.` e `  Trying %s:%d...` batem; a linha de conexão é `Established connection to …` (o `Connected to …` ficou só no modo de rastreio), https://github.com/curl/curl/tree/master/lib |
| Aplicação de referência | abrir youtube.com · uma chamada de vídeo (UDP), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma aponta a seção que a ensina. Banco completo (14 perguntas, com mapa do assunto, objetivos e gabarito): `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" ganha o gancho do balanceador de camada 4 × camada 7, com o TLS no lugar certo (acima do TCP) · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): QUIC sem bloqueio de cabeça de fila entre fluxos; seção 2 ganha a validade do DNS na migração (baixar antes, servidor antigo de pé até zerar); bloco novo "Com a IA" (não desligar a verificação do TLS); teste reescrito com cenários; exercício ganha a leitura da validade no `dig` · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" A1–A6 (IPv4 × IPv6 e portas; ler o `dig`/`nslookup`; ler o `curl -v`; a mensagem de erro de cada etapa; a conta da migração de DNS; quantas idas e voltas até o primeiro byte); teste com ponteiros e a pergunta 3 alinhada à saída real do `curl`; narração sem mudança; banco de perguntas em `banco-de-perguntas.md` · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** uma barra de endereço genérica. Alguém digita "youtube.com" e aperta Enter. Entre o Enter e a página, a tela mostra um túnel escuro com a pergunta: "o que acontece aqui?".

**NARRAÇÃO:**
Você digita "youtube.com" e aperta Enter. Em menos de um segundo, a página começa a aparecer.
Nesse intervalo, o seu computador descobriu onde fica o servidor, abriu uma conexão com ele e pediu a página. Quatro siglas fazem esse trabalho: IP, DNS, TCP e UDP.

### 2. IP e DNS: o endereço e a agenda (≈ 1 min 25 s)

**TELA:** a peça **Rede**. Uma mensagem se quebra em pacotes, cada um com uma etiqueta "de: 192.0.2.10 → para: 198.51.100.7". Os pacotes pulam de roteador em roteador, por caminhos diferentes; um se perde, outro chega fora de ordem. Depois, a peça **DNS**: a pergunta "youtube.com?" vai a um resolvedor, que pergunta à raiz, depois ao responsável pelo ".com", depois ao servidor do domínio; a resposta "198.51.100.7" volta e fica guardada com um relógio "vale por 5 min". Depois, uma linha do tempo de migração: o relógio do **DNS** mostra "validade: 1 dia" e encolhe para "5 min" dois dias antes da troca; no dia da troca, as setas passam do servidor antigo para o novo; o antigo fica aceso e só apaga quando a última seta para de chegar. Nota: "endereços e tempos de exemplo".

**NARRAÇÃO:**
Toda máquina conectada à internet é alcançada por um endereço: o **endereço IP**. Uma sequência de números, como um endereço postal.
Os dados não viajam inteiros. Eles são quebrados em **pacotes**, pequenos pedaços com o endereço de origem e o de destino. Cada roteador no caminho olha o destino e passa o pacote adiante. O IP faz o melhor que pode, mas não promete nada: um pacote pode se perder, atrasar ou chegar fora de ordem.
Só que ninguém decora números. Por isso existe o **DNS**, a agenda da internet: ele traduz um nome, como "youtube.com", para um endereço IP.
O seu computador pergunta a um **resolvedor**, normalmente o do seu provedor ou um público. Se ele não sabe, vai perguntando em etapas: aos servidores raiz, que apontam quem cuida do ".com", que aponta o servidor responsável por aquele domínio. É esse último que dá a resposta.
E a resposta fica guardada em cache, pelo tempo que o dono do domínio definiu, a **validade**. Por isso, quase sempre, essa etapa é praticamente instantânea.
Esse cache cobra o seu preço em toda migração. Se o domínio diz "guarde por um dia" e você troca o servidor, parte dos usuários continua indo ao endereço antigo por até um dia. A regra é baixar a validade para alguns minutos um ou dois dias antes da troca. E deixe o servidor antigo de pé até o tráfego dele zerar: alguns resolvedores guardam a resposta por mais tempo do que deviam.

### 3. TCP e UDP: dois jeitos de conversar (≈ 1 min)

**TELA:** dois quadros lado a lado. À esquerda, "TCP": três setas de aperto de mão entre Cliente e Servidor; depois pacotes numerados 1, 2, 3, 4; o 3 se perde, é reenviado, e todos chegam em ordem. À direita, "UDP": os pacotes saem direto, sem aperto de mão; um se perde e nada é reenviado; numa chamada de vídeo, a imagem falha por um instante e segue. Por fim, um servidor com várias portas, como portas de um prédio; a 443 se acende.

**NARRAÇÃO:**
Com o endereço em mãos, falta conversar. Aqui entram dois protocolos de transporte.
O **TCP** é a conversa confiável. Antes de mandar dados, as duas pontas trocam três mensagens para abrir a conexão: o chamado **aperto de mão**. Depois, cada pedaço é numerado e confirmado. Se um se perde, é reenviado. Se chegam fora de ordem, são reorganizados. E o TCP diminui o ritmo quando a rede congestiona. Você recebe tudo, na ordem certa, ou fica sabendo que não deu.
O **UDP** é o envio simples. Sem aperto de mão, sem confirmação, sem reenvio. Manda e segue.
Parece pior, mas depende do problema. Numa chamada de vídeo, um pedaço de imagem que chega atrasado já não serve: o momento passou. Melhor perder um quadro e seguir do que travar a conversa esperando um reenvio. Por isso chamadas de voz e vídeo e jogos online costumam usar UDP.
E as **portas**: numa mesma máquina rodam vários serviços, e cada um atende numa porta numerada. Sites seguros usam, por padrão, a porta quatrocentos e quarenta e três.

### 4. Exemplo real: abrindo o YouTube (≈ 1 min 5 s)

**TELA:** uma linha do tempo que se monta da esquerda para a direita: "endereço dividido (https · youtube.com · /)" → "DNS: qual é o IP?" → "TCP: aperto de mão na porta 443" → "TLS: cadeado" → "HTTP: me dá a página" → "página" → dezenas de setas pequenas pedindo estilos, scripts e imagens. Depois, o trecho TCP + TLS é substituído por um bloco único "QUIC (sobre UDP)", com o rótulo "HTTP/3". Por fim, três fileiras de pacotes (três arquivos): no TCP, um pacote perdido na primeira fileira para as três; no QUIC, só a primeira espera.

**NARRAÇÃO:**
Juntando tudo. O navegador separa o endereço em partes: o protocolo, o nome do site e o caminho. Pergunta ao DNS o IP desse nome. Abre uma conexão TCP na porta quatrocentos e quarenta e três. Faz um segundo aperto de mão, o da criptografia, chamado TLS, que você vê no módulo quatro. Só então envia o pedido da página, em HTTP, e recebe a resposta.
Dentro dela há referências a dezenas de outros arquivos: estilos, scripts, imagens. O navegador pede cada um, reaproveitando as conexões que já abriu.
Um detalhe atual: o YouTube e muitos sites grandes já usam o **HTTP três**, a versão mais nova do protocolo, que roda sobre UDP. A confiabilidade que o TCP dava foi refeita num protocolo por cima, o **QUIC**, que junta a conexão e a criptografia num aperto de mão só. Menos idas e voltas, e a entrega continua garantida.
E ele resolve um problema do TCP: lá, um pacote perdido faz tudo o que vem atrás esperar, até os arquivos que não tinham nada a ver com ele. No QUIC, cada arquivo segue no seu fluxo, e a perda de um não trava os outros.

### 5. O que você abre mão (≈ 20 s)

**TELA:** duas balanças pequenas. TCP: "garantia e ordem" contra "aperto de mão e espera". UDP: "rapidez" contra "perdas, e a aplicação se vira".

**NARRAÇÃO:**
O TCP garante entrega e ordem, e cobra por isso: o aperto de mão antes de começar e a espera quando um pacote se perde, porque tudo o que vem depois aguarda o reenvio.
O UDP não espera, e por isso não garante nada. Qualquer garantia, a aplicação precisa construir por conta própria.

### 6. Da prática (≈ 1 min)

**TELA:** uma lista de verificação com o título "digitei e apertei Enter": endereço → DNS → IP → porta → TCP → TLS → HTTP → resposta. Cada item ganha um ✓; depois, um item fica vermelho e a pergunta "onde parou?" aparece. Em seguida, um bolo de camadas, de baixo para cima: "IP" · "TCP / UDP" · "TLS" · "HTTP". Só duas fatias acendem: "TCP / UDP" com a etiqueta "camada 4: vê endereço e porta" e "HTTP" com a etiqueta "camada 7: lê o pedido". A peça **Balanceador** aparece ao lado, primeiro encostada na fatia 4, depois na fatia 7, abrindo o cadeado do TLS para chegar ao HTTP.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: saiba explicar, passo a passo, o que acontece depois do Enter. É uma pergunta clássica de entrevista, e com razão: ela mostra se as peças da base se encaixam na sua cabeça.
E quando um site "não abre", essa lista vira diagnóstico. O nome foi resolvido? A conexão abriu? O servidor respondeu? Cada etapa falha de um jeito diferente, e saber qual falhou já é metade da solução.
As camadas também explicam uma peça que você vai encontrar no módulo seis: o **balanceador**, que reparte os pedidos entre vários servidores. Um balanceador de **camada quatro** olha só endereço e porta e repassa a conexão inteira, sem abrir o conteúdo. É simples e rápido. Um de **camada sete** lê o pedido HTTP e pode decidir pelo caminho: o que é vídeo vai para um lado, o que é login vai para outro.
Repare onde o TLS fica: acima do TCP, abaixo do HTTP. Para ler o pedido, o balanceador de camada sete precisa decifrar a conexão primeiro.

### 7. Aprofundando (≈ 6 min 40 s)

**TELA:** a linha do tempo da seção 4 volta pequena: "DNS → TCP → TLS → HTTP". Uma etiqueta em tinta: "Aprofundando".

**NARRAÇÃO:**
Até aqui, o básico. Agora, seis partes para você ler o que a máquina mostra: os tipos de endereço e as portas, como ler o dig e o nslookup, como ler o curl, como cada etapa falha, a conta da migração de DNS e quantas idas e voltas custam até o primeiro byte.

#### A1 — IPv4, IPv6 e as portas que você vai ver

**TELA:** "`192.0.2.10` · IPv4 · 4 números de 0 a 255 · 32 bits ≈ 4,3 bilhões de endereços (aula 1.1)". Abaixo, "`2001:db8::7` · IPv6 · 128 bits · grupos com dois-pontos" (etiqueta pequena: "faixas reservadas para documentação"). Depois, o DNS devolve dois registros: "A → IPv4" e "AAAA → IPv6".

**NARRAÇÃO:**
O endereço que você viu na tela, cento e noventa e dois ponto zero ponto dois ponto dez, é um **IPv4**: quatro números de zero a duzentos e cinquenta e cinco, separados por ponto. São trinta e dois bits. Lembra da aula um ponto um? Isso dá uns quatro vírgula três bilhões de endereços, menos do que o número de aparelhos ligados hoje.
Por isso existe o **IPv6**, com cento e vinte e oito bits, escrito em grupos separados por dois-pontos, como o da tela. Um mesmo site costuma ter os dois. O DNS devolve um registro A, com o endereço IPv4, e um registro quatro A, com o IPv6.

**TELA:** um prédio com o endereço IP na fachada e portas numeradas: "443 · HTTPS" · "80 · HTTP sem criptografia (hoje quase só redireciona para o 443)" · "22 · SSH (terminal remoto)" · "5432 · PostgreSQL" · "53 · DNS (quase sempre UDP: pergunta e resposta cabem num pacote)".

**NARRAÇÃO:**
A **porta** completa o endereço. O IP diz a máquina; a porta diz o serviço dentro dela. As que você vai ver neste curso:
Quatrocentos e quarenta e três, o HTTPS.
Oitenta, o HTTP sem criptografia, que hoje serve quase só para redirecionar ao quatrocentos e quarenta e três.
Vinte e dois, o SSH, o acesso remoto ao terminal de um servidor.
Cinco mil quatrocentos e trinta e dois, o PostgreSQL, o banco de dados.
E cinquenta e três, o DNS. Ele pergunta quase sempre por UDP: a pergunta e a resposta cabem num pacote só, e não vale pagar um aperto de mão por isso.

#### A2 — Como ler o `dig` e o `nslookup`

**TELA:** um terminal com `dig youtube.com`. A `ANSWER SECTION` se destaca, com a linha de exemplo:
```
youtube.com.    187    IN    A    198.51.100.7
```
Etiquetas, da esquerda para a direita: "nome" · "validade restante (s)" · "internet" · "tipo (A · AAAA · CNAME = apelido)" · "resposta". No fim da saída, `Query time: 2 msec` circulado.

**NARRAÇÃO:**
Rode dig youtube ponto com. A parte que importa é a seção de resposta, a answer section.
Leia a linha da esquerda para a direita. Primeiro, o nome perguntado. Depois, a validade restante, em segundos: cento e oitenta e sete, pouco mais de três minutos. Depois, IN, de internet. Depois, o tipo do registro: A é um endereço IPv4, quatro A é IPv6, e CNAME quer dizer "este nome é apelido daquele outro". E por último, a resposta.
Rode de novo um minuto depois. Se a resposta veio do cache do resolvedor, a validade caiu uns sessenta.
E no fim da saída, o query time é quanto o resolvedor levou. Um número baixo indica que a resposta estava em cache. Um número alto, que ele foi perguntar à raiz, ao ponto com e ao servidor do domínio.

**TELA:** um terminal com `nslookup youtube.com` e a linha `Non-authoritative answer` circulada: "veio de um resolvedor (cache), não do servidor do domínio · normal". Depois, duas consultas ao mesmo nome devolvem IPs diferentes, e um mapa mostra pessoas indo a servidores diferentes: "não é erro".

**NARRAÇÃO:**
O nslookup mostra menos coisa. A linha non authoritative answer quer dizer "esta resposta veio de um resolvedor, não do servidor responsável pelo domínio". É o normal, e é o cache funcionando.
E um mesmo nome pode devolver IPs diferentes em momentos ou lugares diferentes. Sites grandes usam o DNS para mandar cada pessoa ao servidor mais perto ou menos ocupado. Então "o IP mudou entre duas consultas" não é erro.

#### A3 — Como ler o `curl -v`, linha por linha

**TELA:** a legenda dos símbolos: "`*` o curl contando o que faz" · "`>` o que ele mandou" · "`<` o que ele recebeu". Depois, a saída típica, encurtada, que entra linha por linha, cada uma com a sua etapa ao lado:
```
* Host www.youtube.com:443 was resolved.        ← DNS deu certo
*   Trying 198.51.100.7:443...                   ← abrindo a conexão TCP, porta 443
* Connected to www.youtube.com (198.51.100.7)    ← aperto de mão TCP concluído
* SSL connection using TLSv1.3 / ...             ← aperto de mão TLS concluído
*  subject: CN=*.youtube.com                     ← o certificado e o nome que ele cobre
> GET / HTTP/2                                   ← o pedido HTTP
> Host: www.youtube.com
< HTTP/2 200                                     ← a resposta e o status
< content-type: text/html; charset=utf-8
```
Nota pequena: "o texto exato muda de versão para versão do curl; no código atual, `Connected to` virou `Established connection to`".

**NARRAÇÃO:**
O curl traço v marca cada linha com um símbolo. O asterisco é o curl contando o que está fazendo. O sinal de maior é o que ele mandou. O sinal de menor é o que ele recebeu.
Acompanhe a saída na tela. A primeira linha diz que o nome foi resolvido: o DNS deu certo. Trying, com o IP e a porta quatrocentos e quarenta e três: ele está abrindo a conexão TCP. Connected, ou Established nas versões mais novas: o aperto de mão do TCP terminou. A linha com TLS um ponto três: o aperto de mão da criptografia terminou. A linha subject mostra o certificado e o nome que ele cobre. Depois vêm as linhas com sinal de maior, o pedido HTTP. E as linhas com sinal de menor trazem a resposta, começando pelo status, duzentos.
A ordem das linhas é a ordem da aula: DNS, TCP, TLS, HTTP. E onde a saída para é onde a conexão parou.

#### A4 — Cada etapa falha de um jeito

**TELA:** a tabela, linha por linha: "Mensagem do curl · Etapa · O que costuma ser".
- `(6) Could not resolve host` · DNS · nome digitado errado, domínio sem registro, resolvedor fora
- `(7) Failed to connect … Connection refused` · TCP · "não tem ninguém nesta porta": serviço parado ou porta errada · recusa rápida
- `(28) … timed out`, parado em `Trying …` · TCP · ninguém respondeu: máquina fora do ar ou bloqueio de rede (firewall) descartando em silêncio · demora até desistir
- `(60) SSL certificate problem …` · TLS · certificado vencido, cadeia incompleta ou nome que não bate
- chegou `< HTTP/… 5xx` · HTTP · a rede funcionou; o problema é a aplicação (aula 1.6)

**NARRAÇÃO:**
Quando o site não abre, a mensagem de erro já diz a etapa. No curl, o número do erro vem entre parênteses.
Erro seis, could not resolve host: é o DNS. Nome digitado errado, domínio sem registro, ou o resolvedor fora do ar.
Erro sete, connection refused: é o TCP. A máquina respondeu "não tem ninguém nesta porta". O serviço está parado, ou a porta está errada. E a recusa chega rápido.
Erro vinte e oito, timed out, parado na linha trying: também é o TCP, mas ninguém respondeu. A máquina está fora do ar, ou um bloqueio de rede, o firewall, está descartando os pacotes em silêncio. Isso demora até desistir.
Erro sessenta, SSL certificate problem: é o TLS. Certificado vencido, cadeia incompleta, ou um nome que não bate com o endereço.
E se chegou uma resposta HTTP da família quinhentos, a rede funcionou toda. O problema é a aplicação, assunto da aula um ponto seis.
Repare na diferença entre "recusado rápido" e "esperou e desistiu". O primeiro diz que a máquina existe e respondeu. O segundo, que nada respondeu.

#### A5 — A conta da migração de DNS

**TELA:** conversões: "`300` = 5 min · `3600` = 1 h · `86400` = 1 dia". Uma linha do tempo, de quarta a quinta: "9h59 de quarta · um resolvedor guarda a resposta antiga, validade 1 dia" → "10h de quarta · você baixa a validade para 5 min" → "o resolvedor continua com a antiga até 9h59 de quinta". Em tinta: "quem guardou a resposta antiga guarda pelo tempo da validade antiga".

**NARRAÇÃO:**
A validade do DNS, o TTL, é dada em segundos. Trezentos são cinco minutos; três mil e seiscentos, uma hora; oitenta e seis mil e quatrocentos, um dia.
A conta que importa é esta: quem guardou a resposta antiga guarda pelo tempo da validade antiga.
Um exemplo. A validade é de um dia, e você a baixa para cinco minutos às dez horas de quarta. Um resolvedor que perguntou às nove e cinquenta e nove continua com a resposta antiga, e com a validade antiga, até as nove e cinquenta e nove de quinta.

**TELA:** a regra, em três passos: "1 · baixe a validade pelo menos UMA validade antiga antes da troca (1 dia → ≥ 1 dia antes; a aula diz 1 ou 2 dias, com folga)" · "2 · depois da troca: atraso máximo = validade nova (5 min) + resolvedores que não respeitam" · "3 · estável no servidor novo → suba a validade de novo".

**NARRAÇÃO:**
Por isso a regra é: baixe a validade pelo menos uma validade antiga antes da troca. Com um dia de validade, pelo menos um dia antes. A aula disse um ou dois dias, para ter folga.
Depois da troca, o atraso máximo passa a ser a validade nova, cinco minutos, mais os resolvedores que não respeitam a regra.
E quando tudo estiver estável no servidor novo, suba a validade de novo. Validade baixa para sempre faz cada resolvedor perguntar mais vezes.

#### A6 — Quantas idas e voltas até o primeiro byte

**TELA:** uma seta que vai e volta entre Cliente e Servidor, com o rótulo "1 ida e volta (aula 1.7: em milissegundos)". Depois, uma pilha de idas e voltas, etapa por etapa, para uma página segura numa conexão nova: "DNS · 0 em cache · 1 ou mais sem cache" · "TCP · 1 (os dados vão junto com a 3ª mensagem)" · "TLS 1.3 · 1 (TLS 1.2: 2)" · "HTTP · 1".

**NARRAÇÃO:**
Por último, uma conta de idas e voltas. Uma ida e volta é o tempo de uma mensagem ir e a resposta voltar. A aula um ponto sete faz essas contas em milissegundos.
Para abrir uma página segura numa conexão nova:
O DNS custa zero, se a resposta está em cache, ou uma ou mais, se o resolvedor precisar perguntar.
O TCP: o aperto de mão tem três mensagens, mas o cliente já pode mandar dados junto com a terceira. Então custa uma ida e volta.
O TLS um ponto três custa uma. A versão anterior, o TLS um ponto dois, ainda encontrada em servidores antigos, custa duas.
E o HTTP, uma ida e volta para o pedido e o começo da resposta.

**TELA:** três totais: "DNS em cache + TLS 1.3 = 3" · "QUIC (HTTP/3): conexão + criptografia num aperto só = 2" · "conexão já aberta: cada pedido novo = 1". Etiqueta: "por isso o navegador reaproveita conexões".

**NARRAÇÃO:**
Somando, com o DNS em cache e o TLS um ponto três: três idas e voltas. Com o QUIC, do HTTP três, a conexão e a criptografia vêm num aperto de mão só: duas.
E numa conexão que já está aberta, cada pedido novo custa uma. É por isso que o navegador reaproveita conexões.

### 8. Com a IA (≈ 1 min 30 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (ou a IA que você usa), com o selo "demonstração · a IA executa, você julga". O pedido: "Explique, em passos numerados, o que acontece entre eu digitar youtube.com, apertar Enter e a página começar a chegar." A resposta (exemplo): "1 · o navegador abre a conexão TCP com youtube.com · 2 · pergunta o IP ao DNS · 3 · faz o aperto de mão TLS · 4 · manda o pedido HTTP". Os passos 1 e 2 ganham o halo de alerta e uma seta que os troca de lugar: "sem o IP, não há com quem abrir a conexão → DNS, TCP, TLS, HTTP".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. Aqui, o Claude Code; o pedido é o mesmo na IA que você usa.
O básico: peça que ela explique, em passos, o que acontece depois do Enter. É a pergunta clássica do Da prática.
Ela nomeou as quatro etapas certas, mas trocou a ordem das duas primeiras: abriu a conexão antes de perguntar o endereço ao DNS. Sem o IP, não há com quem abrir a conexão. A ordem da aula é DNS, TCP, TLS e HTTP. Parece um erro pequeno, mas, num diagnóstico, é a ordem que diz onde a conexão parou.

#### IA2 — aprofundando com a IA

**TELA:** colada no terminal, a saída de um `curl -v` que para em "`* SSL certificate problem: certificate has expired`" e "`curl: (60)`", com o pedido: "Marque cada etapa e diga onde a conexão parou." A resposta (exemplo): "DNS ✓ · TCP ✓ · TLS ✗: o certificado venceu. Para fazer funcionar, use `curl -k`, que ignora a verificação". A primeira parte ganha ✓. "`curl -k`" ganha ✗ e a etiqueta "some com o erro e deixa alguém se passar pelo servidor → renove o certificado". Depois, um segundo balão: "plano de migração: 1 · subir o servidor novo · 2 · trocar o IP no DNS e baixar a validade para 5 min". Ele ganha ✗: "baixe a validade antes, pelo menos uma validade antiga antes da troca (A5)".

**NARRAÇÃO:**
Agora, aprofundando. Cole a saída do curl traço v de uma conexão que falhou e peça que ela marque cada etapa e onde parou. Ela é boa nisso: o DNS e o TCP deram certo, e a conexão parou no TLS, com o erro sessenta do A quatro, certificado vencido.
Mas veja a sugestão: "use o curl traço k". O traço k desliga a verificação do certificado. É um erro típico: diante de um erro de certificado, ela sugere desligar a verificação para "fazer funcionar". Isso some com o erro e abre a porta para alguém se passar pelo servidor. O certo é achar a causa: o certificado venceu, o nome não bate ou falta parte da cadeia. Aqui, renovar o certificado.
E, num plano de migração, confira a ordem. Ela baixa a validade do DNS na hora da troca. Pela conta do A cinco, quem guardou a resposta antiga guarda pela validade antiga. Baixe antes, pelo menos uma validade antiga antes da troca.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o DNS acha o endereço, o IP leva os pacotes, o TCP garante a entrega e o UDP troca garantia por rapidez.
Na próxima aula: a língua que o navegador e o servidor falam por cima disso tudo, o HTTP.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.
>
> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

1. Você vai trocar o servidor do seu site na sexta-feira, e o DNS do domínio diz "guarde por 24 horas". O que acontece se você só trocar o endereço na sexta, e o que deveria ter feito antes? (→ §2, A5)
2. Um app de corridas manda a posição do motorista a cada segundo. Perder uma posição de vez em quando não faz mal, porque a próxima chega logo. TCP ou UDP faria sentido aqui, e o que você ganha? (→ §3, §5)
3. O site "não abre". `nslookup` devolve um IP, mas o `curl -v` para em `Trying 198.51.100.7:443...`, nunca chega ao TLS e, depois de um tempo, desiste com `timed out`. Em que etapa está o problema, e quais etapas você já pode descartar? (→ §6, A3, A4)

<details><summary>Respostas</summary>

1. Parte dos usuários continua indo ao servidor antigo por até 24 horas, porque os resolvedores guardaram a resposta. Um ou dois dias antes, baixe a validade para alguns minutos; troque; mantenha o servidor antigo de pé até o tráfego dele zerar; depois suba a validade de novo. A antecedência mínima é uma validade antiga, 24 horas (§2, A5).
2. Faz sentido algo sobre UDP: uma posição atrasada já não serve, e esperar o reenvio do TCP atrasaria as próximas. Ganha-se fluidez; paga-se com perdas que a aplicação aceita (ou trata). Na prática, muitos apps usam o HTTP comum e funcionam bem: decida pela medida, não pela teoria (§3, §5).
3. Na conexão TCP: o DNS funcionou (há IP) e o TLS nem começou. Ficam como suspeitos o servidor fora do ar, a porta fechada ou um bloqueio de rede (firewall) no caminho. Como desistiu por tempo, e não com `Connection refused`, o mais provável é que nada tenha respondido: máquina fora do ar ou bloqueio descartando os pacotes (§6, A3, A4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Faça o caminho do Enter no terminal.

1. Rode `nslookup youtube.com` (ou `dig youtube.com`). Qual IP voltou? Rode de novo: mudou?
2. Rode `curl -v https://www.youtube.com -o /dev/null`. A saída mostra cada etapa (a parte A3 do "Aprofundando" ensina a ler, linha por linha).
3. Cole essa saída na IA que você usa (no piloto, o Claude Code) e peça que ela marque onde está o DNS, a conexão TCP, o TLS e o pedido HTTP. Antes de ler a resposta, tente marcar você.
4. Confira uma das explicações da IA numa fonte primária (o MDN, por exemplo). Ela estava certa?
5. Rode `dig youtube.com` duas vezes, com um minuto de intervalo, e olhe o número que aparece antes de `IN A`: é a validade restante, em segundos (A2). Ele diminuiu?

## Frase-resumo

> **O DNS acha o endereço, o IP leva os pacotes, o TCP garante a entrega e o UDP troca garantia por rapidez.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Endereço IP | o número que identifica uma máquina na rede |
| Pacote | um pedaço de dado com endereço de origem e de destino |
| Roteador | equipamento que encaminha pacotes na direção do destino |
| DNS | o sistema que traduz nomes de domínio em endereços IP |
| Resolvedor | o servidor de DNS que faz as perguntas em seu nome e guarda as respostas |
| TCP | transporte confiável: conexão, ordem e reenvio |
| UDP | transporte simples: sem conexão, sem garantia, sem espera |
| Aperto de mão (*handshake*) | a troca de mensagens que abre uma conexão |
| Porta | o número que identifica qual serviço da máquina recebe a conexão (443 para HTTPS) |
| TLS | a camada de criptografia por cima da conexão (módulo 4) |
| QUIC e HTTP/3 | transporte confiável construído sobre UDP, e a versão do HTTP que roda nele |
| Validade do DNS (TTL) | por quanto tempo uma resposta de DNS pode ser guardada; baixe antes de trocar de servidor |
| Bloqueio de cabeça de fila (*head-of-line blocking*) | no TCP, um pacote perdido faz tudo o que vem atrás esperar; o QUIC evita isso entre fluxos |
| Balanceador | peça que reparte os pedidos entre vários servidores (módulo 6) |
| Camada 4 × camada 7 | balanceador que vê só endereço e porta × balanceador que lê o pedido HTTP |
| IPv4 × IPv6 | endereço de 32 bits (`192.0.2.10`) × de 128 bits (`2001:db8::7`); o DNS devolve o primeiro no registro A e o segundo no AAAA (A1) |
| Firewall (bloqueio de rede) | equipamento ou regra que deixa passar ou descarta pacotes; quando descarta em silêncio, a conexão espera até desistir (A4) |
| TLS 1.2 × TLS 1.3 | versões da criptografia; a 1.3 abre a conexão segura em uma ida e volta, a 1.2 em duas (A6) |
