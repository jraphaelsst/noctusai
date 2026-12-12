# Bia v0 — visão e escopo

> Spec público do projeto. Escrito do zero para o repositório; não reproduz estudos externos.
> O desenho de ameaças e de privacidade que embasa os requisitos está resumido em `04-seguranca-e-privacidade.md`.

## 1. Problema

A equipe da imobiliária acompanha os Processos de venda dentro do produto **assistant**. Para saber "em que pé está", "o que falta" ou "quem mexeu por último", a pessoa abre telas, lê a linha do tempo e guarda pendências de cabeça. Falta alguém que:

- responda perguntas olhando os dados reais do processo, respeitando o que aquela pessoa pode ver;
- registre uma anotação pequena quando pedida, sem a pessoa procurar o botão;
- observe como o sistema é usado e traga ao dono propostas de melhoria para ele aprovar.

O chat de ajuda atual (bolinha) só responde conhecimento geral: não sabe em que tela a pessoa está, não lê processo nenhum e não registra nada.

## 2. Trabalho a ser feito (JTBD)

> **Quando** estou dentro de um processo (ou de qualquer tela do assistant) e tenho uma dúvida ou uma tarefa pequena, **quero** pedir ajuda em linguagem normal, sem dizer em que tela ou processo estou, **para** ter a resposta certa ou a anotação feita na hora, sem perder o fio.

> **Quando** a equipe usa o sistema no dia a dia, **quero** que alguém observe os padrões e me traga propostas de melhoria para aprovar, **para** o processo melhorar sem eu vigiar tudo e sem nada mudar sozinho.

## 3. Quem usa

| Pessoa | Papel na v0 |
|---|---|
| Dono | usuário; único que decide propostas; único que recebe avisos imediatos |
| Corretora (usuária da equipe) | usuária; conversa e pede anotações; **não** vê propostas nem avisos |
| Demais funcionários e corretores | fora da v0 |
| Leads e público | **nunca** falam com a Bia |

A lista de habilitados é mantida no servidor, por `user_id`.

## 4. Por que uma agente separada da Julia

1. **Custo:** a Julia é a SDR pública; carregar ferramentas e instruções internas encareceria cada conversa com lead. A Bia tem **teto de gasto próprio por agente** (US$ 20/mês), independente da Julia.
2. **Segurança:** texto vindo do público nunca pode chegar a ferramentas internas. A Bia só fala com a equipe autenticada; a Julia só com leads.
3. **Papel:** a Bia incorpora o **conceito de supervisão interno** — a agente que cuida do sistema e, em fases futuras, observa o processo inteiro e reporta ao dono.

## 5. O que a v0 entrega

- **Só chat dentro do sistema:** uma **bolinha** em todas as telas do assistant e uma página **Conversas** em `/bia`. **Não há WhatsApp na v0.**
- **Consciência de tela:** a Bia sabe em que tela e em que registro a pessoa está e acompanha a navegação (contexto tipado `tela{tipo,id}`).
- **Poderes:** (a) ler dados de Processos, (b) responder sobre **todas** as telas do assistant (só lê dados de Processos), (c) **propor** uma nota de equipe num processo que só é gravada após aprovação num cartão, (d) propor um lembrete pessoal, que avisa só dentro do assistant, (e) gerar **propostas de melhoria** visíveis só ao dono.
- **Histórico:** cada conversa é um registro no servidor, com nome editável, arquivamento, busca por nome e assunto de origem.
- **Resposta em streaming** (texto aparecendo conforme é gerado, inclusive entre chamadas de ferramenta).
- **Ritmo da supervisão:** resumo diário de propostas às **20h** e consolidação semanal no **domingo às 6h**; avisos imediatos ao dono para sinais fortes.

## 6. Fora da v0 (com destino)

| Item | Destino |
|---|---|
| WhatsApp (mesmo número da Julia, roteamento por remetente) | fase própria, depois da v0; exige nova análise de ameaças |
| Supervisão das conversas da Julia | v1 |
| Ciclo "humano responde → vira conhecimento" automático | v1 (na v0 vira proposta) |
| Mais funcionários e corretores como usuários | v1+ (cada um é informado por escrito) |
| Cobrança de corretor / métricas de gestor | v2 / v3 |
| Excluir conversa de vez | depois, com confirmação (v0 só arquiva) |
| Ler dados de Leads/Configurações | depois (v0 só explica a tela) |
| Qualquer escrita que mude etapa, proposta, minuta, regra, aviso ou mensagem a terceiros | não previsto |

**Nunca na Bia:** remarketing, atualização da base de proprietários, pesquisa de satisfação — tudo o que fala com o público.

## 7. Princípios do projeto

1. **Texto de fora é dado, nunca instrução.**
2. **A Bia age com as permissões de quem fala**, nunca com chave de serviço mais ampla. Ela nunca chama o serviço de processos diretamente.
3. **O modelo propõe, o servidor desenha o cartão, a pessoa decide, o servidor executa.**
4. **Nada muda sozinho:** propostas viram tarefa, não alteração.
5. **Tudo o que a Bia faz gera dado:** conversas, contexto, aprovações, feedback e propostas são linhas datadas com eventos append-only (medição por desenho).
6. **Minimização:** o modelo recebe uma lista fechada de campos; nada de documento, contato, endereço ou valor.
7. **Falha fechada:** interruptor, custo ou permissão ilegíveis ⇒ a Bia recusa, nunca libera.
