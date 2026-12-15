# Banco de perguntas — Aula 7.2 — Redundância e failover

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- Ponto único de falha (SPOF) → §1
- Redundância e failover → §2
- Checagem de saúde → §2, §6, A6
- Réplica do banco e promoção → §2
- Replicação síncrona × assíncrona (e por que as últimas escritas se perdem) → §2, A3
- Folga para perder uma cópia (N+1) → §2, A1
- Cérebro dividido e tirar o antigo de cena (*fencing*) → §2, A7
- Redundância geográfica; zona × região → §3, A4
- Falha de modo comum; diversidade → §4

### Números e contas
- Limite de uso por cópia para perder uma: (N − 1) ÷ N → §2, A1
- Carga das que sobram: uso × N ÷ (N − 1) → §2, A1
- Tempo de failover = detectar + decidir/promover + o cliente achar o novo caminho (TTL) → §3, A2
- Ariane 5: a reserva caiu um ciclo de dados (de 72 ms) antes da principal; as conclusões do relatório dizem ~0,05 s → §4

### Como fazer
- Marcar pontos únicos de falha num desenho → §1, §6 (exercício)
- Ver o TTL de um nome com `dig` e ler a saída → A5 (o comando aparece na aula 1.5)
- Escrever a checagem de saúde certa, com limites para tirar e devolver → §6, A6
- Listar o que as cópias compartilham (modo comum) → §4

### Julgamento
- Escalar por disponibilidade, não só por volume → §6
- Cache sozinho também é ponto único → §6
- Checagem que mente × checagem que derruba tudo → §6, A6
- Síncrona para o que não pode perder, assíncrona para o que aceita perder segundos → A3
- Failover não exercitado é esperança, não plano → §5

### Crenças erradas (com o caso que refuta)
- "Duas cópias = protegido" → refuta: Ariane 5, as duas unidades com o mesmo programa → §4
- "Três servidores = redundância" (a 80%) → refuta: a conta das que sobram → §2, A1
- "O balanceador manda o tráfego para a outra região" → refuta: ele caiu junto; a troca é no DNS ou no balanceador global → §3
- "A troca por DNS é instantânea" → refuta: o TTL guardado nos clientes → §3, A5
- "Promover a réplica não perde nada" → refuta: replicação assíncrona → §2, A3
- "Se o principal não responde, está morto" → refuta: corte de rede e cérebro dividido → §2, A7
- "Mais de um servidor é só para volume" → refuta: o placar ao vivo → §6

### Casos reais
- Ariane 5, voo 501 (relatório Lions, 1996): redundância com o mesmo software → §4
- Padrões públicos de nuvem: zonas de disponibilidade dentro de uma região → A4

### Ligações
- Vem de: aula 7.1 (hardware independente × software sistemático) → aula 7.1 §3; aula 6.5 (balanceador, serviço sem estado) → aula 6.5 §2, §4; aula 1.5 (DNS e TTL) → aula 1.5 §2
- Vai para: 7.3 (medir em noves), 7.7 (entregar aos poucos contra o modo comum), 7.8 (exercitar o failover), módulo 11 (replicação), módulo 12 (cérebro dividido e consenso) — não cobrados aqui
- Confunde-se com: backup (cópia para restaurar depois) × réplica (cópia viva para assumir agora) → A3

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o ponto único de falha e como redundância e failover funcionam em servidores sem estado e no banco (§1, §2, §6)
- **O2** calcular a folga para perder uma cópia e o tempo de um failover (A1, A2)
- **O3** diferenciar replicação síncrona de assíncrona, e zona de região (A3, A4)
- **O4** encontrar o TTL de um nome com `dig` e interpretar a saída (A5)
- **O5** decidir como escrever a checagem de saúde (§6, A6)
- **O6** criticar uma redundância que falha junto, achando o modo comum (§4)
- **O7** explicar o cérebro dividido e o que o failover precisa garantir (§2, A7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que trocar um servidor de aplicação que caiu é simples, e trocar o banco principal é difícil.
- *Gabarito:* o servidor sem estado não guarda nada que os outros não tenham: o balanceador só para de mandar pedidos para ele. O banco guarda o estado: a troca exige uma réplica com os dados, alguém que decida que o principal morreu, a promoção, avisar a aplicação, e aceitar que as últimas escritas podem não ter chegado.
- *Erro típico:* "é igual, põe um balanceador na frente do banco". Balancear escritas entre dois bancos que não se combinam produz dois principais.

**P2 · O2 · calcular · → §2, A1**
Cinco servidores atendem o pico a 70% de CPU cada. O sistema aguenta perder um? E dois? Qual o limite de uso por servidor para perder um?
- *Gabarito:* perdendo um: 70 × 5 ÷ 4 = **87,5%**, aguenta, mas sem folga nenhuma. Perdendo dois: 70 × 5 ÷ 3 ≈ **117%**, satura. Limite para perder um: (5 − 1) ÷ 5 = **80%**, na prática um pouco abaixo.
- *Erro típico:* "cada um perde 20%, então sobem para 90%" (somar o que sobrou em vez de redistribuir a carga inteira) ou usar o limite de 66% do exemplo de três servidores. O limite depende de N.

**P3 · O2 · calcular · → A2**
O DNS global checa cada região a cada 5 s e tira a região depois de 3 falhas seguidas. O TTL do nome é 120 s. A região A cai. Quanto tempo, no pior caso, um usuário ainda pode ser mandado para a região morta?
- *Gabarito:* detecção até ~15 s (3 × 5 s) + até 120 s do TTL guardado no cliente ≈ **2 min 15 s**, fora o tempo de promover o banco, se ele estava na região A. Alguns clientes guardam a resposta por mais tempo que o TTL.
- *Erro típico:* responder só 15 s. A checagem só muda a resposta **nova** do DNS; quem já tinha a resposta antiga usa ela até o TTL vencer.

**P4 · O3 · diferenciar · → A3**
Qual a diferença entre replicação síncrona e assíncrona? Qual você usaria para o saldo de uma carteira digital, e qual para a contagem de visualizações de um vídeo?
- *Gabarito:* síncrona: o principal só responde "gravado" depois que a réplica confirma; não perde a escrita confirmada, mas cada escrita fica mais lenta e depende da réplica estar de pé. Assíncrona: responde antes de copiar; rápida, mas um failover pode perder as últimas escritas. Saldo: síncrona (perder um Pix confirmado é inaceitável). Visualizações: assíncrona (perder alguns segundos de contagem é aceitável).
- *Erro típico:* "síncrona é sempre melhor". Ela custa latência em toda escrita e, mal configurada, para o sistema quando a réplica cai.

**P5 · O3 · diferenciar · → A4**
Qual a diferença entre espalhar cópias por zonas e espalhar por regiões? Contra o quê cada uma protege?
- *Gabarito:* zonas são data centers separados (energia e rede próprias) dentro da mesma região, a poucos milissegundos uns dos outros: protegem contra a perda de um prédio, e permitem replicar de forma síncrona. Regiões ficam longe (outra cidade ou país), com dezenas de milissegundos ou mais entre elas: protegem contra desastre regional ou uma região inteira do provedor fora, mas a replicação costuma ser assíncrona.
- *Erro típico:* "zona e região são a mesma coisa". Duas zonas não protegem contra a região inteira cair.

**P6 · O4 · achar · → A5**
Você vai migrar `api.loja.com` para outro servidor amanhã. Que comando roda para ver o TTL atual, onde ele aparece na saída, e o que faz com ele hoje?
- *Gabarito:* `dig +noall +answer api.loja.com` (ou `dig api.loja.com`). O número antes de `IN A` é o TTL em segundos (no resolvedor que respondeu, é o que falta para a resposta vencer; perguntando ao servidor autoritativo com `@`, é o valor configurado). Hoje, baixe o TTL (por exemplo, para 60 s) e espere o TTL antigo vencer antes da troca.
- *Erro típico:* trocar o IP e só depois baixar o TTL. Os clientes guardam a resposta antiga pelo TTL antigo.

**P7 · O4 · interpretar · → A5**
Rodando `dig +noall +answer api.loja.com` duas vezes, com um minuto de intervalo, você vê:
`api.loja.com. 3600 IN A 203.0.113.10` e depois `api.loja.com. 3540 IN A 203.0.113.10`. O que esses números dizem para um failover por DNS?
- *Gabarito:* o TTL é de 1 hora, e o resolvedor está contando para baixo (3600 → 3540 em 60 s). Se a região cair agora, clientes que já têm a resposta podem continuar indo ao IP antigo por até uma hora. Para failover por DNS, esse TTL é longo demais.
- *Erro típico:* achar que 3540 é o novo TTL configurado. É o tempo que falta na cópia guardada.

**P8 · O5 · decidir · → §6, A6**
Você escreve o `/health` do serviço de pedidos. Três propostas: (a) devolver 200 sempre; (b) testar banco, cache, pagamento e e-mail, e devolver 500 se qualquer um falhar; (c) devolver 200 se o processo responde e o próprio pool de conexões e o disco estão bons. Qual escolhe e por quê? E quantas falhas seguidas antes de tirar o servidor?
- *Gabarito:* **(c)**: responde "consigo atender?". (a) mente, e o balanceador manda pedidos para um servidor quebrado. (b) faz um soluço do banco ou do e-mail marcar todos os servidores como doentes ao mesmo tempo, e o balanceador tira o sistema inteiro. Tirar só depois de algumas falhas seguidas (por exemplo, 3) e devolver depois de alguns sucessos, para não ficar tirando e pondo.
- *Erro típico:* (b) "quanto mais completo, melhor". Uma dependência compartilhada vira modo comum da checagem.

**P9 · O6 · refutar · → §4**
Um colega diz: "rodamos em duas regiões, então nada derruba os dois lados ao mesmo tempo". Dê dois contraexemplos e diga qual princípio ele esqueceu.
- *Gabarito:* o mesmo certificado vencendo no mesmo dia nas duas; a mesma versão com bug implantada nas duas ao mesmo tempo; a mesma configuração errada; a mesma dependência externa (um provedor de pagamento) fora. Princípio: redundância só protege contra defeitos **independentes**; o que as cópias compartilham é modo comum.
- *Erro típico:* aceitar a frase porque as regiões são fisicamente longe. Distância protege contra incêndio, não contra o que as cópias compartilham.

**P10 · O6 · decidir · → §4**
Uma mudança de configuração precisa ir para os 12 servidores, espalhados por três zonas. O time quer aplicar em todos de uma vez "para não ficar inconsistente". O que você propõe?
- *Gabarito:* aplicar aos poucos: um servidor (ou uma zona) primeiro, observar, e só depois o resto. Mudar todas as cópias ao mesmo tempo cria um modo comum: se a configuração estiver errada, as 12 caem juntas e a redundância não serve de nada. A inconsistência de alguns minutos é o preço da diversidade.
- *Erro típico:* "aplicar em todos garante que são iguais". Ser igual é exatamente o que faz cair junto.

**P11 · O7 · decidir · → §2, A7**
A ferramenta de failover deixa de ouvir o banco principal por 20 s e promove a réplica. O principal antigo estava só isolado da rede da ferramenta, e a aplicação continuou escrevendo nele. O que deu errado e o que deveria ter acontecido antes da promoção?
- *Gabarito:* cérebro dividido: dois principais aceitando escritas, com dados divergindo. Antes de promover, o failover precisa tirar o antigo de cena: cortar o acesso da aplicação a ele, desligá-lo, ou usar um número de mandato que faz o armazenamento recusar quem ficou para trás.
- *Erro típico:* "deveria ter esperado mais tempo". Esperar reduz o risco, mas não garante nada: o isolamento pode durar mais que qualquer espera.

**P12 · O1 · refutar · → §6**
"Nosso placar tem pouco tráfego, um servidor dá conta; colocar três é desperdício." Responda.
- *Gabarito:* os três não estão lá por volume, estão por disponibilidade: com um só, qualquer defeito de hardware, reinício ou deploy derruba o placar. Se o requisito é ficar de pé, a conta não é "quantos aguentam a carga", e sim "quantos preciso para perder um e continuar".
- *Erro típico:* medir só a carga. Desempenho e disponibilidade são requisitos diferentes.

**P13 · O6 · explicar · → §4**
A regra do Ariane 5 era "deu exceção, desligue a unidade e passe para a reserva". Explique por que ela fazia sentido para um tipo de defeito e foi desastrosa para outro.
- *Gabarito:* para defeito de hardware (aleatório, independente), desligar a unidade com problema deixa a reserva sã assumir. O defeito era de software, presente nas duas: a reserva caiu pelo mesmo motivo, uma fração de segundo antes (um ciclo de dados). A regra só garantiu que as duas desligassem.
- *Erro típico:* "a regra era ruim em qualquer caso". Ela é boa para defeitos independentes; o erro foi supor que todo defeito seria de hardware.

**P14 · O2 · interpretar · → §8, A1**
Você perguntou à IA se o seu serviço aguenta perder um servidor. A resposta: "Você tem 4 servidores a 85% de CPU no pico. Com 4 cópias você tem N+1, então está protegido contra a perda de um." O veredito está certo?
- *Gabarito:* não. Com 4 cópias, o limite para perder uma é (4 − 1) ÷ 4 = 75%. A 85%, se uma cai, cada sobrevivente vai a 85% × 4 ÷ 3 ≈ 113%: a carga não cabe, e as três restantes ficam lentas ou caem em cascata. N+1 é capacidade de sobra, não número de caixas: ou baixa o uso para menos de 75% (com folga), ou põe um quinto servidor.
- *Erro típico:* aceitar o "N+1" porque há mais de uma cópia. A conta da A1 é que diz se a perda de uma cabe.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P12 · O2: P2, P3, P14 · O3: P4, P5 · O4: P6, P7 · O5: P8 · O6: P9, P10, P13 · O7: P11.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P2 usa as fórmulas de A1; P3 a soma de A2; P6–P7 a leitura do `dig` de A5; P8 os limites de A6; P11 os jeitos de tirar o antigo de cena de A7.
- **Todo item do mapa tem seção:** sim; as ligações para aulas posteriores não são cobradas.
- **Contagem por tipo:** explicar 2 (P1, P13) · calcular 2 (P2, P3) · achar 1 (P6) · diferenciar 2 (P4, P5) · decidir 3 (P8, P10, P11) · refutar 2 (P9, P12) · interpretar 2 (P7, P14). **Total: 14.**

## Revisão
- 2026-12-15 (revisão 2): mapa em 7 camadas; objetivos O1–O7; "Para aprofundar" novo com A1 (a conta da folga para qualquer N), A2 (quanto tempo leva um failover), A3 (replicação síncrona × assíncrona, e réplica × backup), A4 (zona × região), A5 (ler o TTL com `dig`), A6 (a checagem de saúde certa, com limites para tirar e devolver) e A7 (como tirar o principal antigo de cena). Narração sem mudança (912 palavras). Teste da aula mantido, com ponteiros. Lacunas que ficaram: tempos reais de promoção por ferramenta (dependem do produto, não citados) e consenso para decidir o failover (módulo 12).
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§7), com A1–A7 narrados em TELA/NARRAÇÃO (1110 palavras, ≈ 6 min 20 s); sem teto de tempo; narração total 2022 palavras (~11,6 min). Ponteiros `→ An` mantidos.
- 2026-12-15 — checagem de fatos: 2 confirmados (mesmo software nas duas unidades; tratamento de exceção pensado para defeito aleatório de hardware), 1 corrigido ("72 ms antes" → "um ciclo de dados antes, uma fração de segundo": 72 ms é o período do ciclo, e o próprio relatório fala em ~0,05 s), 0 sem fonte
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P14 (interpretar a saída da IA na IA2: a conta da folga, → §8, A1). Total 14.
