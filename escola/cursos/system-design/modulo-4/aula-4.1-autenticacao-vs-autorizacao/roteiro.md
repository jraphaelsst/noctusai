# Aula 4.1 — Autenticação vs autorização

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Segurança básica (todo sistema precisa) |
| Duração-alvo | ~3,6 min de narração (≈ 628 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno separa "quem é você" (autenticação) de "o que você pode fazer" (autorização), sabe que a autorização é decidida no servidor a cada pedido e reconhece o erro de checar só o login. |
| Pré-requisito | Módulo 1 (cliente e servidor, HTTP) e Módulo 2 (API como contrato) |
| Fontes (internas, não narradas) | S3 L03 51:30–52:00 (G2) · S3 insight I1-36 · RFC 9110 §15.5.2 e §15.5.4 (401 e 403) · OWASP API Security Top 10 2023, API1 (BOLA) · central de ajuda do Google Drive (papéis de compartilhamento: leitor, comentarista, editor) |
| Aplicação de referência | Google Drive: o login vs "quem pode ver este arquivo", real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** uma tela genérica de lista de arquivos, com o rótulo "logado como Ana". Ana clica num arquivo de outra pessoa. Aparece um cartão: "Você precisa de acesso".

**NARRAÇÃO:**
Você entrou na sua conta de um serviço de arquivos, como o Google Drive. Digitou a senha, passou pelo código no celular. O sistema sabe exatamente quem você é.
Aí você abre o link de um arquivo de outra pessoa, e aparece: "você precisa de acesso".
Se o sistema já sabe quem você é, por que ele não te deixa entrar?
Porque saber quem você é e decidir o que você pode fazer são duas perguntas diferentes.

### 2. O conceito: duas perguntas, duas respostas (≈ 55 s)

**TELA:** duas portas em sequência entre a peça **Cliente** e a peça **Servidor (API)**. Na primeira porta, o rótulo "Quem é você?" e o termo **Autenticação**. Na segunda, "O que você pode fazer?" e o termo **Autorização**. Um pedido (o ponto amarelo) passa pela primeira porta e é parado na segunda.

**NARRAÇÃO:**
A primeira pergunta é: **quem é você?** Responder a ela se chama **autenticação**.
Você prova que é você com algo que sabe, como uma senha; algo que tem, como o celular que recebe um código; ou algo que você é, como a digital. Usar dois desses juntos é a **autenticação em dois fatores**.
A segunda pergunta é: **o que essa pessoa pode fazer, neste recurso, agora?** Responder a ela se chama **autorização**.
A autenticação acontece uma vez, no login. A autorização acontece **a cada pedido**: abrir este arquivo, editar aquele, apagar outro.
O próprio protocolo da web tem um código para cada falha. **Quatrocentos e um** quer dizer: eu não sei quem você é, faça login. **Quatrocentos e três** quer dizer: eu sei quem você é, e você não pode.
Um detalhe que confunde todo mundo: o nome oficial do quatrocentos e um, em inglês, quer dizer "não autorizado", mas ele fala de autenticação. É um nome histórico; o significado é o que vale.

### 3. Exemplo real: o compartilhamento do Drive (≈ 40 s)

**TELA:** um arquivo no centro, com uma lista ao lado: "Ana · proprietária", "Bruno · editor", "Carla · leitor". Bruno e Carla tentam a mesma ação, "editar". Bruno passa com ✓; Carla recebe "403" (valores de exemplo). Depois aparece uma quarta linha: "qualquer pessoa com o link · leitor", e um visitante sem login abre o arquivo.

**NARRAÇÃO:**
No Drive, o login responde à primeira pergunta. Cada arquivo responde à segunda.
Todo arquivo tem uma lista de acesso: quem é dono, quem é editor, quem pode comentar, quem só pode ler.
Bruno e Carla estão logados, os dois. Os dois pedem para editar o mesmo documento. Bruno consegue, porque é editor. Carla não, porque é leitora. A autenticação foi igual para os dois. A autorização foi diferente.
E repare no outro extremo: "qualquer pessoa com o link pode ler". Aqui o dono decidiu autorizar a leitura **sem exigir autenticação**.
Isso mostra que as duas coisas são independentes. Você pode estar autenticado e não autorizado. E pode estar autorizado sem estar autenticado, quando o dono escolheu abrir o recurso.

### 4. Onde a autorização mora (≈ 25 s)

**TELA:** a mesma lista de arquivos. Um botão "Excluir" some da tela de Carla. Em seguida, um pedido direto "DELETE /arquivos/42" sai do Cliente, sem passar pelo botão, e chega ao Servidor (API). O servidor consulta a lista de acesso e responde "403".

**NARRAÇÃO:**
Agora o ponto que separa o iniciante do profissional: **a autorização é decidida no servidor**.
Esconder o botão de excluir na tela é bom para quem usa, mas não protege nada. Qualquer pessoa pode mandar o pedido direto para a API, sem passar pela tela.
Por isso o servidor confere, em todo pedido: quem está pedindo, qual recurso, qual ação. Se a regra não está no servidor, ela não existe.

### 5. O que você abre mão (≈ 20 s)

**TELA:** uma balança. No prato "o que eu ganho", o rótulo "cada um vê só o que pode". No prato "o que eu pago", os rótulos "uma checagem por pedido" e "regras para manter".

**NARRAÇÃO:**
O custo: checar permissão a cada pedido é trabalho a mais. Às vezes é uma consulta a mais no banco de dados, às vezes uma regra a mais para manter.
E quanto mais fina a regra, por arquivo, por pasta, por pessoa, mais difícil fica de testar e de explicar. Esse custo se paga; o contrário é vazar o dado de alguém.

### 6. Da prática (≈ 35 s)

**TELA:** um endereço na barra: "/pedidos/1001". O número muda para "/pedidos/1002" e a tela mostra o pedido de outra pessoa, com um aviso na cor de alerta: "dado de outro cliente".

**NARRAÇÃO:**
Um conselho de quem já revisou muito sistema: o erro mais comum não é esquecer o login. É **checar só o login**.
O sistema confere que você está autenticado e devolve o pedido mil e um. Você troca o número para mil e dois, e ele devolve o pedido de outra pessoa.
Esse erro tem nome: **autorização quebrada no nível do objeto**. Ele aparece em primeiro lugar na lista de riscos de APIs da OWASP, uma organização aberta de segurança.
A pergunta que evita esse erro é sempre a mesma: **este recurso pertence a quem está pedindo?**

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: autenticação responde quem você é. Autorização responde o que você pode fazer, e é decidida no servidor, a cada pedido.
Na próxima aula: o que protege os dados no caminho entre o seu celular e o servidor.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Carla está logada no Drive, mas não consegue editar um documento. O problema é de autenticação ou de autorização? Qual código HTTP combina com isso?
2. Um app esconde o botão "Excluir" para quem não é administrador. Isso basta para proteger a exclusão? Por quê?
3. Complete: o erro mais comum de autorização é checar que a pessoa está logada e esquecer de checar se ______.

<details><summary>Respostas</summary>

1. De autorização: o sistema sabe quem ela é, mas ela não tem permissão para editar. O código é 403.
2. Não. O pedido pode ir direto para a API sem passar pela tela; a regra precisa estar no servidor.
3. O recurso pedido pertence a ela (ou se ela tem permissão sobre aquele recurso específico).
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Escolha um app que você usa e que tem conteúdo compartilhado (Drive, um grupo de mensagens, um app de banco com conta conjunta, um sistema da sua empresa).

1. Como o app faz a **autenticação**? Só senha, ou mais de um fator?
2. Liste **3 ações** do app e, para cada uma, **quem pode fazê-la** (ex.: "apagar uma mensagem do grupo: quem enviou e os administradores").
3. Escolha uma dessas ações e escreva a pergunta que o servidor precisa responder antes de executá-la, no formato: "este ______ pertence a ______, e essa pessoa pode ______?".

Bônus, com a sua IA: peça ao Claude Code, ou à IA que você usa, para gerar uma rota de API que devolve um pedido pelo número. Depois revise o código você mesmo: ele confere se o pedido pertence a quem está logado? Se não conferir, explique para a IA o que falta e por quê.

## Frase-resumo

> **Autenticação: quem é você. Autorização: o que você pode fazer, decidido no servidor, a cada pedido.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Autenticação (*authentication*, *authn*) | provar quem você é: senha, código no celular, digital |
| Autorização (*authorization*, *authz*) | decidir se uma identidade pode fazer uma ação num recurso |
| Autenticação em dois fatores | usar duas provas de tipos diferentes juntas (ex.: senha e código no celular) |
| Lista de acesso | a lista, presa a um recurso, de quem pode fazer o quê com ele |
| 401 | resposta HTTP para "não sei quem você é"; o nome oficial é *Unauthorized*, mas trata de autenticação |
| 403 | resposta HTTP para "sei quem você é, e você não pode" |
| Autorização quebrada no nível do objeto (BOLA) | a API confere o login, mas não confere se o recurso pedido é de quem pede |
| OWASP | organização aberta que publica guias e listas de riscos de segurança de software |
