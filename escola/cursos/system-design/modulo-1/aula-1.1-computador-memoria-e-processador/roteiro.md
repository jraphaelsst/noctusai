# Aula 1.1 — Computador, memória e processador

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Como o computador e a rede funcionam |
| Duração-alvo | ~4,1 min de narração (≈ 712 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica por que a memória é rápida e o disco é lento, e o que isso muda num sistema: o que fica em memória, o que precisa chegar ao disco e por que o cache existe. |
| Pré-requisito | Módulo 0 |
| Fontes (internas, não narradas) | S3 L03 (fase 1, tópicos 1 a 3) · S3 insights I1-17, I1-20 · ordens de grandeza de latência de memória, SSD e HD (conhecimento consolidado de arquitetura de computadores; tabela "latency numbers every programmer should know", valores atualizados) · DDIA cap. 1 (durabilidade) |
| Aplicação de referência | buscador do Google (respostas vindas da memória), real · script que lê um CSV grande, simulado (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** duas barras de progresso lado a lado. À esquerda, "buscar na internet": enche quase na hora. À direita, "ler uma planilha grande no meu computador": avança devagar. Nota embaixo: "valores de exemplo".

**NARRAÇÃO:**
Você digita uma pergunta num buscador e a resposta aparece em menos de um segundo, depois de vasculhar um índice de bilhões de páginas.
Um script simples, que lê uma planilha grande no seu próprio computador, pode demorar mais do que isso.
A diferença não é mágica, nem só código melhor. Boa parte dela está em **onde o dado está na hora em que ele é lido**.

### 2. O conceito: as três partes que importam (≈ 45 s)

**TELA:** um computador se abre em três blocos: **Processador (CPU)**, **Memória (RAM)** e **Disco (SSD ou HD)**. Uma seta leva um dado do Disco para a Memória, e outra da Memória para o Processador. Depois a máquina "desliga": a Memória fica vazia, o Disco continua cheio.

**NARRAÇÃO:**
Para pensar em sistemas, um computador tem três partes que importam.
O **processador**, ou CPU, é quem executa as instruções do programa. Bilhões delas por segundo.
A **memória**, ou RAM, é a mesa de trabalho. Fica ligada quase direto ao processador e guarda o que os programas estão usando agora.
O **disco**, hoje quase sempre um SSD, às vezes um HD, é o armário. Guarda tudo o que precisa continuar existindo.
E aqui está a diferença que muda tudo. A memória é **volátil**: desligou a máquina, o conteúdo some. O disco é **persistente**: o dado continua lá amanhã.
O processador não trabalha direto no disco. Para usar um dado guardado, o sistema primeiro copia esse dado do disco para a memória. Só então o processador consegue trabalhar com ele.

### 3. Por que a memória é tão mais rápida (≈ 1 min 5 s)

**TELA:** uma régua de tempo. Três marcas: Memória "~100 ns", SSD "~100 µs", HD "~10 ms". Depois a régua vira escala humana: "se a memória levasse 1 segundo…" → SSD "~17 minutos" → HD "mais de 1 dia". Nota: "ordens de grandeza, valores de exemplo".

**NARRAÇÃO:**
Quanto mais rápida? Os números exatos mudam de máquina para máquina, então guarde a ordem de grandeza.
Buscar um dado na memória leva perto de cem nanossegundos. Um nanossegundo é um bilionésimo de segundo.
Ler um bloco num lugar qualquer de um SSD leva perto de cem microssegundos: umas mil vezes mais.
Num HD, que tem um disco girando e um braço que precisa se mover até o lugar certo, leva perto de dez milissegundos: umas cem mil vezes mais que a memória.
Em escala humana fica mais fácil. Se buscar na memória levasse um segundo, ler do SSD levaria uns dezessete minutos. E ler do HD, mais de um dia.
O motivo é físico. A memória responde por sinal elétrico, pertinho do processador. O SSD guarda os dados em chips de memória flash, que respondem mais devagar e são lidos em blocos, por meio de um controlador. O HD ainda depende de peças que se movem.
Um detalhe importante: ler em sequência, um bloco atrás do outro, é bem mais rápido do que pular de um lugar para outro. Por isso tanto software de banco de dados é desenhado para ler e escrever em sequência.

### 4. Exemplo real: o buscador e a planilha (≈ 40 s)

**TELA:** à esquerda, várias máquinas, cada uma com um pedaço do índice dentro do bloco Memória e a peça **Busca** na frente; as respostas saem rápidas. À direita, um script lendo um arquivo linha por linha direto do Disco. Na segunda execução do script, uma cópia do arquivo aparece na Memória e a barra corre mais rápido.

**NARRAÇÃO:**
Voltando aos dois casos do começo.
Um buscador grande divide o seu índice entre milhares de máquinas e mantém em memória a parte que responde às buscas. A consulta quase não toca o disco. Por isso volta tão rápido.
O script faz o contrário: lê a planilha do disco, linha por linha, toda vez que roda. Rode duas vezes seguidas e a segunda costuma ser mais rápida. É o sistema operacional guardando em memória o que acabou de ler, apostando que você vai pedir de novo.
Esse é o princípio de uma peça que você já conhece: o **cache**. Guardar em memória o que vai ser pedido outra vez, para não voltar ao disco nem refazer a conta.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma balança. Num prato, "memória: rápida". No outro, três pesos: "cara por gigabyte", "cabe menos", "some quando desliga".

**NARRAÇÃO:**
O preço da memória: por gigabyte, ela é muito mais cara que o disco, e cabe bem menos numa máquina. E ela some quando a máquina desliga ou quando o programa cai.
Por isso, todo dado que não pode se perder precisa chegar ao disco. Quando um banco de dados confirma que salvou o seu pedido, ele normalmente esperou pelo menos o registro dessa mudança ser gravado no disco.
Essa espera é um dos motivos de gravar custar mais do que ler.

### 6. Da prática (≈ 25 s)

**TELA:** a peça **Cache** aparece entre um servidor e a peça **Banco de dados**. Embaixo do Cache, o rótulo "memória"; embaixo do Banco de dados, "disco". Uma seta tracejada vai do Banco de dados para o Cache com o rótulo "cópia".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: quem entende a diferença entre memória e disco não decora padrões, deduz.
O cache deixa de ser truque e vira consequência. Se a memória é milhares de vezes mais rápida, guardar ali o que é muito lido faz sentido.
E a mesma conta mostra o limite. O cache é uma cópia, que pode sumir a qualquer momento. A versão que vale continua no disco, no banco de dados.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: memória é rápida, pequena e volátil. Disco é mais lento, maior e persistente. Grande parte do desenho de um sistema é decidir o que fica em cada um.
Na próxima aula: quem reparte o processador e a memória entre os programas, o sistema operacional.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O que quer dizer "a memória é volátil e o disco é persistente"? Por que um banco de dados precisa dos dois?
2. Em ordem de grandeza, buscar um dado na memória é quantas vezes mais rápido do que ler um bloco qualquer de um SSD: 10, cerca de 1.000 ou 1 milhão?
3. O servidor de cache reiniciou e perdeu tudo o que guardava. Por que, num sistema bem desenhado, isso deixa o sistema mais lento por um tempo, mas não perde nenhum dado?

<details><summary>Respostas</summary>

1. Volátil: o conteúdo some quando a máquina desliga. Persistente: o dado continua guardado. O banco usa a memória para responder rápido e o disco para não perder nada.
2. Cerca de 1.000 vezes (perto de 100 nanossegundos contra perto de 100 microssegundos).
3. Porque o cache é só uma cópia. A versão que vale está no banco de dados, no disco; o cache vai sendo preenchido de novo conforme os dados são pedidos.
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Meça a diferença no seu próprio computador.

1. Peça à IA que você usa (no piloto, o Claude Code) um script curto que gere um arquivo de texto grande (uns 500 MB) e depois meça o tempo de ler esse arquivo inteiro **duas vezes seguidas**.
2. Rode o script e anote os dois tempos. A segunda leitura foi mais rápida? Explique o porquê **com as suas palavras**, antes de perguntar à IA.
3. Agora pergunte à IA a explicação dela e compare. Se discordar de algo, peça a fonte (a documentação do seu sistema operacional, por exemplo).
4. Abra o monitor de atividade do seu computador: quanta memória e quanto disco ele tem? Quantas vezes o disco é maior?

Bônus: pense num app que você usa todo dia. Que dado dele você acha que fica em memória, e qual precisa estar no disco?

## Frase-resumo

> **Memória é rápida, pequena e volátil; disco é lento, grande e persistente. Desenhar um sistema é decidir o que fica em cada um.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Processador (CPU) | a parte que executa as instruções dos programas |
| Memória (RAM) | onde fica o que está em uso agora; rápida e volátil |
| Disco (SSD, HD) | onde fica o que precisa continuar existindo; mais lento e persistente |
| Volátil | que se perde quando a máquina desliga |
| Persistente | que continua guardado depois de desligar |
| Nanossegundo, microssegundo, milissegundo | um bilionésimo, um milionésimo e um milésimo de segundo |
| Leitura sequencial | ler blocos vizinhos, um atrás do outro; bem mais rápida que pular de lugar em lugar |
| Cache | cópia em memória de algo que vai ser pedido de novo |
