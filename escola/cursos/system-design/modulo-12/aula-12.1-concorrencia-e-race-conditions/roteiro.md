# Aula 12.1 — Concorrência e race conditions

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~3,8 min de narração (≈ 659 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno reconhece uma condição de corrida num fluxo real (do Therac-25 a dois compradores e um ingresso) e a impede com isolamento mais uma restrição ou uma escrita atômica. |
| Pré-requisito | Aula 3.3 (transações e ACID) · Aula 1.3 (processos e concorrência) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `4WCYIdJxTQw` [20:01–23:01] (Therac-25: a janela de edição rápida) · Renato Augusto, YouTube `3XSijmIZxXU` [11:01], [33:31–42:00] (reserva de assento em duas camadas) · Leveson e Turner, *An Investigation of the Therac-25 Accidents*, IEEE Computer, 1993 (6 acidentes conhecidos, 3 mortes; mecanismo da edição dentro da janela) · DDIA cap. 7 (atualização perdida, escrita atômica, trava explícita) · docs do Postgres (Transaction Isolation; `SELECT … FOR UPDATE`; `UPDATE … RETURNING`) |
| Precisão ensinada (⚠) | quem impede a venda dupla não é o "C" do ACID, e sim o isolamento junto com uma restrição ou uma escrita atômica; no READ COMMITTED, ler, checar no código e depois atualizar ainda é corrida. Therac-25: 6 acidentes conhecidos e 3 mortes (não "a primeira paciente morreu"); a edição rápida mudava a tela, não o estado da máquina |
| Aplicação de referência | Therac-25 (caso histórico, real) · Sympla, o último ingresso de um show (real; desenho genérico) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: a máquina que ficou perigosa quando o operador ficou rápido (≈ 1 min)

**TELA:** um console genérico de máquina hospitalar, desenhado em linha (sem marca). Uma linha do tempo horizontal embaixo, com etiquetas de horário (padrão P9). A operadora digita "X", percebe o erro e troca para "E". Acima da linha, uma janela de "≈ 8 s" acende na cor de alerta. Dois painéis lado a lado: "na tela: modo E" e "na máquina: preparada para X". No fim, o rótulo "6 acidentes conhecidos · 3 mortes (1985–1987)".

**NARRAÇÃO:**
Entre mil novecentos e oitenta e cinco e mil novecentos e oitenta e sete, uma máquina de radioterapia, o Therac-vinte-e-cinco, causou seis acidentes conhecidos com doses muito acima do previsto. Três pessoas morreram.
A causa estava no software. A operadora digitava o tratamento. Se ela escolhesse o modo errado e corrigisse em menos de uns oito segundos, a tela mostrava o valor corrigido. Só que a rotina que preparava a máquina já tinha lido o valor antigo e não voltava a olhar durante esse intervalo. **A tela dizia uma coisa, e a máquina estava em outra.**
O detalhe mais cruel: no começo, quase ninguém digitava tão rápido. O defeito só apareceu quando as operadoras ganharam prática.

### 2. O conceito: condição de corrida (≈ 1 min)

**TELA:** duas faixas horizontais, "rotina A" e "rotina B", com a mesma variável no meio. As setas de leitura e escrita se intercalam em duas ordens diferentes; numa ordem o resultado fica verde, na outra fica na cor de alerta. Rótulo: "o resultado depende da ordem".

**NARRAÇÃO:**
Isso tem nome: **condição de corrida**, ou *race condition*. É quando o resultado depende da ordem em que duas atividades se intercalam no tempo.
Na maior parte das vezes, a ordem é a boa e tudo funciona. Por isso o teste passa e o defeito chega à produção. Ele espera uma janela de tempo e duas coisas acontecendo dentro dela.
No seu sistema, as duas coisas quase nunca são rotinas de uma máquina. São **dois pedidos** que chegam ao mesmo tempo e mexem no mesmo dado.

### 3. Exemplo real: o último ingresso (≈ 1 min 15 s)

**TELA:** um mapa de assentos genérico, com um único assento livre. Duas peças **Cliente** ("Ana" e "Bruno") mandam "comprar A12" para a peça **Servidor (API)**, que conversa com a peça **Banco de dados**. Linha do tempo com etiquetas: "10:00:00,010 Ana lê: disponível" · "10:00:00,012 Bruno lê: disponível" · "Ana grava: vendido" · "Bruno grava: vendido". Os dois recebem "compra confirmada". O assento ganha dois donos, em alerta.

**NARRAÇÃO:**
Agora o caso que você vai encontrar: o último ingresso de um show, num site como a Sympla ou o Ticketmaster.
A Ana e o Bruno clicam em "comprar" com dois milésimos de segundo de diferença. O código faz o óbvio: lê o assento, vê "disponível", grava "vendido".
Só que os dois leram **antes** de qualquer um gravar. Os dois viram "disponível". Os dois gravaram "vendido". Duas pessoas pagaram pelo mesmo lugar.
Esse padrão se chama **ler, checar e depois escrever**. Entre a leitura e a escrita existe uma janela. E, com milhares de pessoas disputando o mesmo show, alguém sempre cai dentro dela.

### 4. Como impedir: o banco como barreira (≈ 1 min 15 s)

**TELA:** três cartões entram um por vez embaixo do mesmo desenho.
1. "Escrita atômica": `UPDATE ingressos SET status = 'vendido' … WHERE id = 'A12' AND status = 'disponivel'`, e a resposta "1 linha → você ganhou" / "0 linhas → alguém foi antes".
2. "Restrição": uma tabela "vendas" com a regra "um assento, uma venda", e o segundo INSERT recusado com um ✗.
3. "Trava": `SELECT … FOR UPDATE`, com o Bruno numa fila esperando a Ana terminar.
Por cima, uma etiqueta corrigida: "não é o C do ACID" riscado; "é isolamento + restrição ou escrita atômica".

**NARRAÇÃO:**
Como fechar a janela? Três ferramentas, todas dentro do banco.
**Um, a escrita atômica.** Em vez de ler e depois gravar, você manda um comando só: "mude para vendido, **se ainda estiver disponível**". O banco checa e muda de uma vez e responde quantas linhas mudou. Uma linha, você ganhou. Zero, alguém chegou antes.
**Dois, a restrição.** Uma regra no próprio banco, como "um assento tem no máximo uma venda". A segunda tentativa é recusada, não importa a ordem.
**Três, a trava.** Você lê a linha já travando, e quem chega depois espera.
Uma correção importante: muita gente diz que é o "C" do ACID que impede a venda dupla. Não é. Quem impede é o **isolamento**, junto com uma **restrição** ou uma **escrita atômica**. E no nível de isolamento padrão de bancos como o Postgres, ler, checar no código e só depois atualizar ainda deixa a corrida passar.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Prato esquerdo: "trava: fila no assento disputado". Prato direito: "escrita atômica ou restrição: quem perde recebe um erro e o app precisa tratar". Embaixo, um cartão menor: "trava otimista: confere a versão ao gravar; barata com pouca disputa".

**NARRAÇÃO:**
A troca: a trava enfileira todo mundo que disputa o mesmo assento, e isso pesa quando a disputa é grande. A escrita atômica e a restrição não enfileiram, mas quem perde recebe um erro. E o app precisa transformar esse erro numa mensagem honesta: "alguém foi mais rápido".
E um alívio: a trava otimista, que só confere na hora de gravar se a linha mudou, quase não custa nada quando a disputa é pequena.

### 6. Da prática (≈ 40 s)

**TELA:** duas camadas empilhadas. Em cima, a peça **Cache** com um anel de contagem regressiva de "7 min" (valor de exemplo, padrão P21) e o rótulo "reserva: experiência". Embaixo, a peça **Banco de dados** com uma parede grossa e o rótulo "restrição: barreira final". O Cache apaga; o Banco continua de pé.

**NARRAÇÃO:**
Na prática, as plataformas de ingresso usam **duas camadas**. Quando você clica num assento, ele fica reservado por alguns minutos numa memória rápida, com prazo para expirar, e some do mapa dos outros. Isso é a experiência.
A correção mora embaixo, no banco. Se a camada rápida cair, o pior que acontece é alguém clicar num assento que parecia livre e receber "indisponível". Venda dupla não acontece, porque a barreira final é a restrição do banco.
A camada de cache por cima volta no projeto de ingressos, mais adiante.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: corrida é ler, decidir e escrever com uma janela no meio. Feche a janela dentro do banco, com uma escrita atômica, uma restrição ou uma trava.
Na próxima aula: os níveis de isolamento, e o que cada um deixa passar.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que uma condição de corrida costuma passar nos testes e aparecer só em produção?
2. O código lê o assento, vê "disponível" e grava "vendido". O que está errado, se os dois pedidos chegam juntos?
3. Verdadeiro ou falso: o "C" do ACID garante sozinho que dois compradores não levem o mesmo assento.

<details><summary>Respostas</summary>

1. Porque ela depende de uma janela de tempo e de duas coisas acontecendo dentro dela. Na maior parte das vezes a ordem é a boa; o problema aparece com volume ou com gente rápida (como no Therac-25).
2. Os dois leem "disponível" antes de qualquer um gravar, e os dois gravam "vendido". A leitura e a escrita precisam virar uma operação só (escrita atômica), ou o banco precisa recusar a segunda (restrição), ou a linha precisa ser travada.
3. Falso. Quem impede é o isolamento junto com uma restrição ou uma escrita atômica. O "C" é a regra que a aplicação define; o banco só a garante se ela estiver escrita como restrição.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. No projeto-espinha (ou na loja do aluno), ache um fluxo de **ler, checar e escrever**: estoque do último item, cupom de uso único, vaga de agenda.
2. Com a sua IA: peça ao Claude Code, ou à IA que você usa, o endpoint "comprar o último item" na sua linguagem. Antes de aceitar, responda:
   - o código lê e depois grava em dois passos?
   - existe uma escrita atômica (`UPDATE … WHERE estoque > 0`) ou uma restrição no banco?
   - o código confere quantas linhas mudaram?
3. Peça à IA um teste que dispare **dois pedidos ao mesmo tempo** contra esse endpoint. Rode antes e depois da correção. Explique para você mesmo por que o primeiro falha.

## Frase-resumo

> **Corrida é ler, decidir e escrever com uma janela no meio. Feche a janela dentro do banco: escrita atômica, restrição ou trava.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Concorrência | duas ou mais atividades acontecendo ao mesmo tempo sobre o mesmo dado |
| Condição de corrida (*race condition*) | quando o resultado depende da ordem em que as atividades se intercalam |
| Ler, checar e escrever (*check-then-act*) | padrão em que a decisão é tomada sobre uma leitura que pode ficar velha antes da escrita |
| Atualização perdida (*lost update*) | duas escritas baseadas na mesma leitura; uma apaga o efeito da outra |
| Escrita atômica | um comando só, que checa e muda junto (`UPDATE … WHERE status = 'disponivel'`) |
| Restrição (*constraint*) | regra guardada no banco que recusa o dado inválido, como "um assento, uma venda" |
| Trava (*lock*) | marca que faz quem chega depois esperar quem chegou antes |
| Trava otimista | não trava nada na leitura; ao gravar, confere se a linha mudou (por um número de versão) e, se mudou, recusa |
