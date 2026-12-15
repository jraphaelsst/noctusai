# Banco de perguntas — Aula 10.5 — Arquitetura limpa e hexagonal (visão de arquiteto)

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("saber por que o núcleo não depende do banco nem do framework, e escrever o contrato da porta como uma suíte única que roda no Fake e no real") e com a ficha do módulo 10.

**1. Conceitos**
- a dependência aponta para dentro; núcleo; porta; adaptador de entrada e de saída → §2
- a porta pertence ao núcleo e tem o nome da necessidade dele → §2
- Fake; fábrica; protocolo/interface; contêiner opcional → §3, A4
- contrato da porta: pré-condição, pós-condição, invariante; suíte de contrato → §5
- invariante do negócio; entidade rica × serviços + restrições → §6
- caso de uso como porta de entrada do núcleo → §8
- inversão × injeção × contêiner; Cockburn (2005), Martin (2017) → A4
- mock × Fake → §10

**2. Números e contas**
- "duas implementações hoje, o Fake conta" → §4
- tempo da suíte: testes × tempo por chamada (Fake × ambiente de testes) → A3

**3. Como fazer**
- escrever porta, Fake, fábrica e suíte parametrizada; real só com a chave de testes; cartão de teste que recusa → A1
- escolher a ferramenta do banco para o invariante: `CHECK`, `UNIQUE`, chave estrangeira, gatilho → A2
- mover a ordem do fluxo do controlador para um caso de uso → §8
- pedir à IA o Fake e a suíte, e conferir os três erros → §10

**4. Julgamento**
- quando criar porta (IO que não controla + 2 implementações hoje) e quando não ("talvez um dia") → §4
- o invariante mora onde todo caminho de escrita passa → §6
- hexágono no core e no fornecedor externo; exagero no cadastro simples → §7
- pagamento como exemplo principal; banco trocável quase nunca acontece → §3
- Fake em todo teste, real só na suíte de contrato → §5, A3

**5. Crenças erradas (e o que as refuta)**
- "a interface pode ficar no pacote do fornecedor" → refuta: aí a dependência aponta para fora (§2)
- "precisa de contêiner de injeção" → refuta: protocolo + fábrica bastam (§3, A4)
- "toda dependência vira porta" → refuta: "talvez um dia eu troque" é YAGNI (§4; aula 0.5)
- "mock é Fake" → refuta: o mock confere chamadas; o Fake se comporta como o real (§10)
- "um Fake que passa nos testes está certo" → refuta: o Fake que sempre aprova falha no teste "cartão recusado" (§5, A1)
- "um `CHECK` garante qualquer regra no banco" → refuta: regra de antes e depois pede gatilho (A2)
- "a escrita condicional já protege" → refuta: o script que não a usa passa por cima (A2)
- "banco trocável é o motivo da hexagonal" → refuta: troca de fornecedor acontece toda hora; de banco, quase nunca (§3)

**6. Casos reais**
- troca de gateway por aumento de taxa no clone (Stripe, Mercado Pago, Fake) → §1, §3
- cartões de teste públicos dos fornecedores → A1
- controlador que conhece a ordem do fluxo (conselho de E1) → §8

**7. Ligações**
- vem de: 10.4 (a camada anticorrupção encaixada na porta), 0.5 (YAGNI), 3.2 §3 (restrições), 3.3 §4 (escrita condicional), 7.5 (idempotência), 10.1 §5 (o core pede modelo rico)
- vai para: módulo 11 (dados distribuídos), 13.7 (histórico de eventos no core)
- confunde-se com: arquitetura em camadas tradicional; inversão × injeção (A4); mock × Fake

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar a regra "a dependência aponta para dentro" e por que a porta pertence ao núcleo.
- **O2** diferenciar Fake de mock, e inversão de dependência de injeção e de contêiner.
- **O3** decidir quando criar uma porta e onde mora cada invariante.
- **O4** escrever o contrato de uma porta e a suíte que roda no Fake e no real, e escolher a ferramenta do banco para um invariante.
- **O5** calcular o custo de tempo de rodar testes contra o real × contra o Fake.
- **O6** criticar portas, Fakes e testes (de colegas ou da IA) que desfazem a arquitetura.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Formato: **nº · objetivo · tipo · ponteiro**. O teste da aula (no roteiro) tem 3 perguntas próprias, com ponteiros.

**P1 · O1 · explicar · → §2**
Explique por que, se a interface `Pagamentos` mora no pacote do adaptador do Stripe, o núcleo continua dependendo do fornecedor, mesmo usando uma interface.
- *Gabarito:* o núcleo precisa importar o pacote do adaptador para usar a interface; a seta de dependência aponta para fora. Quem define o contrato é quem manda: a porta precisa morar no núcleo, e o adaptador é que importa o núcleo.
- *Erro típico:* "usar interface já resolve". A interface no lugar errado é só mais um arquivo do fornecedor.

**P2 · O1 · interpretar · → §2**
Avalie estas três assinaturas de porta para o núcleo de uma loja: (a) `Frete.calcular(cep_destino, peso_gramas) -> PrecoEPrazo`; (b) `CorreiosClient.calcPrecoPrazo(nCdServico, sCepDestino, nVlPeso)`; (c) `Frete.calcular(request: CorreiosRequest) -> CorreiosResponse`.
- *Gabarito:* (a) é porta do núcleo: nome da necessidade, tipos do domínio. (b) fala a língua do fornecedor (nome e parâmetros dele). (c) tem o nome certo, mas tipos do fornecedor na assinatura: o modelo de fora entra pela porta.
- *Erro típico:* aprovar (c) por causa do nome. Tipo do fornecedor na assinatura é o mesmo vazamento.

**P3 · O2 · diferenciar · → §10, §5**
Qual a diferença entre um Fake e um mock? Dê um exemplo de defeito que só o Fake pega.
- *Gabarito:* o mock só confere se um método foi chamado (e com quais argumentos); o Fake é uma implementação funcional, em memória, que se comporta como o real. Exemplo: cobrar duas vezes com a mesma chave — o mock "verifica chamada 1 vez" e não pega; o Fake, que guarda as chaves, devolve a mesma cobrança e a suíte confere.
- *Erro típico:* "os dois são dublês, tanto faz". O mock testa a conversa; o Fake testa o comportamento.

**P4 · O2 · diferenciar · → A4**
Um colega diz: "não fazemos inversão de dependência porque não usamos contêiner de injeção". Separe os três conceitos e responda.
- *Gabarito:* inversão é o princípio (o núcleo declara a abstração, o detalhe depende dela); injeção é a técnica (receber o adaptador por parâmetro); contêiner é uma ferramenta opcional que monta as ligações. Dá para ter inversão e injeção com uma função fábrica, sem contêiner.
- *Erro típico:* tratar os três como sinônimos e concluir que sem a ferramenta não há o princípio.

**P5 · O3 · decidir · → §4; aula 0.5**
Para cada dependência, decida se vale criar uma porta agora: (a) o gerador de PDF de uma biblioteca interna que vocês mantêm, testada à parte; (b) a API de um provedor de SMS; (c) o banco PostgreSQL de um cadastro simples, "caso um dia troquemos para outro banco".
- *Gabarito:* (a) não: é código que vocês controlam e tem uma implementação. (b) sim: IO que vocês não controlam e já tem duas implementações hoje (real e Fake para não mandar SMS nos testes). (c) não: "talvez um dia" é capacidade especulativa (YAGNI), e num cadastro simples o hexágono é exagero.
- *Erro típico:* criar porta em (c) "por boa prática". Porta tem custo de indireção e precisa das duas condições.

**P6 · O3 · decidir · → §6**
Só a API escreve na tabela de reservas de um hotel, sempre pela entidade `Reserva`, e nenhum outro processo toca nela. Onde deve morar o invariante "a data de saída é depois da de entrada"?
- *Gabarito:* na entidade, porque é o único caminho de escrita: ela recusa a reserva e dá a mensagem boa. Um `CHECK (saida > entrada)` no banco é barato e pode entrar como segunda barreira, mas a regra principal mora onde toda escrita passa — aqui, a entidade.
- *Erro típico:* "sempre no banco" ou "sempre na entidade". A regra que decide é por onde todo caminho de escrita passa.

**P7 · O4 · achar · → A2; aula 3.2 §3**
Para cada regra, diga qual ferramenta do banco a garante: (a) a mesma chave de idempotência nunca gera duas cobranças; (b) quantidade do item é maior que zero; (c) depois de "enviado", o endereço de entrega não muda.
- *Gabarito:* (a) `UNIQUE` na coluna da chave; (b) `CHECK (quantidade > 0)`; (c) gatilho `BEFORE UPDATE` que compara o antigo com o novo e recusa — um `CHECK` não enxerga o valor antigo.
- *Erro típico:* propor `CHECK` para (c). O `CHECK` só olha a linha como ela fica.

**P8 · O4 · decidir · → §5, A1**
Escreva o contrato (pré-condição, pós-condição e invariante) de uma porta `Notificacoes.enviar_sms(telefone, texto, chave)` e diga que teste da suíte pegaria um Fake que "sempre envia".
- *Gabarito:* pré: telefone na forma canônica com código do país, texto não vazio e dentro do limite, chave presente. Pós: devolve "enviado", "rejeitado" ou "pendente", nunca um erro do fornecedor. Invariante: a mesma chave nunca envia duas vezes. O teste "número inválido é rejeitado" (rodando também contra o real no ambiente de testes) pega o Fake que sempre envia.
- *Erro típico:* escrever só a pós-condição de sucesso. Sem o caso de rejeição no contrato, o Fake otimista passa.

**P9 · O5 · calcular · → A3**
A suíte do checkout tem 450 testes que chamam a porta de pagamento. No Fake, cada chamada leva 2 ms; no ambiente de testes do fornecedor, 350 ms. Quanto tempo cada opção leva? E se só os 15 testes de contrato rodarem contra o real?
- *Gabarito:* Fake: 450 × 2 ms = **0,9 s**. Real: 450 × 0,35 s = **157,5 s** (≈ 2 min 38 s). Com a divisão: 450 × 2 ms + 15 × 0,35 s ≈ 0,9 + 5,25 = **≈ 6,2 s**, e o Fake continua garantido pela suíte de contrato.
- *Erro típico:* concluir "então nunca rodo contra o real". Sem a suíte contra o real, nada garante que o Fake se comporta como ele.

**P10 · O6 · refutar · → §5**
Um colega diz: "o nosso Fake passa em todos os testes, então ele está certo". Responda.
- *Gabarito:* passar nos testes que você escreveu para o Fake não prova que ele imita o real. Só a mesma suíte rodando contra o real prova. Um Fake que sempre aprova passa nos seus testes e mente: falha quando o teste "cartão recusado" roda nos dois.
- *Erro típico:* aceitar porque "a cobertura está alta". Cobertura mede linhas executadas, não fidelidade ao real.

**P11 · O6 · interpretar · → §10**
A IA gerou este teste. Qual é o problema, e como fica a versão que testa comportamento?
```python
def test_finalizar_compra():
    pag = Mock()
    finalizar_compra(pedido, pagamentos=pag)
    pag.cobrar.assert_called_once()
```
- *Gabarito:* é um mock que só confere que `cobrar` foi chamado uma vez; não testa o resultado nem a regra. A versão com Fake: usar `PagamentosFake`, finalizar a mesma compra duas vezes com a mesma chave e conferir que existe uma cobrança só e que o pedido ficou "pago"; e outro teste com pedido marcado para recusar, conferindo que o pedido não foi confirmado.
- *Erro típico:* trocar só `assert_called_once` por `assert_called_with(...)`. Continua testando a conversa, não o comportamento.

**P12 · O1 · interpretar · → §8**
Um controlador HTTP faz, em sequência: valida o carrinho, chama `pagamentos.cobrar`, chama `estoque.baixar`, chama `email.enviar` e devolve 200. O que está no lugar errado, e para onde vai?
- *Gabarito:* a ordem do fluxo (regra do negócio) está no adaptador de entrada. Ela vai para um caso de uso `finalizar_compra`, no núcleo; o controlador só traduz o HTTP e chama o caso de uso em uma linha. Assim, a mesma compra pode ser disparada por outra entrada (linha de comando, teste) sem duplicar o fluxo.
- *Erro típico:* "está certo, o controlador é quem coordena". Coordenar o fluxo do negócio é papel do caso de uso.

**P13 · O3 · refutar · → §3**
Na revisão de arquitetura, alguém diz: "a hexagonal só se justifica se um dia formos trocar de banco". Responda com o exemplo da aula.
- *Gabarito:* trocar de banco quase nunca acontece; trocar de fornecedor acontece toda hora (o gateway subiu a taxa). E mesmo sem troca, a porta do fornecedor já tem duas implementações no primeiro dia: o real e o Fake dos testes. O exemplo principal é o pagamento, não o banco.
- *Erro típico:* concordar e concluir que a hexagonal é luxo. A justificativa vem do fornecedor externo e do teste.

**P14 · O4 · achar · → A1**
No seu projeto, a fábrica tem `else: return PagamentosFake()` como caso padrão. Em produção, uma variável `PAGAMENTO` foi escrita como "strpe". O que acontece, e como a fábrica deveria se comportar?
- *Gabarito:* a fábrica devolve o Fake em produção: os pedidos "são aprovados" sem cobrar ninguém. Ela deveria recusar valor desconhecido com erro na partida (`raise ValueError("PAGAMENTO desconhecido")`), para o problema aparecer antes do primeiro cliente.
- *Erro típico:* "o Fake como padrão é mais seguro". Seguro para teste; em produção, é cobrança silenciosamente desligada.

**P15 · O6 · interpretar · → §10, A1**
Para a porta `Notificacoes` (contrato: número de telefone inválido → `Recusado`), a IA escreveu:

```python
class FakeNotificacoes:
    def enviar(self, telefone, texto): return Enviado()

def criar_notificacoes(config):
    if config == "twilio": return TwilioNotificacoes()
    return FakeNotificacoes()

def test_enviar():
    n = MagicMock(); confirmar_consulta(n); n.enviar.assert_called()
```

Aponte os três problemas e o conserto de cada um.
- *Gabarito:* (1) o Fake sempre envia: precisa recusar o número inválido como o real recusa, senão o que passa no Fake falha em produção; a suíte de contrato pega isso (A1). (2) a fábrica devolve o Fake para qualquer configuração desconhecida: um erro de digitação em produção e nada é enviado, em silêncio; valor desconhecido é erro (A1). (3) o teste com *mock* só confere que `enviar` foi chamado; a suíte de contrato roda o mesmo teste de comportamento no Fake e no real, como "número inválido → Recusado" (§10, A1).
- *Erro típico:* ver só o *mock*. O padrão silencioso da fábrica é o mais perigoso dos três, porque não aparece em teste nenhum.

### Conferência nos dois sentidos (2026-12-15)

- Toda pergunta aponta seção existente desta aula (§2–§10, A1–A4) ou aulas anteriores (0.5, 3.2 §3); nenhuma aponta aula posterior.
- Objetivos cobertos: O1 (P1, P2, P12), O2 (P3, P4), O3 (P5, P6, P13), O4 (P7, P8, P14), O5 (P9), O6 (P10, P11, P15).
- Tipos: explicar (P1), calcular (P9), achar (P7, P14), diferenciar (P3, P4), decidir (P5, P6, P8), refutar (P10, P13), interpretar (P2, P11, P12, P15).
- Exercício: o passo 3 (real, Fake, fábrica e teste de contrato) tem o "como" em A1; o passo 4 (invariante e restrição) tem o "como" em A2.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 14 perguntas. A aula ganhou as partes A1 (porta, Fake, fábrica e suíte de contrato em Python/pytest; o real só com a chave de testes; cartões de teste que recusam), A2 (ferramenta do banco por tipo de invariante: `CHECK`, `UNIQUE`, chave estrangeira, gatilho; a escrita condicional protege só quem a usa), A3 (conta de tempo Fake × ambiente de testes) e A4 (inversão × injeção × contêiner; Cockburn 2005, Martin 2017). Glossário: gatilho, injeção de dependência. Teste com ponteiros. Narração sem mudança (1.026 palavras).
- **2026-12-15 (Aprofundando narrado, decisão do dono):** a antiga leitura "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (TELA + NARRAÇÃO, partes A1, A2… com os mesmos números); sem teto de tempo. Os ponteiros `→ An` continuam válidos; nenhuma pergunta mudou.
- **Erro de precisão corrigido:** a resposta 3 do teste ("no banco, uma restrição ou uma função") deixava entender que um `CHECK` garante "pedido confirmado não muda de valor"; essa regra compara antes e depois e pede um gatilho. A resposta foi reescrita e aponta A2.
- **Lacunas que ficaram:** o código de A1 é um esqueleto mostrado na tela (o adaptador real do Stripe não está escrito); o número exato do cartão de teste que recusa fica na documentação do fornecedor, não na aula.
- **2026-12-15 (ordem nova; Com a IA como demonstração, decisão do dono):** a seção Com a IA (§10) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os erros típicos antigos continuam nela. Nova pergunta P15 (interpretar a saída da IA no nível aprofundado). Banco com 15 perguntas; os ponteiros antigos para a seção Com a IA continuam válidos.
