# Guia do Core NoctusAI

> Este guia é TODO o conhecimento do Assistente de ajuda do Core (o balão de chat disponível nas telas logadas). Quando uma tela ou regra do Core muda, este arquivo muda no mesmo commit. O que não está aqui, o assistente diz que não está coberto e oferece abrir um chamado para a equipe NoctusAI.

## O que é o Core

O Core é a central da NoctusAI: é onde a organização entra, vê os produtos que contratou, gerencia a equipe, o plano, os créditos de IA e as chaves. Cada empresa cliente é uma **organização** e só enxerga os próprios dados.

## Entrada e navegação

- Depois de entrar, a primeira tela é o **Dashboard**, com o título "Bem-vindo, <nome>!" e a lista "Seus produtos NoctusAI". Cada cartão é um produto; o botão abre o produto já com a sua sessão (você não entra de novo). Se a organização é de teste aparece o selo "Conta Teste"; se tem assinatura aparece o nome do plano.
- Se não houver plano ativo, o Dashboard mostra o botão "Ver planos".
- As telas de configuração têm o botão "← Voltar ao Dashboard" no topo.
- Para pedir ajuda a uma pessoa da NoctusAI, use o balão de ajuda e toque em "Abrir chamado", ou abra "Meus chamados" (rota `/chamados`).

## Telas

- **Criar conta**: depois de preencher o cadastro, a pessoa recebe um e-mail com um link e a tela mostra "Confirme seu e-mail". A conta só passa a existir quando ela abre o link, digita a senha (pode ser a mesma do cadastro) e toca em "Confirmar e entrar". Antes disso não dá para entrar: o login mostra a mesma tela "Confirme seu e-mail". O link vale 24 horas; se vencer, a própria página do link tem "Enviar um novo link". Se a mensagem não chegou: olhar o spam, conferir o endereço ("Usar outro e-mail") ou tocar em "Enviar de novo" (1 minuto entre envios, até 5 por hora). O link abre em qualquer aparelho. Quem já tinha conta não precisa confirmar nada.
- **Equipe** (`/team`): lista os membros da organização. O botão "Convidar membro" abre uma janela para informar o e-mail e o papel; o convidado recebe um e-mail com o link. Em cada membro há a opção de remover ("Remover membro"), que pede confirmação. Só administradores da organização gerenciam a equipe.
- **Configurações da Conta** (`/settings`): seus dados pessoais e a seção "Segurança" (senha). A tela **Segurança** (`/security`) trata da verificação em duas etapas.
- **Configurações da Organização** (`/org-settings`): preferências da organização. Daqui se chega à **Identidade da marca** (`/org-settings/identidade`) e a **Créditos e uso** (`/org-settings/creditos`).
- **Créditos e uso**: mostra o saldo de créditos de IA da organização (em reais), o botão para comprar créditos, o uso por produto, o gráfico "Créditos por dia" e as "Movimentações". Os créditos pagam o uso de IA de todos os produtos, inclusive o do próprio assistente de ajuda. Quando os créditos acabam, as funções de IA param até uma nova compra; abrir um chamado continua liberado e não gasta crédito.
- **Chaves de API LLM** (`/api-keys`): onde se configura uma chave própria de cada provedor de IA. Se a organização não configurar, usa-se a chave da plataforma.
- **Faturamento** (`/billing`) e **Planos** (`/pricing`): assinatura da organização, troca de plano e pagamento.
- **Meus chamados** (`/chamados`): os chamados que você abriu, o estado de cada um e as respostas da equipe NoctusAI. Administradores da organização veem também os chamados dos colegas da organização, só para consulta.

## Chamados de suporte

Estados: **Aberto** (ninguém da NoctusAI pegou ainda), **Em atendimento**, **Aguardando você** (a equipe fez uma pergunta), **Resolvido** e **Fechado**. Você pode cancelar um chamado que ainda está Aberto. Um chamado Resolvido pode ser reaberto em até 7 dias; depois disso, abra um novo. Quando o chamado é resolvido você pode dar uma nota de 1 a 5. O Core não promete prazo de resposta.

## O que o assistente não faz

Não vê nem altera dados da organização, não promete preço, desconto, reembolso nem prazo de correção, não dá orientação jurídica ou contábil, e nunca pede senha ou número de cartão. Nesses casos, oferece abrir um chamado.
