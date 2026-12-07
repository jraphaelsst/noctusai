# Aula 1.5 — Internet: IP, DNS, TCP e UDP

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~5,9 min de narração (≈ 1.026 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica o que acontece entre digitar um endereço e a página chegar: DNS, endereço IP, porta, conexão TCP (e quando UDP), criptografia e o pedido HTTP. |
| Pré-requisito | Aula 1.4 |
| Fontes (internas, não narradas) | S3 L03 (fase 1, tópico 11: internet, DNS, URL, portas, TCP/UDP) · S3 insights I1-30, I1-31, I1-33, I1-45 · RFC 791 (IP), RFC 9293 (TCP), RFC 768 (UDP), RFC 1034/1035 (DNS), RFC 9000 (QUIC), RFC 9114 (HTTP/3), RFC 8446 (TLS 1.3) · MDN, "How the web works". Endereços IP de exemplo tirados das faixas reservadas para documentação (RFC 5737). · E1, vídeo `E1:V13` [13:30–16:01] (camadas 4 e 7 aplicadas ao balanceador) · versão precisa: o TLS fica acima do TCP (não na camada 4, como o vídeo agrupa); o ganho do L4 é não abrir o conteúdo, e o L7 precisa terminar o TLS para ler o HTTP · documentação do nginx e do HAProxy (modos TCP e HTTP) · RFC 1035 e RFC 2181 (TTL do DNS) e prática de migração (baixar a validade antes da troca) · RFC 9000 §2 (fluxos independentes; fim do bloqueio de cabeça de fila entre fluxos) · RFC 6125 / RFC 9525 (verificação do nome do certificado) |
| Aplicação de referência | abrir youtube.com · uma chamada de vídeo (UDP), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" ganha o gancho do balanceador de camada 4 × camada 7, com o TLS no lugar certo (acima do TCP) · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): QUIC sem bloqueio de cabeça de fila entre fluxos; seção 2 ganha a validade do DNS na migração (baixar antes, servidor antigo de pé até zerar); bloco novo "Com a IA" (não desligar a verificação do TLS); teste reescrito com cenários; exercício ganha a leitura da validade no `dig` |
| Produção (vídeo) | não produzida |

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

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "marque nesta saída do `curl -v` onde está cada etapa, e onde ela parou". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "erro de certificado resolvido desligando a verificação ✗" e "troca de servidor só pelo DNS, sem olhar a validade ✗".

**NARRAÇÃO:**
Com a IA, cole a saída de um comando como o `curl` e peça que ela marque cada etapa e onde a conexão parou. Ela é boa nisso.
Agora, dois erros comuns. Diante de um erro de certificado, é frequente a IA sugerir desligar a verificação do TLS para "fazer funcionar". Isso some com o erro e abre a porta para alguém se passar pelo servidor. O certo é achar a causa: o certificado venceu, o nome não bate, falta a cadeia.
E, numa migração, confira se o plano baixa a validade do DNS antes da troca.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o DNS acha o endereço, o IP leva os pacotes, o TCP garante a entrega e o UDP troca garantia por rapidez.
Na próxima aula: a língua que o navegador e o servidor falam por cima disso tudo, o HTTP.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você vai trocar o servidor do seu site na sexta-feira, e o DNS do domínio diz "guarde por 24 horas". O que acontece se você só trocar o endereço na sexta, e o que deveria ter feito antes?
2. Um app de corridas manda a posição do motorista a cada segundo. Perder uma posição de vez em quando não faz mal, porque a próxima chega logo. TCP ou UDP faria sentido aqui, e o que você ganha?
3. O site "não abre". `nslookup` devolve um IP, mas o `curl` para em "conectando…" e nunca chega ao TLS. Em que etapa está o problema, e quais etapas você já pode descartar?

<details><summary>Respostas</summary>

1. Parte dos usuários continua indo ao servidor antigo por até 24 horas, porque os resolvedores guardaram a resposta. Um ou dois dias antes, baixe a validade para alguns minutos; troque; mantenha o servidor antigo de pé até o tráfego dele zerar; depois suba a validade de novo.
2. Faz sentido algo sobre UDP: uma posição atrasada já não serve, e esperar o reenvio do TCP atrasaria as próximas. Ganha-se fluidez; paga-se com perdas que a aplicação aceita (ou trata). Na prática, muitos apps usam o HTTP comum e funcionam bem: decida pela medida, não pela teoria.
3. Na conexão TCP: o DNS funcionou (há IP) e o TLS nem começou. Ficam como suspeitos o servidor fora do ar, a porta fechada ou um bloqueio de rede (firewall) no caminho.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Faça o caminho do Enter no terminal.

1. Rode `nslookup youtube.com` (ou `dig youtube.com`). Qual IP voltou? Rode de novo: mudou?
2. Rode `curl -v https://www.youtube.com -o /dev/null`. A saída mostra cada etapa.
3. Cole essa saída na IA que você usa (no piloto, o Claude Code) e peça que ela marque onde está o DNS, a conexão TCP, o TLS e o pedido HTTP. Antes de ler a resposta, tente marcar você.
4. Confira uma das explicações da IA numa fonte primária (o MDN, por exemplo). Ela estava certa?
5. Rode `dig youtube.com` duas vezes, com um minuto de intervalo, e olhe o número que aparece antes de `IN A`: é a validade restante, em segundos. Ele diminuiu?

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
