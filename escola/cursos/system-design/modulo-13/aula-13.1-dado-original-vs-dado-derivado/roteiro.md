# Aula 13.1 — Dado original vs dado derivado

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~11,6 min de narração (≈ 2.024 palavras a ~175 palavras/min, das quais 930 na seção "Aprofundando" e 299 na seção "Com a IA"), sem teto de tempo, mais as pausas de interação |
| Objetivo | Ao final, o aluno separa a fonte da verdade das cópias que servem outros usos (cache, índice de busca, relatório, projeção), aplica o teste "se eu apagar, consigo reconstruir?", sabe que decisões leem a fonte e telas podem ler cópias, reconhece o CDC como um jeito de alimentar as cópias (o que mudou, não por quê; a intenção pede um evento gravado pelo código), mede a idade de cada cópia e faz a exclusão chegar a todas elas (marca de exclusão, retenção do backup). |
| Pré-requisito | Aula 0.2 (onde o original × derivado apareceu pela primeira vez); ajudam 3.4 (índices), 6.6 (cache) e 11.2 (réplicas) |
| Fontes (internas, não narradas) | DDIA cap. 10–12 (sistemas de registro × dados derivados; captura de mudanças; o banco "desagregado") · S2 K9 · E1, vídeo `E1:V04` [21:30–24:30] (banco de escrita como fonte da verdade; banco de leitura descartável e trocável; CDC lendo o log do banco) · `E1:V03` [32:31] (várias projeções dos mesmos fatos) · `E1:V12` [37:00] (consumidor que monta o estado pronto para leitura) · LGPD, Lei 13.709/2018, art. 18, VI (direito à eliminação dos dados) e art. 16 (conservação só nas hipóteses da lei) · documentação do PostgreSQL (WAL e replicação lógica) para a parte de CDC · documentação do Debezium (eventos de exclusão e *tombstones*) · padrão de arquitetura orientada a eventos da casa (evento com nome de intenção × mudança de linha) · checagem de fatos 2026-12-15: caso GitLab conferido em https://about.gitlab.com/blog/gitlab-dot-com-database-incident/ (1/2/2017: "out of five backup/replication techniques deployed none are working reliably"; restauração de um backup de seis horas antes) e https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/ (31/1/2017; diretório do primário apagado no lugar do secundário; cópia LVM de ~6 h feita para staging; transmissão ao vivo no YouTube), lido 2026-12-15 |
| Aplicação de referência | pedido de uma loja online (original) × cache, índice de busca, relatório e tela (derivados), real · sincronização de arquivos com a nuvem (LOCAL × REMOTO), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 15 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A6 (medir a idade da cópia, custo de reconstruir, slot de replicação, arquivo enviado é fonte, caso GitLab 2017, exclusão × backup); ponteiros no teste; narração inalterada · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** o mesmo pedido "#1042" (valores de exemplo) aparece em cinco lugares ao mesmo tempo: na peça Banco de dados, num cartão da peça Cache, sob a lupa da peça Busca, numa linha de uma tabela "relatório de vendas" e na tela da peça Cliente. Os cinco mostram "pago". Só o do banco muda para "cancelado"; os outros quatro continuam "pago" por um instante, com um leve halo de alerta.

**NARRAÇÃO:**
Um pedido numa loja online não mora num lugar só. Ele está no banco de dados, numa cópia no cache, no índice de busca, no relatório de vendas e na tela do cliente.
Agora o pedido é cancelado. Por um instante, quatro desses lugares ainda dizem "pago".
Qual deles está certo? E, mais importante: qual deles você pode apagar sem perder nada?

### 2. O conceito: fonte da verdade e dado derivado (≈ 1 min 40 s)

**TELA:** o tile do Banco de dados ganha contorno em tinta e o rótulo "fonte da verdade". As outras quatro cópias ficam com contorno tracejado em cinza e o rótulo "derivado". De cada cópia sai uma pequena seta circular com o rótulo "reconstruir a partir da fonte". Depois, uma linha horizontal se desenha: "Banco de dados → log do banco (WAL) → CDC → Busca · Cache · relatório", com o ponto de dado correndo por ela. Por fim, lado a lado de estados: o ponto que sai do CDC tem a etiqueta "linha 1042: status pago → cancelado"; um segundo ponto, saindo do próprio código do pedido, tem a etiqueta "pedido cancelado pelo cliente · motivo: atraso".

**NARRAÇÃO:**
Você viu essa ideia no começo do curso. Agora ela vira ferramenta de arquitetura.
A **fonte da verdade**, também chamada de sistema de registro, é o lugar onde o fato é gravado primeiro e onde ele vale. Se ela diz que o pedido foi cancelado, ele foi cancelado.
Um **dado derivado** é qualquer coisa calculada a partir da fonte para servir outro uso: o cache, para ler rápido; o índice, para buscar por texto; o relatório, para somar; a tela já montada, para o cliente.
O teste que separa os dois é simples: **se eu apagar isto, consigo reconstruir a partir de outro lugar?** Se sim, é derivado. Se não, é fonte, e precisa de backup e de cuidado redobrado.
E como as cópias ficam em dia? Um jeito comum é o **CDC**, captura de mudanças de dados. Bancos como o Postgres gravam cada alteração num log interno, o WAL, antes de aplicá-la, para não perder nada numa queda. O CDC lê esse log, pela chamada replicação lógica, e repassa cada mudança para quem precisa. A cópia que nasce assim, montada para um uso, tem nome: **projeção**.
Repare no que o CDC entrega: "a linha mil e quarenta e dois mudou de pago para cancelado". Ele sabe **o quê** mudou, não **por quê**. Se a cópia precisa do motivo, por exemplo "cancelado pelo cliente" ou "cancelado por fraude", quem sabe é o código que fez a mudança, gravando um evento com esse nome. Você verá isso daqui a quatro aulas, na de arquitetura orientada a eventos. Regra prática: CDC quando você não pode mexer em quem escreve, ou quer copiar tabelas inteiras; evento gravado pelo código quando a intenção importa.

### 3. Exemplo real: a pasta sincronizada e a loja (≈ 1 min)

**TELA:** padrão LOCAL × REMOTO. O quadro se divide ao meio. À direita, "REMOTO": a peça Servidor (API) com a peça Armazenamento de arquivos em tinta. À esquerda, "LOCAL": um notebook com a mesma pasta, tracejada. Um arquivo é apagado no notebook; o ponto de dado volta do remoto e o recria. A cena volta à loja: o índice inteiro é apagado (a lupa fica cinza, peça apagada) e uma barra "reconstruindo a partir do banco" enche até o fim. A lupa volta à cor.

**NARRAÇÃO:**
Pense num app que sincroniza seus arquivos com a nuvem. A pasta no seu notebook parece ser "o arquivo". Mas, para o sistema, a cópia que vale está no servidor. A do notebook é derivada: se o disco morrer, você instala o app de novo e baixa tudo.
Na loja é igual. O pedido no banco é a fonte. O índice de busca é derivado. Se ele corromper, ninguém entra em pânico: você apaga e reconstrói lendo o banco. Leva tempo, mas não perde nada.
O relatório de vendas também é derivado. Se a conta sair errada, você corrige a fórmula e recalcula a partir do banco. Quem não sabe qual é a fonte acaba corrigindo o relatório à mão, e o erro volta no mês seguinte.
Repare na mudança de atitude. Uma cópia derivada pode trocar de tecnologia, ser refeita do zero ou ficar desligada por uma hora. A fonte, não.

### 4. O que você abre mão (≈ 40 s)

**TELA:** o cartão do Cache mostra "pago" enquanto o Banco de dados mostra "cancelado"; um relógio entre os dois conta "atraso". A seta de um botão "estornar pagamento" tenta ler do Cache, e um ✗ na cor de alerta aparece sobre ela. A seta é refeita indo direto ao Banco de dados. A seta de "lista de pedidos" continua lendo do Cache, sem alerta. Por fim, sobre cada cópia tracejada, um mostrador pequeno: "idade: 2 s", "idade: 40 s", "idade: 6 h" (valores de exemplo); o de 6 h ganha o halo de alerta.

**NARRAÇÃO:**
Toda cópia atrasa em relação à fonte. Às vezes milissegundos, às vezes minutos.
Esse atraso é aceitável para mostrar. Não é aceitável para decidir.
Daí a regra: **decisões leem a fonte da verdade; telas podem ler cópias.** O botão que estorna um pagamento consulta o banco. A lista de pedidos pode vir do cache.
E meça esse atraso. Cada cópia deveria mostrar a própria idade: há quantos segundos ela reflete a fonte. Uma cópia que parou de atualizar não dá erro; ela só fica velha, em silêncio.

### 5. Da prática (≈ 1 min 5 s)

**TELA:** duas raias, "escrita" e "leitura". Na escrita, o Banco de dados em tinta com uma etiqueta "aqui está o valor". Na leitura, uma peça tracejada é apagada e trocada por outra peça tracejada, sem que nada mude na raia de cima. Depois, um cartão "cliente: Ana" é apagado do Banco de dados e some, mas três peças tracejadas ao redor continuam com "Ana": "backup da semana passada", "índice de busca" e "log". Um selo pequeno: "pedido de exclusão (LGPD)". Por fim, no fluxo do CDC passa um ponto com a etiqueta "excluído: cliente 77" (a marca de exclusão); ao chegar, o cartão "Ana" some do índice de busca. O backup ganha um relógio "sai em 30 dias" (valor de exemplo).

**NARRAÇÃO:**
Quem trabalha com sistemas grandes costuma resumir assim: o valor está no banco onde se escreve. O banco de leitura você pode apagar, trocar de tecnologia, reconstruir. Se o de escrita se perder, não tem de onde refazer.
E tem o outro lado, que pouca gente lembra. Você apaga o cadastro de um cliente no banco principal. Só que ele continua no backup da semana passada, no índice de busca que ninguém reconstruiu e nas linhas de log que gravaram o e-mail dele. O original sumiu; as cópias derivadas ficaram.
A lição vale para qualquer sistema: **apagar a fonte não apaga as cópias.** Quando um cliente pede para excluir os dados dele, como a LGPD garante, você precisa saber onde estão todas as projeções.
Duas defesas resolvem quase tudo. Primeira: a exclusão também viaja como mudança, uma **marca de exclusão**. Uma cópia que só recebe linhas novas nunca fica sabendo que algo foi apagado. Segunda: o backup sai pelo prazo de retenção, e quem restaurar um backup antigo precisa reaplicar as exclusões feitas depois dele.

### 6. Aprofundando (≈ 5 min 20 s)

**TELA:** o quadro da loja volta: a fonte em tinta no centro, as quatro cópias tracejadas em volta. Seis etiquetas pequenas se acendem uma a uma em volta do quadro: "A1 idade", "A2 reconstruir", "A3 slot", "A4 arquivo enviado", "A5 GitLab", "A6 exclusão".

**NARRAÇÃO:**
Até aqui, o básico: a fonte, as cópias e o teste de apagar. Agora, seis pontos que separam quem entendeu a ideia de quem consegue operar um sistema com ela.

#### A1 — Como medir a idade de uma cópia

**TELA:** uma linha do tempo. Na fonte, uma mudança marcada "14:00:05". Ela viaja até o índice de busca carregando a etiqueta `fonte_atualizada_em = 14:00:05`. No índice, um campo "maior valor aplicado: 14:00:05". Um relógio "agora: 14:00:30". A conta aparece: `idade = agora − maior valor aplicado = 25 s`.

**NARRAÇÃO:**
A idade de uma cópia é: agora, menos a hora da última mudança da fonte que ela já aplicou.
Para medir, cada mudança viaja levando a hora em que aconteceu na fonte, num campo como "fonte atualizada em". A cópia guarda o maior valor que já aplicou. E a conta é agora menos esse valor.
Exemplo: são catorze horas e trinta segundos. O índice aplicou por último uma mudança das catorze horas e cinco segundos. A idade é vinte e cinco segundos.

**TELA:** um terminal conectado a uma réplica do PostgreSQL: `SELECT now() - pg_last_xact_replay_timestamp();` e a saída `00:00:02.4`. Depois, a mesma consulta de madrugada, com a fonte sem nenhuma escrita: a saída sobe para `00:47:10` e ganha um ponto de interrogação. Ao lado, na fonte, uma linha "batida" com a hora sendo atualizada a cada 5 s (valor de exemplo); na réplica, a idade da batida mostra `3 s`.

**NARRAÇÃO:**
Numa réplica do Postgres, que você viu na aula onze ponto dois, existe uma consulta pronta, rodada na própria réplica. Ela devolve há quanto tempo foi gravada a última transação que a réplica já aplicou.
Cuidado com a leitura. Se a fonte ficou um tempo sem nenhuma escrita, de madrugada, por exemplo, esse número cresce mesmo sem atraso nenhum. Não há nada novo para aplicar.
Por isso, quem mede a sério grava uma **batida** na fonte: uma linha atualizada a cada poucos segundos, só para isso. Na cópia, você mede a idade da batida.
E o alarme? Ele vem da tabela do exercício: para cada cópia, o atraso aceitável. Se a busca aceita um minuto, o alarme toca quando a idade passa de um minuto. Não quando "algo dá erro", porque a cópia parada não dá erro.

#### A2 — Quanto custa reconstruir

**TELA:** a conta escrita: `tempo ≈ linhas ÷ vazão` → `30.000.000 ÷ 5.000 por s = 6.000 s ≈ 1 h 40 min` (valores de exemplo). A barra "reconstruindo a partir do banco" enche devagar; uma seta de leitura sai dela e pesa sobre o Banco de dados, ao lado das setas dos clientes. A seta é desviada para uma réplica. Por fim, um índice novo é montado ao lado do antigo, e uma chave "trocar" vira no fim.

**NARRAÇÃO:**
"Dá para reconstruir" não quer dizer "é de graça".
A conta é: tempo, mais ou menos, igual à quantidade de linhas dividida pela vazão da reconstrução. Um índice com trinta milhões de pedidos, reconstruído a cinco mil pedidos por segundo, leva seis mil segundos. Cerca de uma hora e quarenta.
Durante esse tempo, a reconstrução também lê a fonte. E essa leitura disputa o banco com os clientes. Por isso ela costuma ler uma réplica, ou rodar fora do horário de pico.
Duas consequências. Primeira: a cópia não precisa de backup, mas precisa de um **procedimento de reconstrução** testado, com o tempo medido. Segunda: se a busca não pode ficar uma hora e quarenta fora do ar, monte o índice novo **ao lado** do antigo e troque os dois no fim. A aula treze ponto três mostra esse truque.

#### A3 — Onde o CDC lê no PostgreSQL, e a armadilha do slot

**TELA:** o log do banco (WAL) como uma fita que cresce para a direita. Uma configuração aparece: `wal_level = logical`. Um marcador sobre a fita, com o rótulo "slot de replicação · Debezium", avança enquanto o consumidor lê. O consumidor ganha um ✗ e para. O marcador para; a fita continua crescendo atrás dele, e o disco do Banco de dados enche até a cor de alerta.

**NARRAÇÃO:**
Para o CDC funcionar no Postgres, o banco precisa estar configurado para replicação lógica. E o consumidor, o Debezium por exemplo, cria um **slot de replicação**: um marcador, guardado no próprio banco, de até onde aquele consumidor já leu o WAL.
O banco só descarta um trecho do WAL depois que todos os slots passaram dele. Isso é bom: se o consumidor cair por uma hora, ele não perde nada.
O outro lado: se o consumidor morre e ninguém percebe, o slot continua lá. O WAL se acumula. E o **disco do banco principal enche**. A fonte cai por causa de uma cópia.

**TELA:** um terminal: `SELECT slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), confirmed_flush_lsn)) AS retido FROM pg_replication_slots;`. Saída de exemplo: `busca_debezium | f | 38 GB`. A coluna `active = f` e o número `38 GB` são circulados. Embaixo, um cartão: "PostgreSQL 13+: `max_slot_wal_keep_size` = teto do WAL retido; passou do teto, o slot é abandonado → reconstruir a cópia (A2)".

**NARRAÇÃO:**
Onde olhar? Numa consulta à tabela de slots do banco. Leia duas colunas. "Active" igual a falso diz que ninguém está consumindo aquele slot. "Retido" diz quanto WAL o banco está guardando por causa dele. Um slot inativo com esse número crescendo é alarme.
Desde a versão treze, o Postgres tem um parâmetro que põe um teto nisso. Passado o teto, o banco abandona o slot e preserva o disco. O preço: aquela cópia perdeu o fio e precisa ser reconstruída do zero, com o custo que você acabou de calcular.

#### A4 — Nem tudo que está fora do banco é derivado

**TELA:** a peça Armazenamento de arquivos com dois itens: "foto do documento" e "contrato assinado.pdf". O teste "se eu apagar, consigo reconstruir?" passa por cima de cada um e responde "não"; os dois ganham contorno em tinta e o rótulo "fonte". Ao lado, um "log de auditoria" passa pelo mesmo teste e também fica em tinta.

**NARRAÇÃO:**
O teste da seção dois vale para qualquer coisa, não só para o banco principal.
Um arquivo que o cliente enviou, a foto do documento, o PDF assinado, e que só existe no armazenamento de arquivos, **é fonte**. Nada o reconstrói. O mesmo vale para um log de auditoria que é o único registro de quem fez o quê.
O erro comum é pensar "fonte é o banco, o resto é cópia". Aí fica sem backup justamente o que só existe num lugar. Aplique o teste item a item.

#### A5 — Caso real: a fonte que quase não tinha de onde voltar (GitLab, 2017)

**TELA:** um cartão de caso: "GitLab.com · 31/01/2017". Uma linha do tempo: "diretório de dados do banco principal apagado por engano" → cinco mecanismos de backup e réplica, cada um ganhando um ✗ → "restaurado de uma cópia de ~6 h antes, feita para testes" → "escritas desse intervalo perdidas". No fim, a frase: "backup que nunca foi restaurado é uma suposição".

**NARRAÇÃO:**
Um caso real. Em janeiro de dois mil e dezessete, durante um incidente, um engenheiro do GitLab apagou por engano o diretório de dados do banco principal. Ele achava que estava no servidor secundário.
A empresa descobriu, ali, que dos vários mecanismos de backup e replicação que tinha, nenhum estava funcionando de forma confiável. A restauração veio de uma cópia feita umas seis horas antes, para um ambiente de testes. As escritas desse intervalo, projetos, comentários, issues, se perderam. A empresa publicou o relatório do incidente e chegou a transmitir a recuperação ao vivo.
A lição para esta aula: o banco de escrita é a única coisa que não se reconstrói. Então o backup dele precisa ser **restaurado de verdade, em teste, de tempos em tempos**. Backup que nunca foi restaurado é uma suposição.

#### A6 — Exclusão, backup e a LGPD

**TELA:** um selo "LGPD · Lei 13.709/2018 · art. 18, VI (eliminação) · exceções: art. 16 (guarda exigida por lei)". Três passos numerados: "1. backup tem prazo de retenção e sai sozinho" · "2. lista de exclusões guardada fora do backup" · "3. restaurou um backup antigo? reaplique a lista antes de liberar". Depois, a cena errada: um backup restaurado sem o passo 3, e o cartão "cliente: Ana" reaparece com o halo de alerta. Por fim, um cartão: "quanto guardar e o que a lei obriga: jurídico".

**NARRAÇÃO:**
A LGPD dá ao titular o direito de pedir a eliminação dos dados tratados com o consentimento dele. Com exceções, como a guarda que a própria lei exige.
Na prática, ninguém edita um backup linha a linha. O que se faz são três coisas. Um: o backup tem prazo de retenção e sai sozinho. Dois: existe uma **lista das exclusões** feitas, guardada fora do backup. Três: quem restaurar um backup antigo reaplica essa lista antes de liberar o sistema.
Se você restaurar sem reaplicar, o cliente excluído volta à vida.
E uma divisão de papéis: quanto tempo guardar, e o que a lei obriga a guardar, é decisão do jurídico, não do desenvolvedor. O seu trabalho é fazer a exclusão chegar a todas as cópias.

### 7. Com a IA (≈ 1 min 45 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (o assistente de exemplo do curso; vale qualquer um), com o selo "a IA executa, você julga". O pedido aparece digitado: "Numa loja online, o pedido aparece no banco, no cache, no índice de busca, no relatório de vendas e na tela do cliente. Qual é a fonte da verdade? Para cada cópia, diga de onde ela se reconstrói e quanto atraso aceita." A resposta (exemplo plausível) sobe linha a linha: "Fonte: o banco (tabela de pedidos) · cache: relê o banco, segundos · busca: reindexa a partir do banco, até 1 min · relatório: recalcula a partir do banco, horas · tela: recarrega da API · o botão de estorno pode ler do cache, que é mais rápido." Ao lado, o cartão "confira": "fonte = banco ✓" · "cada cópia com origem e atraso ✓" · "estorno lendo do cache ✗ → decisão lê a fonte (§4)".

**NARRAÇÃO:**
Agora, a aula inteira com um assistente de IA. No curso, o Claude Code serve de exemplo; vale qualquer um. A regra não muda: a IA executa, você julga.
Primeiro, o básico. Descreva a loja e peça três coisas: qual é a fonte da verdade, de onde cada cópia se reconstrói e quanto atraso cada uma aceita.
Uma resposta típica acerta o grosso. A fonte é o banco. O cache, a busca e o relatório se reconstroem lendo o banco. Confira com o teste da aula: se eu apagar, consigo reconstruir? Para cada cópia, a resposta precisa ser sim, e dizer de onde.
Agora leia até o fim. Nesta resposta, a IA sugere que o botão de estorno leia do cache, "porque é mais rápido". É aí que você entra. Estorno é decisão, e decisão lê a fonte. A lista de pedidos, essa sim, pode vir do cache.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Escreva o consumidor que mantém o índice de busca em dia a partir do CDC do Postgres, com um alarme de idade da cópia." O código devolvido aparece em trechos, e três marcas se acendem uma de cada vez: um trecho que trata só inserção e atualização, sem ramo para exclusão: "e as exclusões? ✗ → marca de exclusão (§5)"; o alarme calculado só com `now() - pg_last_xact_replay_timestamp()`: "de madrugada dispara sem atraso ✗ → batida (A1)"; um comentário "se o índice divergir, corrija o documento direto no índice": "corrige na cópia ✗ → corrija na fonte ou na regra (§3)". Embaixo, um cartão "peça também": a consulta do slot (A3) e o tempo de reconstruir (A2), com a resposta `30.000.000 ÷ 5.000 = 6.000 s ≈ 1 h 40 min` e um ✓ depois que o aluno refaz a conta.

**NARRAÇÃO:**
Agora, aprofundando. Peça o consumidor que mantém o índice de busca em dia a partir do CDC, com um alarme de idade da cópia. O código vem rápido. Revise com três perguntas.
Primeira: ele trata exclusões? Muitas vezes o consumidor só sabe inserir e atualizar, e o dado apagado continua na busca. Falta tratar a marca de exclusão.
Segunda: como ele mede a idade? Se o alarme usa só a hora da última transação aplicada, ele dispara de madrugada, sem atraso nenhum. Falta a batida.
Terceira: onde ele corrige um erro? É comum a IA consertar o valor direto no cache, no índice ou no relatório. A correção vai na fonte, ou na regra que gera a cópia.
Use a IA também para as contas e as consultas: o tempo de reconstruir o índice, a consulta que mostra um slot parado. Refaça a conta você mesmo antes de confiar no número.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha, com a fonte em tinta no centro e as cópias tracejadas em volta.

**NARRAÇÃO:**
Resumindo: para cada dado, saiba qual é a fonte da verdade. Todo o resto é derivado, pode atrasar, e deve poder ser apagado e reconstruído.
Na próxima aula: a mesma peça, a fila, usada para dois propósitos bem diferentes.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um colega propõe parar de fazer backup do índice de busca para economizar disco, e também da tabela de pedidos, "porque o índice já tem tudo". O que você aceita e o que você recusa, e com que teste? (→ §2, §3)
2. O time de dados quer saber quantos pedidos foram cancelados **por fraude**. Alimentar o relatório com o CDC da tabela de pedidos basta? Por quê? (→ §2)
3. Um cliente pediu a exclusão da conta. Uma semana depois, ele ainda aparece na busca da loja. O que provavelmente falhou, e qual é a correção? (→ §5, A6)

<details><summary>Respostas</summary>

1. Aceita para o índice e recusa para os pedidos. O teste é "se eu apagar, consigo reconstruir a partir de outro lugar?": o índice se reconstrói lendo o banco (é derivado); os pedidos não têm de onde ser refeitos (são a fonte) e precisam de backup (§2, §3; e o backup precisa ser restaurado em teste, A5).
2. Só se o motivo estiver numa coluna. O CDC diz o que mudou na linha ("pago → cancelado"), não por quê. Se o motivo só existe no código que cancelou, esse código precisa gravar um evento com a intenção ("cancelado por fraude") (§2).
3. A exclusão não chegou à cópia: o consumidor que alimenta a busca só trata linhas novas e alteradas. A correção é a exclusão viajar como mudança (marca de exclusão) e o consumidor apagar o item; e conferir as outras cópias da lista (logs, backups pelo prazo de retenção) (§5; a restauração de backup reaplica a lista de exclusões, A6).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Escolha um app que você usa (ou o seu projeto do curso) e um dado importante dele, como um pedido, uma mensagem ou um perfil.

1. Liste **todos** os lugares onde esse dado aparece: banco, cache, busca, relatório, notificação, tela, backup, log, cópia no celular.
2. Marque qual é a fonte da verdade. Para cada cópia, escreva: como ela seria reconstruída e quanto atraso é aceitável.
3. Escolha uma **decisão** do app (cobrar, cancelar, liberar acesso). Ela lê a fonte ou uma cópia?
4. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para listar as cópias derivadas que ela enxerga no seu projeto. Compare com a sua lista: o que ela achou que você esqueceu? O que ela errou? Explique com as suas palavras antes de aceitar.
5. Bônus: um usuário pede para excluir a conta. De quantos lugares da sua lista o dado precisa sair?

## Frase-resumo

> **Para cada dado, saiba qual é a fonte da verdade. Todo o resto é derivado: pode atrasar e deve poder ser apagado e reconstruído.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Fonte da verdade (sistema de registro) | o lugar onde o fato é gravado primeiro e onde ele vale |
| Dado derivado | cópia ou cálculo feito a partir da fonte para outro uso; pode ser apagado e reconstruído |
| Projeção | cópia derivada montada no formato de um uso específico (uma tela, uma busca, um relatório) |
| CDC (captura de mudanças de dados) | ler o log de alterações do banco e repassar cada mudança para as cópias |
| WAL (*write-ahead log*) | log interno em que o banco grava cada alteração antes de aplicá-la |
| Leitura de decisão × leitura de exibição | decidir lê a fonte; mostrar pode ler uma cópia atrasada |
| Replicação lógica | o jeito de o banco entregar o WAL como mudanças por linha (o que mudou em qual tabela), que o CDC consome |
| Idade da cópia | há quanto tempo a cópia reflete a fonte; o atraso medido, que deve ser vigiado |
| Marca de exclusão (*tombstone*) | registro de que algo foi apagado, enviado às cópias para que também apaguem |
| Slot de replicação | marcador, guardado no banco, de até onde um consumidor de CDC já leu o WAL; enquanto ele não avança, o banco guarda o WAL (A3) |
| Batida (*heartbeat*) | linha atualizada na fonte a cada poucos segundos só para medir a idade da cópia mesmo sem escritas (A1) |
