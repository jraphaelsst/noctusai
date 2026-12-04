# Aula 9.2 — Formatos de dados e compatibilidade

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 9 · Evolução: mudar sem quebrar |
| Duração-alvo | ~3,8 min de narração (≈ 658 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno muda um schema sem derrubar quem ainda usa a versão antiga: garante compatibilidade para trás e para frente nos formatos de dados, muda o banco em etapas (expandir e contrair) e trata faixas de valor e premissas como parte do contrato. |
| Pré-requisito | Aula 2.4 (versionamento de API) · Aula 1.1 (o número que não cabe) · Aula 7.7 (deploy sem parar o sistema) |
| Fontes (internas, não narradas) | DDIA cap. 4 (o dado vive mais que o código; compatibilidade para trás e para frente; implantação gradual; Protocol Buffers, Thrift e Avro: números de campo, campos opcionais, valores padrão) · documentação do Protocol Buffers (regras de atualização: não reusar número de campo, `reserved`) · padrão "expand and contract" / *parallel change* (Danilo Sato, no site de Martin Fowler, 2014) · relatório do comitê de investigação do voo 501 do Ariane 5 (J.-L. Lions, 1996) · Renato Augusto, YouTube `fybymNqbzLg` [09:32–11:30] (a conversão para inteiro de 16 bits) e [38:00–39:01] (software do Ariane 4 reaproveitado; dados do Ariane 5 fora dos testes) |
| Aplicação de referência | app antigo no celular falando com a API nova · o Ariane 5 (1996), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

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

### 3. As regras para mudar formato e banco (≈ 1 min 20 s)

**TELA:** um registro com campos numerados, no estilo dos formatos binários: "1 nome", "2 e-mail", "3 telefone". O campo 4 "apelido (opcional, padrão vazio)" entra com ✓. O campo 3 é removido e o número 3 fica marcado como "reservado, nunca reusar". Depois, a peça **Banco de dados** em três quadros (padrão expandir e contrair): "1. expandir: coluna nova, escreve nas duas" · "2. migrar: copia o dado antigo" · "3. contrair: remove a coluna velha quando ninguém mais lê".

**NARRAÇÃO:**
Formatos como JSON, Protocol Buffers e Avro seguem as mesmas regras de bom senso.
**Campo novo entra como opcional, com valor padrão.** Assim o código novo consegue ler um dado antigo, que não tem o campo.
**Quem lê ignora o campo que não conhece.** Assim o código antigo sobrevive ao dado novo.
**Nunca reuse o nome ou o número de um campo removido.** Um dado antigo, ainda guardado em algum lugar, seria lido com o sentido errado.
E **mudar o tipo de um campo é, na prática, criar um campo novo.**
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

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o dado vive mais que o código. Mude em etapas, compatível para trás e para frente, e trate faixa de valor e premissa como contrato.
Na próxima aula: dívida técnica e sistemas legados.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O que é compatibilidade para trás e para frente? Dê um exemplo de cada.
2. Você precisa trocar a coluna `telefone` (texto livre) por `telefone_e164` (formato padronizado). Descreva as três etapas.
3. Qual é a lição do Ariane 5 para quem reaproveita um componente?

<details><summary>Respostas</summary>

1. Para trás: o código novo lê um dado antigo (o app novo abre um registro gravado ano passado). Para frente: o código antigo lê um dado novo sem quebrar (o app velho do celular ignora um campo novo da resposta).
2. Expandir: criar `telefone_e164` e passar a escrever nas duas colunas. Migrar: preencher `telefone_e164` nas linhas antigas. Contrair: remover `telefone` quando nenhuma versão do código ler mais dela.
3. O contrato inclui faixas de valor e premissas, não só nomes e tipos. Ao reusar um componente num lugar novo, teste com a faixa de entrada do lugar novo.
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
| Número de campo | identificador fixo de cada campo em formatos binários; nunca é reusado |
| Expandir e contrair | mudar o banco em etapas: cria o novo, migra, remove o velho quando ninguém mais usa (definido na aula 7.7; aqui é retomado) |
| Estouro (*overflow*) | valor grande demais para o tipo que deveria guardá-lo |
| Premissa | algo que o código supõe sobre o dado sem conferir ("nunca passa de cem") |
