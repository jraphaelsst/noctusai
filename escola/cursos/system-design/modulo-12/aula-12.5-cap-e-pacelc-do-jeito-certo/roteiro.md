# Aula 12.5 — CAP e PACELC (do jeito certo)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~12,5 min de narração (≈ 2193 palavras a ~175 palavras/min; sem teto, decisão do dono 2026-12-15), mais as pausas de interação |
| Objetivo | Ao final, o aluno usa a versão precisa dos teoremas para justificar uma escolha, classificando **configurações**, não produtos: durante uma partição, disponibilidade ou consistência; sem partição, latência ou consistência; classifica uma configuração real por caminho de leitura e declara, componente por componente, a falha aberta ou fechada. |
| Pré-requisito | Aula 12.4 (consistência forte e eventual) · Aula 11.3 (replicação síncrona × assíncrona) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V28` [09:31–17:31] (o arco: saldo velho numa réplica → replicação síncrona derruba a disponibilidade → CAP → PACELC), [18:30–22:00] (curtidas × banco), [40:01–41:00] (consistência por operação) · Brewer, palestra na PODC, 2000 (a conjectura) · Gilbert e Lynch, *Brewer's Conjecture and the Feasibility of Consistent, Available, Partition-Tolerant Web Services*, 2002 (a prova; C = linearizabilidade) · Abadi, *Consistency Tradeoffs in Modern Distributed Database System Design*, IEEE Computer, 2012 (PACELC) · Brewer, *Spanner, TrueTime and the CAP Theorem*, 2017 · GitHub, "October 21 post-incident analysis" (blog do GitHub, 2018) (A4) · DDIA cap. 9 · E1, vídeo `E1:V28` [22:30] (classificar o próprio banco) · docs do Postgres, *High Availability, Load Balancing, and Replication* (réplica assíncrona: perda de transações confirmadas na troca) · caixa de ferramentas do estudo privado, item "mapa PACELC da nossa configuração + falha aberta × fechada" (síntese nossa) · **Checagem de fatos 2026-12-15:** GitHub, 21/10/2018: conexão restaurada em 43 s; orquestrador passou as escritas para a costa oeste; escritas da costa leste não replicadas; 24 h e 11 min de serviço degradado; análise publicada em 30/10/2018: https://blog.github.com/news-insights/company-news/oct21-post-incident-analysis/ (lido 2026-12-15) · Postgres, replicação síncrona: "Some transactions may not show as committed on the standby, even though they show as committed on the primary" (principal que reinicia com commits esperando): https://www.postgresql.org/docs/current/warm-standby.html (lido 2026-12-15) |
| Precisão ensinada (⚠) | nada de "escolha 2 de 3": o CAP só obriga a escolher **durante** uma partição; "CA" não é uma opção num sistema distribuído; Postgres numa máquina só não é sistema distribuído; o C do CAP é linearizabilidade, não o C do ACID; foi conjectura em 2000 e prova em 2002; PACELC é um quadro de análise, não um teorema; rótulos valem para **configurações** (o mesmo banco muda de letra conforme a replicação e o nível de leitura); "réplica síncrona + leitura na principal" **tende** a PC/EC, com brechas (se a principal reinicia com commits esperando a confirmação, eles voltam confirmados nela sem garantia de terem chegado à réplica, segundo a documentação do Postgres; uma ex-principal atrasada pode servir leituras depois de uma troca); quando há partição, cada lado escolhe, não "a máquina isolada"; um banco global como o Spanner continua CP, e a partição é rara pela rede privada redundante do Google, não pelo TrueTime (que dá consistência externa) |
| Aplicação de referência | WhatsApp sem rede (mensagens ficam pendentes e chegam depois) · saldo bancário (prefere recusar a mostrar errado) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): PACELC de uma configuração real (Postgres com réplica assíncrona e troca automática: letras por caminho de leitura, perda dos últimos segundos na troca); falha aberta × fechada declarada por componente; bloco novo "Com a IA"; teste reescrito com cenários; exercício ganha a coluna "se cair" · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" com A1 (a conta da espera do E-C: 200 km/ms na fibra, escritas em sequência), A2 (perda na troca = escritas/s × atraso), A3 (como ler a configuração do Postgres: `synchronous_standby_names`, `sync_state`, `synchronous_commit`), A4 (caso GitHub, 21/10/2018), A5 (falha aberta e fechada no código); glossário + 2 termos; fonte do A4 acrescentada; ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando); a A5 passa a retomar a falha aberta e fechada do Da prática (que agora vem antes) em vez de apresentá-la |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra. **Nunca** desenhar o diagrama de três círculos "escolha 2 de 3".

### 1. Abertura: o saldo velho e a saída que não funciona (≈ 1 min)

**TELA:** a peça **Banco de dados** principal com três réplicas tracejadas, ligadas por linhas de **Rede**. Um Pix muda o saldo de "R$ 1.000" para "R$ 500" na principal; a cópia chega a duas réplicas. A linha para a terceira se rompe (um corte na Rede, rótulo "partição"). Uma leitura cai na terceira e mostra "R$ 1.000", em alerta. Quadro seguinte: a replicação vira síncrona; a escrita espera a terceira réplica, que não responde; um relógio gira e a escrita falha com "indisponível", em alerta.

**NARRAÇÃO:**
Um banco de dados com uma máquina principal e três réplicas. A pessoa faz um Pix, e o saldo cai de mil para quinhentos reais. A cópia chega a duas réplicas. A terceira está do outro lado de um cabo que acabou de falhar. Isso é uma **partição de rede**: as máquinas estão de pé, mas não conseguem conversar.
Uma leitura cai justo na terceira e mostra mil reais.
A primeira ideia é: só confirma o Pix quando **todas** as réplicas tiverem a cópia. Mas a terceira não responde. Então o Pix não é confirmado. O sistema ficou **indisponível**.
Não existe saída que dê as duas coisas. E isso não é falta de criatividade. É um resultado provado.

### 2. O CAP, do jeito certo (≈ 1 min 10 s)

**TELA:** uma árvore de decisão desenhada em linha (padrão P18 na forma de árvore): no topo, "há partição?". Ramo "sim": "responder com o que tem (A)" ou "recusar ou esperar (C)". Ramo "não" fica apagado por enquanto. Ao lado, uma linha do tempo: "2000: conjectura · 2002: prova". Um selo: "C do CAP = consistência forte (aula 12.4), não o C do ACID".

**NARRAÇÃO:**
O **teorema CAP** fala de três coisas: consistência, disponibilidade e tolerância a partição. Você talvez já tenha ouvido "escolha duas das três". Essa versão engana.
A versão precisa é esta: **quando acontece uma partição**, o sistema tem que escolher, de cada lado da divisão. Ou **responde** com o que tem, mesmo que esteja velho: isso é disponibilidade. Ou **recusa**, ou espera, até poder garantir o valor certo: isso é consistência.
Repare em duas coisas. Primeiro, a escolha só é obrigatória **durante a partição**. Segundo, não dá para escolher "consistência e disponibilidade, sem partição". Partição não é uma opção sua: a rede falha quando quer.
O "C" do CAP é a consistência forte da aula anterior, não o "C" do ACID. A ideia foi apresentada como conjectura em dois mil e provada em dois mil e dois.

### 3. PACELC: o que acontece no resto do tempo (≈ 1 min)

**TELA:** o ramo "não" da árvore acende: "sem partição: responder rápido (L) ou esperar as cópias (C)". Uma escrita é replicada para uma, cinco, dez réplicas; um cronômetro de latência cresce a cada uma. O nome completo aparece: "P → A ou C; senão (E) → L ou C".

**NARRAÇÃO:**
Partição é rara. E no resto do tempo? Aí entra o **PACELC**, um quadro proposto por Daniel Abadi para completar o CAP.
Ele diz: se há partição, escolha entre disponibilidade e consistência. **Senão**, que é o "E" do nome, escolha entre **latência e consistência**.
Mesmo com a rede perfeita, garantir que todas as cópias têm o valor novo antes de responder custa espera. Quanto mais cópias, mais espera. Responder logo, e copiar depois, é rápido, mas abre a janela do dado velho.
O PACELC não é um teorema. É uma forma de fazer a pergunta certa sobre o dia a dia, que é onde o sistema passa quase todo o tempo.

### 4. Classifique configurações, não produtos (≈ 1 min 40 s)

**TELA:** o mesmo banco genérico aparece duas vezes, com etiquetas diferentes. Configuração 1: "réplicas assíncronas, leitura em qualquer réplica" → "PA/EL". Configuração 2: "réplica síncrona, leitura na principal" → "tende a PC/EC". Embaixo, um cartão "uma máquina só" com o rótulo "não é distribuído: CAP não se aplica". No fim, dois exemplos: "curtidas: PA/EL" e "saldo: PC/EC".
Depois, uma configuração real, desenhada inteira: a peça **Banco de dados** "principal" numa zona e uma réplica tracejada "assíncrona" em outra zona, com a seta "troca automática". Dois caminhos de leitura saem do **Servidor (API)**: "telas → réplica" e "decisões → principal". Etiquetas por caminho: "sem partição: EL" (as duas) · "na partição: telas PA, decisões PC". Um cartão pequeno em alerta: "troca automática com cópia assíncrona: os últimos segundos confirmados podem se perder".

**NARRAÇÃO:**
Aqui está o erro mais comum: dar uma letra para um **produto**. "Esse banco é AP, aquele é CP."
A letra é da **configuração**. O mesmo banco, com réplicas assíncronas e leitura em qualquer réplica, responde rápido e continua de pé numa partição: P-A, E-L. Com uma réplica síncrona e leitura só na principal, ele tende a esperar ou recusar: P-C, E-C. Tende, porque ainda sobram brechas, como uma principal antiga que segue respondendo depois de uma troca. E um banco numa máquina só nem é sistema distribuído. O CAP não fala dele.
Agora aplique por dado, como na aula anterior. Curtidas: responda rápido e copie depois. Ninguém se prejudica com uma curtida que aparece dois segundos atrasada. Saldo: prefira esperar ou recusar a mostrar errado.
O WhatsApp sem rede mostra isso no seu celular: a mensagem fica pendente e chega depois. O aplicativo do banco, sem rede, simplesmente não deixa pagar.
Agora uma configuração que você vai encontrar muito: um Postgres gerenciado, com uma principal e uma réplica assíncrona em outra zona, e troca automática se a principal cair. As telas leem a réplica; as decisões leem a principal.
Sem partição, a escrita não espera a réplica: E-L. Na partição, a réplica continua respondendo, com dado velho: para as telas, P-A. As decisões vão à principal, e quem não alcança a principal recebe erro, não um valor velho: para elas, P-C. Uma configuração, letras diferentes por caminho de leitura.
E um preço escondido: como a cópia é assíncrona, uma troca automática pode perder os últimos segundos de escritas que já tinham sido confirmadas. Saiba disso antes de prometer ao negócio que nada se perde.

### 5. O que você abre mão (≈ 20 s)

**TELA:** a balança. Prato "consistência": "espera e, na partição, recusa". Prato "disponibilidade e latência": "rápido e de pé, mas pode mostrar o passado".

**NARRAÇÃO:**
A troca, então: consistência custa espera no dia a dia e recusa durante a partição. Disponibilidade e latência baixa custam a chance de mostrar o passado. Você não escapa da troca. Você escolhe **onde** pagar, dado por dado.

### 6. Da prática (≈ 1 min 10 s)

**TELA:** uma lista que se monta: "1. qual dado? · 2. o que acontece na partição? · 3. e sem partição? · 4. dá para ajustar por operação?". No fim, um globo genérico ligado por uma rede privada com caminhos duplicados e o rótulo "banco global: continua CP; a rede redundante torna a partição rara". Depois, uma tabela curta de componentes com a coluna "se cair": "cache do limite de taxa → falha aberta (deixa passar)" · "checagem de permissão → falha fechada (recusa)" · "cache da vitrine → lê do banco, mais lento".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: o CAP serve para **argumentar uma escolha**, não para decorar letras. Em entrevista e na vida real, a pergunta boa é: para este dado, o que acontece na partição? E sem partição?
E pergunte sempre: **dá para ajustar a consistência por operação?** Muitos bancos deixam. Aí uma configuração não precisa servir para tudo.
Um último cuidado: bancos globais com relógios muito precisos não "derrotam" o CAP. Eles continuam escolhendo consistência. A partição fica rara por causa da rede privada e redundante do dono, não dos relógios.
E um conselho de operação: a mesma escolha aparece nas dependências pequenas. Quando o cache que guarda o limite de taxa cai, o sistema deixa passar, a **falha aberta**, ou bloqueia tudo, a **falha fechada**? Para o limite de taxa, quase sempre aberta: melhor aceitar um abuso por alguns minutos que derrubar o site. Para a checagem de permissão, sempre fechada. O erro não é escolher uma ou outra. É não escolher, e deixar o comportamento para o tratamento de erro que o código tiver por acaso. Escreva, componente por componente, como cada um se degrada.

### 7. Aprofundando (≈ 5 min 25 s)

**TELA:** o título "Aprofundando" e os cinco rótulos que vêm a seguir: A1 a conta da espera (E-C) · A2 quanto a troca automática perde · A3 descobrir a configuração do seu Postgres · A4 o GitHub em 21/10/2018 · A5 falha aberta e fechada no código.

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas e o caso real: quanto custa esperar a cópia, quanto a troca automática pode perder, como descobrir a configuração do seu banco, o que aconteceu com o GitHub em dois mil e dezoito e como declarar falha aberta ou fechada no código.

#### A1 — Quanto custa o "E-C": a conta da espera

**TELA:** um mapa com a principal em São Paulo e duas réplicas: uma "na mesma região, outra zona" (algumas dezenas de km) e uma "costa leste dos EUA, ~7.500 km". A régua da física: "luz na fibra ≈ 200 km por milissegundo".
- Zona vizinha: "piso ≪ 1 ms; pesam os equipamentos; provedores falam em poucos ms".
- Outro continente: "ida e volta = 15.000 km ÷ 200 km/ms = **75 ms**, só pela física".
Depois, um checkout com 8 escritas em fila, cada uma esperando a réplica distante: "8 × 75 ms = **600 ms** a mais". Conclusão em dois cartões: "réplica síncrona → perto (outra zona)" · "outro continente → assíncrona". No canto: "esperar 'qualquer uma de três' (aula 11.3 §4) = esperar a **mais rápida**".

**NARRAÇÃO:**
Sem partição, esperar a cópia antes de responder custa, no mínimo, uma **ida e volta** até a réplica que a escrita espera. E a física põe um piso nessa conta: a luz na fibra ótica anda cerca de duzentos quilômetros por milissegundo.
Com a réplica na mesma cidade, em outro prédio, a algumas dezenas de quilômetros, o piso é bem menor que um milissegundo. O que pesa são os equipamentos de rede. É o caso de duas zonas da mesma região de nuvem, que os provedores descrevem com latência de poucos milissegundos.
Agora a réplica em outro continente, a uns sete mil e quinhentos quilômetros, mais ou menos de São Paulo até a costa leste dos Estados Unidos. Ida e volta: quinze mil quilômetros, divididos por duzentos quilômetros por milissegundo. Setenta e cinco milissegundos, só pela física, antes de qualquer equipamento.
Agora multiplique pelas escritas em sequência de uma requisição. Se um checkout faz oito escritas, uma depois da outra, e cada uma espera a réplica do outro continente, são pelo menos seiscentos milissegundos a mais.
Por isso a réplica síncrona costuma ficar **perto**, em outra zona da mesma região, e a de outro continente fica assíncrona. E esperar "qualquer uma de três" réplicas faz a escrita esperar a **mais rápida** delas, não a mais lenta.

#### A2 — Quanto a troca automática com cópia assíncrona pode perder

**TELA:** a fórmula "perda ≈ escritas confirmadas por segundo × atraso da réplica na hora da troca". A principal confirmando "400 escritas/s"; a réplica "1,5 s atrás"; a principal cai e a réplica vira principal: "400 × 1,5 = até **600 escritas** que o usuário viu como 'pronto' e que não existem na nova principal", em alerta. Etiqueta: "= o RPO da aula 11.3 §3, em pedidos". Embaixo, a pergunta ao negócio: "perder os últimos 600 pedidos é aceitável?" → "não → cópia síncrona para quem pode virar principal (e a conta do A1)".

**NARRAÇÃO:**
O preço escondido da troca automática também tem conta: escritas confirmadas por segundo, vezes o atraso da réplica no momento da troca.
Se a principal confirma quatrocentas escritas por segundo e a réplica está um segundo e meio atrás quando a principal cai, até seiscentas escritas que o usuário viu como "pronto" podem não existir na nova principal. Esse é o RPO da aula onze ponto três, a perda máxima aceitável, agora contada em pedidos.
Antes de ligar a troca automática, pergunte ao negócio: perder os últimos seiscentos pedidos é aceitável? Se não for, a cópia para a réplica que pode virar principal precisa ser síncrona. E aí você paga a conta da espera que acabou de ver.

#### A3 — Como descobrir a configuração do seu Postgres

**TELA:** um terminal na principal, com três comandos e as respostas possíveis:
1. `SHOW synchronous_standby_names;` → vazio = "nenhuma réplica síncrona: tudo assíncrono".
2. `SELECT application_name, sync_state FROM pg_stat_replication;` → uma etiqueta por réplica: `async` (assíncrona) · `sync` (a escrita espera por ela) · `quorum` (parte de um "qualquer N destas") · `potential` (fica síncrona se a atual sair).
3. `SHOW synchronous_commit;` → `on` (padrão: espera a réplica gravar no disco, não aplicar; aula 11.3 §4) · `remote_apply` (espera aplicar) · `off` (nem espera o disco da própria principal; aula 12.6).
Depois, o código com duas setas: "tela → conexão de leitura" e "decisão → conexão da principal". Fórmula final: "configuração do banco + caminho de leitura = a letra". No canto: "serviço gerenciado → a documentação do provedor diz (muda de produto para produto)".

**NARRAÇÃO:**
As letras do PACELC são da configuração, então o primeiro passo é saber qual é a sua. No Postgres, na principal, três perguntas.
A primeira: quais réplicas são síncronas? Se a resposta vier vazia, **nenhuma** é: toda a replicação é assíncrona.
A segunda lista as réplicas com o estado de cada uma: assíncrona, síncrona, parte de um "qualquer N destas", ou candidata a síncrona se a atual sair.
A terceira mostra o que a confirmação espera. No padrão, com réplica síncrona, ela espera a réplica **gravar no disco**, não aplicar. Existe um valor que espera a réplica aplicar. E existe um valor que nem espera o disco da própria principal, assunto da próxima aula.
Depois, olhe **de onde o código lê**: que conexão a tela usa e que conexão a decisão usa. Configuração do banco mais caminho de leitura dá a letra.
Num serviço gerenciado, quem responde é a documentação do provedor: se a cópia para a outra zona é síncrona ou assíncrona, e se a réplica pode ser lida. Isso muda de produto para produto.

#### A4 — Um caso real: a troca automática do GitHub em 21 de outubro de 2018

**TELA:** um mapa dos Estados Unidos. O data center da costa leste perde a conexão: um cronômetro "43 s". Bancos MySQL da costa oeste acendem como "principal". A rede volta: dois blocos de escritas, um de cada lado, que o outro não tem (alguns segundos de escritas da costa leste ausentes na oeste), em alerta. Depois, as escritas da costa leste atravessando o continente até as principais do oeste: "E-L × E-C virou latência". Por fim, uma faixa "degradado ≈ 24 h · reconciliar antes de reabrir". Rodapé: "fonte: GitHub, *October 21 post-incident analysis*, blog do GitHub, out. 2018".
Ao lado, a leitura com a aula, em três etiquetas: "partição curta" · "cópia assíncrona + troca automática → na partição escolheu A, pagou com dados divergentes" · "reconciliar antes de reabrir = preferir C a A".

**NARRAÇÃO:**
Um caso real, contado pelo próprio GitHub na análise pública que publicou depois do incidente.
Em vinte e um de outubro de dois mil e dezoito, durante uma manutenção, o data center principal da costa leste dos Estados Unidos perdeu a conexão com o resto da rede por quarenta e três segundos. Uma partição curta.
A ferramenta de troca automática promoveu bancos da costa oeste a principais. Quando a rede voltou, os dois lados tinham escritas que o outro não tinha: alguns segundos de escritas confirmadas na costa leste não estavam na costa oeste.
E tem mais: com as principais do outro lado do país, cada escrita dos servidores da costa leste passou a pagar a viagem de ida e volta pelo continente.
O GitHub escolheu reconciliar os dados antes de voltar ao normal, e o site ficou degradado por cerca de vinte e quatro horas.
Lido com esta aula: uma partição de quarenta e três segundos, numa configuração com cópia assíncrona e troca automática. Na partição, o sistema escolheu responder com um novo líder, o "A", e pagou com dados divergentes. Depois, a troca entre latência e consistência virou latência de um lado ao outro do país. E a decisão de reconciliar antes de reabrir foi preferir a consistência à disponibilidade.

#### A5 — Falha aberta e fechada no código

**TELA:** o código, linha a linha:
```
try:
    permitido = limitador.consumir(usuario)
except LimitadorIndisponivel:
    registrar_metrica("limitador_falha_aberta")   # alguém precisa ver
    permitido = True                              # decisão escrita: falha aberta
```
Ao lado, o par para permissões: `except PermissoesIndisponivel: responder 503 ("tente de novo")` com um ✗ sobre "libera". Depois, três regras numeradas: "1. capture só o erro daquela dependência (`except Exception: pass` ✗)" · "2. toda falha aberta gera métrica e alerta" · "3. uma tabela por componente". Por último, a tabela: **componente · se cair · decisão · quem é avisado**, com o rótulo "comportamento degradado declarado = o plano B da aula 7.4 §5".

**NARRAÇÃO:**
Por último, a falha aberta e a falha fechada do conselho de operação, agora no código. Relembrando: quando uma dependência cai, o componente ou deixa passar, que é a **falha aberta**, ou recusa, que é a **falha fechada**. Declarar essa escolha quer dizer escrevê-la no código, com o erro **específico** da dependência.
Veja o limitador de requisições. O código tenta consumir uma ficha. Se o limitador estiver indisponível, o código registra uma métrica, porque alguém precisa ver isso, e deixa passar. É uma falha aberta, escrita como decisão.
Para a checagem de permissão, o mesmo tipo de erro vira recusa: a resposta é "tente de novo", com o código quinhentos e três. Nunca "libera".
Três regras. Um: capture só o erro daquela dependência, nunca "qualquer erro". Engolir qualquer erro esconde defeitos que não têm nada a ver com a dependência. Dois: toda falha aberta gera métrica e alerta, porque está deixando passar algo que normalmente seria barrado. Três: registre numa tabela, por componente: o componente, o que acontece se ele cair, a decisão e quem é avisado.
Essa tabela é o comportamento degradado declarado. É o plano B da aula sete ponto quatro.

### 8. Com a IA (≈ 1 min 50 s)

**TELA:** o título "Com a IA" e os dois rótulos que vêm a seguir: IA1 o básico com a IA · IA2 aprofundando com a IA. Num canto, a etiqueta "a IA executa, você julga". O assistente aparece como um terminal genérico do Claude Code (exemplo; vale qualquer assistente).

**NARRAÇÃO:**
Agora a aula de novo, com um assistente de IA. O exemplo aqui é o Claude Code, mas vale para qualquer assistente. A IA executa; quem julga é você, com o que acabou de aprender. E ela nem sempre acerta.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto: "Meu app usa Postgres com uma réplica assíncrona; telas leem a réplica, decisões leem a principal. Para as curtidas e para o saldo, o que acontece numa partição e sem partição?" Embaixo, uma resposta plausível em tabela: "curtidas (réplica): na partição responde velho → PA · sem partição, rápido → EL" e "saldo (principal): na partição, erro em vez de valor velho → PC · sem partição, a escrita não espera a réplica → EL". Ao lado, o cartão "confira": "letra por configuração e caminho de leitura? ✓" · "'o Postgres é CP'? (se aparecer, ✗)" · "'escolha 2 de 3' ou 'CA'? (se aparecer, ✗)".

**NARRAÇÃO:**
Primeiro o básico. Descreva a sua configuração à IA, por exemplo, um Postgres com réplica assíncrona, telas lendo a réplica e decisões lendo a principal. E pergunte, para as curtidas e para o saldo, o que acontece numa partição e sem partição.
Uma resposta boa dá letras por caminho de leitura: as curtidas, na réplica, P-A e E-L; o saldo, na principal, P-C na partição.
Confira com a aula. Se ela disser "o Postgres é CP", deu a letra para o produto, não para a configuração. Se falar em "escolha dois de três", ou num sistema "CA", é a versão do CAP que engana.

#### IA2 — aprofundando com a IA

**TELA:** novo pedido: "Calcule quanto a troca automática pode perder, e escreva o tratamento de erro em volta do limitador e da checagem de permissão." A conta devolvida: "400 escritas/s × 1,5 s = até 600 escritas" (✓, A2). O código devolvido, com trechos em alerta: `try: … limitador.consumir(u) … permissoes.checar(u) … except Exception: pass  # segue`. Quatro cartões "pegue na revisão": "configuração suposta ou conferida nos comandos? (A3)" · "`except Exception` no limitador? ✗ falha aberta que ninguém decidiu (A5)" · "permissão que libera ou derruba a página quando cai? ✗ falha fechada: 503 (A5)" · "falha aberta sem métrica? ✗". No fim, a tabela da A5 com a coluna "quem é avisado" acesa.

**NARRAÇÃO:**
Agora o aprofundando. Peça à IA duas coisas: a conta de quanto a troca automática pode perder, e o tratamento de erro em volta do limitador e da checagem de permissão.
A conta ela costuma acertar: escritas por segundo vezes o atraso da réplica na hora da troca, como na parte A2. Confira os números contra os seus, e confira a configuração com os comandos da parte A3, em vez de aceitar o que ela supôs.
No código, aparecem os erros típicos. Um: "capture qualquer erro e siga" em volta do limitador. É uma falha aberta que ninguém decidiu, e ainda engole defeitos que não têm nada a ver com o cache. Dois: a checagem de permissão com o mesmo tratamento, que libera quando a dependência cai; ou sem tratamento nenhum, que derruba a página junto, uma falha fechada por acaso. Três: a falha aberta sem métrica, que ninguém vê.
As duas precisam ser escolhas escritas, não acidentes. Peça o que a parte A5 ensinou: o erro específico de cada dependência, a decisão escrita, a métrica e a tabela com quem é avisado.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: na partição, disponibilidade ou consistência; no resto do tempo, latência ou consistência. E a letra é da configuração, não do produto.
Na próxima aula: ACID e BASE, e o que cada um realmente promete.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Numa entrevista, alguém justifica: "escolhemos CA, porque a nossa rede é confiável". O que você responde? *(→ §2, §3, §4)*
2. A loja usa um Postgres com uma réplica assíncrona e troca automática; as telas leem a réplica e o checkout lê a principal. Classifique cada caminho de leitura no PACELC. E, se a principal cair, o que o negócio pode perder? *(→ §4, A2)*
3. O cache que guarda o limite de taxa da API caiu às 3 horas da manhã. O que o sistema deveria fazer? E se fosse o serviço que confere permissões? *(→ §6, A5)*

<details><summary>Respostas</summary>

1. Que "CA" não é uma opção num sistema distribuído: partição não se escolhe, a rede falha quando quer. A escolha (responder ou recusar) só é obrigatória durante a partição, e precisa ser feita mesmo assim. E, sem partição, ainda sobra a troca do PACELC: latência ou consistência. Por fim, a letra é da configuração, não do sistema inteiro (§2, §3, §4).
2. Sem partição, os dois caminhos são EL (a escrita não espera a réplica). Na partição, as telas são PA (a réplica responde, velha) e o checkout é PC (sem a principal, recusa). Como a cópia é assíncrona, a troca automática pode perder os últimos segundos de escritas já confirmadas (§4; quantas, pela conta escritas/s × atraso, A2).
3. Para o limite de taxa, em geral falha aberta: deixa passar e avisa alguém, aceitando abuso por alguns minutos em vez de derrubar o site. Para permissões, falha fechada: recusa. O importante é que as duas escolhas estejam escritas, componente por componente, e não dependam do tratamento de erro que o código tiver por acaso (§6; como fica no código, A5).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha três dados do projeto-espinha (ou da loja do aluno): um da vitrine, um de estoque, um de pagamento. Para cada um, preencha: **na partição: A ou C? Sem partição: L ou C? Por quê?** E, para cada cópia ou dependência por onde esse dado passa (cache, réplica, limitador), escreva o comportamento quando ela cai: **falha aberta ou falha fechada**, e por quê.
2. Pegue o banco que você usa (ou pretende usar). Pela documentação oficial, descubra **como ajustar** a consistência: replicação síncrona ou assíncrona, leitura na principal ou em réplica, nível de escrita ou de leitura por operação.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para classificar o seu banco no CAP. Se ela responder com uma letra para o **produto**, pergunte: "em qual configuração?". Anote se a resposta mudou.

## Frase-resumo

> **Na partição, disponibilidade ou consistência; no resto do tempo, latência ou consistência. A letra é da configuração, não do produto.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Partição de rede | as máquinas estão de pé, mas não conseguem conversar entre si |
| Teorema CAP | durante uma partição, um sistema distribuído escolhe entre responder (disponibilidade) e garantir o valor certo (consistência forte) |
| Disponibilidade (no CAP) | toda máquina que está de pé responde, mesmo isolada |
| Consistência (no CAP) | consistência forte, a linearizabilidade; não é o C do ACID |
| PACELC | quadro de análise: na partição, A ou C; senão (*else*), latência ou consistência |
| Configuração | como o banco replica e de onde lê; é ela, não o produto, que recebe as letras |
| Falha aberta (*fail-open*) | quando uma dependência cai, o componente deixa passar (ex.: o limite de taxa para de limitar) |
| Falha fechada (*fail-closed*) | quando uma dependência cai, o componente recusa (ex.: sem checagem de permissão, nada é liberado) |
| Comportamento degradado declarado | a escolha escrita, por componente, do que ele faz quando uma dependência cai |
| Troca automática (*failover* automático) | promoção de uma réplica a principal sem ação humana quando a principal parece ter caído |
| RPO | quanto dado (medido em tempo) se aceita perder numa falha; com cópia assíncrona, é do tamanho do atraso (aula 11.3) |
