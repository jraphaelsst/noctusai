# Aula 0.5 — Não construa o que você não precisa (KISS e YAGNI)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~3,5 min de narração (≈ 490 palavras a ~140 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno reconhece over-engineering, projeta para a carga real e registra conscientemente os atalhos que toma. |
| Pré-requisito | Aulas 0.1 a 0.4 |
| Fontes (internas, não narradas) | DDIA cap. 1 (p. 8, cortar caminho com consciência; p. 16, produto inicial e carga hipotética) · S3 insights I1-56, I1-62, I1-63, I2-10, I2-31 |
| Aplicação de referência | agenda de uma clínica pequena, simulada (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** um terreno vazio com um portão enorme e trancado no meio, sem nenhum muro em volta.

**NARRAÇÃO:**
Imagine alguém que compra um terreno e, antes de construir qualquer muro, instala um portão de segurança caríssimo.
Parece ridículo. Mas em software isso acontece o tempo todo.
Na aula passada, você aprendeu a pensar em trade-offs. Agora vem o erro mais comum de quem acabou de aprender: construir defesas para problemas que ainda não existem.

### 2. O conceito: KISS e YAGNI (≈ 1 min 30 s)

**TELA:** duas placas aparecem: "KISS: mantenha simples" e "YAGNI: você não vai precisar disso".

**NARRAÇÃO:**
Dois princípios protegem você disso.
O primeiro é o **KISS**, do inglês *Keep It Simple*: mantenha simples. Entre duas soluções que resolvem o problema, escolha a mais simples.
O segundo é o **YAGNI**, do inglês *You Aren't Gonna Need It*: você não vai precisar disso. Não construa hoje o que só seria útil num futuro que talvez nunca chegue.
Não é preguiça. É uma questão de custo.
Toda peça a mais no sistema é mais uma coisa para entender, testar, operar e consertar. E uma arquitetura feita para escalar é sempre uma aposta: você aposta que certas operações vão ser muito usadas e outras não. Se a aposta estiver errada, o esforço foi jogado fora, ou pior, atrapalha.
Para um produto novo, que ainda está descobrindo o que os usuários querem, conseguir mudar rápido vale muito mais do que aguentar uma carga imaginária.

### 3. Exemplo real: a startup que nasceu "pronta para escalar" (≈ 1 min 30 s)

**TELA:** dois times lado a lado. O time A desenha dez serviços, três filas e um cluster. O time B tem um único sistema, bem organizado em módulos. Um relógio corre, e o time B entrega três versões enquanto o time A ainda configura a infraestrutura.

**NARRAÇÃO:**
Dois times começam o mesmo produto, com duzentos usuários.
O **time A** quer nascer escalável: dez microsserviços, filas de mensagens, um cluster. Cada mudança agora mexe em vários serviços, e metade do tempo vai para manter a infraestrutura de pé.
O **time B** começa com um sistema único, mas bem organizado por dentro, em módulos separados por assunto: pedidos, pagamentos, clientes.
Seis meses depois, o time B já mudou o produto várias vezes e descobriu o que os clientes querem. O time A ainda está ajustando a comunicação entre serviços.
E se o time B crescer de verdade? Como os módulos já estão bem separados, ele tira um módulo para virar um serviço próprio **quando houver um motivo real**, com números na mão.

### 4. O que você abre mão (≈ 45 s)

**TELA:** um caderno de decisões se abre. Uma linha é escrita: "Sem réplica do banco por enquanto. Rever quando passar de 10 mil usuários."

**NARRAÇÃO:**
Simplicidade também tem preço: um dia, talvez você precise refazer uma parte.
Isso é aceitável, desde que seja uma decisão consciente, não um esquecimento.
Por isso, todo atalho vira um registro: o que foi deixado de fora, por quê, e qual sinal faz a gente rever. Assim, simplicidade nunca vira descuido.

### 5. Da prática (≈ 45 s)

**TELA:** uma setinha percorre a ordem "monólito bem organizado → monólito modular → serviço separado, quando houver motivo".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: nunca comece um sistema novo com microsserviços. Comece com um sistema único, bem dividido em módulos.
As primeiras fronteiras que você desenha quase sempre estão erradas. Você só descobre onde cortar de verdade depois de entender bem o negócio.
Num sistema único, corrigir uma fronteira é mover código. Em microsserviços, é migrar dados entre sistemas.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: projete para o problema que você tem, não para o que você imagina. Mantenha simples, e registre cada atalho com o motivo e a hora de rever.
Com isso, você fecha o Módulo 0. No próximo módulo, a gente desce para a base: como o computador e a rede funcionam de verdade.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O que significam KISS e YAGNI?
2. Uma startup com 200 usuários vai começar com microsserviços e várias filas de mensagens "para já nascer escalável". Qual é o problema?
3. Você decidiu pular uma proteção porque o produto ainda é pequeno. O que você precisa fazer com essa decisão?

<details><summary>Respostas</summary>

1. KISS: *Keep It Simple* (mantenha simples). YAGNI: *You Aren't Gonna Need It* (você não vai precisar disso, pelo menos não agora).
2. Ela paga hoje o custo de uma complexidade feita para um problema que talvez nunca chegue, e perde velocidade justo quando mais precisa dela.
3. Registrar: o que foi pulado, por quê, e qual sinal faz a gente rever (por exemplo, "quando passar de 10 mil usuários").
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

1. Pense num projeto (seu, de um colega ou da empresa onde trabalha). Ache **uma peça** que foi construída "para o futuro" e ainda não é usada. Quanto ela custa para manter?
2. Agora o contrário: ache **um atalho** que foi tomado. Ele foi registrado? Escreva o registro que deveria existir, no formato: *o que foi pulado · por quê · quando rever*.
3. Uma frase: qual sinal concreto (número de usuários, de pedidos, de dados) faria você mudar a arquitetura desse projeto?

## Frase-resumo

> **Projete para o problema que você tem, não para o que você imagina. E registre cada atalho com o motivo e a hora de rever.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| KISS | *Keep It Simple*: entre duas soluções que funcionam, escolha a mais simples |
| YAGNI | *You Aren't Gonna Need It*: não construa hoje o que só seria útil num futuro incerto |
| Over-engineering | complexidade acima do que o problema pede |
| Monólito modular | um sistema único, organizado por dentro em módulos separados por assunto |
| Microsserviços | o sistema dividido em vários serviços independentes, cada um com seu deploy |
| Registro de decisão | anotação do que foi decidido, por quê e quando rever |
