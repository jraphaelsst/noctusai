# Roteiro de aprendizado do curso V2

Proposta de 2026-12-07. **Objetivo:** sair do zero e chegar a entender sistemas distribuídos, a ponto de decidir quando usá-los e quando não.

## Como a ordem foi feita

- **Nada aparece antes da base.** Cada etapa lista os conceitos de que precisa; todos foram ensinados em etapa anterior (conferido por script).
- **As áreas se misturam.** Dados, código, segurança e operação voltam em cada nível, um pouco mais fundo.
- **Um exemplo só.** Uma loja pequena cresce do começo ao fim. Cada etapa nasce de um problema que ela passou a ter.
- **Código curto, para ver acontecer.** Poucas linhas por exemplo, que depois viram simulação interativa. O funcionamento da máquina por dentro fica nos capítulos de estudo.

## As áreas em cada nível

| Área | Básico | Intermediário | Avançado |
|---|---|---|---|
| Web e APIs | requisição, API | cache, CDN | falha de rede, contratos entre serviços |
| Código e negócio | função, JSON | camadas, DDD, monólito modular | microsserviços |
| Dados | tabela, SQL | índice, concorrência | réplicas, sharding, consistência |
| Comunicação | pedir e esperar | filas, eventos | saga, CQRS |
| Segurança | login, permissão | aplicada ao projeto | segurança entre serviços |
| Operação | deploy, log, backup | escala, observabilidade | rastreamento, caos, custo de equipe |

## Nível 1 · Básico: como um aplicativo funciona

### 1. O que é um sistema

*O que acontece quando eu toco em "comprar"?*

- **Precisa de:** nada
- **Ensina:** sistema; dado; tela (frontend); servidor (backend); banco de dados; cliente e servidor
- **Simulação:** Seguir um toque da tela ao banco e de volta
- **Aulas da V1 aproveitadas:** 00.1, 00.2, 00.3, 0.1, 0.2, 0.3, 1.4

### 2. O mínimo de código

*Como eu digo ao computador o que fazer?*

- **Precisa de:** dado (1); servidor (backend) (1)
- **Ensina:** variável; condição; lista; função; JSON; erro; memória e disco
- **Simulação:** Mudar o preço num código de poucas linhas e rodar
- **Aulas da V1 aproveitadas:** 1.1

### 3. A conversa pela internet

*Como a tela encontra o servidor?*

- **Precisa de:** cliente e servidor (1); JSON (2); erro (2)
- **Ensina:** endereço (URL, DNS, IP); requisição e resposta HTTP; código de status; latência
- **Simulação:** Enviar uma requisição e ver cada parada do caminho
- **Aulas da V1 aproveitadas:** 1.5, 1.6, 1.7

### 4. APIs

*Como um programa pede algo a outro?*

- **Precisa de:** função (2); JSON (2); requisição e resposta HTTP (3); código de status (3)
- **Ensina:** API; contrato; REST; paginação
- **Simulação:** Testador de API: escolher o pedido, enviar, ler a resposta, provocar um 404
- **Aulas da V1 aproveitadas:** 2.1, 2.2, 2.3

### 5. Guardar dados

*Onde fica o pedido quando o servidor desliga?*

- **Precisa de:** banco de dados (1); memória e disco (2); API (4)
- **Ensina:** tabela; relação entre tabelas; SQL; restrição; transação simples
- **Simulação:** Criar um pedido pela API e vê-lo aparecer na tabela
- **Aulas da V1 aproveitadas:** 3.1, 3.2

### 6. Segurança básica

*Como impedir que alguém veja o pedido do vizinho?*

- **Precisa de:** API (4); tabela (5); requisição e resposta HTTP (3)
- **Ensina:** login (autenticação); permissão (autorização); sessão e token; HTTPS
- **Simulação:** Tentar abrir o pedido de outra pessoa e ver a API recusar
- **Aulas da V1 aproveitadas:** 4.1, 4.2, 4.3, 4.4

### 7. Colocar no ar

*Como isso sai do meu computador?*

- **Precisa de:** servidor (backend) (1); API (4); banco de dados (1); login (autenticação) (6); erro (2)
- **Ensina:** Git; ambiente de teste e de produção; container; deploy; log; backup
- **Simulação:** Publicar uma mudança, quebrar e voltar atrás
- **Aulas da V1 aproveitadas:** nenhuma; conteúdo novo

> **Ao fim deste nível, o aluno consegue:** explicar e desenhar um aplicativo simples de ponta a ponta, e testar a API dele.

## Nível 2 · Intermediário: um aplicativo que cresce sem virar bagunça

### 8. Decidir como arquiteto

*Antes de escolher a tecnologia, o que eu pergunto?*

- **Precisa de:** sistema (1); API (4); banco de dados (1); deploy (7); latência (3)
- **Ensina:** requisito funcional e não funcional; trade-off; estimativa; registro de decisão (ADR)
- **Simulação:** Mudar a prioridade (custo, velocidade, segurança do dado) e ver a escolha mudar
- **Aulas da V1 aproveitadas:** 0.4, 0.5, 5.1, 5.2, 5.3, 5.5, 5.7, 16.1

### 9. Organizar o código

*Por que mexer aqui quebrou ali?*

- **Precisa de:** função (2); API (4); banco de dados (1); trade-off (8); Git (7)
- **Ensina:** responsabilidade; acoplamento e coesão; camadas; teste automatizado; dívida técnica
- **Simulação:** Mudar a forma de pagamento na versão bagunçada e na organizada
- **Aulas da V1 aproveitadas:** 9.1, 9.3, 10.5

### 10. DDD e monólito modular

*Como dividir o sistema do jeito que o negócio funciona?*

- **Precisa de:** responsabilidade (9); acoplamento e coesão (9); camadas (9); requisito funcional e não funcional (8)
- **Ensina:** domínio; linguagem do negócio; contexto delimitado; EventStorming; evento de negócio; monólito modular
- **Simulação:** Arrastar eventos da loja e desenhar as fronteiras
- **Aulas da V1 aproveitadas:** 10.1, 10.2, 10.3, 10.4, 9.4

### 11. Medir e acelerar

*Está lento. Onde?*

- **Precisa de:** latência (3); SQL (5); tabela (5); estimativa (8); API (4)
- **Ensina:** throughput; percentil; gargalo; índice; N+1; cache; dado desatualizado; CDN
- **Simulação:** Ligar e desligar índice e cache e ver o tempo mudar
- **Aulas da V1 aproveitadas:** 6.1, 6.2, 6.3, 3.4, 3.5, 6.6, 6.7, 5.6, 6.9

### 12. Tudo ao mesmo tempo

*Duas pessoas compraram o último item. E agora?*

- **Precisa de:** transação simples (5); restrição (5); API (4); gargalo (11)
- **Ensina:** processo e thread; concorrência; corrida (race condition); isolamento; idempotência
- **Simulação:** Dois compradores e um item, com e sem proteção
- **Aulas da V1 aproveitadas:** 1.2, 1.3, 3.3, 12.1, 12.2, 7.5

### 13. Filas e eventos

*O cliente precisa esperar o e-mail sair?*

- **Precisa de:** evento de negócio (10); idempotência (12); transação simples (5); monólito modular (10)
- **Ensina:** fila; worker; nova tentativa; mensagem duplicada; evento como mensagem; outbox
- **Simulação:** Derrubar o worker no meio e ver a fila guardar o trabalho
- **Aulas da V1 aproveitadas:** 6.8, 13.1, 13.2, 12.7

### 14. Crescer e não cair

*O que acontece com dez vezes mais gente?*

- **Precisa de:** gargalo (11); cache (11); fila (13); sessão e token (6); container (7); deploy (7); log (7); estimativa (8)
- **Ensina:** escala vertical e horizontal; balanceador de carga; servidor sem estado; redundância; disponibilidade; observabilidade; nuvem
- **Simulação:** Aumentar o tráfego, somar servidores e derrubar um
- **Aulas da V1 aproveitadas:** 5.4, 6.4, 6.5, 7.1, 7.2, 7.3, 7.6, 7.7, 14.1, 14.2

> **Ao fim deste nível, o aluno consegue:** transformar a loja bagunçada num monólito modular que aguenta crescer, justificando cada escolha com números.

## Nível 3 · Avançado: sistemas distribuídos

### 15. Quando a rede falha

*Não respondeu. Deu certo ou não?*

- **Precisa de:** requisição e resposta HTTP (3); idempotência (12); nova tentativa (13); redundância (14); observabilidade (14)
- **Ensina:** falha parcial; timeout; relógios diferentes; circuit breaker; degradação
- **Simulação:** Cortar a rede antes e depois da cobrança e comparar
- **Aulas da V1 aproveitadas:** 12.3, 7.4

### 16. Dados em várias máquinas

*Um banco só não basta. E agora?*

- **Precisa de:** índice (11); cache (11); dado desatualizado (11); escala vertical e horizontal (14); falha parcial (15); SQL (5)
- **Ensina:** réplica; atraso de réplica; particionamento (sharding); tipos de banco
- **Simulação:** Gravar numa máquina e ler o valor antigo em outra
- **Aulas da V1 aproveitadas:** 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 8.1, 8.2, 8.5

### 17. Consistência e acordo

*Quem está com o valor certo?*

- **Precisa de:** réplica (16); atraso de réplica (16); falha parcial (15); isolamento (12); relógios diferentes (15)
- **Ensina:** consistência forte e eventual; CAP e PACELC; quórum; consenso
- **Simulação:** Separar a rede em dois lados e escolher entre responder e acertar
- **Aulas da V1 aproveitadas:** 12.4, 12.5, 12.6, 12.9

### 18. Separar em serviços (ou não)

*Vale a pena virar microsserviço?*

- **Precisa de:** monólito modular (10); contexto delimitado (10); contrato (4); falha parcial (15); consistência forte e eventual (17); deploy (7); trade-off (8); observabilidade (14)
- **Ensina:** microsserviço; critério para separar; extração gradual; monólito distribuído; gateway; versão de contrato
- **Simulação:** Responder sobre equipe, carga e custo e ver se separar compensa
- **Aulas da V1 aproveitadas:** 14.5, 9.2, 2.4, 2.5

### 19. Coordenar serviços

*O pagamento passou, o estoque não. Como desfaz?*

- **Precisa de:** microsserviço (18); evento como mensagem (13); outbox (13); consistência forte e eventual (17); idempotência (12)
- **Ensina:** arquitetura orientada a eventos; saga; compensação; CQRS
- **Simulação:** Falhar o estoque depois do pagamento e acompanhar o estorno
- **Aulas da V1 aproveitadas:** 13.5, 12.8, 13.6

### 20. Operar sistemas distribuídos

*Quem cuida disso às três da manhã?*

- **Precisa de:** microsserviço (18); observabilidade (14); container (7); disponibilidade (14); circuit breaker (15); permissão (autorização) (6); saga (19)
- **Ensina:** rastreamento entre serviços; orquestração de containers; limite de uso (rate limit); segurança entre serviços; teste de caos; custo de operação e de equipe
- **Simulação:** Achar, pelo rastro, qual serviço deixou a compra lenta
- **Aulas da V1 aproveitadas:** 7.8, 14.4, 15.8

### 21. Projeto final

*Distribuir ou não? Prove.*

- **Precisa de:** registro de decisão (ADR) (8); critério para separar (18); saga (19); particionamento (sharding) (16); CAP e PACELC (17); custo de operação e de equipe (20); estimativa (8)
- **Ensina:** projeto defendido
- **Simulação:** Defender a arquitetura da loja diante de mudanças de cenário
- **Aulas da V1 aproveitadas:** 15.1, 15.5, 16.2

> **Ao fim deste nível, o aluno consegue:** escolher entre manter o monólito modular e distribuir, e defender o porquê, o custo e o que fazer quando falhar.

## Continuação · Depois dos sistemas distribuídos

### 22. Alternativas e caminho de volta

*E se distribuir foi um erro?*

- **Precisa de:** critério para separar (18); monólito distribuído (18); custo de operação e de equipe (20); nuvem (14)
- **Ensina:** volta ao monólito; serverless; arquitetura em células
- **Aulas da V1 aproveitadas:** 14.3

### 23. DDD e eventos a fundo

*Como o sistema acompanha um negócio que muda?*

- **Precisa de:** contexto delimitado (10); saga (19); CQRS (19)
- **Ensina:** agregados a fundo; event sourcing; arquitetura evolutiva
- **Aulas da V1 aproveitadas:** 13.7

### 24. Dados em escala

*Como transformar o que acontece em informação?*

- **Precisa de:** evento como mensagem (13); tipos de banco (16); réplica (16)
- **Ensina:** lote; fluxo; armazém de dados
- **Aulas da V1 aproveitadas:** 13.3, 13.4, 8.3, 8.4

### 25. Escala global

*E quando há usuários no mundo inteiro?*

- **Precisa de:** consenso (17); CDN (11); particionamento (sharding) (16); teste de caos (20)
- **Ensina:** várias regiões; recuperação de desastre
- **Aulas da V1 aproveitadas:** nenhuma; conteúdo novo

### 26. Grandes casos

*Como se projeta um YouTube?*

- **Precisa de:** projeto defendido (21); fila (13); CDN (11); particionamento (sharding) (16)
- **Ensina:** casos completos
- **Aulas da V1 aproveitadas:** 15.2, 15.3, 15.4a, 15.4b, 15.6, 15.7

## Distribuir é o objetivo do estudo, não a resposta certa

A pergunta "vale a pena?" entra na etapa 18, antes de o aluno montar serviços, e volta nas 21 e 22. O preço: chamadas remotas são lentas e falham, manter os dados iguais fica mais difícil e a operação exige equipe madura [1]. Antes de ter microsserviços, é preciso criar servidores rápido, monitorar e publicar rápido [2]. A recomendação de começar pelo monólito tem um motivo: no início ainda não se sabe onde ficam as fronteiras. O próprio autor diz que a evidência é limitada e que há equipes que defendem o contrário [3].

## Exemplo de código que vira simulação (etapa 4)

```python
from fastapi import FastAPI, HTTPException

app = FastAPI()
precos = {"camiseta": 50, "caneca": 30}

@app.get("/produtos/{nome}")
def ver_produto(nome: str):
    if nome not in precos:
        raise HTTPException(404, "Produto não encontrado")
    return {"produto": nome, "preco": precos[nome]}
```

Executado em 2026-12-07:

```text
GET /produtos/caneca → 200 {"produto":"caneca","preco":30}
GET /produtos/bone   → 404 {"detail":"Produto não encontrado"}
```

Na simulação, o aluno vê o código ser escrito, aperta "rodar", escolhe o produto, envia e acompanha o pedido ir e voltar. Depois muda o preço e tenta de novo.

## Da V1 para a V2

As 105 aulas da V1 têm lugar aqui; algumas serão divididas ou reescritas. Os principais consertos de ordem:

| Na V1 | Problema | Na V2 |
|---|---|---|
| Processos, threads e pool de conexões na 1.2 | vêm antes de o aluno conhecer cliente, servidor (1.4) e banco (3.2) | etapa 12 |
| Monólito e microsserviços na 9.4 | vêm antes das fronteiras de negócio (módulo 10) | 10 e 18 |
| Corrida e isolamento no módulo 12 | um banco só já tem esse problema; vinham depois de réplicas e quórum | 12 |
| Outbox e saga no módulo 12 | vêm antes de eventos (módulo 13) | 13 e 19 |
| Registro de decisão na 16.1 | o aluno decide o curso todo sem registrar | 8 |
| Código mínimo, Git e containers | sem aula própria | 2 e 7 |

## Fontes

Consultadas em 2026-12-07.

1. Martin Fowler, [Microservice Trade-Offs](https://martinfowler.com/articles/microservice-trade-offs.html)
2. Martin Fowler, [Microservice Prerequisites](https://martinfowler.com/bliki/MicroservicePrerequisites.html)
3. Martin Fowler, [Monolith First](https://martinfowler.com/bliki/MonolithFirst.html)

A ordem das etapas é proposta nossa, a partir das dependências entre os conceitos.
