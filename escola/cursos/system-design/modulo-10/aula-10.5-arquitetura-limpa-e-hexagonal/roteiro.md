# Aula 10.5 — Arquitetura limpa e hexagonal (visão de arquiteto)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Decompor sistemas: domínio e fronteiras |
| Duração-alvo | ~5,9 min de narração (≈ 1.030 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe por que o núcleo não depende do banco nem do framework: a dependência aponta para dentro, a porta pertence ao núcleo e os adaptadores ficam na borda; sabe quando vale criar uma porta (IO que não controlamos e já com 2 implementações, o Fake contando como uma) e onde mora cada invariante (onde todo caminho de escrita passa); dá à porta o nome da necessidade do núcleo e escreve o contrato dela (pré-condições, pós-condições, invariantes) como uma suíte que roda igual no Fake e no real. |
| Pré-requisito | Aula 10.4 · Aula 0.5 (KISS e YAGNI) · Aula 3.3 (transações e restrições do banco) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V45` [01:00–02:00] (hexagonal = inversão de dependência + adaptador), [16:30–20:30] (a interface no meio; "se nunca vai trocar, o embrulho já basta"; trocar por outro gateway sem mexer no processador) · E1, vídeo `E1:V44` [14:00–15:00] (camadas de aplicação, domínio e testes dentro de cada módulo) · pontes: `E1:V62` [13:00–14:30] (tomada e adaptadores; objeto falso para teste), `E1:V60` [04:30–06:00] (o controlador que conhece o fluxo), `E1:V42` [11:59–12:31] (a entidade guarda as regras; o serviço como sinal de entidade anêmica), `E1:V37` [15:31–16:01] (banco, framework e mensageria são detalhes), `E1:V54` (substituição de Liskov: toda implementação honra o contrato) · E1, vídeo `E1:V47` [00:01–00:32] (o gateway trocável como capacidade especulativa) · S3 L05 0:34:30–0:41:30 (insights I2-24 a I2-29) · Cockburn, "Hexagonal Architecture" (2005) · Martin, *Clean Architecture* (2017), regra da dependência · docs do Python (`typing.Protocol`, PEP 544) |
| Aplicação de referência | troca de gateway de pagamento (principal) · banco trocável (secundário), real (clone) (ver `../../APLICACOES-DE-REFERENCIA.md`; o exemplo principal segue o mapa de necessidades v2, decisão #12) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro para a seção que a ensina; banco completo (14 perguntas, com gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): a porta tem o nome da necessidade do núcleo, não do fornecedor; seção "o contrato: o que faz o Fake valer" (pré-condição, pós-condição, invariante; uma suíte de contrato rodando no Fake e no real; o Fake que sempre aprova mente); bloco "Com a IA"; pergunta 1 virou cenário · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (porta, Fake, fábrica e suíte de contrato em código, com o real rodando só com a chave de testes; qual ferramenta do banco serve para qual invariante — `CHECK`/`UNIQUE`/chave estrangeira × gatilho para regra de antes e depois; a conta de tempo Fake × ambiente de testes; inversão × injeção × contêiner); precisão: a resposta 3 do teste dizia "uma restrição" para "confirmado não muda de valor", regra que um `CHECK` não expressa — agora aponta o gatilho; teste com ponteiros; narração sem mudança (1.026 palavras) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** a caixa "checkout" do clone ligada a uma tomada na parede com o rótulo **pagamento**. Um plugue "gateway A" está encaixado. Uma etiqueta pergunta: "trocar por gateway B sem tocar no checkout?".

**NARRAÇÃO:**
O seu gateway de pagamento subiu a taxa. A empresa quer trocar de fornecedor.
Em quanto tempo você troca, sem mexer em uma linha da regra do checkout?

### 2. O conceito: a dependência aponta para dentro (≈ 1 min 30 s)

**TELA:** um hexágono no centro, com o rótulo **núcleo** (entidades e casos de uso). No fim, dois cartões de nome de porta: "Pagamentos.cobrar(pedido)" com ✓ e "ClienteStripe.criar_intencao_de_pagamento(...)" riscado, na cor de alerta. Na borda, pequenos encaixes com o rótulo **porta**. Fora, à esquerda, os adaptadores de entrada: "HTTP", "linha de comando", "teste". À direita, os de saída: **Banco de dados**, "gateway de pagamento", "e-mail". Todas as setas de dependência apontam de fora para dentro do hexágono.

**NARRAÇÃO:**
A arquitetura hexagonal, também chamada de portas e adaptadores, e a arquitetura limpa dizem a mesma coisa central: **a dependência aponta para dentro**.
No centro fica o **núcleo**: as regras do negócio e os casos de uso. O núcleo não sabe que existe HTTP, nem qual banco, nem qual gateway.
Quando o núcleo precisa de algo de fora, ele declara uma **porta**: um contrato com as palavras dele. Por exemplo: "cobrar este pedido e me dizer se foi aprovado".
Do lado de fora ficam os **adaptadores**. Os de entrada trazem pedidos para o núcleo: uma rota HTTP, um comando, um teste. Os de saída implementam as portas: o adaptador do banco, o adaptador do gateway.
E aqui está a precisão que muita explicação pula: **a porta pertence ao núcleo**. É o núcleo que define o contrato, e o adaptador é que depende dele. Se a interface mora junto da biblioteca do fornecedor, a dependência continua apontando para fora.
O nome entrega de quem a porta é. Uma porta do núcleo se chama pagamentos, com a operação cobrar. Se ela se chama cliente do Stripe, com a operação criar intenção de pagamento, ela fala a língua do fornecedor, e o núcleo continua preso a ele.

### 3. Exemplo: a tomada do pagamento (≈ 1 min)

**TELA:** a tomada **pagamento** com três plugues lado a lado: "Stripe", "Mercado Pago", "Fake (para testes)". Uma pequena caixa "fábrica" lê uma linha de configuração "PAGAMENTO=…" e escolhe o plugue. Abaixo, um trecho de código genérico: "class Pagamentos(Protocol): def cobrar(pedido) -> Resultado" e "def criar_pagamentos(config) -> Pagamentos".

**NARRAÇÃO:**
No clone, o caso de uso de checkout recebe uma porta de pagamentos. Ele chama cobrar e recebe aprovado ou recusado, no idioma do domínio. É a camada anticorrupção da aula passada, agora encaixada numa porta.
Atrás da porta, podem estar o Stripe, o Mercado Pago ou um **Fake**: uma implementação falsa, em memória, que responde como o real, para os testes.
Quem escolhe qual usar é uma **fábrica**: uma função que lê a configuração e devolve o adaptador certo.
E não precisa de cerimônia. Em Python, um protocolo de tipagem e uma função fábrica bastam; em outras linguagens, uma interface e uma função. Um contêiner de injeção de dependências é opcional.
O segundo exemplo clássico é o banco trocável. Ele existe, mas trocar de banco quase nunca acontece. Trocar de fornecedor acontece toda hora. Por isso o pagamento é o exemplo principal.

### 4. Quando criar uma porta (≈ 45 s)

**TELA:** dois cartões com ✓: "embrulha IO que eu não controlo" e "já tem 2 implementações hoje (o Fake conta)". Embaixo, um terceiro cartão riscado, na cor de alerta: "talvez um dia eu troque".

**NARRAÇÃO:**
Então toda dependência vira porta? Não. A regra que usamos tem duas condições.
Primeira: a porta embrulha entrada e saída que você **não controla**: um fornecedor, uma API externa, um banco.
Segunda: ela **já tem duas implementações hoje**. E o Fake de teste conta como uma.
"Talvez um dia eu troque" não é motivo. É a capacidade especulativa que a aula de YAGNI condenou. Mas um fornecedor externo que você precisa testar sem chamar de verdade já tem duas implementações no primeiro dia: o real e o Fake.

### 5. O contrato: o que faz o Fake valer (≈ 1 min)

**TELA:** a porta **pagamento** vira uma ficha com três linhas: "pré-condição: valor > 0, em centavos; chave de idempotência presente" · "pós-condição: devolve aprovado, recusado ou pendente; nunca um erro do fornecedor" · "invariante: a mesma chave nunca cobra duas vezes". Uma única lista de testes, "suíte de contrato", corre primeiro contra o Fake e depois contra o real (ambiente de testes do fornecedor), com ✓ nos dois. Por fim, um Fake que "sempre aprova" falha no teste "cartão recusado", na cor de alerta.

**NARRAÇÃO:**
Um Fake só vale se ele se comporta como o real. E "se comporta" precisa estar escrito: é o **contrato** da porta.
O contrato tem três partes. A **pré-condição** é o que quem chama promete: valor positivo, em centavos, com uma chave de idempotência. A **pós-condição** é o que a porta promete de volta: aprovado, recusado ou pendente, e nunca um erro do fornecedor. E o **invariante** é a regra que vale sempre: a mesma chave nunca cobra duas vezes.
Escreva isso como **uma única suíte de testes** e rode contra os dois: o Fake em todo teste, o real no ambiente de testes do fornecedor. Um Fake que sempre aprova passa nos seus testes e mente para você. **Qualquer implementação da porta tem de passar na mesma suíte.**

### 6. Onde moram as regras (≈ 1 min)

**TELA:** à esquerda, uma entidade "Pedido" com métodos "adicionarItem", "aplicarCupom", "confirmar", e uma barreira em volta, com o rótulo "um só caminho de escrita". À direita, quatro setas chegando ao **Banco de dados**: "API", "tarefa agendada", "script de correção", "outro serviço". No banco, três selos: "CHECK", "UNIQUE", "chave estrangeira". O título: **o invariante mora onde todo caminho de escrita passa**.

**NARRAÇÃO:**
Falta decidir onde ficam os invariantes do próprio negócio, as regras que nunca podem ser violadas. Por exemplo: um pedido confirmado não muda de valor.
Existem duas escolas, e as duas estão certas no contexto delas.
Uma diz: a **entidade rica** guarda as próprias regras. Em vez de alguém ler o preço e decidir o desconto de fora, você pede ao pedido que aplique o cupom, e ele recusa se não pode.
A outra diz: uma camada de serviços aplica as regras, e o **banco** garante os invariantes com restrições.
A regra que decide: **o invariante mora onde todo caminho de escrita passa.** Se só o seu código orientado a objetos escreve, a entidade é a barreira certa. Se a API, as tarefas agendadas, os scripts e outros serviços escrevem no mesmo banco, só o banco vê todos eles. Ali entram as restrições, e a entidade continua dando as mensagens de erro boas.

### 7. O que você abre mão (≈ 30 s)

**TELA:** um CRUD simples de três telas cercado por cinco camadas de caixas, com o rótulo "exagero" na cor de alerta. Ao lado, o checkout com um hexágono do tamanho certo, com ✓.

**NARRAÇÃO:**
O custo é indireção: mais arquivos, mais nomes, mais um passo entre a rota e o banco.
Num cadastro simples, cinco camadas são exagero. O hexágono paga no core e onde há fornecedor externo, que são exatamente os lugares onde mudança e teste mais importam.

### 8. Da prática (≈ 45 s)

**TELA:** um controlador genérico chamando, em sequência, "cobrar", "baixar estoque" e "enviar e-mail". As três chamadas se movem para dentro de um único caso de uso "finalizar compra", e o controlador fica com uma linha só.

**NARRAÇÃO:**
Um bom resumo da hexagonal: inversão de dependência mais o padrão adaptador, e a prova é trocar o gateway sem mexer no processador de pedidos. Seja honesto sobre o limite: se você nunca vai trocar, o embrulho já resolve. A nossa regra das duas implementações é o critério que fecha essa dúvida.
De outro vídeo dele vem um sinal prático: quando o controlador conhece a ordem do fluxo, cobrar, baixar estoque, mandar e-mail, essa ordem está no lugar errado. Ela pertence a um caso de uso, que é a porta de entrada do núcleo.
E o resumo dele, que vale guardar: banco, framework e mensageria são detalhes. **O domínio vem primeiro.**

### 9. Com a IA (≈ 30 s)

**TELA:** uma janela de conversa genérica gera dois arquivos a partir da porta: "fake" e "teste de contrato". No teste, uma linha acende na cor de alerta: "verifica que cobrar foi chamado 1 vez". Ela é trocada por "cobrar com a mesma chave duas vezes → uma cobrança só". Ao lado, a assinatura da porta com um tipo "PaymentIntent" do fornecedor, riscado.

**NARRAÇÃO:**
A IA escreve bem o Fake e a suíte de contrato, se você der a porta e o contrato por escrito. Peça os dois e rode a suíte contra o real antes de confiar.
Confira três coisas. Ela tende a trocar o Fake por um objeto simulado, um *mock*, que só confere se o método foi chamado, sem testar comportamento nenhum. Ela escreve um Fake que sempre aprova. E ela deixa tipos do fornecedor escaparem para a assinatura da porta. Os três desfazem o que esta aula construiu.

### 10. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o núcleo declara as portas, os adaptadores ficam na borda, e cada invariante mora onde toda escrita passa.
Com isso fecha o módulo dez. No próximo, os dados saem de uma máquina só: replicação e particionamento.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (14 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. No seu projeto, a porta de pagamento se chama `GatewayStripe`, fica no pacote do adaptador e tem o método `criar_payment_intent`. O que está errado, e como ficaria? (→ §2)
2. Você integra um serviço de e-mail e quer testar sem mandar e-mail de verdade. Pela regra da aula, vale criar uma porta? Por quê? (→ §4)
3. Três sistemas escrevem na tabela de pedidos: a API, um job noturno e um script de correção. Onde deve morar o invariante "pedido confirmado não muda de valor", e com qual ferramenta? (→ §6, A2)

<details><summary>Respostas</summary>

1. A porta está no lugar errado e fala a língua errada. Ela pertence ao núcleo, com o nome da necessidade dele: `Pagamentos`, com `cobrar(pedido)` devolvendo aprovado, recusado ou pendente. O adaptador do Stripe é que depende dela. Do jeito atual, a dependência continua apontando para fora, e trocar de fornecedor mexe no núcleo (§2).
2. Sim. É IO que você não controla e já tem duas implementações hoje: o adaptador real e o Fake de teste (§4).
3. No banco, porque é o único lugar por onde os três passam (§6). Como a regra compara o valor antigo com o novo, um `CHECK` não serve: é um gatilho que recusa a alteração (A2). A entidade pode continuar validando para dar mensagens boas, mas a barreira final é o banco.
</details>

---

## Exercício (≈ 45 min, fora do vídeo) · projeto-espinha

Este exercício fecha o Módulo 10 no seu **projeto-espinha**. Capacidade nova: **mapa de subdomínios e contextos, e a porta do gateway de pagamento com Fake + Real**. Use o seu projeto ou, se não tiver um, o padrão do curso: **a loja do aluno** (catálogo, carrinho, checkout, pagamento, avisos).

1. Junte o que você fez nas aulas 10.1 a 10.4 num documento curto: os subdomínios classificados, os contextos e o context map.
2. Escreva a porta do **gateway de pagamento** (ou de outro fornecedor externo, se o seu projeto não cobra) no idioma do seu domínio, com 1 a 3 operações.
3. Implemente três coisas: o adaptador **real**, um **Fake** em memória e a **fábrica** que escolhe pela configuração. Escreva um teste de contrato que rode igual contra os dois (o real pode rodar só no ambiente de testes do fornecedor).
4. Escolha **um** invariante do seu core e escreva onde ele mora, pela regra "onde todo caminho de escrita passa". Se for o banco, escreva a restrição.
5. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para gerar o Fake a partir da porta. Antes de aceitar, explique você mesmo por que cada resposta do Fake imita o real, e rode o teste de contrato.
6. Feche com **uma frase de decisão e um número** no diário de arquitetura do projeto (ex.: "o pagamento ganhou porta porque já tem 2 implementações hoje, o real e o Fake; o checkout não importa nenhuma biblioteca do fornecedor").

## Frase-resumo

> **O núcleo declara as portas; os adaptadores ficam na borda; o invariante mora onde toda escrita passa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Arquitetura hexagonal (portas e adaptadores) | o núcleo no centro, conversando com o mundo só por portas; os adaptadores ficam na borda |
| Arquitetura limpa | variação da mesma ideia em camadas, com a regra: a dependência aponta para dentro |
| Núcleo | as regras do negócio e os casos de uso, sem saber de banco, framework ou fornecedor |
| Porta | contrato declarado pelo núcleo, nas palavras dele, para falar com o lado de fora |
| Adaptador | implementação de uma porta para uma tecnologia concreta (banco, gateway, HTTP) |
| Fake | implementação falsa e funcional de uma porta, usada nos testes no lugar do real |
| Fábrica | função que lê a configuração e devolve o adaptador certo |
| Inversão de dependência | a regra de negócio depende de abstrações; os detalhes dependem delas |
| Invariante | regra que nunca pode ser violada (pedido confirmado não muda de valor) |
| Entidade rica | objeto do domínio que guarda e aplica as próprias regras |
| Caso de uso | uma ação do sistema do ponto de vista do usuário, que coordena o fluxo no núcleo |
| Contrato (de uma porta) | o comportamento prometido, escrito: pré-condições, pós-condições e invariantes |
| Pré-condição | o que quem chama precisa garantir antes da chamada (valor positivo, em centavos) |
| Pós-condição | o que a porta garante depois da chamada (devolve aprovado, recusado ou pendente) |
| Suíte de contrato | um único conjunto de testes que toda implementação da porta precisa passar, o Fake e o real |
| Mock (objeto simulado) | dublê de teste que só confere se um método foi chamado; diferente do Fake, que se comporta como o real |
| Gatilho (*trigger*) | função que o banco roda antes (ou depois) de toda alteração numa tabela, venha de onde vier; serve para regras que comparam o antes e o depois |
| Injeção de dependência | técnica de entregar o adaptador de fora, por parâmetro, em vez de criá-lo dentro de quem usa |

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional, para depois do vídeo. Também é conteúdo da aula: o banco de perguntas pode apontar para estes itens (A1 a A4).

### A1 · A porta, o Fake, a fábrica e a suíte de contrato, em código

Um esqueleto em Python com pytest (outras linguagens seguem a mesma forma: interface, duas classes, uma função e um teste parametrizado). Os nomes são do núcleo, não do fornecedor:

```python
# nucleo/pagamentos.py  (a porta mora no núcleo)
from typing import Protocol, Literal
Resultado = Literal["aprovado", "recusado", "pendente"]

class Pagamentos(Protocol):
    def cobrar(self, pedido_id: str, valor_centavos: int, chave: str) -> Resultado: ...

# adaptadores/pagamentos_fake.py
class PagamentosFake:
    def __init__(self, recusar_pedidos=()):
        self.recusar = set(recusar_pedidos)
        self.cobrancas = {}                      # chave -> resultado
    def cobrar(self, pedido_id, valor_centavos, chave):
        assert valor_centavos > 0                # pré-condição
        if chave in self.cobrancas:              # invariante: mesma chave, uma cobrança
            return self.cobrancas[chave]
        r = "recusado" if pedido_id in self.recusar else "aprovado"
        self.cobrancas[chave] = r
        return r

# adaptadores/fabrica.py
def criar_pagamentos(config) -> Pagamentos:
    if config["PAGAMENTO"] == "fake":
        return PagamentosFake()
    if config["PAGAMENTO"] == "stripe":
        from adaptadores.pagamentos_stripe import PagamentosStripe
        return PagamentosStripe(config["STRIPE_CHAVE_TESTE"])
    raise ValueError("PAGAMENTO desconhecido")   # nada de padrão silencioso
```

A suíte de contrato é **uma** lista de testes que recebe a implementação como parâmetro:

```python
# testes/test_contrato_pagamentos.py
import os, pytest

def implementacoes():
    yield PagamentosFake(recusar_pedidos={"p-recusa"})
    if os.getenv("STRIPE_CHAVE_TESTE"):          # o real só roda com a chave do ambiente de testes
        yield PagamentosStripe(os.environ["STRIPE_CHAVE_TESTE"], recusar_pedidos={"p-recusa"})

@pytest.fixture(params=list(implementacoes()), ids=lambda i: type(i).__name__)
def pag(request): return request.param

def test_aprova_pedido_comum(pag):
    assert pag.cobrar("p-1", 1099, "k-1") == "aprovado"

def test_recusa_cartao_recusado(pag):
    assert pag.cobrar("p-recusa", 1099, "k-2") == "recusado"

def test_mesma_chave_nao_cobra_duas_vezes(pag):
    assert pag.cobrar("p-3", 500, "k-3") == pag.cobrar("p-3", 500, "k-3")
```

Como o adaptador real recusa no ambiente de testes? Os fornecedores publicam **cartões de teste** que sempre recusam (o Stripe, por exemplo, documenta um número de cartão de teste para "cartão recusado"); o adaptador real de teste usa esse cartão para o pedido marcado. Um Fake que sempre aprova falha em `test_recusa_cartao_recusado`, que é exatamente o que se quer (§5).

### A2 · O invariante no banco: qual ferramenta serve para qual regra

"O invariante mora onde todo caminho de escrita passa" (§6). Quando esse lugar é o banco, nem toda regra cabe na mesma ferramenta. As restrições que você viu na aula 3.2 §3 olham **uma linha de cada vez, como ela fica**:

- `CHECK (valor_centavos > 0)`: valor positivo;
- `UNIQUE (chave_idempotencia)`: a mesma chave nunca gera duas cobranças;
- chave estrangeira: o item aponta para um pedido que existe.

Uma regra que compara **o antes e o depois**, como "pedido confirmado não muda de valor", **não cabe num `CHECK`**: ele não enxerga o valor antigo. Para ela, o PostgreSQL usa um **gatilho** (*trigger*), uma função que o banco roda antes de toda alteração na tabela, venha de onde vier:

```sql
CREATE FUNCTION impede_mudar_valor() RETURNS trigger AS $$
BEGIN
  IF OLD.status = 'confirmado' AND NEW.valor_centavos <> OLD.valor_centavos THEN
    RAISE EXCEPTION 'pedido confirmado não muda de valor';
  END IF;
  RETURN NEW;
END $$ LANGUAGE plpgsql;

CREATE TRIGGER valor_congelado BEFORE UPDATE ON pedidos
  FOR EACH ROW EXECUTE FUNCTION impede_mudar_valor();
```

E a escrita condicional da aula 3.3 §4 (`UPDATE … WHERE status = 'aguardando'`)? Ela protege **quem a usa**. Um script de correção que faz `UPDATE pedidos SET valor_centavos = …` sem a condição passa por cima. O gatilho não deixa passar.

### A3 · A conta que justifica o Fake (valores de exemplo)

O Fake responde em memória; o ambiente de testes do fornecedor responde pela rede. Com 300 testes que cobram (valores de exemplo):

- **Fake:** cerca de 1 ms por chamada → 300 × 1 ms = **0,3 s**;
- **ambiente de testes do fornecedor:** cerca de 400 ms por chamada → 300 × 0,4 s = **120 s**, e falha quando a internet ou o fornecedor oscilam.

Por isso a divisão da aula: o Fake em **todo** teste, o real só na **suíte de contrato**, que é pequena (dez a vinte testes) e roda na integração contínua, com a chave do ambiente de testes. A suíte de contrato é o que dá ao Fake o direito de substituir o real nos outros 300.

### A4 · Três nomes que se confundem: inversão, injeção e contêiner

- **Inversão de dependência** é o **princípio**: a regra de negócio depende de uma abstração que ela mesma declara (a porta), e o detalhe (o adaptador) depende dessa abstração (§2).
- **Injeção de dependência** é a **técnica**: quem usa recebe o adaptador de fora, por parâmetro, em vez de criá-lo lá dentro. `finalizar_compra(pagamentos=criar_pagamentos(config))` já é injeção.
- **Contêiner de injeção** é uma **ferramenta** que monta essas ligações sozinha. É opcional (§3): uma função fábrica faz o mesmo num projeto pequeno ou médio.

E uma origem, para situar: a arquitetura hexagonal foi descrita por Alistair Cockburn (2005); a arquitetura limpa, por Robert Martin (livro de 2017). Elas diferem no desenho (hexágono × círculos em camadas), não na regra central: a dependência aponta para dentro.
