# Aula 8.3 — Como os dados vão para o disco

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~4,0 min de narração (≈ 697 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno entende por que alguns bancos escrevem rápido e outros leem rápido: o log que só cresce, a árvore B que atualiza no lugar (com o WAL) e a árvore LSM que acumula e compacta; e sabe que a escolha se confirma medindo com a própria carga. |
| Pré-requisito | Aula 3.4 (índices e árvore B) · Aula 8.2 (wide-column) |
| Fontes (internas, não narradas) | **Lacuna do Renato (sem material dele no núcleo):** DDIA cap. 3 (log, índice hash, SSTable, LSM, árvore B, WAL, amplificação de escrita, compactação, filtro de Bloom; "meça com a sua carga") · documentação do PostgreSQL (índices B-tree; Write-Ahead Logging; a tabela é um *heap* e cada UPDATE grava uma nova versão da linha, MVCC; *replication slots* retêm WAL enquanto o consumidor de CDC atrasa) · documentação do MySQL/InnoDB (índice clusterizado em árvore B+; *undo log* e MVCC) · wiki do RocksDB (LSM, memtable, compactação) · O'Neil, Cheng, Gawlick e O'Neil, "The Log-Structured Merge-Tree" (1996) · gancho: Renato Augusto, YouTube `3XSijmIZxXU` [30:31–31:31] (o WAL lido por ferramenta de CDC sem abrir transação) |
| Aplicação de referência | app que grava métricas de sensores (simulado; ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: cinquenta mil pontos por segundo (≈ 25 s)

**TELA:** um painel de sensores de uma fábrica (simulado) manda pontos de dado sem parar para a peça **Banco de dados**: "50.000 escritas/s" (valor de exemplo). A peça ganha o halo de alerta (P2). Abaixo do banco, um disco aparece aberto, como um corte.

**NARRAÇÃO:**
Um app de métricas de fábrica grava cinquenta mil pontos por segundo. Temperatura, pressão, vibração. O banco começa a engasgar.
Trocar de máquina ajuda um pouco. Mas a pergunta que resolve é outra: **como esse banco organiza o dado no disco?** Porque é isso que decide se ele escreve rápido ou lê rápido.

### 2. O jeito mais rápido de escrever: o log (≈ 50 s)

**TELA:** um caderno. Cada escrita é uma linha nova anotada no fim: "sensor-42 = 71,3", "sensor-7 = 18,0", "sensor-42 = 71,9". Uma caneta só anda para a frente. Depois, uma busca por "sensor-42" percorre o caderno inteiro, de cima a baixo, com o rótulo "ler = varrer tudo".

**NARRAÇÃO:**
O jeito mais rápido de escrever é anotar sempre no fim, como num caderno. Isso se chama **log**: um arquivo que só cresce. O disco adora, porque escrever em sequência é muito mais barato do que pular de um lugar para outro.
O problema aparece na leitura. Para achar o valor mais recente do sensor quarenta e dois, você teria que ler o caderno inteiro.
Então todo banco junta duas coisas: um jeito de escrever e um **índice** para achar o que foi escrito. A diferença entre os bancos está em como eles mantêm esse índice no disco. Existem duas grandes famílias.

### 3. Família um: a árvore B, que atualiza no lugar (≈ 1 min)

**TELA:** um fichário com gavetas em três níveis, a árvore B da aula 3.4. Uma escrita nova desce até a ficha certa e reescreve a página inteira daquela gaveta. Antes disso, uma linha é anotada num caderninho separado com o rótulo "WAL: anote antes de mexer". Uma queda de energia apaga a tela por um instante; ao voltar, o banco lê o caderninho e refaz a mudança.

**NARRAÇÃO:**
A primeira família é a **árvore B**, a mesma dos índices que você já viu. O dado fica em páginas de tamanho fixo, organizadas em níveis, como um fichário. Cada escrita desce até a página certa e a reescreve **no lugar**.
A leitura é rápida e previsível: poucos níveis até o dado. A escrita custa mais, porque cada inserção vai parar numa página diferente do disco, e às vezes uma página cheia precisa se dividir em duas.
E se a luz cair no meio de uma reescrita? Para isso existe o **WAL**, o log de escrita antecipada. Antes de mexer na página, o banco anota a mudança num log. Se cair, ele relê o log e termina o trabalho.
A maioria dos bancos relacionais está nessa família, com um detalhe. Os índices atualizam páginas no lugar. Mas, no PostgreSQL, a tabela em si é um amontoado de linhas, e cada atualização cria uma nova versão da linha. No MySQL, a tabela é a própria árvore, e as versões antigas ficam num registro à parte.

### 4. Família dois: a árvore LSM, que acumula e arruma depois (≈ 1 min 10 s)

**TELA:** as escritas caem primeiro numa bandeja em memória, que se mantém ordenada. Quando a bandeja enche, ela vira um arquivo ordenado e imutável no disco: "arquivo 1", depois "arquivo 2", "arquivo 3". Em segundo plano, uma engrenagem junta os arquivos em um maior e descarta os valores velhos: "compactação". Uma leitura por "sensor-42" olha a bandeja e depois os arquivos, do mais novo ao mais antigo; um pequeno filtro na frente de cada arquivo diz "aqui não tem" e pula o arquivo.

**NARRAÇÃO:**
A segunda família é a **árvore LSM**. A ideia é nunca reescrever no lugar.
As escritas entram numa estrutura ordenada em memória, também protegida por um log. Quando ela enche, vai inteira para o disco como um arquivo ordenado, que nunca mais muda. Escrever vira, quase sempre, escrever em sequência. Por isso essa família aguenta volumes enormes de escrita.
O custo vai para a leitura e para a arrumação. Uma leitura pode precisar olhar vários arquivos, do mais novo ao mais antigo. Um **filtro de Bloom** na frente de cada arquivo ajuda: ele diz, com certeza, quando a chave não está ali.
E, em segundo plano, o banco junta arquivos pequenos em maiores e descarta o que foi sobrescrito. Isso se chama **compactação**, e ela disputa o disco com as consultas.
Cassandra, ScyllaDB e RocksDB estão nessa família. É ela que está por trás dos bancos wide-column da aula passada.

### 5. O que você abre mão (≈ 40 s)

**TELA:** uma balança. Prato "árvore B": "leitura previsível", "escrita reescreve páginas". Prato "LSM": "escrita em sequência", "leitura olha vários arquivos", "picos durante a compactação". Embaixo, um cartão: "teste com a SUA carga".

**NARRAÇÃO:**
A troca: a árvore B dá leitura previsível e paga na escrita. A LSM escreve muito rápido e paga na leitura e na compactação, que pode causar picos de lentidão justamente quando a carga está alta.
E não existe regra fixa de que uma é sempre melhor. Depende do seu padrão de acesso, do tamanho do dado e do disco. Testes genéricos enganam. **A escolha se confirma medindo com a sua carga.**

### 6. Da prática (≈ 35 s)

**TELA:** o caderninho do WAL da seção 3 ganha uma segunda seta, que sai dele em direção à peça **Busca**, passando por um worker. O rótulo: "o mesmo log que protege contra a queda alimenta a cópia".

**NARRAÇÃO:**
Um detalhe que quem trabalha com isso usa todo dia: o WAL não serve só para sobreviver à queda. Ele é a lista, em ordem, de tudo o que mudou no banco. É esse log que as ferramentas de CDC leem para alimentar um motor de busca, sem abrir transação e sem disputar o banco. O preço: enquanto o leitor atrasa, o banco guarda o log para ele. Um leitor parado pode encher o disco da principal.
E, pela nossa experiência, para a maioria dos apps um banco relacional bem indexado aguenta. Um banco de família LSM entra quando um número de escrita, medido, pedir.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a árvore B atualiza no lugar e lê de forma previsível; a LSM acumula, escreve rápido e arruma depois. A escolha se confirma com a sua carga.
Na próxima aula: o banco que opera e o banco que responde relatórios.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que anotar no fim de um log é tão rápido, e qual é o problema dele sozinho?
2. Para que serve o WAL num banco com árvore B?
3. Um banco de família LSM está com picos de lentidão de tempos em tempos, mesmo com carga constante. Qual é um suspeito provável?

<details><summary>Respostas</summary>

1. Porque o disco escreve em sequência muito mais barato do que pulando de lugar em lugar. Sozinho, o log obriga a varrer tudo para ler; por isso precisa de um índice.
2. Para não perder dado numa queda: o banco anota a mudança no log antes de mexer na página, e refaz a partir dele quando volta. O mesmo log também é lido pelas ferramentas de CDC.
3. A compactação, que junta arquivos em segundo plano e disputa o disco com as consultas.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Descubra a família do banco que o seu projeto usa (árvore B ou LSM). Escreva em uma linha onde achou a resposta: documentação oficial, não blog.
2. Estime, com valores de exemplo, quantas escritas por segundo o seu projeto faz no pico. Compare com o caso dos cinquenta mil pontos por segundo: você está perto ou longe dessa realidade?
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, um script que insira um milhão de linhas numa tabela de teste do seu banco, uma vez sem índice e outra com dois índices, e meça o tempo. Antes de rodar, preveja qual vai ser mais lento e por quê; depois compare a previsão com o resultado.

## Frase-resumo

> **A árvore B atualiza no lugar e lê de forma previsível; a LSM acumula, escreve rápido e arruma depois. A escolha se confirma medindo com a sua carga.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Log | arquivo que só cresce: cada escrita é anotada no fim |
| Escrita sequencial | gravar um dado logo depois do outro no disco; bem mais barata que pular de lugar |
| Árvore B (*B-tree*) | páginas de tamanho fixo em poucos níveis, atualizadas no lugar |
| WAL (*write-ahead log*) | log de escrita antecipada: a mudança é anotada antes de mexer na página, para sobreviver a quedas |
| Árvore LSM (*log-structured merge-tree*) | acumula escritas em memória e grava arquivos ordenados e imutáveis, juntados depois |
| Compactação | juntar arquivos pequenos em maiores e descartar valores velhos, em segundo plano |
| Filtro de Bloom | estrutura pequena que diz, com certeza, quando uma chave não está num arquivo |
| Amplificação de escrita | quando uma escrita pequena obriga o banco a gravar muito mais no disco |
