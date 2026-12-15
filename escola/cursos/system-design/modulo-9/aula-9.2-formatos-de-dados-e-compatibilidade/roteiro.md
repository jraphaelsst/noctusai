# Aula 9.2 — Formatos de dados e compatibilidade

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 9 · Evolução: mudar sem quebrar |
| Duração-alvo | ~4,8 min de narração (≈ 842 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno muda um schema sem derrubar quem ainda usa a versão antiga: garante compatibilidade para trás e para frente nos formatos de dados, muda o banco em etapas (expandir e contrair) e trata faixas de valor e premissas como parte do contrato. |
| Pré-requisito | Aula 2.4 (versionamento de API) · Aula 1.1 (o número que não cabe) · Aula 7.7 (deploy sem parar o sistema) |
| Fontes (internas, não narradas) | DDIA cap. 4 (o dado vive mais que o código; compatibilidade para trás e para frente; implantação gradual; Protocol Buffers, Thrift e Avro: números de campo, campos opcionais, valores padrão) · documentação do Protocol Buffers (regras de atualização: não reusar número de campo, `reserved`; campos desconhecidos preservados ao regravar) · especificação do Avro (resolução entre o esquema de escrita e o de leitura, pelo nome) · DDIA cap. 4 (o código antigo que lê, altera e regrava pode apagar o campo novo) · padrão "expand and contract" / *parallel change* (Danilo Sato, no site de Martin Fowler, 2014) · relatório do comitê de investigação do voo 501 do Ariane 5 (J.-L. Lions, 1996) · E1, vídeo `E1:V30` [09:32–11:30] (a conversão para inteiro de 16 bits) e [38:00–39:01] (software do Ariane 4 reaproveitado; dados do Ariane 5 fora dos testes) |
| Aplicação de referência | app antigo no celular falando com a API nova · o Ariane 5 (1996), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 14 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): correção de precisão: JSON, Protocol Buffers e Avro não seguem "as mesmas regras" de mecanismo (número de campo × nome com esquema de escrita e de leitura × sem esquema), só os mesmos princípios; bibliotecas que rejeitam campo desconhecido por padrão; armadilhas do código antigo que regrava e apaga o campo novo e do valor novo numa lista fechada; bloco novo "Com a IA"; teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (como Protocol Buffers, Avro e JSON aplicam as regras, com o padrão das bibliotecas; mudar o banco sem travar a tabela, que o exercício já pedia e nenhuma aula ensinava; achar e conferir premissas de faixa, com a conta do tempo até o teto; a ordem das publicações: quem lê antes de quem escreve); teste da aula com ponteiros, pergunta 3 trocada por uma de interpretar (migração da IA); glossário: esquema de escrita/leitura, bloqueio, preenchimento em lotes; narração sem mudança |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o software que já funcionava (≈ 30 s)

**TELA:** uma linha do tempo com dois foguetes genéricos, sem marca: "Ariane 4: dezenas de voos" e "Ariane 5: voo 501, 4/6/1996". Uma caixa com o rótulo "sistema de navegação" sai do primeiro foguete e é encaixada, igual, no segundo. Um relógio marca "≈ 40 s de voo" e a tela escurece por um instante.

**NARRAÇÃO:**
Junho de mil novecentos e noventa e seis. O foguete europeu Ariane cinco decola pela primeira vez e se destrói em menos de quarenta segundos.
O software do sistema de navegação não era novo. Tinha vindo do Ariane quatro, onde funcionou em dezenas de voos. O código não mudou.
**O que mudou foi o dado que entrava nele.** Guarde essa ideia. Ela é o fio desta aula.

### 2. O conceito: versões que convivem (≈ 1 min)

**TELA:** um quadro com duas versões lado a lado (P7). À esquerda, "versão antiga": um celular com o app de seis meses atrás e um servidor ainda não atualizado. À direita, "versão nova": a API recém-publicada e uma linha nova no banco. Setas cruzam os dois lados: "código novo lê dado antigo = para trás" e "código antigo lê dado novo = para frente".

**NARRAÇÃO:**
Num sistema real, versões diferentes convivem o tempo todo.
O app no celular de quem não atualiza continua falando com a sua API nova. Durante uma publicação gradual, metade dos servidores já roda o código novo e metade ainda roda o antigo. Mensagens antigas continuam esperando numa fila. E o banco guarda linhas escritas por todas as versões que já existiram. **O dado vive mais do que o código.**
Por isso a mudança precisa funcionar nos dois sentidos. **Compatibilidade para trás:** o código novo lê o dado antigo. **Compatibilidade para frente:** o código antigo lê o dado novo, sem quebrar.
Na aula dois ponto quatro você viu isso no contrato da API. Aqui o assunto é o formato do dado: o que se grava, o que se manda numa fila, o que fica no banco.

### 3. As regras para mudar formato e banco (≈ 2 min 30 s)

**TELA:** um registro com campos numerados, no estilo dos formatos binários: "1 nome", "2 e-mail", "3 telefone". O campo 4 "apelido (opcional, padrão vazio)" entra com ✓. O campo 3 é removido e o número 3 fica marcado como "reservado, nunca reusar". Em seguida, um quadro curto (P7): o app antigo lê o registro com o campo 4, muda o nome e grava de volta; o campo 4 some da versão gravada, com ✗ e o rótulo "campo novo apagado pelo código antigo". Ao lado, uma lista de situação do pedido ganha o valor novo "devolvido"; um leitor antigo, que só conhece "pago" e "enviado", recebe ✗. Depois, a peça **Banco de dados** em três quadros (padrão expandir e contrair): "1. expandir: coluna nova, escreve nas duas" · "2. migrar: copia o dado antigo" · "3. contrair: remove a coluna velha quando ninguém mais lê".

**NARRAÇÃO:**
Cada formato tem o seu mecanismo, mas as regras de bom senso são as mesmas. O Protocol Buffers identifica cada campo por um número; o Avro, pelo nome, comparando o esquema de quem escreveu com o de quem lê; o JSON não tem esquema, e as regras viram combinado do time.
**Campo novo entra como opcional, com valor padrão.** Assim o código novo consegue ler um dado antigo, que não tem o campo.
**Quem lê ignora o campo que não conhece.** Assim o código antigo sobrevive ao dado novo. Confira isso na sua biblioteca: algumas rejeitam campo desconhecido por padrão.
**Nunca reuse o nome ou o número de um campo removido.** Um dado antigo, ainda guardado em algum lugar, seria lido com o sentido errado.
E **mudar o tipo de um campo é, na prática, criar um campo novo.**
Duas armadilhas clássicas. A primeira: o código antigo lê um registro, muda o nome, e grava o registro inteiro de volta. O campo novo, que ele não conhecia, some. Quem lê e regrava precisa preservar o que não entende. A segunda: um valor novo numa lista fechada, como a situação "devolvido" num pedido. O código antigo, que só conhece "pago" e "enviado", precisa de um caminho para valor desconhecido.
No banco, a mudança vem em etapas, num padrão chamado **expandir e contrair**. Primeiro você expande: cria a coluna nova e passa a escrever nas duas. Depois migra o dado antigo. Só então contrai: remove a coluna velha, quando nenhuma versão do código lê mais dela.

### 4. A compatibilidade que ninguém escreve: faixas e premissas (≈ 1 min)

**TELA:** padrão de estrutura anotada (P6): dezesseis caixinhas de bit, a primeira destacada como sinal; o maior valor possível escrito embaixo: "32.767". Um número de ponto flutuante de 64 bits tenta entrar nas caixinhas. No quadro "Ariane 4", o valor cabe com folga. No quadro "Ariane 5", o mesmo valor cresce rápido e transborda: ✗ na cor de alerta, com o nome "estouro (*overflow*)". Em seguida, uma cadeia de três quadros: "exceção → a unidade se desliga · a reserva, com o mesmo software, já tinha caído → o computador de bordo lê o diagnóstico como se fosse dado de voo".

**NARRAÇÃO:**
Agora, o Ariane. Uma rotina convertia um valor ligado à velocidade horizontal, guardado como número de ponto flutuante de sessenta e quatro bits, para um inteiro de dezesseis bits com sinal. Esse inteiro vai só até trinta e dois mil setecentos e sessenta e sete.
No Ariane quatro, o valor nunca chegava perto. No Ariane cinco, ele crescia cerca de cinco vezes mais rápido no começo do voo. Estourou.
A precisão importa aqui. O estouro sozinho não derrubou o foguete. A exceção desligou a unidade de navegação. A unidade reserva, rodando o mesmo software, já tinha caído do mesmo jeito. E o computador de bordo leu o código de diagnóstico como se fosse dado de voo e mandou os bocais dos motores para o desvio máximo.
A lição para quem muda sistemas: **o contrato não é só nome e tipo. Inclui a faixa de valores e as premissas.** No seu app, é o identificador que passa do limite de um inteiro de trinta e dois bits, ou a quantidade que nunca passava de cem e agora passa.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Prato "compatibilidade": "código que lê dois formatos", "migração em três etapas", "números de campo que não voltam". Prato "quebrar de uma vez": "todo mundo atualiza junto (impossível)".

**NARRAÇÃO:**
Compatibilidade cobra o seu preço: código que lida com dois formatos por um tempo, migrações em várias etapas, campos que nunca mais podem ser reusados.
A alternativa seria atualizar tudo ao mesmo tempo, todos os celulares, servidores e mensagens. Em sistema real, isso não existe.

### 6. Da prática (≈ 35 s)

**TELA:** a caixa "sistema de navegação" da abertura, agora com uma etiqueta "testado com os dados de quem?". Ao lado, dois cartões: "dados do Ariane 4 ✓" e "dados do Ariane 5: não incluídos" com ✗.

**NARRAÇÃO:**
Quem estudou o caso a fundo destaca um detalhe da investigação: para ganhar tempo, os testes com os dados de trajetória do Ariane cinco ficaram de fora, porque o software já tinha funcionado no Ariane quatro.
É a armadilha de todo reaproveitamento. **Ao reusar um componente num lugar novo, teste com a faixa de entrada do lugar novo**, não com a do antigo.

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "escreva esta mudança em etapas de expandir e contrair, e diga o que o código antigo faz em cada etapa". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "renomear ou apagar a coluna na mesma publicação do código novo? ✗" e "coluna obrigatória sem valor padrão numa tabela que o código antigo ainda grava? ✗".

**NARRAÇÃO:**
Com a IA, peça a mudança já dividida em etapas, e peça que ela diga o que o código antigo faz em cada uma.
E confira dois erros comuns. Renomear ou apagar a coluna na mesma publicação do código novo: durante a publicação gradual, metade dos servidores ainda procura o nome antigo. E criar coluna obrigatória sem valor padrão, que faz o código antigo falhar ao gravar.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o dado vive mais que o código. Mude em etapas, compatível para trás e para frente, e trate faixa de valor e premissa como contrato.
Na próxima aula: dívida técnica e sistemas legados.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você acrescentou o campo `apelido` ao perfil. O app antigo, que não conhece o campo, abre o perfil, muda o nome e grava o perfil inteiro de volta. O que pode acontecer com o apelido, e qual regra evita isso? *(→ §3, §2)*
2. Você precisa trocar a coluna `telefone` (texto livre) por `telefone_e164` (formato padronizado), numa tabela de 50 milhões de linhas. Descreva as três etapas e diga onde entra a coluna obrigatória. *(→ §3, A2)*
3. A IA entregou esta migração para ir junto com o código novo: `ALTER TABLE clientes RENAME COLUMN telefone TO telefone_e164;` e, em seguida, `ALTER TABLE clientes ALTER COLUMN telefone_e164 SET NOT NULL;`. O que dá errado durante a publicação gradual? *(→ §3, §7, A2)*

<details><summary>Respostas</summary>

1. O apelido pode sumir: o código antigo regrava o registro sem o campo que não conhecia. A regra é preservar o que não se entende (ou gravar só os campos alterados) (§3). É um caso de compatibilidade para frente: o código antigo precisa conviver com o dado novo sem estragá-lo. Para trás é o inverso: o código novo lê o dado antigo (§2).
2. Expandir: criar `telefone_e164` aceitando vazio e passar a escrever nas duas colunas. Migrar: preencher `telefone_e164` nas linhas antigas, em lotes. Contrair: remover `telefone` quando nenhuma versão do código ler mais dela (§3). A obrigatoriedade (`NOT NULL`) só entra depois do preenchimento, porque conferir 50 milhões de linhas trava a tabela (A2).
3. Renomear na mesma publicação quebra a metade dos servidores que ainda roda o código antigo e procura `telefone` (§3, §7). E tornar a coluna obrigatória numa tabela grande trava a tabela enquanto o banco confere todas as linhas, e falha se alguma linha antiga estiver vazia (A2). O certo é expandir, migrar em lotes e contrair.
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. No seu projeto, escolha um campo que você gostaria de mudar (nome, tipo ou formato). Escreva as três etapas de expandir e contrair para ele, com o que o código faz em cada etapa.
2. Liste duas premissas de faixa de valor escondidas no seu projeto (um número que "nunca passa de X", um texto que "sempre tem até Y caracteres"). Para cada uma, diga o que acontece se a premissa quebrar.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para escrever as migrações da etapa 1. Antes de aceitar, verifique: a migração trava a tabela por muito tempo? O código antigo, que ainda não conhece a coluna nova, continua funcionando com ela?

## Frase-resumo

> **O dado vive mais que o código. Mude em etapas, compatível para trás e para frente, e trate faixa de valor e premissa como contrato.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Compatibilidade para trás | o código novo consegue ler o dado antigo |
| Compatibilidade para frente | o código antigo consegue ler o dado novo sem quebrar |
| Publicação gradual (*rolling deploy*) | trocar a versão aos poucos, com o código antigo e o novo rodando ao mesmo tempo |
| Protocol Buffers / Avro | formatos binários de dados com esquema e regras de compatibilidade |
| Lista fechada (*enum*) | campo que só aceita valores de uma lista; valor novo na lista precisa de caminho no código antigo |
| Número de campo | identificador fixo de cada campo em formatos binários; nunca é reusado |
| Expandir e contrair | mudar o banco em etapas: cria o novo, migra, remove o velho quando ninguém mais usa (definido na aula 7.7; aqui é retomado) |
| Estouro (*overflow*) | valor grande demais para o tipo que deveria guardá-lo |
| Premissa | algo que o código supõe sobre o dado sem conferir ("nunca passa de cem") |
| Esquema de escrita / esquema de leitura | no Avro, o esquema com que o dado foi gravado e o esquema que o código que lê espera; o leitor compara os dois pelo nome dos campos |
| Bloqueio (*lock*) | trava que o banco põe numa tabela durante uma operação; enquanto ela dura, outras leituras ou escritas esperam na fila |
| Preenchimento em lotes (*backfill*) | copiar ou calcular o dado antigo para a coluna nova aos poucos, um pedaço por vez, em vez de numa transação gigante |

## Para aprofundar (leitura, fora do vídeo)

### A1 — Como cada formato aplica as regras

Os princípios da §3 são os mesmos; o jeito de cada formato cumpri-los muda.

| | Protocol Buffers | Avro | JSON |
|---|---|---|---|
| Como identifica o campo | pelo **número** declarado no esquema (`string apelido = 4;`); o nome não vai no dado | pelo **nome**, comparando o esquema de escrita (guardado junto do arquivo ou num registro de esquemas) com o de leitura | pelo nome que está no próprio texto; não há esquema obrigatório |
| Campo novo | entra com número novo; quem não conhece o número o ignora | precisa de **valor padrão** no esquema de leitura, senão o código novo não consegue ler o dado antigo que não tem o campo | entra no texto; quem lê precisa tratar a ausência (dado antigo) |
| Campo removido | o número e o nome vão para a lista `reserved`, para ninguém reusar | só se ele tinha valor padrão; quem ainda lê com o esquema antigo usa o padrão | o combinado do time decide; o código antigo que exige o campo quebra |
| Campo desconhecido | ignorado na leitura e, nas versões atuais da biblioteca, preservado quando a mensagem é relida e regravada | o que só existe no esquema de escrita é ignorado pelo leitor | depende da biblioteca: algumas **rejeitam** por padrão (o Jackson, de Java, falha com campo desconhecido se ninguém mudar a configuração); outras ignoram (o Pydantic, de Python, ignora por padrão) |

Lista fechada (*enum*) segue a mesma ideia: o código antigo precisa de um caminho para o valor que não conhece, como mostrar "em processamento" em vez de travar. Escreva esse caminho **antes** de precisar dele (aula 2.4 §2).

### A2 — Mudar o banco sem travar a tabela

Toda mudança de estrutura pede ao banco um **bloqueio** na tabela. Se ele dura milissegundos, ninguém percebe. Se dura minutos numa tabela de 50 milhões de linhas, todo pedido que precisa daquela tabela espera, e o site para, mesmo com o código certo. Os exemplos abaixo são do PostgreSQL; outros bancos têm regras parecidas, mas confira a documentação do seu.

- **Coluna nova que aceita vazio:** rápida, só muda a definição da tabela.
- **Coluna nova com valor padrão fixo:** rápida a partir do PostgreSQL 11; em versões antigas, o banco reescrevia a tabela inteira.
- **Tornar uma coluna obrigatória (`NOT NULL`) numa tabela grande:** o banco precisa ler todas as linhas para conferir, com a tabela travada. Por isso a obrigatoriedade vem no fim, depois que o dado antigo foi preenchido.
- **Mudar o tipo de uma coluna:** em geral reescreve a tabela inteira. É mais um motivo para tratar mudança de tipo como coluna nova (§3).
- **Índice novo:** o `CREATE INDEX` comum bloqueia as escritas enquanto o índice é montado; o `CREATE INDEX CONCURRENTLY` monta sem bloquear as escritas, mais devagar.
- **Preencher o dado antigo:** em **lotes** (por exemplo, dez mil linhas por vez), não num único comando sobre a tabela toda, que seguraria bloqueios e uma transação enorme.
- **Proteção extra:** um limite de espera pelo bloqueio (`lock_timeout`) faz a migração desistir, em vez de ficar na fila e fazer todos os pedidos esperarem atrás dela.

A pergunta do exercício, "a migração trava a tabela por muito tempo?", se responde com esta lista: para cada comando, qual bloqueio ele pede e se ele lê ou reescreve a tabela inteira.

### A3 — Como achar e conferir uma premissa de faixa

Uma premissa de faixa é um número que o código supõe sem conferir. Três lugares para procurar:

1. **O tipo da coluna ou do campo.** No PostgreSQL, `\d pedidos` (no `psql`) mostra se o `id` é `integer` (32 bits, até 2.147.483.647, aula 1.1 §5) ou `bigint` (64 bits).
2. **O valor atual e a velocidade.** `SELECT max(id) FROM pedidos;` hoje e daqui a uma semana. A conta de quanto tempo falta é: (teto − valor atual) ÷ crescimento por dia. Exemplo: `id` em 2.000.000.000, crescendo 1 milhão por dia → (2.147.483.647 − 2.000.000.000) ÷ 1.000.000 ≈ 147 dias.
3. **As regras escritas no código:** campos de texto com tamanho fixo, validações que "nunca passam de 100", contadores de 8 ou 16 bits.

Para cada premissa achada: escreva-a (um comentário, um teste ou uma validação na entrada que recusa o valor fora da faixa com mensagem clara) e ponha um alerta antes do teto, não no teto. Foi isso que faltou nas três conversões sem proteção do Ariane 5: a premissa existia, mas não estava escrita em lugar nenhum.

### A4 — A ordem das publicações

Quando uma mudança tem um lado que **escreve** o dado novo e um lado que **lê**, a ordem importa:

- **primeiro publique quem lê**, já preparado para o valor ou o campo novo (e ainda funcionando com o antigo);
- **depois publique quem escreve** o valor novo.

Se a ordem for inversa, o dado novo chega a leitores antigos. É o caso do "devolvido" da §3: se o serviço de pedidos começa a gravar "devolvido" antes de os apps e os consumidores da fila saberem lidar com ele, cada leitor antigo vira um ponto de falha. Num app de celular, "quem lê" inclui as versões que o usuário não atualizou; por isso o caminho para o valor desconhecido precisa existir desde a primeira versão (aula 2.4 §2).
