# Perguntas para o owner — modelo de negócio v0 + CNPJ

> **Como responder:** por voz, em ~10 minutos. Para cada pergunta basta dizer o número e a letra (ex.: "P1 a, P2 b…"). Onde houver **(rec.)** é a recomendação; "pode seguir a recomendação" em um bloco inteiro também vale.
> **Referência:** `modelo-de-negocio-v0.md` (mesma pasta) e `project-history/plans/abertura-cnpj/plano-abertura-cnpj.md` §3.
> **Tamanho:** 31 perguntas em 7 blocos e 2 blocos extras (P28; P29–P31 da revisão 5).

---

## Bloco 1 — O que vendemos (2 min)

**P1. Como cobrar o Assistant?**
a) por linha de WhatsApp, até 3 usuários **(rec.)** · b) por usuário · c) preço único sem limite
→ Muda: o limite que o app controla (linhas ou usuários) e a conta de infraestrutura (cada linha é um servidor de WhatsApp).

**P2. Quem pode assinar o Assistant?**
a) corretor pessoa física e imobiliária **(rec.)** · b) só imobiliária (CNPJ)
→ Muda: com "a", o CDC vale (arrependimento em 7 dias, ver P25) e o cadastro aceita CPF.

**P3. Teste grátis?**
a) 7 dias sem cartão, só Assistant **(rec.)** · b) 14 dias, os dois produtos · c) sem teste
→ Muda: o Asaas hoje não faz teste grátis; "a" ou "b" exige codificar o teste nele.

**P4. Implantação no Social Wiring é obrigatória?**
a) obrigatória no SW, opcional no Assistant **(rec.)** · b) opcional nos dois
→ Muda: sem implantação, o cliente SW entra sem funil, Julia e pré-venda configurados. Isso contradiz "opcional" (CONFLITO no spec).

**P5. O SW pode ser assinado sozinho no site na v0?**
a) não, só vendido por você com implantação; o site mostra "fale com a gente" **(rec.)** · b) sim, os dois no site
→ Muda: "a" adia o onboarding self-service do SW e reduz o que precisa estar pronto para o CNPJ.

## Bloco 2 — Preço (2 min)

**P6. Unidade de preço do SW?**
a) por imobiliária, com usuários inclusos + usuário extra **(rec.)** · b) só por usuário · c) por faixa de imóveis
→ Muda: a regra de limite no convite e a página de preços.

**P7. Quantos usuários inclusos no SW?**
a) 3 · b) 5 **(rec.)** · c) 10
→ Muda: o limite codificado e o preço do usuário extra (faixa R$ 39–69).

**P8. Em que ponto das faixas começamos?**
a) Assistant R$ 97 / SW R$ 690 (entrar barato) · b) Assistant R$ 147 / SW R$ 990 **(rec.)** · c) Assistant R$ 197 / SW R$ 1.490 (premium)
→ Muda: margem por cliente e argumento de venda. Implantação SW na faixa R$ 2.500–9.000 (rec. R$ 4.000); diga o número se quiser outro.

## Bloco 3 — Uso de IA (2 min)

**P9. O que "50% de margem" quer dizer?**
a) preço = custo × 1,5, cerca de 30% de margem sobre o preço · b) preço = custo × 2, cerca de 45–50% de margem sobre o preço (já está no código) **(rec.)**
→ Muda: o preço da IA em 33%. Exemplo: US$ 1 de custo vira R$ 9,48 em "a" e R$ 12,65 em "b".

**P10. Modelo de cobrança da IA?**
a) franquia mensal no plano + recarga pré-paga **(rec.)** · b) só créditos pré-pagos · c) franquia + excedente na próxima fatura
→ Muda: "a" reaproveita a carteira que existe; "c" exige cobrança pós-paga (não existe).

**P11. Quando a IA zera, o que acontece?**
a) só a IA para; o agente passa a conversa para um humano e você é avisado **(rec.)** · b) a IA continua e cobra depois
→ Muda: "b" cria risco de calote e exige "c" da P10.

**P12. Como mostrar a IA ao cliente?**
a) em reais ("R$ 37 de IA disponíveis") **(rec.)** · b) em créditos
→ Muda: só o texto da tela; o código já calcula os dois.

## Bloco 4 — Atraso, cancelamento e custos (1,5 min)

**P13. Atraso no pagamento:**
a) 7 dias normal com aviso, depois 8 dias só leitura, depois corta **(rec.)** · b) corta no 1º dia · c) 30 dias normais
→ Muda: os prazos codificados e o risco de prestar serviço sem receber.

**P14. Depois do cancelamento, guardar os dados por quanto tempo?**
a) 30 dias · b) 90 dias **(rec.)** · c) 1 ano
→ Muda: a data mostrada ao cliente e a rotina de apagar. O `legal-advisor` confirma.

**P15. Certidões (InfoSimples, ~R$ 0,25 cada) entram na conta do cliente?**
a) não, ficam no preço do SW · b) sim, descontam da carteira de IA com a mesma margem **(rec.)**
→ Muda: hoje esse custo é só da NoctusAI.

**P16. Criação de mídia (CoreStudio) entra no SW v0?**
a) não, fica para depois como produto à parte **(rec.)** · b) sim, como módulo
→ Muda: o que precisa ser testado para o critério 3 do CNPJ.

**P17. O SW v0 é só para imobiliárias que usam o Vista?**
a) sim **(rec.)** · b) não, também com cadastro manual de imóveis
→ Muda: o que a implantação precisa cobrir e testar.

## Bloco 5 — Posicionamento (1 min)

**P18. A tagline do site usa "produtora de sistemas de gestão"?**
a) "NoctusAI — a produtora de sistemas de gestão. Sua empresa inteira em um app." **(rec.)** · b) "Sistemas de gestão com IA, um para cada mercado. Começando pelas imobiliárias." · c) "A empresa vira um produto: vendas, gestão, financeiro e impostos em um sistema só."
→ Muda: o texto do site. Em todas, a palavra-chave é **sistema/software**, e o CNAE continua de tecnologia (nunca "consultoria em gestão", risco CRA). O `legal-advisor` revisa a escolhida.

**P19. Agente "Suporte" com ticket: se não ficar pronto até a abertura do CNPJ?**
a) segura a abertura (é o critério 7) · b) abre com suporte humano por WhatsApp e o agente vem logo depois **(rec.)**
→ Muda: o que trava a data de 10/01/2027.

## Bloco 6 — Abertura do CNPJ (2 min)

**P20. Teste do pagamento antes de cobrar clientes?**
a) só no sandbox do gateway **(rec.)** · b) sandbox + uma cobrança real pequena no seu CPF, estornada depois
→ Muda: "b" testa nota e estorno de verdade, mas mexe no seu CPF e já gera imposto.

**P21. Cidade e estado da sede, e se é endereço residencial?**
(resposta livre: cidade/UF; residencial sim ou não)
→ Muda: o ISS (alíquota municipal) e se a prefeitura aceita sede em casa. Alternativa: endereço fiscal.

**P22. Nome da empresa?**
a) "NoctusAI Tecnologia Ltda." **(rec.)** · b) "Noctus Tecnologia Ltda." · c) outro
→ Muda: o registro na Junta e a busca de marca.

**P23. Capital social?**
a) R$ 1.000 · b) R$ 10.000 **(rec.)** · c) outro valor
→ Muda: credibilidade com cliente e banco; é dinheiro que você declara colocar na empresa.

**P24. Desde quando "Noctus/NoctusAI" é usado em público?**
(resposta livre: mês e ano, e onde — site, Instagram, contrato)
→ Muda: a prova de uso anterior no pedido de marca no INPI.

**P25. Vender online para pessoa física (corretor)?**
a) sim, com arrependimento em 7 dias nos termos **(rec., se P2 = a)** · b) não, só CNPJ
→ Muda: termos de uso, reembolso e o cadastro.

## Bloco 7 — Pró-labore e treinamento (1 min)

**P26. Pró-labore (com o contador):**
a) mínimo para manter o Fator R (28% da receita) desde o 1º mês **(rec.)** · b) valor fixo que você define
→ Muda: o imposto: com Fator R, 6% (Anexo III); sem, 15,5% (Anexo V). Exemplo: R$ 10 mil de receita ⇒ pró-labore R$ 2.800, DAS R$ 600 contra R$ 1.550. Diga também o mês de início.

**P27. Treinamento será vendido separado?**
a) não, faz parte da implantação **(rec.)** · b) sim, como serviço à parte
→ Muda: "b" pede CNAE de treinamento (8599-6/04) e classe 41 no INPI.

---

**Se não der tempo de tudo:** as que travam a codificação são P1, P4, P6, P7, P9, P10, P13. As que travam a abertura do CNPJ são P21, P22, P23, P26.

## Bloco extra: IA inclusa × IA cobrada à parte (ideia do owner, 11/12/2026)

**P28. Como vender a IA: os dois modelos lado a lado na página de preços?**
- **A. Plano com créditos:** assinatura (ex.: SW R$ 990) e IA paga pelo uso, com margem de 50%, mais recarga.
- **B. Plano "IA inclusa":** assinatura mais cara (ex.: SW R$ 1.190) e IA sem cobrança à parte, até um limite de uso justo. O limite é invisível para quase todos; acima dele, a Noctus avisa e conversa.
- **C. Só créditos, sem assinatura:** o owner já descartou.
- **Recomendação:** oferecer A e B **lado a lado** como dois planos, e não como teste A/B escondido. Com poucos clientes um teste A/B não tem significância, e o que o cliente escolhe já é o dado.
- **O que a conta diz:** no uso de hoje da One, a IA custa para a Noctus cerca de R$ 15/mês. Os R$ 200 a mais do plano B cobrem cerca de 13 vezes esse uso.
  - **Riscos:**
    - o uso pesado no Assistant, onde a IA chega a 23% do plano;
    - modelos caros (o Opus custa 2,5 vezes o Sonnet).
  - **Proteção:**
    - um limite de uso justo por plano;
    - o modelo padrão escolhido pela Noctus (só chave da plataforma).
- **O que medir:**
  - a escolha entre A e B;
  - a conversão do visitante em assinante;
  - o custo de IA por cliente;
  - a margem líquida por plano;
  - quantos clientes do plano B passam do limite.
  Revisão no dia 60.
- **O que muda no código:** o plano B é a franquia mensal (E-07) com um valor alto, não um sistema novo. A carteira continua registrando o custo real, e o painel mostra a margem do plano B também.

## Bloco extra: revisão 5, operação gerenciada (11/12/2026)

Base: `operacao-gerenciada.md` e `piloto-one-operacao-gerenciada.md` (mesma pasta).

**P29. Adotar a operação gerenciada como degrau da oferta, com a One como piloto? E qual o valor-hora?**
a) sim: piloto de 2–3 meses na One, mensalidade fixa, horas e margem medidas por org; valor-hora R$ ___ **(rec.)** · b) sim, mas só depois do CNPJ · c) não agora
→ Muda: o valor-hora entra na fórmula `mensalidade = custo direto ÷ (1 − DAS − gateway − margem)`. Sem ele não há preço de tabela. Exemplo com R$ 150/h e 10 h: ≈ R$ 2.590/mês.
✅ **Resposta do owner (11/12/2026):** sim, adotar, com a One como piloto. O valor-hora é alto e será definido depois de aprofundarmos o tema; o exemplo de R$ 150/h é só ilustração, não piso. A operação, quando redonda, é muito valiosa e deve ser precificada assim.

**P30. A One é parte relacionada?**
a) sim, sou sócio (ou parente de sócio) da One · b) não, a One é cliente independente · c) outra relação (diga qual)
→ Muda: com "a", o contrato do piloto precisa de preço de tabela com desconto de piloto escrito e datado, sem nenhum fluxo de comissão, e o CRC e o advogado revisam a documentação.
✅ **Resposta do owner (11/12/2026):** sim, a One é do owner (parte relacionada). Mas é cliente normal, tratada como tal: preço de tabela e contrato padrão, sem condição especial. Só tem prioridade de atendimento e uma condição de pagamento diferente, de parceira (registrar por escrito no contrato).

**P31. Contratar um advogado (OAB) para o parecer sobre preço por resultado antes de qualquer preço desse tipo?**
a) sim, antes de oferecer preço por lead qualificado ou por visita confirmada **(rec.)** · b) só quando o degrau 4 for lançado
→ Muda: sem o parecer, só mensalidade fixa ou por SLA (risco baixo). Percentual da venda ou da comissão fica proibido em qualquer caso (risco de corretagem sem CRECI).
✅ **Resposta do owner (11/12/2026):** não agora; pode ser preciso depois. Até lá, só mensalidade fixa ou por SLA; preço por resultado fica fora da oferta.

### Pendências abertas que exigem profissional habilitado

**CRC (contador):**
1. Escrituração e norma de reconhecimento da receita por resultado (NBC TG 47 ou 1002). *Reservado por lei.*
2. Fator R no início de atividade e pró-labore com a receita da operação (0,28 × receita total).
3. Anexo do CNAE 6311-9/00 e eventual troca do CNAE principal se a operação virar a maior receita.
4. Item da LC 116 (1.07, 1.03 ou 1.05) com o município, e se a NFS-e nacional exige uma nota por item.
5. Documentação do contrato com a One, parte relacionada (P30 = sim): preço de tabela + condição de pagamento de parceira por escrito.
6. Opção pelo Simples híbrido em março/2027, considerando o regime dos clientes da operação.

**OAB (advogado):**
1. Parecer sobre preço por lead qualificado e por visita confirmada frente à Lei 6.530/78 (P31).
2. Objeto social com a operação gerenciada, sem "intermediação", "corretagem" ou "atendimento ao público".
3. Redação final de MSA, SOW de Operação Gerenciada, SLA, Anexo de IA e teto de responsabilidade.
4. DPA final, incluindo a cláusula de métricas anonimizadas (risco de virar controladora).
5. Estrutura do contrato com a One e o risco do art. 20 II da Lei 6.530 para a imobiliária cliente.
6. Decisão sobre o WhatsApp não oficial (WAHA) num tier com SLA.
7. Seguro E&O/cyber, com corretor de seguros.
