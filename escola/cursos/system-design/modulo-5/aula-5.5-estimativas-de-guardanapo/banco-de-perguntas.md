# Banco de perguntas — Aula 5.5 — Estimativas de guardanapo

Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha da aula 5.5 em `../../GRADE.md` ("estimar requisições por segundo, armazenamento e banda com contas simples, sempre com fator de pico e tráfego de fundo, e separar estimativa de capacidade (confiável em 10×) de estimativa de prazo") e com a ficha do módulo. Ponteiros: `→ §n` = seção do `roteiro.md`; `→ An` = parte rotulada da seção narrada "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### 1. Conceitos
- estimativa de guardanapo e ordem de grandeza → §1, §2
- a linha de etapas (por dia → por segundo → × leitura → × retenção → × pico) → §2
- fator de pico → §4
- tráfego de fundo (sincronização, front-end que se atualiza sozinho, tarefas agendadas, webhooks, verificações de saúde) → §4
- média × teto de pior caso → §4
- estimativa de capacidade × estimativa de prazo → §5
- P50 / P90, falácia do planejamento → §5, A5
- bit × byte → §8, A1
- fator de replicação (cópias), índices, crescimento → A3
- concorrência de pessoas e banda → A2

### 2. Números e contas
- 1 dia = 86.400 s ≈ 10⁵ s; 1 milhão/dia ≈ 12/s → §2, A1
- prefixos KB → PB de mil em mil; Mbps ÷ 8 = MB/s → A1
- encurtador: 1.160 escritas/s, 11.600 leituras/s, 365 bilhões de links, 36,5 TB → §3
- tamanho do código: 62⁶ ≈ 57 bilhões, 62⁷ ≈ 3,5 trilhões → §3
- pico: 2× a 10× (35 mil leituras/s com fator 3) → §4
- tráfego de fundo: 10 milhões ÷ 30 s ≈ 333 mil req/s; 20.000 abas × 4 ÷ 10 s = 8.000 req/s → §4
- volume com cópias (36,5 TB × 3 ≈ 110 TB) → A3
- ao mesmo tempo = chegadas × duração; banda = simultâneos × taxa → A2 (base: aula 5.4 §2)

### 3. Como fazer
- montar o guardanapo com a unidade em cada linha → §2, §8, A1
- achar o tráfego de fundo num sistema que existe (aba Rede do navegador, log de acesso por rota, lista de tarefas agendadas, painel de webhooks) → A4
- montar prazo em P50/P90 (quebrar a tarefa, comparar com o histórico, nomear incógnitas) → §5, A5
- pedir à IA a conta passo a passo e conferi-la → §6, §8

### 4. Julgamento
- a conta escolhe a classe da solução, não o reflexo (35 escritas/s cabem num banco mediano) → §6
- no encurtador, o volume pede dividir o banco, não a vazão → §6
- estimar pela média com fator de pico, nunca pela média pura nem pelo teto → §4
- errar dentro de 10× é aceitável na capacidade; o número exato vem do teste de carga → §5, §6 (aula 5.4 §4)
- prazo nunca em número único → §5, A5

### 5. Crenças erradas (com o caso que refuta)
- "a média por dia basta" → encurtador: 11.600 viram ~35.000 no pico (§4)
- "a carga é o que o usuário clica" → sincronização: 333 mil req/s contra 35 uploads/s (§4)
- "estimar pelo máximo é mais seguro" → vídeo: 256 PB/dia de teto contra 500 TB pela média (§4, exercício)
- "muitas escritas → banco distribuído" → armazenamento de arquivos: 35 escritas/s (§6)
- "a estimativa errou porque deu 2× diferente" → capacidade só precisa da ordem de grandeza (§5)
- "prazo se estima como capacidade" → falácia do planejamento, Ópera de Sydney (A5)
- "Mbps e MB/s são a mesma coisa" → fator 8 (§8, A1)

### 6. Casos reais
- encurtador de URL (enunciado clássico de entrevista) → §3
- armazenamento de arquivos com programa de sincronização (contas nossas, valores de exemplo) → §4, §6
- YouTube simplificado (enunciado com valores de exemplo) → exercício
- Ópera de Sydney (prevista para 1963 por ~7 milhões de dólares australianos; inaugurada em 1973 por ~102 milhões) → A5

### 7. Ligações
- vem de: perguntas 3, 4 e 8 da prancheta → aula 5.1 §2; requisitos com número → aula 5.2; parâmetro de carga → aula 5.3; lei de Little, teste de carga → aula 5.4 §2, §4
- vai para: proporção leitura × escrita → aula 5.6; custo do volume e da banda → aula 5.7; CDN → módulo 6 (aula 6.7); particionamento → módulo 11
- confunde-se com: estimativa de prazo (§5); média × percentil (aula 5.2)

### Lacunas que ficaram
- Ordens de grandeza de referência de hardware (quantas escritas/s um banco relacional comum aguenta, latência de disco × memória × rede): não entraram, porque dependem muito da máquina e da consulta; a aula 5.4 manda medir com teste de carga. Fica para o módulo 6 se o dono quiser uma tabela "números que todo engenheiro deveria saber", com fonte.
- Fator de replicação "3" é dado como valor comum e de exemplo, com "confirme o do seu banco" (A3).

## Objetivos

Ao final, o aluno consegue:
- **O1** calcular a vazão por segundo a partir de um número por dia, em média e no pico;
- **O2** calcular o volume guardado (itens × tamanho × retenção), sabendo o que ainda falta somar (cópias, índices, crescimento);
- **O3** encontrar e quantificar o tráfego de fundo de um sistema;
- **O4** calcular quantas pessoas usam ao mesmo tempo e a banda, sem confundir bits e bytes;
- **O5** diferenciar média, pico e teto de pior caso, e dizer qual usar;
- **O6** decidir a classe da solução pela conta (vazão ou volume), não pelo reflexo;
- **O7** diferenciar estimativa de capacidade de estimativa de prazo, e dar um prazo em P50/P90;
- **O8** criticar uma estimativa pronta (de um colega ou de uma IA).

## Banco de perguntas

**P1 · O1 · calcular · → §2, §4**
Um app de delivery recebe 8 milhões de pedidos por dia. Quantos pedidos por segundo em média, mais ou menos? E no pico, com fator 5?
- *Gabarito:* 8.000.000 ÷ 86.400 ≈ **93/s** (com o atalho de 10⁵ s, ~80/s: mesma ordem de grandeza). No pico, × 5 ≈ **460/s**. O que dimensiona é o pico.
- *Erro típico:* dividir por 24 (horas) ou por 1.440 (minutos) e dar "333 mil" ou "5.500 por segundo". A unidade escrita em cada linha pega o erro.

**P2 · O2 · calcular · → §3, A3**
Um app de notas recebe 2 milhões de notas novas por dia, cada uma com uns 2 KB, guardadas por 5 anos. O banco guarda 3 cópias de cada dado. Quanto disco, mais ou menos?
- *Gabarito:* 2.000.000 × 365 × 5 ≈ 3,65 bilhões de notas × 2 KB ≈ **7,3 TB** de dado útil. Com 3 cópias, **~22 TB**, antes de índices e crescimento.
- *Erro típico:* parar nos 7,3 TB. O dado útil não é o disco comprado: as cópias multiplicam o volume (A3).

**P3 · O3 · calcular · → §4**
Um app de mensagens tem 5 milhões de celulares com o app aberto. Cada um pergunta ao servidor "tem mensagem nova?" a cada 20 segundos. As pessoas mandam 40 milhões de mensagens por dia. Compare as duas cargas.
- *Gabarito:* fundo: 5.000.000 ÷ 20 = **250.000 req/s**. Mensagens: 40.000.000 ÷ 86.400 ≈ **460/s**. A pergunta automática é umas 500 vezes maior que a ação das pessoas; é ela que dimensiona o servidor.
- *Erro típico:* estimar só pelas mensagens enviadas, porque "é o que o usuário faz". Tráfego de fundo é carga que ninguém clicou.

**P4 · O3 · achar · → A4**
Seu sistema interno recebe mais requisições de madrugada do que você esperava. Diga dois lugares onde você procura a origem e o que você lê em cada um.
- *Gabarito:* (1) o **log de acesso**: agrupar por rota e ver quais rotas recebem pedidos num ritmo constante, inclusive de madrugada; (2) a **lista de tarefas agendadas**: o que roda "a cada X minutos" e quanto trabalho faz. Também valem: a aba Rede do navegador com a página parada (contar chamadas por minuto × abas abertas) e o painel de webhooks do fornecedor.
- *Erro típico:* olhar a ferramenta de análise de cliques (quantas pessoas visitaram). Ela conta pessoas, não requisições automáticas; o fundo não aparece lá.

**P5 · O4 · calcular · → A2, aula 5.4 §2**
Um app de podcasts tem 36 milhões de episódios tocados por dia, com 40 minutos em média, a 64 kbps. Quantas pessoas ouvem ao mesmo tempo, em média, e quanta banda sai?
- *Gabarito:* ao mesmo tempo = 36.000.000 × 40 ÷ 1.440 = **1.000.000** pessoas. Banda = 1.000.000 × 64.000 bits/s = **64 Gbps** (≈ 8 GB/s). E isso é a média: o pico leva o fator de pico.
- *Erro típico:* dividir por 86.400 com a duração em minutos (unidades misturadas), o que dá ~17 mil pessoas, 60 vezes menos.

**P6 · O4 · explicar · → §8, A1**
Explique por que um arquivo de 1 GB não chega em 1 segundo numa conexão de 1 Gbps, mesmo sem nenhum atraso de rede.
- *Gabarito:* o arquivo está em **bytes** (GB) e a conexão em **bits** por segundo (Gbps). 1 GB = 8 Gb, então leva pelo menos ~8 segundos.
- *Erro típico:* "por causa do atraso da rede". O atraso existe, mas o fator principal aqui é a unidade: 8 vezes.

**P7 · O5 · diferenciar · → §4**
Um app de fotos aceita arquivos de até 50 MB, mas a foto média tem 3 MB, e chegam 1 milhão de fotos por dia. Qual a diferença entre a estimativa pela média e o teto de pior caso, e para que serve cada uma?
- *Gabarito:* média: 1.000.000 × 3 MB = **3 TB/dia**, a estimativa (com fator de pico para a vazão). Teto: 1.000.000 × 50 MB = **50 TB/dia**, ~17× maior: diz o limite do impossível, não o que vai acontecer. Serve para limitar (tamanho máximo por pedido), não para comprar disco.
- *Erro típico:* "usar o teto por segurança". Compra-se ~17 vezes mais do que o necessário, e o pico já é coberto pelo fator de pico.

**P8 · O6 · decidir · → §6, §4**
Um sistema de agendamento de consultas tem 500 mil agendamentos por dia. Um colega quer começar com um banco distribuído "porque são muitos agendamentos". O que você faz?
- *Gabarito:* faz a conta: 500.000 ÷ 86.400 ≈ **6 escritas/s**; mesmo com fator de pico 10, ~60/s. Cabe com folga num banco comum. A conta escolhe a classe da solução; o distribuído traria custo sem motivo.
- *Erro típico:* decidir pelo número por dia, que "parece grande". Meio milhão por dia é pouco por segundo.

**P9 · O6 · decidir · → §3, §6**
Um serviço guarda eventos de uso: 2.000 eventos por segundo, 1 KB cada, guardados por 3 anos. O que pressiona o desenho: a vazão ou o volume?
- *Gabarito:* volume: 2.000 × 86.400 ≈ 173 milhões de eventos/dia × 1 KB ≈ **173 GB/dia**; × ~1.095 dias ≈ **190 TB** (antes das cópias). É o volume, como no encurtador, que pede dividir ou escolher um armazenamento próprio para isso; 2.000 escritas/s pequenas são uma vazão moderada.
- *Erro típico:* olhar só os 2.000/s. No encurtador também a vazão era moderada; quem pediu dividir foi o volume.

**P10 · O7 · diferenciar · → §5**
Qual a diferença entre uma estimativa de capacidade e uma estimativa de prazo? Dê um exemplo de cada.
- *Gabarito:* capacidade conta coisas contáveis (pessoas, cliques, bytes) e só precisa acertar a ordem de grandeza (dentro de 10×), porque escolhe o tipo de solução. Ex.: "uns 30 TB em 5 anos". Prazo é probabilidade sobre trabalho ainda não feito; dá-se em faixa. Ex.: "P50 3 dias, P90 7 dias".
- *Erro típico:* "as duas são chutes, então tanto faz". A de capacidade é conta com dado contável; a de prazo tem incógnitas que só o trabalho revela.

**P11 · O7 · decidir · → §5, A5**
Sua chefe pergunta: "quanto tempo para integrar o novo meio de pagamento?". Você nunca mexeu nessa parte do código. O que você responde, e como chega na resposta?
- *Gabarito:* não dá um número na hora. Abre o código, quebra a tarefa em partes parecidas com coisas que você já fez, compara com quanto tarefas parecidas levaram de verdade e responde em faixa, por exemplo "P50 4 dias, P90 9 dias", com as incógnitas escritas ("não sei se a API do fornecedor tem ambiente de teste").
- *Erro típico:* responder "dois dias" imaginando o caminho sem imprevistos: a falácia do planejamento.

**P12 · O1, O5 · refutar · → §4**
Um colega diz: "fiz a conta: dá 200 requisições por segundo por dia. Vamos comprar servidor para 200". Responda com um caso.
- *Gabarito:* 200 é a **média**. O tráfego tem pico, normalmente de 2× a 10× a média; no encurtador, 11.600 leituras/s viram ~35.000 com fator 3. Com fator 3, você precisa de ~600/s, e ainda falta somar o tráfego de fundo.
- *Erro típico:* aceitar a média porque "no total do dia fecha". O sistema cai no minuto do pico, não no total do dia.

**P13 · O8 · interpretar · → §4, §8, A1**
Uma IA entregou esta estimativa para um app de vídeos curtos:
| Linha | Conta |
|---|---|
| requisições | 10 milhões de pessoas × 20 por dia = 200 milhões/dia ÷ 86.400 ≈ 2.300 req/s |
| uploads | 1 milhão por dia × 5 MB = 5 TB/dia |
| banda | 2.300 × 5 MB = 11.500 Mbps |
O que está bom e o que está errado?
- *Gabarito:* bom: a conversão por dia → por segundo e o volume pela média. Errado: (1) falta o fator de pico e o tráfego de fundo na linha de requisições; (2) a linha de banda multiplica **todas** as requisições pelo tamanho do upload (só uploads carregam 5 MB) e (3) troca MB por Mb: 11.500 **MB**/s seriam ~92.000 Mbps, 8 vezes mais.
- *Erro típico:* aceitar porque "as contas batem". As multiplicações estão certas; as unidades e o que se multiplica, não.

**P14 · O7 · refutar · → §5, §6**
Um colega diz: "estimativa de guardanapo não serve: eu previ 3.000 req/s e medi 6.000". Responda.
- *Gabarito:* a estimativa de capacidade só precisa acertar a ordem de grandeza (dentro de 10×), porque decide a classe da solução. 3.000 e 6.000 estão na mesma ordem; a classe não muda. O número exato vem depois, do teste de carga (aula 5.4).
- *Erro típico:* concluir que, se não acerta o número, não serve. O guardanapo não substitui a medição; ele escolhe o que medir.

**P15 · O2 · calcular · → §3**
Um encurtador interno vai guardar, no máximo, 10 bilhões de links. Com 62 símbolos (letras maiúsculas, minúsculas e números), quantos caracteres o código precisa ter?
- *Gabarito:* 62⁶ ≈ 57 bilhões é maior que 10 bilhões: **6 caracteres** bastam, com folga de ~5×. 62⁵ ≈ 916 milhões não basta.
- *Erro típico:* copiar os 7 caracteres do exemplo da aula sem fazer a conta, ou usar 26 símbolos (só minúsculas), o que dá 26⁶ ≈ 309 milhões, pouco.

**P16 · O8 · interpretar · → §8**
A IA estimou um app de podcast: "36 milhões de episódios ouvidos por dia, 40 minutos cada, a 64 kbps. Ao mesmo tempo: 36.000.000 × 40 ÷ 1.440 = 1.000.000 de pessoas no pico. Banda: 1.000.000 × 64 kbps = 64 GB/s." O que está certo e o que está errado?
- *Gabarito:* a conta de quantos ao mesmo tempo está certa, mas dá a **média** do dia, não o pico: falta o fator de pico (A2, §4). E a banda trocou bit por byte: 1.000.000 × 64 kbps = 64 Gbps, uns 8 GB/s (A1).
- *Erro típico:* refazer a conta, achar o mesmo 1 milhão e aprovar. O número bate; o rótulo "no pico" é que está errado.

### Conferência nos dois sentidos

- **Todo objetivo tem pergunta:** O1: P1, P12 · O2: P2, P15 · O3: P3, P4 · O4: P5, P6 · O5: P7, P12 · O6: P8, P9 · O7: P10, P11, P14 · O8: P13, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P4 (como achar) → A4, escrito nesta revisão; P5 usa a lei de Little da aula 5.4 §2 (anterior) e o A2; P6 → A1 (bits × bytes); P15 → §3 (62⁶, 62⁷; 62⁵ e 26⁶ são a mesma conta com outro expoente/base).
- **Todo item do mapa tem seção:** sim; exceções em "Lacunas que ficaram" não são cobradas.
- **Ponteiros para outras aulas:** só aula 5.4 (anterior). Menções a 5.6, 5.7, 6.7 e módulo 11 ficam no mapa (ligações), nunca em ponteiro de pergunta.
- **Contagem por tipo:** explicar 1 (P6) · calcular 5 (P1, P2, P3, P5, P15) · achar 1 (P4) · diferenciar 2 (P7, P10) · decidir 3 (P8, P9, P11) · refutar 2 (P12, P14) · interpretar 2 (P13, P16). **Total: 16.**
- **Teste da aula no roteiro:** mantidas as 3 perguntas (calcular/pico, tráfego de fundo, capacidade × prazo), agora com ponteiro (§2, §4, §5, A5).

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O8; banco de 15 perguntas. "Para aprofundar" novo: A1 (unidades, prefixos, bits × bytes), A2 (pessoas ao mesmo tempo e banda, pela lei de Little), A3 (cópias, índices e crescimento no volume), A4 (onde achar o tráfego de fundo num sistema que existe), A5 (prazo em P50/P90; falácia do planejamento, Kahneman e Tversky, 1979; Ópera de Sydney). O exercício passou a apontar o A2 na dica de banda. Narração sem mudança (879 palavras). Contas conferidas: nenhum erro de precisão encontrado no conteúdo existente.
- Lacunas que ficaram: tabela de ordens de grandeza de hardware (ver acima).
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- **2026-12-15 (ordem nova da aula):** o Com a IA (§8) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §8 continuam válidos. Pergunta nova P16 (interpretar a saída da IA no IA2, → §8). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
