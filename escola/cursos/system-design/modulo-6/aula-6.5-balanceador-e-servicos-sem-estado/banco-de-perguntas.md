# Banco de perguntas — Aula 6.5 — Balanceador de carga e serviços sem estado

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte "#### An" da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- balanceador de carga; único endereço público, servidores na rede privada → §2
- checagem de saúde → §2; ajustes (intervalo, falhas, acertos) → A1
- checagem ativa × passiva → A1
- camada 7 × camada 4; a camada 4 distribui por conexão → §2; A2 (nginx com `proxy_pass` é camada 7)
- cinco algoritmos: rodízio, rodízio com peso, menos conexões, menor tempo de resposta, afinidade → §3
- serviço sem estado; afinidade de sessão como ponte de legado → §4
- conexões longas; tempo ocioso; sinal de vida → §5
- o balanceador como ponto único de falha; par com endereço compartilhado ou serviço gerenciado → §6
- checagem rasa × profunda; vivo × pronto → §9; A3

**2. Números e contas**
- divisão por peso: parte de cada um = peso ÷ soma dos pesos → §3
- tempo para tirar um servidor ≈ intervalo × falhas seguidas; pedidos perdidos nesse tempo → A1
- sinal de vida com intervalo menor que o tempo ocioso (60 s → 25 s no exemplo) → §5
- padrões: HAProxy `inter 2s fall 3 rise 2`; nginx aberto `max_fails=1 fail_timeout=10s`; tempo ocioso comum de 60 s → A1; §5

**3. Como fazer**
- ler e escrever o bloco `upstream`/`backend` (grupo, algoritmo, peso, `check`) → A2
- mostrar qual cópia atendeu (cabeçalho com o nome da máquina; `$upstream_addr`) → A2
- medir o tempo de retirada derrubando uma cópia → A1
- escrever a rota de saúde rasa → §9; A3
- montar um balanceador na própria máquina → §7

**4. Julgamento**
- custo parecido → rodízio; custo desigual → menos conexões ou fila → §3
- conexões longas → menos conexões, reciclar conexões antigas, sinal de vida → §5
- sem estado é o alvo; afinidade só como ponte → §4
- sessão: cache/banco compartilhado (custa uma ida por pedido) ou token assinado (aula 4.3) → §4, §6
- checagem que decide tráfego olha só o processo → §9; A3
- tentar o próximo servidor é bom para leitura e perigoso para quem muda algo → A1

**5. Crenças erradas**
- "camada 4 balanceia cada pedido" — o navegador reaproveita a conexão → §2
- "afinidade de sessão resolve o estado" — três preços: carga desigual, sessão perdida, nó novo vazio → §4
- "rodízio é sempre justo" — relatório lento acumula num servidor → §3
- "com balanceador não há mais ponto único de falha" — o balanceador é um → §6
- "checagem que consulta o banco é mais cuidadosa" — tira todas as cópias juntas → §9; A3
- "depois do deploy a carga se espalha sozinha" — conexões longas não voltam → §5
- "o servidor sai da lista na primeira falha" — intervalo × falhas → A1

**6. Casos reais**
- nginx de código aberto: `least_time`, `sticky` e checagem ativa só no NGINX Plus (docs do nginx) → §3; A1
- HAProxy: `roundrobin`, `leastconn`, `source`; padrões `inter 2s`, `fall 3`, `rise 2` (docs do HAProxy) → A1; A2
- tempo ocioso de 60 s como padrão comum (nginx `proxy_read_timeout`; balanceadores gerenciados de nuvem) → §5
- Kubernetes: *readiness* tira do tráfego, *liveness* reinicia (docs do Kubernetes) → A3

**7. Ligações**
- vem de: 6.4 (horizontal, peso, estreia do balanceador); 3.1 (sessão na memória do servidor); 4.3 (sessão × token); 1.5 (TCP, conexão)
- vai para: 6.8 (tirar o trabalho lento da requisição); 7.4 e 7.5 (tentativas e idempotência); 6.6 (cache compartilhado)
- confunde-se com: camada 4/7 × qualquer "camada"; afinidade × sem estado; vivo × pronto; checagem ativa × passiva

**Lacunas encontradas e o que foi feito:**
- o exercício pede "quanto tempo o balanceador leva para tirar a cópia" sem ensinar de onde vem esse tempo → A1;
- o exercício pede explicar a configuração do balanceador sem mostrar uma → A2 (nginx e HAProxy);
- a rota de saúde só aparecia no bloco "Com a IA", sem a diferença vivo × pronto → A3.

## Objetivos

Ao final, o aluno consegue…
- **O1** · explicar o que o balanceador faz: distribuir, ser o único endereço público, conferir a saúde;
- **O2** · diferenciar camada 4 de camada 7 e prever o efeito de cada uma no navegador;
- **O3** · decidir o algoritmo pelo tipo de pedido e calcular a divisão por peso;
- **O4** · explicar por que estado no servidor atrapalha, criticar a afinidade e decidir para onde a sessão vai;
- **O5** · decidir o que fazer com conexões longas (algoritmo, reciclagem, sinal de vida);
- **O6** · calcular o tempo de retirada de um servidor e desenhar uma checagem de saúde que não derruba todas as cópias;
- **O7** · reconhecer o balanceador como ponto único de falha e as saídas;
- **O8** · encontrar, numa configuração, o algoritmo, os pesos e a checagem.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique as três coisas que o balanceador faz, além de "dividir os pedidos".
- *Gabarito:* (1) distribui os pedidos entre as cópias pelo algoritmo; (2) é o único endereço público: os servidores ficam na rede privada, fora do alcance direto da internet; (3) faz a checagem de saúde e tira da lista quem não responde, até voltar.
- *Erro típico:* parar em "divide a carga". A checagem de saúde é o que faz a horizontal sobreviver à queda de uma cópia.

**P2 · O2 · diferenciar · → §2**
Qual a diferença entre um balanceador de camada 4 e um de camada 7? Dê um caso em que só o de camada 7 serve.
- *Gabarito:* o de camada 4 só vê conexões (TCP/UDP): mais leve, mas distribui por conexão. O de camada 7 lê o pedido HTTP e pode rotear por caminho, cabeçalho ou cookie. Só o de camada 7 serve para mandar `/pagamentos` para um grupo e `/pedidos` para outro.
- *Erro típico:* "o de camada 4 é o mais rápido, então é sempre melhor". Ele não enxerga o pedido e distribui pior com conexões reaproveitadas.

**P3 · O2 · interpretar · → §2; A2**
Atrás de um balanceador de camada 4, você abre o app no navegador e faz 20 pedidos: o cabeçalho `X-Servidor` diz `api2` nos 20. Depois roda 20 vezes um comando que abre uma conexão nova a cada pedido: dá `api1`, `api2`, `api3` em rodízio. O que esses resultados dizem? E o que mudaria com um nginx com `proxy_pass` na frente?
- *Gabarito:* o balanceador está funcionando: ele distribui por **conexão**, e o navegador reaproveitou uma conexão para os 20 pedidos. O comando, abrindo uma conexão por pedido, mostra o rodízio. Com o nginx em `proxy_pass` (camada 7), cada pedido é distribuído, mesmo na mesma conexão do navegador.
- *Erro típico:* "o balanceador está quebrado" ou "o rodízio não funciona". É o efeito esperado da camada 4.

**P4 · O3 · calcular · → §3**
Três servidores com pesos 4, 1 e 1 recebem 1.800 pedidos por segundo no rodízio com peso. Quantos vão para cada um? Se o servidor de peso 4 aguenta 1.000 por segundo e os outros 300 cada, a configuração está boa?
- *Gabarito:* soma dos pesos = 6. Peso 4: 1.800 × 4/6 = 1.200; os outros: 300 cada. O grande recebe 1.200 e aguenta 1.000: está sobrecarregado, enquanto os pequenos estão no limite. Os pesos deveriam seguir a capacidade medida (1.000 : 300 : 300 ≈ 10 : 3 : 3), e a capacidade total (1.600) já é menor que o pico: falta uma cópia.
- *Erro típico:* dividir 1.800 por 3 (600 cada), ignorando os pesos; ou acertar a divisão e não comparar com a capacidade.

**P5 · O3 · decidir · → §3**
Sua API tem uma listagem de 30 ms e uma exportação em PDF que leva 8 segundos, pedida algumas vezes por minuto. O balanceador está em rodízio, e de vez em quando a listagem fica lenta em uma das cópias. O que você muda?
- *Gabarito:* os pedidos têm custo muito desigual. Duas saídas: trocar para **menos conexões** (o pedido novo vai para quem tem menos em andamento, desviando da cópia ocupada com o PDF) ou, melhor, tirar a exportação da requisição e pô-la numa fila com worker (aula 6.8 aprofunda). Rodízio só vai bem com custo parecido.
- *Erro típico:* "subir mais uma cópia". Com rodízio, os PDFs continuam caindo em cima das listagens em qualquer cópia.

**P6 · O3 · diferenciar · → §3**
Qual a diferença entre "menos conexões" e "menor tempo de resposta"? Em que situação o segundo ajuda mais?
- *Gabarito:* menos conexões olha quantos pedidos cada servidor tem em andamento; menor tempo de resposta olha quanto cada um está demorando e manda mais para o mais rápido. O segundo protege um servidor "doente" (lento mas ainda vivo), que pode ter poucas conexões e mesmo assim responder mal. Cuidado: nem todo balanceador oferece; no nginx, só na versão paga.
- *Erro típico:* tratar os dois como o mesmo critério.

**P7 · O4 · explicar · → §4; aula 3.1 §3**
Por que guardar a sessão de login na memória do servidor atrapalha quando o app passa para três cópias?
- *Gabarito:* a sessão fica só na cópia que fez o login. O próximo pedido pode cair em outra cópia, que não conhece o usuário ("quem é você?"). E se a cópia reinicia, a sessão some. Estado temporário na memória precisa ser cópia ou coisa refazível (aula 3.1); a sessão não é.
- *Erro típico:* "porque ocupa memória". O problema não é o tamanho, é que só uma cópia sabe.

**P8 · O4 · refutar · → §4**
Um colega diz: "liga a afinidade de sessão no balanceador e pronto, o problema do estado está resolvido para sempre". Responda com os três preços.
- *Gabarito:* a afinidade funciona como ponte, mas cobra: (1) carga desigual (um usuário pesado fica preso numa cópia); (2) se a cópia cai, todos amarrados a ela perdem a sessão; (3) uma cópia nova demora a receber tráfego, porque os usuários antigos continuam presos às antigas. O alvo é tirar o estado do servidor.
- *Erro típico:* aceitar porque "o usuário não percebe". Ele percebe quando a cópia cai e ele é deslogado.

**P9 · O4 · decidir · → §4, §6; aula 4.3 §5**
Você vai tirar a sessão da memória do servidor. Compare as duas saídas da aula (sessão num cache ou banco compartilhado × token assinado) e diga qual escolhe para um app em que é preciso cortar o acesso de alguém na hora.
- *Gabarito:* sessão compartilhada: custa uma ida ao cache ou ao banco por pedido, mas cortar o acesso é apagar a linha. Token assinado: qualquer cópia confere sem consultar nada, mas ele vale até vencer, então cortar na hora exige token curto + renovação canceláveis (aula 4.3). Para cortar na hora com simplicidade, sessão compartilhada.
- *Erro típico:* "token, porque é mais moderno". Esquece que o token não se cancela antes de vencer.

**P10 · O5 · decidir · → §5**
Um painel de vendas recebe atualizações por uma conexão longa; à noite, ele pode ficar até 2 minutos sem nenhuma mensagem. O balanceador corta conexões paradas depois de 60 segundos. Os usuários reclamam que o painel "congela" de madrugada. O que está acontecendo, e que intervalo você escolhe para o sinal de vida?
- *Gabarito:* depois de 60 s sem tráfego, o balanceador corta a conexão sem aviso (corte silencioso) e o painel deixa de receber. Mande um sinal de vida em intervalo bem menor que 60 s, por exemplo a cada 20–30 s, com folga para atrasos.
- *Erro típico:* escolher 60 s exatos, ou "aumentar o tempo ocioso para 2 minutos". No limite, qualquer atraso corta; e aumentar o tempo ocioso só empurra o problema para o próximo silêncio maior.

**P11 · O5 · interpretar · → §5**
Depois de um deploy que trocou a cópia 3, o painel mostra conexões abertas: cópia 1 = 4.100, cópia 2 = 3.900, cópia 3 = 40. O algoritmo é rodízio. O que esses números dizem, e o que você muda?
- *Gabarito:* conexões longas só são distribuídas quando abrem. As da cópia antiga se reconectaram nas que ficaram; ninguém tem motivo para se reconectar na nova (os 40 são só os que chegaram depois). Mude para menos conexões (as conexões novas vão para a cópia 3) e faça os servidores encerrarem com calma, de tempos em tempos, as conexões muito antigas, para a carga se espalhar.
- *Erro típico:* "a cópia 3 está com defeito". Ela está saudável; só não recebeu conexões.

**P12 · O6 · calcular · → A1**
No HAProxy, uma cópia está com `inter 3s fall 4`. Ela recebe 250 pedidos por segundo e morre de repente. Quanto tempo, mais ou menos, o balanceador leva para tirá-la, e quantos pedidos vão para ela nesse tempo? O que pode esconder essas falhas do usuário, e por que isso é perigoso num pagamento?
- *Gabarito:* ≈ 3 s × 4 = 12 s; 12 × 250 ≈ 3.000 pedidos. Tentar o próximo servidor depois da falha (como faz o `proxy_next_upstream` do nginx) esconde as falhas, mas num pedido que muda algo pode repetir a operação (um pagamento cobrado duas vezes) se o servidor morto chegou a executá-lo.
- *Erro típico:* "na primeira falha ela sai" (ignora o `fall`), ou contar só o intervalo (3 s).

**P13 · O6 · decidir · → §9; A3**
A rota `/saude` da sua API faz `SELECT 1` no banco e chama o serviço de pagamento. O banco fica lento por 15 segundos. O que acontece com as três cópias, e como você reescreve a checagem?
- *Gabarito:* as três falham a checagem juntas, o balanceador tira todas e o app inteiro cai, embora os processos estejam bem e muitas rotas nem precisassem do banco. A checagem que decide tráfego deve ser **rasa** (o processo iniciou e responde). O estado do banco e do pagamento vai para um painel e um alerta, ou uma rota de diagnóstico que o balanceador não usa.
- *Erro típico:* "melhor assim, não vai mandar pedido para uma cópia sem banco". Transforma um problema parcial em queda total.

**P14 · O6 · diferenciar · → A3**
Qual a diferença entre a checagem "vivo" e a checagem "pronto"? O que acontece quando cada uma falha?
- *Gabarito:* "vivo" pergunta se o processo responde; falhou, o processo é reiniciado (no Kubernetes, *liveness*). "Pronto" pergunta se pode receber tráfego; falhou, a cópia sai da lista de quem recebe pedidos, sem reiniciar (*readiness*). Reiniciar por causa do banco lento não conserta o banco.
- *Erro típico:* usar a mesma rota profunda para as duas, e reiniciar cópias saudáveis em cascata.

**P15 · O7 · refutar · → §6**
Um colega diz: "agora temos um balanceador e três cópias, não existe mais ponto único de falha". Responda.
- *Gabarito:* o próprio balanceador virou o ponto único de falha: tudo passa por ele. Na prática usa-se um par de balanceadores com um endereço que passa de um para o outro, ou um balanceador gerenciado pela nuvem.
- *Erro típico:* concordar, porque "as cópias se cobrem". As cópias se cobrem, mas o caminho até elas é um só.

**P16 · O8 · achar · → A2**
Abaixo, a configuração do balanceador do clone:
```
upstream api {
    server api1:8000 weight=2;
    server api2:8000;
}
```
Que algoritmo ele usa? Que parte dos pedidos vai para `api1`? Onde você escreveria a troca para "menos conexões"? E como confirmar, no navegador, qual cópia atendeu?
- *Gabarito:* nenhuma linha de algoritmo → rodízio (com peso). `api1` recebe 2/3 dos pedidos. A troca é a linha `least_conn;` dentro do bloco `upstream`. Para confirmar, a API devolve um cabeçalho com o nome da máquina (ou o nginx devolve `$upstream_addr` com `add_header`), visto nas ferramentas do navegador.
- *Erro típico:* achar que, sem linha de algoritmo, "ele escolhe aleatório" ou que o peso 2 significa "2 pedidos por segundo".

**P17 · O6 · interpretar · → §9, A1, A3**
A IA entregou, para um nginx de código aberto, um `upstream` com `least_conn`, um `location` com `proxy_pass http://api; health_check interval=5;` e uma rota `/saude` que roda `SELECT 1` no banco e consulta o Redis. Aponte o que está certo e os dois problemas.
- *Gabarito:* o grupo, o algoritmo e o `proxy_pass` estão certos. `health_check` é diretiva do NGINX Plus: o nginx de código aberto só faz checagem passiva (e a configuração nem carrega com essa linha). E a rota de saúde é profunda: se o banco ou o Redis ficam lentos, todas as cópias falham juntas e o balanceador tira todas de uma vez. A checagem que decide o tráfego olha só o próprio processo; o estado do banco vai para um painel e um alerta.
- *Erro típico:* achar que checar o banco na rota de saúde é "mais cuidadoso".

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1 · O2: P2, P3 · O3: P4, P5, P6 · O4: P7, P8, P9 · O5: P10, P11 · O6: P12, P13, P14, P17 · O7: P15 · O8: P16 (e P3).
- Tipo → perguntas: explicar P1, P7 · calcular P4, P12 · achar P16 · diferenciar P2, P6, P14 · decidir P5, P9, P10, P13 · refutar P8, P15 · interpretar P3, P11, P17. Total: 17.
- Ponteiros externos: aula 3.1 §3 (sessão na memória do servidor; conferida), aula 4.3 §5 (sessão × token, corte de acesso; conferida). Ambas anteriores à 6.5. Menções à 6.8 e à 7.5 ficam só como "aprofunda depois", sem cobrança.
- Teste da aula: mantidas as 3 perguntas do roteiro, agora com ponteiro (→ §3; → §5; → §2); equivalem a P5, P11 e P3.
- Item do mapa sem seção: nenhum. Releitura como aluno: P12 depende de A1 (conta e padrões ensinados ali); P16 depende de A2.

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): narração sem mudança (900 palavras antes e depois). Criado o "Para aprofundar" com A1 (tempo para tirar um servidor: intervalo × falhas, padrões do HAProxy, checagem passiva do nginx aberto, tentativa no próximo servidor), A2 (ler a configuração do nginx e do HAProxy; mostrar qual cópia atendeu) e A3 (checagem rasa × profunda; vivo × pronto). Glossário com checagem passiva, rasa × profunda e vivo × pronto. Teste da aula com ponteiros. Nenhum erro de precisão encontrado no conteúdo existente. Lacuna que ficou: o par de balanceadores com endereço compartilhado (§6) é só nomeado, sem o como fazer (VRRP/keepalived); não é cobrado além do conceito (destino: módulo 7, confiabilidade, se o dono quiser o como fazer).
- 2026-12-15 ("Aprofundando"): "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (sem teto de tempo, decisão do dono); os itens A1… viraram partes `#### An` com TELA e NARRAÇÃO, sem perder conteúdo; os ponteiros `→ An` continuam valendo. Narração da aula: 1.608 palavras (Aprofundando: 708).
- 2026-12-15 (Com a IA como demonstração): a seção §9 (Com a IA) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos antigos mantidos; os ponteiros para §9 continuam valendo; +1 pergunta de interpretar a saída da IA (P17, → §9).
