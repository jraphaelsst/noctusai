# Banco de perguntas — Aula 15.1 — O roteiro da entrevista de system design

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte An da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**Conceitos**
- as oito estações do roteiro, na ordem, e o que cada uma entrega → §2, §3, §4
- "o que este problema testa?" (funcionalidade, contenção, leitura pesada, tempo real) → §2, §6
- entidade; metadado × blob (bytes) → §2
- desenho ingênuo → lista numerada de problemas → uma correção por vez → §3
- banco escolhido **depois** do padrão de acesso → §4
- trade-off com "o número que faria mudar de ideia" → §4, A4
- rubrica da entrevista (9 linhas × 0–3; critério "justificado com um número") → Rubrica

**Números e contas**
- 1 dia ≈ 86.400 s ≈ 10⁵ s; 1 milhão por dia ≈ 12 por segundo → §2
- fator de pico (2 a 10 vezes a média) → §2; aula 5.5 §4
- ordens de grandeza: banco relacional comum, milhares de escritas simples/s; cache em memória, ~100 mil operações/s por máquina → §2, A2
- armazenamento = tamanho × itens/dia × 365 × anos × cópias → A1; aula 5.5 §3
- banda = bytes por resposta × QPS × 8 (bits ≠ bytes) → A1, §8
- divisão típica dos 45 minutos (5 · 5 · 5 · 15 · 10 · 5) → §5
- limiar da prova do Nível 3: nenhuma etapa com 0 e ≥ 18 de 27 → Rubrica

**Como fazer**
- montar a estimativa em três contas (vazão, armazenamento, banda) com unidade em cada linha → A1
- conferir um número de bolso: `pgbench` (ler `tps = …`, sabendo que a transação padrão tem 5 comandos) e `redis-benchmark -t set,get -n 100000 -q` (ler `requests per second`) → A2
- teste da pergunta: "se a resposta for A ou B, o desenho muda?"; e, quando o entrevistador diz "você decide", assumir um número e escrevê-lo → A3
- escrever a frase de trade-off em três partes → A4
- combinar o aprofundamento em voz alta ("quer que eu aprofunde X ou Y?") → §6
- dar nota a si mesmo com a rubrica → Rubrica

**Julgamento**
- quando a conta fica bem abaixo dos números de bolso, o desenho simples serve → §2, §4
- pergunta só o que muda o desenho (entrevista) × esclarecer tudo (cliente real) → §2; aula 5.1 §4
- o roteiro é andaime: dá para fundir a estimativa ao desenho (placar), não dá para pular o raciocínio → §5
- deixar pontos no raso de propósito, e dizer → §5
- qual conta pesa depende do caso (às vezes a banda, não a vazão) → A1

**Crenças erradas (e o caso que refuta)**
- "sênior desenha logo a arquitetura final, cheia de peças" → caso do Drive: 35 escritas/s, banco relacional comum resolve; balanceadores e réplicas "não eram o que o problema testava" → §4, §6
- "o banco se escolhe primeiro" → mesmo caso: a conta é que desclassificou o banco distribuído → §4
- "estimativa boa calcula tudo, com precisão" → só o que machuca, em ordem de grandeza → §2; aula 5.5 §5
- "guardar o vídeo no banco, junto com o título, simplifica" → metadado × bytes: backup e réplicas incham → §2, Teste
- "a conta da IA está certa porque parece certa" → troca de unidade: por dia × por segundo, GB × Gb (8×) → §8
- "o roteiro é rígido" → placar: estimativa feita ao longo do desenho → §5

**Casos reais**
- o caso do Drive no material de casos do curso (E1): 3 milhões de envios/dia ≈ 35 escritas/s → §4, §6
- três "faros": Drive (funcionalidade), ingressos (contenção), encurtador (identificadores e leitura pesada) → §2
- placar ao vivo de uma Copa como desenho ingênuo + três problemas → §3

**Ligações**
- vem de: 5.1 (perguntas), 5.2 (requisitos), 5.5 (guardanapo, pico, tráfego de fundo), 5.6 (leitura × escrita), 8.5 (escolher banco por números), 6.6 (cache) → citadas em §2–§4, A1–A3
- vai para: todas as aulas 15.2–15.8 (o trilho no topo) e a prova do Nível 3 / projeto final 16.2 (a rubrica)
- confunde-se com: estimativa de **prazo** (aula 5.5 §5), que é outra coisa; "aprofundar" com "escalar tudo"

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que cada estação do roteiro entrega e por que a ordem importa (o que testa antes de desenhar; banco depois do padrão de acesso).
- **O2** calcular vazão média e de pico, armazenamento e banda com números de bolso e unidade certa.
- **O3** diferenciar metadado × bytes, e pergunta que muda o desenho × pergunta que não muda.
- **O4** decidir, num caso novo, o que o problema testa e onde gastar os 45 minutos.
- **O5** aplicar o laço ingênuo → problemas numerados → uma correção por vez.
- **O6** criticar um desenho ou uma estimativa (de colega ou de IA) que não tem número ou troca a unidade.
- **O7** fechar um trade-off com o número que faria mudar de ideia, e se avaliar pela rubrica.
- **O8** encontrar e medir: conferir um número de bolso com `pgbench` ou `redis-benchmark` e ler a linha certa da saída.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · explicar · → §2, §6**
Explique por que a estação "o que este problema testa?" vem antes das perguntas e da estimativa, e não depois do desenho.
- *Gabarito:* ela decide **onde** gastar o tempo e quais perguntas e contas importam. No Drive, saber que o desafio é enviar arquivos grandes e sincronizar manda o tempo para o envio e a sincronização; descoberto depois do desenho, o tempo já foi gasto em balanceador e réplicas.
- *Erro típico:* "é só para quebrar o gelo". Trata a estação como cortesia, quando ela é a que distribui os 45 minutos.

**B2 · O1 · explicar · → §4**
Por que o banco aparece **depois** do padrão de acesso no roteiro?
- *Gabarito:* porque o banco certo depende de quantas escritas, quantas leituras e quais consultas. No caso do Drive, a conta (≈ 35 escritas/s) desclassificou o banco distribuído que parecia óbvio. Escolher antes é escolher pelo nome.
- *Erro típico:* "porque o banco é detalhe de implementação". Não é detalhe; é decisão cara, e por isso precisa do número antes.

**B3 · O2 · calcular · → §2; aula 5.5 §4**
Um app de delivery recebe 8 milhões de pedidos por dia, com pico 6 vezes a média no almoço. Quantas escritas por segundo na média e no pico? Um banco relacional comum dá conta?
- *Gabarito:* 8.000.000 ÷ 86.400 ≈ **93/s**; × 6 ≈ **555/s** no pico. Abaixo de "milhares de escritas simples por segundo": um banco relacional comum, bem indexado, dá conta, e o desenho simples serve.
- *Erro típico:* parar na média (93/s) ou dividir por 3.600 (um hora) e achar ≈ 2.200/s, concluindo que precisa particionar.

**B4 · O2 · calcular · → A1**
Um app de fotos recebe 20 milhões de envios por dia, foto média de 3 MB, guardadas por 5 anos, com 3 cópias. Metadado de 500 bytes por foto. Calcule o armazenamento dos bytes e o do metadado, e diga onde cada um mora.
- *Gabarito:* bytes: 20 M × 3 MB = 60 TB/dia; × 365 ≈ 21,9 PB/ano; × 5 ≈ 110 PB; × 3 cópias ≈ **330 PB** → armazenamento de arquivos. Metadado: 20 M × 365 × 5 ≈ 36,5 bilhões de linhas × 500 B ≈ **18 TB** (antes das cópias) → banco (grande, mas da ordem que um banco particionado guarda). Sem contar as cópias, os bytes são uns 6.000 vezes o metadado: é o motivo da separação.
- *Erro típico:* esquecer as cópias ou a retenção, ou somar bytes e metadado num número só, perdendo a conclusão de onde cada um mora.

**B5 · O2 · calcular · → A1, §8**
Cada visualização de página baixa 250 KB. No pico, são 4.000 visualizações por segundo. Quanto de banda de saída, em Gbps?
- *Gabarito:* 250 KB × 4.000 = 1.000 MB/s = 1 GB/s; × 8 = **8 Gbps**. Isso passa de um link de 1 Gbps com folga: CDN entra na conversa (aula 6.7).
- *Erro típico:* responder "1 Gbps" esquecendo o × 8 (bytes → bits). É exatamente a troca GB × Gb que a aula manda conferir.

**B6 · O3 · diferenciar · → §2**
Qual a diferença entre o metadado e o blob de um vídeo? Dê um exemplo de cada e diga onde mora.
- *Gabarito:* metadado: título, dono, tamanho, data, pequeno e consultável → banco de dados. Blob: os bytes do vídeo, grandes e lidos inteiros → armazenamento de arquivos. São duas entidades com dois destinos.
- *Erro típico:* "o metadado é a miniatura". A miniatura também é blob (bytes de imagem); metadado é informação **sobre** o arquivo.

**B7 · O3 · diferenciar · → A3; §2**
Num "projete um app de podcasts", quais destas perguntas mudam o desenho, e por quê? (a) "O áudio pode ter 3 horas?" (b) "O ouvinte pode favoritar um episódio?" (c) "Quantas vezes um episódio é ouvido para cada um publicado?" (d) "A cor do player é configurável?"
- *Gabarito:* (a) muda: arquivo grande e longo pesa no armazenamento e na banda (A1). (c) muda: proporção leitura × escrita decide cache e cópias (aula 5.6). (b) e (d) não mudam o desenho: são mais um endpoint ou só tela. Teste: "se a resposta for A ou B, o desenho muda?".
- *Erro típico:* achar que toda pergunta conta ponto. Pergunta que não muda o desenho gasta tempo e mostra falta de foco.

**B8 · O4 · decidir · → §2, §4, §5; aula 12.1 §4**
"Projete o sistema de reserva de salas de reunião de uma empresa de 3.000 funcionários." O que este problema testa e quanto tempo você gasta com escala?
- *Gabarito:* o volume é minúsculo (alguns milhares de reservas por dia, bem menos de 1 escrita/s), então escala não é o desafio. O que ele testa é **contenção leve**: duas pessoas reservando a mesma sala no mesmo horário (o banco como barreira). Gasto quase nada em escala, digo isso em voz alta com o número, e aprofundo a regra de conflito.
- *Erro típico:* desenhar balanceador, réplicas e cache por reflexo. É o mesmo erro do caso do Drive.

**B9 · O4 · decidir · → §5, §6**
Você está no minuto 28, terminou o desenho ingênuo e as correções, e o entrevistador ficou em silêncio. O que você faz agora?
- *Gabarito:* proponho o aprofundamento em voz alta, escolhendo o ponto que o problema testa e oferecendo a outra opção: "quer que eu aprofunde X ou Y?". Pela divisão típica, ainda tenho ~10 min para aprofundar e ~5 para trade-offs; deixo o resto no raso e digo que deixei.
- *Erro típico:* começar a aprofundar tudo ao mesmo tempo, ou ficar esperando. O silêncio é a deixa para combinar o caminho.

**B10 · O5 · explicar · → §3**
Por que desenhar primeiro o ingênuo, listar os problemas e corrigir um por vez, em vez de mostrar logo o desenho final?
- *Gabarito:* cada correção fica ligada ao problema que ela resolve, então o entrevistador vê o raciocínio (por que o cache está ali, por que a réplica). O desenho final de uma vez só mostra memória, e não deixa ver se você sabe **por que** cada peça existe.
- *Erro típico:* "porque o ingênuo é mais rápido de desenhar". A rapidez é efeito colateral; o ponto é ligar peça a problema.

**B11 · O5 · decidir · → §3**
Desenho ingênuo de um ranking de jogo online: cada abertura da tela de ranking faz `ORDER BY pontos LIMIT 100` sobre 50 milhões de jogadores. Liste três problemas numerados e diga qual corrige primeiro e com qual peça.
- *Gabarito:* 1. a mesma ordenação cara recalculada a cada abertura; 2. milhões de telas abrindo ao mesmo tempo no fim de uma partida; 3. um servidor só. Corrijo o 1 primeiro: o top 100 pronto vai para o **cache** (atualizado de tempos em tempos), e o problema 1 sai da lista; o gargalo pula para a próxima peça.
- *Erro típico:* corrigir três coisas de uma vez ("cache, réplicas e balanceador"), sem dizer qual problema cada uma resolve. Na rubrica, isso não passa de 2 na linha 7.

**B12 · O6 · refutar · → §4, §6**
Um colega diz: "em entrevista de sênior, o certo é já começar com banco distribuído, fila e microsserviços; quem desenha simples parece júnior". Responda com o caso da aula.
- *Gabarito:* no caso do Drive, a conta deu ≈ 35 escritas/s e a conclusão foi que um banco relacional comum resolve; o desafio real era enviar arquivos grandes e sincronizar. Quem gastou o tempo em balanceador e réplicas errou o que o problema testava. Sênior é quem justifica cada peça com um número.
- *Erro típico:* responder "depende" sem número. A refutação precisa do caso e da conta.

**B13 · O6 · interpretar · → §8, A1; aula 5.5 §8**
Uma IA entregou esta estimativa para um app de vídeos curtos: "50 milhões de visualizações por dia → 50.000.000 ÷ 86.400 ≈ 580 por segundo. Cada vídeo tem 4 MB → banda de 580 × 4 = 2.320 Mbps ≈ 2,3 Gbps." O que está errado e qual o número certo (sem pico)?
- *Gabarito:* a vazão está certa (≈ 580/s). A banda trocou unidade: 580 × 4 **MB** = 2.320 **MB/s**, e só então × 8 ≈ **18.560 Mbps ≈ 18,6 Gbps**. A IA chamou megabytes de megabits e errou 8 vezes. Falta também o fator de pico.
- *Erro típico:* aceitar o 2,3 Gbps porque "a divisão por 86.400 está certa". Conta parcialmente certa é o vício que a aula manda conferir.

**B14 · O7 · decidir · → §4, A4; Rubrica linha 9**
Sua conta deu 180 leituras por segundo no pico para o perfil do usuário, e você decidiu **não** usar cache. Escreva a frase de trade-off que tira 3 na linha 9 da rubrica.
- *Gabarito:* "Não uso cache porque são 180 leituras/s no pico, que o banco atende com índice; ganho simplicidade e nenhum dado velho; pago carga no banco; coloco cache se as leituras passarem de alguns milhares por segundo ou se o p95 da leitura passar do alvo." Três partes: número que justifica, custo, número que muda.
- *Erro típico:* "não uso cache porque não precisa". Sem número, a decisão não passa de 2 (critério transversal).

**B15 · O7 · interpretar · → Rubrica**
Um candidato: perguntou "quantos usuários?" e anotou "10 milhões"; fez a conta de escritas sem pico; separou metadado e bytes; desenhou o ingênuo e listou problemas, mas corrigiu três de uma vez; não falou de trade-offs. Dê a nota das linhas 2, 3, 4, 7 e 9.
- *Gabarito:* linha 2 = **3** (perguntou o que muda e registrou com número; se a pergunta não mudasse o desenho, seria 1); linha 3 = **2** (conta do que machuca, sem pico); linha 4 = **3** (separou metadado dos bytes); linha 7 = **2** (listou e corrigiu alguns, mas não um por vez); linha 9 = **0** (não diz o que paga).
- *Erro típico:* dar 3 na linha 7 porque "chegou ao desenho certo". A linha mede o laço (um problema por vez), não o desenho final.

**B16 · O8 · achar · → A2**
Você quer saber se o Postgres de homologação aguenta a ordem de grandeza da sua estimativa. Que ferramenta usa, que comando roda e que linha da saída lê? Que cuidado tem ao comparar com "escritas simples por segundo"?
- *Gabarito:* `pgbench`: `pgbench -i -s 10 banco` para criar as tabelas e `pgbench -c 10 -j 2 -T 60 banco` para rodar; leio `tps = …`. Cuidado: a transação padrão tem cinco comandos (três atualizações, uma leitura, uma inserção), então tps ≠ escritas simples por segundo; o número serve para ordem de grandeza e comparação, e o número de verdade vem do teste de carga com o meu padrão de acesso.
- *Erro típico:* copiar o tps como "escritas por segundo" da estimativa, ou rodar o `redis-benchmark` na mesma máquina e tratar o resultado como o que a aplicação verá pela rede.

**B17 · O6 · interpretar · → §8 (IA2), A1**
Você pediu à IA, no papel de candidato, a banda de um app com páginas de 400 KB e pico de 250 req/s. Ela respondeu: "400 KB × 250 = 100 MB/s; cabe com folga num link de 1 Gbps". O que está errado, qual é a banda certa e o que muda no desenho?
- *Gabarito:* Faltou o × 8: rede se mede em bits. 100 MB/s × 8 = 800 Mbps, quase todo o link de 1 Gbps, sem folga para o pico seguinte. A conta que pesa é a de banda, e ela puxa a CDN.
- *Erro típico:* aceitar a conta porque a multiplicação está certa; o erro é de unidade, não de aritmética.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar).** Narração sem mudança (1.013 palavras). Criado o "Para aprofundar" com A1 (cadeia vazão → armazenamento → banda, com bits × bytes), A2 (de onde vêm os números de bolso e como conferir com `pgbench` e `redis-benchmark`), A3 (teste da pergunta que muda o desenho; "você decide" → assumir e escrever o número), A4 (frase de trade-off em três partes). Glossário: QPS, banda, tráfego de fundo. Teste da aula mantido, agora com ponteiros. Nenhum erro de precisão encontrado no conteúdo existente.
- **Lacunas que ficaram:** o caso do Drive vem do material E1 (interno), não de fonte pública datada; os números de bolso são ordens de grandeza típicas nossas (o A2 diz como medir). O limiar da prova (18/27) segue como proposta para o dono avaliar.
- **2026-12-15 (decisão do dono: tudo dentro da aula).** O "Para aprofundar" (leitura fora do vídeo) virou a seção narrada §7 "Aprofundando", com as mesmas partes A1… (TELA + NARRAÇÃO, nada de conteúdo perdido); os ponteiros `→ An` continuam valendo e agora apontam para partes narradas. Sem teto de tempo: narração total 1.811 palavras (≈ 10,3 min), dos quais 797 na seção "Aprofundando".
- **2026-12-15 (ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração).** A §8 "Com a IA" passou a IA1 (o básico com a IA: o pedido, a resposta e o que conferir) e IA2 (aprofundando com a IA: partes A1 e outras aplicadas com a IA, com os erros típicos de antes mantidos). Ponteiros `→ §8` continuam valendo. Nova pergunta B17 (interpretar a saída da IA, → §8 IA2). Narração total 1811 → 2045 palavras (330 na seção "Com a IA").
