# Banco de perguntas — Aula 13.4 — Processamento de fluxo

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- fluxo: entrada sem fim, cada evento tratado ao chegar → §2
- janela fixa, deslizante, de sessão → §3
- hora do evento × hora da chegada → §3
- marca d'água e tolerância; evento atrasado e a regra escrita → §3, A2
- estado e checkpoint → §5, A4
- "exatamente uma vez" e a letra miúda → §5
- atraso do consumidor → §5, A5
- último valor × janela de tempo → §4
- fluxo mantém pronto o que a decisão síncrona consulta → §6

**2. Números e contas**
- atraso de cada evento = chegada − evento; p99 como tolerância inicial → §3, A1
- marca d'água = maior hora vista − tolerância → A2
- janelas por evento (deslizante 5 min, passo 1 min → 5) e tamanho do estado → A3
- atraso em segundos ≈ LAG ÷ vazão → A5

**3. Como fazer**
- medir o atraso real e tirar o percentil → A1 (percentis da 6.2)
- calcular quando a janela fecha → A2
- escrever o consumidor de janela pela hora do evento → A4
- checkpoint: contagens + offset na mesma transação → A4
- vigiar o atraso em segundos → §5, A5

**4. Julgamento**
- fluxo quando a resposta perde valor com o atraso; lote quando não → §1, §4 da 13.3
- esperar mais = conta mais certa; esperar menos = resposta mais rápida → §3
- consumidor simples basta muitas vezes; ferramenta dedicada para janelas pela hora do evento, junções, muito estado → §6
- recusar eventos "do futuro" (relógio do aparelho errado) → A1
- marca d'água parada quando o fluxo para → A2

**5. Crenças erradas (e o que as refuta)**
- "o fluxo aprova a compra" → refuta: a aprovação é síncrona; o fluxo mantém as contagens prontas (§6)
- "exatamente uma vez dispensa idempotência" → refuta: e-mail e cobrança para fora se repetem (§5)
- "a hora certa é a do servidor" → refuta: o evento do túnel aconteceu 14:03 e chegou 14:09 (§3)
- "atraso se mede em número de mensagens" → refuta: o que perde valor é o tempo (§5, A5)
- "fluxo exige Flink/Kafka Streams" → refuta: o placar é um grupo de consumidores e um cache (§6)
- "estado em memória basta" → refuta: some na reinicialização (§8, A4)

**6. Casos reais**
- antifraude de cartão: compra em outro país dois minutos depois → §1, §6
- posição do entregador: último valor × parados há 10 min → §4
- placar ao vivo da 13.2 como fluxo simples → §6
- modelo de janelas e marcas d'água: Akidau et al., *The Dataflow Model*, VLDB 2015 (fonte interna; não narrado)

**7. Ligações**
- vem de: 13.2 (log, LAG, retenção), 13.3 (lote: o oposto), 6.2 (percentis), 7.5 (idempotência)
- vai para: 13.5 (eventos entre serviços), 13.6 (projeção mantida por consumidor), 14.3 (funções disparadas por evento)
- confunde-se com: trabalho assíncrono por fila (6.8); janela deslizante × fixa

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que uma entrada sem fim exige janela e decidir entre lote e fluxo pelo custo do atraso.
- **O2** diferenciar hora do evento e hora da chegada e pôr um evento na janela certa.
- **O3** calcular quando uma janela fecha (marca d'água) e escolher a tolerância pelo atraso medido.
- **O4** decidir a regra para o evento atrasado e o tipo de janela de um caso.
- **O5** explicar o custo de operar estado (checkpoint, releitura, "exatamente uma vez") e medir a saúde pelo atraso em segundos.
- **O6** criticar um consumidor de fluxo (hora da máquina, estado só em memória, checkpoint descasado do offset).

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §2**
Por que a pergunta "quantos acessos este usuário fez?" não tem resposta num fluxo, e como você a completa?
- *Gabarito:* no fluxo a entrada não acaba; "quantos" muda a cada evento. É preciso dizer em que intervalo: "nos últimos 10 minutos", "neste bloco de 1 hora". Isso é a janela.
- *Erro típico:* "conta desde o início". Uma contagem sem fim não serve para decidir nada recente.

**P2 · O1 · decidir · → §1, §4; aula 13.3 §4**
Para cada caso, lote ou fluxo: (a) avisar o motorista que o passageiro cancelou; (b) calcular o ranking mensal de motoristas; (c) bloquear um login após muitas senhas erradas em 2 minutos.
- *Gabarito:* (a) fluxo, ou mesmo uma notificação direta: o aviso perde valor em segundos. (b) lote: atraso de horas é aceitável. (c) fluxo com janela de 2 min.
- *Erro típico:* (c) em lote "porque é contagem". Contagem de madrugada não bloqueia o ataque que está acontecendo.

**P3 · O2 · calcular · → §3**
Janelas fixas de 10 minutos (10:00–10:10, 10:10–10:20…). Um evento aconteceu às 10:08 e chegou às 10:13. Em qual janela entra, contando pela hora do evento? E pela hora da chegada?
- *Gabarito:* pela hora do evento, 10:00–10:10 (a certa). Pela chegada, 10:10–10:20 (a errada).
- *Erro típico:* 10:10–10:20 "porque foi quando o sistema viu". Conta o atraso da rede como se fosse o fato.

**P4 · O3 · calcular · → A2**
Tolerância de 3 minutos. A maior hora de evento vista até agora é 09:47. A janela 09:40–09:45 já fechou? Que hora de evento precisa chegar para ela fechar?
- *Gabarito:* marca d'água = 09:47 − 3 = 09:44, que ainda não passou de 09:45: a janela está aberta. Fecha quando chegar um evento com hora a partir de 09:48 (marca ≥ 09:45).
- *Erro típico:* "fecha às 09:45 do relógio". A marca d'água anda com a hora dos eventos, não com o relógio.

**P5 · O3 · interpretar · → A1**
Atrasos medidos em uma semana: p50 = 0,8 s; p95 = 20 s; p99 = 90 s; p99,9 = 40 min. O painel precisa ser atualizado em até 3 minutos. Que tolerância você escolhe e o que faz com o resto?
- *Gabarito:* cerca de 90 s (o p99), que cabe nos 3 minutos. O 1% mais atrasado segue a regra escrita: descartar e contar, corrigir o resultado ou separar. Esperar 40 min para cobrir o p99,9 quebra o prazo do painel.
- *Erro típico:* escolher 40 minutos "para não perder nada". Troca a velocidade que o painel exige por 0,9% de exatidão.

**P6 · O4 · decidir · → §3**
Um painel de vendas por hora e um sistema de pagamento de comissão por hora recebem os mesmos eventos. Um evento chega depois do fechamento da janela dele. Que regra você escolhe para cada um?
- *Gabarito:* painel: descartar e contar quantos (ou corrigir se for barato); a pequena diferença é tolerável. Comissão: corrigir o resultado (ou separar para análise) — dinheiro não pode sumir.
- *Erro típico:* a mesma regra para os dois. A regra depende do custo do erro.

**P7 · O4 · diferenciar · → §3**
Diferencie janela deslizante e janela de sessão com um exemplo de cada num app de vídeo.
- *Gabarito:* deslizante: "visualizações nos últimos 10 minutos", recalculada continuamente. Sessão: "uma maratona" = vídeos assistidos com pausas menores que 30 min entre si; a janela fecha depois da pausa.
- *Erro típico:* tratar sessão como janela fixa de duração definida. A sessão tem tamanho variável, fechada pela pausa.

**P8 · O4 · calcular · → A3**
Janela deslizante de 15 minutos que anda de 5 em 5 minutos. Em quantas janelas cada evento cai? Com 800 mil chaves ativas e 24 bytes por contagem, quanto estado?
- *Gabarito:* 15 ÷ 5 = 3 janelas. 800.000 × 3 × 24 = 57,6 MB.
- *Erro típico:* 1 janela por evento. Isso só vale para janela fixa.

**P9 · O5 · refutar · → §5**
"Nossa ferramenta garante exatamente uma vez, então o SMS de alerta nunca sai duplicado." Responda.
- *Gabarito:* a garantia vale para o estado dentro da ferramenta e para destinos transacionais (como outro tópico do log). O SMS é efeito externo: depois de uma queda e releitura, pode sair de novo. Precisa de idempotência (guardar o id do alerta já enviado).
- *Erro típico:* aceitar a promessa sem ler a letra miúda.

**P10 · O5 · calcular · → A5**
O grupo do antifraude tem LAG de 36 mil eventos e processa 600 eventos por segundo. Qual o atraso aproximado em segundos? O alarme é em 30 s.
- *Gabarito:* 36.000 ÷ 600 = 60 s. Passa de 30 s: alarme.
- *Erro típico:* alarmar por "mais de 10 mil mensagens". Número de mensagens não diz quanto a resposta está velha.

**P11 · O5 · decidir · → §6**
Um time quer pôr o antifraude para aprovar cada compra dentro do processador de fluxo, lendo do log. Qual o problema e qual o desenho certo?
- *Gabarito:* a aprovação é uma chamada síncrona de milissegundos, e o fluxo pode estar segundos atrasado. O fluxo mantém prontas as contagens por cartão; a aprovação, síncrona, as consulta.
- *Erro típico:* "fluxo é rápido, então serve para aprovar". Rápido não é síncrono: a compra não pode esperar a fila.

**P12 · O6 · interpretar · → §8, A4**
Trecho do consumidor gerado pela IA: `janela = inicio_do_minuto(now())` e `contagens = {}` (um dicionário na memória). Aponte os dois problemas.
- *Gabarito:* `now()` é a hora da chegada, não a do evento: deveria ser `evento.hora_evento`. E as contagens só em memória somem na reinicialização: precisam de checkpoint.
- *Erro típico:* achar só um dos dois. São os dois erros típicos da IA neste assunto.

**P13 · O6 · interpretar · → A4**
O consumidor grava o offset do log a cada 10 s e, num processo separado, grava as contagens a cada 60 s. O que acontece se ele cair 50 s depois do último salvamento das contagens?
- *Gabarito:* o offset salvo está ~40 s à frente das contagens salvas. Ao voltar, ele carrega contagens antigas e retoma do offset mais novo: os eventos desses ~40 s nunca entram na conta (perda). Contagens e offset têm de ser gravados juntos, na mesma transação.
- *Erro típico:* "relê e conta em dobro". Isso aconteceria na ordem inversa (contagens à frente do offset).

**P14 · O3 · refutar · → A1**
Um colega diz: "a hora do evento vem do celular, então é sempre confiável". Responda com o que a aula mostrou.
- *Gabarito:* o relógio do aparelho pode estar errado: um celular adiantado manda eventos "do futuro" e empurra a marca d'água, fechando janelas antes da hora. O processador limita ou separa eventos com hora muito à frente da chegada.
- *Erro típico:* trocar para a hora da chegada para "resolver". Volta ao erro da janela errada.

**P15 · O5 · achar · → A5; aula 13.2 A2**
Você quer saber, agora, quantos segundos o grupo `antifraude` está atrasado. Que comando dá o número de partida, qual coluna você lê e que conta faz?
- *Gabarito:* `kafka-consumer-groups.sh --describe --group antifraude`; soma a coluna `LAG` das partições (ou olha a maior) e divide pela vazão do consumidor para ter segundos. Melhor ainda, se o consumidor publicar: agora − hora do evento mais recente processado.
- *Erro típico:* ler a CPU do processador. CPU não diz quanto ele está atrás.

**P16 · O6 · interpretar · → §8, §5, A4**
O consumidor da IA calcula `janela = floor(time.time() / 60)`, guarda as contagens num dicionário em memória e grava o offset do log a cada mil eventos, numa transação separada da das contagens. Quais são as três falhas, e o que cada uma causa?
- *Gabarito:* (1) `time.time()` é o relógio da máquina, a hora da chegada: o evento atrasado cai na janela errada; use a hora do evento (§3, §8). (2) contagens só em memória somem na primeira reinicialização; precisam de checkpoint (§5). (3) offset e contagens gravados separados: uma queda entre os dois perde eventos ou conta em dobro; os dois vão na mesma transação (A4).
- *Erro típico:* ver o checkpoint do offset e concluir que "o estado está salvo". O ponteiro sem as contagens do mesmo instante não recupera nada.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3 · O3: P4, P5, P14 · O4: P6, P7, P8 · O5: P9, P10, P11, P15 · O6: P12, P13, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** cálculo da marca d'água em A2; percentis do atraso em A1 (com a 6.2); estado por janelas em A3; pseudocódigo e ordem offset × contagens em A4; LAG ÷ vazão em A5. "Marca d'água empurrada por evento do futuro" (P14) junta A1 e A2.
- **Exercício:** o passo 3 agora tem com o que comparar (A4).
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 4 (P3, P4, P8, P10) · achar 1 (P15) · diferenciar 1 (P7) · decidir 3 (P2, P6, P11) · refutar 2 (P9, P14) · interpretar 4 (P5, P12, P13, P16). **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 15 perguntas. "Para aprofundar" novo: A1 (medir o atraso real em percentis; relógio do aparelho), A2 (como a marca d'água é calculada; ela para quando o fluxo para), A3 (janelas por evento e tamanho do estado), A4 (consumidor de janela em pseudocódigo; checkpoint casado com o offset), A5 (atraso em segundos a partir do LAG). Exercício passa a apontar para A4. Glossário: tolerância. Narração inalterada (833 palavras). Nenhum erro de precisão encontrado.
- **Lacunas que ficaram:** nenhum caso real datado de fluxo em produção (os exemplos seguem genéricos).
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1531 palavras, 698 delas na seção nova.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §8 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P16 acrescentada (interpretar a saída da IA, → §8, §5, A4); total 16. Ponteiros `→ §8` existentes continuam válidos. Narração: 1.765 palavras (305 no Com a IA, antes 71).
