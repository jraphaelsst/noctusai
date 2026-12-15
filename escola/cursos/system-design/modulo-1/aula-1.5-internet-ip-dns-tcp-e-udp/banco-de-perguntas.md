# Banco de perguntas — Aula 1.5 — Internet: IP, DNS, TCP e UDP

> Documentação interna (procedimento: skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Nada aqui aponta para aula posterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

### Conceitos
- endereço IP: o número que identifica a máquina → §2
- pacote e roteador; o IP entrega "do melhor jeito", sem prometer nada (perda, atraso, fora de ordem) → §2
- IPv4 (32 bits) × IPv6 (128 bits); registros A e AAAA → A1
- DNS como agenda; resolvedor; a pergunta em etapas (raiz → `.com` → servidor do domínio) → §2
- validade (TTL) e cache do DNS → §2, A5
- TCP: aperto de mão, numeração, confirmação, reenvio, reordenação, controle de ritmo → §3
- UDP: sem conexão, sem confirmação, sem reenvio → §3
- porta: o serviço dentro da máquina (443, 80, 22, 5432, 53) → §3, A1
- TLS: o aperto de mão da criptografia, acima do TCP → §4, §6
- QUIC e HTTP/3: confiabilidade refeita sobre UDP, conexão + criptografia num aperto de mão; fim do bloqueio de cabeça de fila entre fluxos → §4
- balanceador de camada 4 × camada 7 → §6

### Números e contas
- portas padrão: 443 (HTTPS), 80, 22, 5432, 53 → §3, A1
- IPv4 ≈ 4,3 bilhões de endereços (2³²) → A1
- validade em segundos (300 = 5 min; 86400 = 1 dia) e a antecedência mínima da troca = uma validade antiga → A5
- idas e voltas até o primeiro byte: DNS 0 ou mais · TCP 1 · TLS 1.3 1 (1.2: 2) · HTTP 1 = 3; com QUIC, 2; conexão reaproveitada, 1 → A6

### Como fazer
- consultar o DNS com `dig`/`nslookup` e ler a validade, o tipo e o `Query time` → A2, Exercício
- ler o `curl -v`: `*`, `>` e `<`; a ordem DNS → TCP → TLS → HTTP → A3
- diagnosticar pelo ponto onde parou e pela mensagem de erro (6, 7, 28, 60, 5xx) → §6, A4
- planejar uma migração de servidor pelo DNS → §2, A5

### Julgamento
- TCP quando tudo precisa chegar em ordem; UDP quando o dado atrasado já não serve (voz, vídeo, jogos, posição em tempo real) → §3, §5
- com UDP, toda garantia é trabalho da aplicação → §5
- camada 4 (simples, rápido, não abre o conteúdo) × camada 7 (decide pelo pedido, precisa terminar o TLS) → §6
- erro de certificado: achar a causa, nunca desligar a verificação → §8
- validade baixa ajuda na troca, mas não deve ficar para sempre → A5

### Crenças erradas
- "UDP é pior que TCP" — refutada por: a chamada de vídeo, em que esperar o reenvio trava a conversa → §3
- "o HTTP/3 roda sobre TCP" / "UDP não serve para nada confiável" — refutada por: o QUIC, que refaz a confiabilidade sobre UDP e é usado pelo YouTube → §4
- "trocou o IP no DNS, todo mundo vai junto na hora" — refutada por: o cache dos resolvedores pela validade antiga → §2, A5
- "baixei a validade agora, posso trocar agora" — refutada por: quem guardou antes guarda pela validade antiga → A5
- "erro de certificado se resolve desligando a verificação" — refutada por: isso abre a porta para alguém se passar pelo servidor → §8
- "o TLS fica na camada 4" — refutada por: o TLS fica acima do TCP e abaixo do HTTP; o balanceador de camada 7 precisa decifrá-lo para ler o pedido → §6
- "IP diferente em duas consultas = DNS quebrado" — refutada por: sites grandes mandam cada pessoa a um servidor diferente → A2
- "site não abre = servidor caiu" — refutada por: a lista de etapas; DNS, porta fechada, bloqueio e certificado falham de jeitos diferentes → §6, A4

### Casos reais
- abrir youtube.com, do Enter à página → §4
- YouTube e sites grandes usando HTTP/3 sobre QUIC → §4
- chamada de vídeo sobre UDP → §3

### Ligações
- vem da 1.4: o caminho cliente → rede → servidor; a rede pode perder e atrasar (três resultados) → aula 1.4 §3, §5
- vem da 1.1: 32 bits têm limite (IPv4) → aula 1.1 §5
- vai para a 1.6 (o HTTP por cima de tudo isso) e para a 1.7 (o custo de cada ida e volta); balanceador no módulo 6; TLS no módulo 4 (citados como próximos passos, nunca cobrados aqui)
- confunde-se com: latência × banda (1.7); TLS × TCP; resolvedor × servidor do domínio

## Objetivos

Ao final, o aluno consegue:

- **O1** explicar, em ordem, o que acontece entre o Enter e a página: DNS → TCP → TLS → HTTP → arquivos seguintes (→ §4).
- **O2** explicar o que o IP entrega e o que ele não promete, e diferenciar IPv4 de IPv6 (→ §2, A1).
- **O3** explicar o DNS em etapas e a validade, e calcular a antecedência de uma migração (→ §2, A2, A5).
- **O4** diferenciar TCP de UDP e decidir qual usar num caso novo (→ §3, §5).
- **O5** explicar o que o QUIC/HTTP/3 muda (aperto de mão único, fim do bloqueio de cabeça de fila entre fluxos) e contar as idas e voltas até o primeiro byte (→ §4, A6).
- **O6** encontrar cada etapa na saída do `dig` e do `curl -v` e diagnosticar onde a conexão parou (→ §6, A2, A3, A4).
- **O7** diferenciar balanceador de camada 4 e de camada 7 e situar o TLS entre as camadas (→ §6).
- **O8** criticar uma sugestão de IA que desliga a verificação do TLS ou migra sem olhar a validade (→ §8).

## Banco de perguntas

**P1 · O1 · explicar · → §4**
Explique, em ordem, as etapas entre você digitar `loja.exemplo` e aparecer a página, dizendo em uma frase o que cada uma resolve.
- *Gabarito:* (1) o navegador separa protocolo, nome e caminho; (2) DNS: descobre o IP do nome; (3) TCP: abre a conexão na porta 443 com o aperto de mão; (4) TLS: segundo aperto de mão, o da criptografia; (5) HTTP: o pedido da página e a resposta; (6) o navegador pede os estilos, scripts e imagens que a página cita, reaproveitando conexões.
- *Erro típico:* pôr o TLS antes do TCP, ou pular o DNS ("o navegador já sabe onde fica"). O TLS roda por cima de uma conexão que já existe, e o navegador só conhece nomes.

**P2 · O2 · explicar · → §2**
Um arquivo de 3 MB é mandado para um servidor do outro lado do país. Explique o que o IP faz com ele e o que pode dar errado só com o IP.
- *Gabarito:* o dado é quebrado em pacotes, cada um com origem e destino; cada roteador olha o destino e passa adiante, e pacotes podem ir por caminhos diferentes. O IP faz o melhor que pode, mas não promete: um pacote pode se perder, atrasar ou chegar fora de ordem. Quem conserta isso é o TCP (ou a aplicação, no UDP).
- *Erro típico:* "o IP garante que chega tudo, em ordem". Isso é o TCP, uma camada acima.

**P3 · O2 · diferenciar · → A1**
Qual a diferença entre `203.0.113.25` e `2001:db8::25`? Por que o segundo formato existe, e em que registro do DNS cada um aparece?
- *Gabarito:* o primeiro é IPv4 (32 bits, quatro números de 0 a 255; registro **A**); o segundo é IPv6 (128 bits, grupos com dois-pontos; registro **AAAA**). O IPv6 existe porque 32 bits dão cerca de 4,3 bilhões de endereços, menos que os aparelhos conectados.
- *Erro típico:* "o IPv6 é mais rápido". A diferença é o tamanho do endereço, não a velocidade.

**P4 · O3 · explicar · → §2**
Explique por que, na maioria das vezes, a etapa do DNS é praticamente instantânea, mesmo exigindo perguntas à raiz, ao `.com` e ao servidor do domínio.
- *Gabarito:* a resposta fica em cache (no resolvedor e no aparelho) pelo tempo da validade definida pelo dono do domínio. Só a primeira pergunta, ou a primeira depois de vencer a validade, faz o caminho todo.
- *Erro típico:* "porque o DNS é um servidor muito rápido". O que corta o tempo é não perguntar de novo.

**P5 · O3 · calcular · → A5**
O domínio da sua loja tem validade de `43200` segundos. A troca de servidor está marcada para sábado às 8h. (a) Quantas horas é essa validade? (b) Qual o último momento para baixar a validade para `120`? (c) Depois da troca, por quanto tempo, no máximo, um resolvedor bem-comportado ainda manda gente ao servidor antigo?
- *Gabarito:* (a) 43200 ÷ 3600 = **12 horas**. (b) pelo menos uma validade antiga antes: **sexta às 20h** (na prática, com folga, sexta de manhã). (c) a validade nova, **2 minutos**; mantenha o servidor antigo de pé até o tráfego dele zerar, por causa dos resolvedores que não respeitam a regra.
- *Erro típico:* baixar a validade no sábado às 7h55. Quem guardou às 7h50 guarda pela validade antiga, 12 horas.

**P6 · O4 · diferenciar · → §3**
Diferencie TCP e UDP em quatro pontos e dê um uso típico de cada um.
- *Gabarito:* TCP: abre conexão com aperto de mão; numera e confirma; reenvia o que se perde; reordena; diminui o ritmo quando a rede congestiona. Uso: páginas, APIs, transferência de arquivo. UDP: sem conexão, sem confirmação, sem reenvio, sem ordem; manda e segue. Uso: chamadas de voz e vídeo, jogos online, DNS.
- *Erro típico:* "TCP é seguro e UDP não". Segurança (criptografia) é o TLS; TCP × UDP é sobre garantia de entrega e ordem.

**P7 · O4 · decidir · → §3, §5**
Você está desenhando o envio de um arquivo de nota fiscal (XML) de um sistema para outro, e o placar ao vivo de um jogo de futebol num app (atualizado a cada segundo). Qual transporte faz sentido em cada caso e por quê?
- *Gabarito:* nota fiscal: TCP (ou HTTP comum por cima dele). Um byte faltando estraga o documento; esperar o reenvio é aceitável. Placar: UDP faria sentido, porque o placar atrasado é substituído pelo próximo. Na prática, HTTP comum também funciona; decida medindo. Com UDP, qualquer garantia (ordem, por exemplo) é trabalho da aplicação.
- *Erro típico:* escolher UDP para a nota "porque é mais rápido". A rapidez não vale nada se o arquivo chega incompleto.

**P8 · O5 · explicar · → §4**
Três imagens são baixadas pela mesma conexão, e um pacote da primeira se perde. Explique o que acontece com as outras duas se a conexão for TCP e se for QUIC (HTTP/3).
- *Gabarito:* no TCP, a entrega é uma fila única em ordem: o pacote perdido faz tudo o que vem atrás esperar o reenvio, inclusive as imagens 2 e 3 (bloqueio de cabeça de fila). No QUIC, cada arquivo segue no seu fluxo: só a imagem 1 espera.
- *Erro típico:* "o QUIC não perde pacote". Perde igual; o que muda é que a perda não trava os outros fluxos.

**P9 · O5 · calcular · → A6**
Primeira visita a um site, DNS já em cache. Conte as idas e voltas até o primeiro byte da página em três casos: (a) TCP + TLS 1.2; (b) TCP + TLS 1.3; (c) HTTP/3. Com 40 ms por ida e volta, quanto custa cada caso? (valores de exemplo)
- *Gabarito:* (a) TCP 1 + TLS 2 + HTTP 1 = **4** → 160 ms. (b) 1 + 1 + 1 = **3** → 120 ms. (c) QUIC 1 + HTTP 1 = **2** → 80 ms.
- *Erro típico:* contar o aperto de mão do TCP como três idas e voltas ("são três mensagens"). São três mensagens, mas o cliente manda dados junto com a terceira: custa uma.

**P10 · O6 · interpretar · → A3, A4**
A saída do `curl -v` foi esta (encurtada):
```
* Host api.exemplo.com:443 was resolved.
*   Trying 198.51.100.40:443...
* connect to 198.51.100.40 port 443 failed: Connection refused
curl: (7) Failed to connect to api.exemplo.com port 443
```
Em que etapa parou? O que você já pode descartar, e qual a suspeita principal?
- *Gabarito:* parou no TCP. O DNS funcionou (o nome virou IP). A máquina **respondeu** recusando: não há serviço ouvindo na porta 443 (serviço parado, porta errada). TLS e HTTP nem começaram. Descarte "DNS" e "máquina inexistente".
- *Erro típico:* "é bloqueio de firewall". Bloqueio que descarta em silêncio faz o curl esperar e desistir por tempo (`timed out`); a recusa rápida vem de uma máquina que respondeu.

**P11 · O6 · achar · → A2**
Na saída do `dig loja.exemplo`, apareceu `loja.exemplo. 58 IN CNAME loja.cdn.exemplo.` e, abaixo, `loja.cdn.exemplo. 20 IN A 192.0.2.80`. Onde você lê o IP final, a validade restante e o que significa o `CNAME`?
- *Gabarito:* o IP final está na linha do tipo `A`: `192.0.2.80`. A validade restante é o número da segunda coluna (58 s para o apelido, 20 s para o endereço). `CNAME` diz que `loja.exemplo` é apelido de `loja.cdn.exemplo`, e o resolvedor seguiu até o registro `A`.
- *Erro típico:* ler o 58 ou o 20 como "tempo da consulta". O tempo da consulta é a linha `Query time` no fim; a segunda coluna é a validade.

**P12 · O7 · diferenciar · → §6**
Você quer mandar `/videos/...` para um grupo de servidores e `/login` para outro. Um balanceador de camada 4 resolve? Por quê, e o que o balanceador de camada 7 precisa fazer para resolver?
- *Gabarito:* camada 4 não resolve: ela vê só endereço e porta, e repassa a conexão inteira sem abrir o conteúdo, então não enxerga o caminho. O de camada 7 lê o pedido HTTP, e para isso precisa decifrar o TLS primeiro (ele fica acima do TCP e abaixo do HTTP).
- *Erro típico:* "a camada 4 lê o caminho na porta 443". A porta diz o serviço, não o caminho do pedido.

**P13 · O8 · refutar · → §8, A4**
Um colega colou na IA o erro `curl: (60) SSL certificate problem: certificate has expired` e recebeu a sugestão "use `curl -k` (ignora a verificação) e pronto". Responda a ele.
- *Gabarito:* `-k` só esconde o sintoma: sem verificação, qualquer um no caminho pode se passar pelo servidor e ler ou trocar os dados. A mensagem já diz a causa: o certificado venceu. A correção é renovar o certificado no servidor. Se fosse o nome que não bate, seria corrigir o nome ou o certificado; se fosse a cadeia, instalar os certificados intermediários.
- *Erro típico:* "em desenvolvimento pode, e depois a gente tira". O atalho costuma ir para produção junto com o código.

**P14 · O6, O1 · decidir · → §6, A4**
Usuários relatam que "o app não carrega". Você tem 2 minutos e pode rodar um comando. Qual você roda e como cada resultado muda o que você faz a seguir?
- *Gabarito:* `curl -v https://api.exemplo.com/...` (ou o endereço real). Leitura: `Could not resolve host` → DNS (registro, domínio, resolvedor); `Connection refused` → o serviço não está ouvindo (reinício, porta); `timed out` em `Trying` → máquina fora ou bloqueio de rede; erro `(60)` → certificado; chegou `HTTP 5xx` → a rede está boa, olhe a aplicação e seus registros. Cada etapa falha de um jeito, e achar qual falhou é metade da solução.
- *Erro típico:* começar reiniciando o servidor sem saber a etapa. Se o problema é DNS ou certificado, o reinício não muda nada e gasta o tempo.

**P15 · O6, O8 · interpretar · → §8; A4**
Você colou na IA a saída `curl: (7) Failed to connect to api.exemplo.com port 443: Connection refused`. Ela respondeu: "o certificado TLS está inválido; rode com -k". O que está errado na leitura, e o que o erro quer dizer?
- *Gabarito:* o erro 7, connection refused, é do TCP: a máquina respondeu "não tem ninguém nesta porta", e a recusa veio rápido. O serviço está parado ou a porta está errada (A4). A conexão nem chegou ao TLS, então o `-k` não muda nada; e, mesmo num erro de certificado, desligar a verificação abre a porta para alguém se passar pelo servidor (§8). Confira se o serviço está de pé e escutando na 443.
- *Erro típico:* aceitar o `-k` "porque funcionou da outra vez". Ele não corrige nada, e aqui nem toca no problema.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P14 |
| O2 | P2, P3 |
| O3 | P4, P5 |
| O4 | P6, P7 |
| O5 | P8, P9 |
| O6 | P10, P11, P14, P15 |
| O7 | P12 |
| O8 | P13, P15 |

| Tipo | Perguntas |
|---|---|
| explicar | P1, P2, P4, P8 |
| calcular | P5, P9 |
| achar | P11 |
| diferenciar | P3, P6, P12 |
| decidir | P7, P14 |
| refutar | P13 |
| interpretar | P10, P15 |

Teste da aula (no roteiro): a pergunta 1 é a forma da P5, a 2 a da P7, a 3 a da P10 (variante `timed out`).

## Conferência nos dois sentidos

- Toda pergunta aponta seção que existe e ensina aquilo: o "como fazer" das P10, P11 e P14 (ler `curl -v`, ler `dig`, a mensagem de cada etapa) estava só implícito em §6 e no exercício; foi escrito em A2–A4. A conta da P5 (antecedência = uma validade antiga) estava só como "um ou dois dias antes" em §2; a regra exata foi para A5. A contagem da P9 (TLS 1.2 × 1.3, QUIC) não estava na aula; foi para A6.
- Todo objetivo tem pelo menos uma pergunta (tabela acima). Todo item do mapa tem seção.
- Nenhum ponteiro para aula posterior. As menções a módulo 4 (TLS), módulo 6 (balanceador) e 1.6/1.7 são "próximo passo", não cobrança.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; "Para aprofundar" A1–A6 no roteiro (IPv4 × IPv6 e portas; ler `dig`/`nslookup`; ler `curl -v`; a mensagem de erro de cada etapa; a conta da migração; idas e voltas até o primeiro byte); glossário ganha IPv4 × IPv6, firewall e TLS 1.2 × 1.3; teste com ponteiros, e a pergunta 3 passou a usar a saída real do `curl` (`Trying …` e `timed out`) em vez de "conectando…", que não aparece no `curl`. Narração sem mudança (1.024 palavras).
- **Lacunas que ficaram:** a saída do `curl -v` muda entre versões; o A3 avisa, mas o exemplo deve ser conferido contra a versão que o primeiro aluno tiver. O caminho físico (cabos submarinos, provedores, trocas de tráfego) não é ensinado aqui; a distância volta na 1.7.
- 2026-12-15 ("Aprofundando"): decisão do dono, sem leitura fora do vídeo e sem teto de 6 min. O "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo. Narração 1.026 → 2.192 palavras (~5,9 → ~12,5 min).
- 2026-12-15 — checagem de fatos: 2 confirmados, 1 corrigidos, 0 sem fonte (mantidos marcados). Corrigido: a nota da TELA e a narração do A3 citam o `Established connection to` do curl atual. Fontes com URL na ficha do roteiro.
- 2026-12-15 (ordem nova e "Com a IA" como demonstração, decisão do dono): a aula segue Da prática → Aprofundando → Com a IA; o §8 "Com a IA" demonstra a aula com uma IA em duas partes, IA1 (o básico) e IA2 (aprofundando), com os erros típicos antigos mantidos no IA2 (ou no IA1, quando são do básico). As perguntas que apontam para §8 continuam valendo. Nova P15 (interpretar, → §8): ler a saída da IA no nível do Aprofundando, com números diferentes dos da demonstração. Narração 2.196 → 2.364 palavras.
