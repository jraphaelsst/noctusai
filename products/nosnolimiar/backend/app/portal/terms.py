"""The consent text a patient reads and accepts before her first use.

PENDING Mônica's approval (owner decision 2026-12-22: Mônica now, a lawyer later). Any edit to the text asks every
patient again: the acceptance is stored with the sha256 of what she read. Bump `version` with it.
"""
from noctusai_lib.domain.client_portal import Terms

TERMS = Terms(
    version="2026-12-22",
    title="Antes de começar",
    body_md="""O **Entre Sessões** é um espaço da Nós no Limiar para você acompanhar suas sessões e, se quiser, escrever entre elas.

**Quem lê o que você escreve**

- Um rascunho é só seu. A Mônica não vê.
- Quando você salva um registro, a Mônica Tangerino, sua psicanalista, pode ler o texto inteiro.
- Se você mudar um registro salvo, ela continua lendo a versão anterior até você enviar as mudanças. Depois, ela lê a versão nova e vê que houve uma mudança.
- Se você apagar um registro, o texto sai do diário para você e para ela. Ela vê apenas que um registro foi apagado e a data.

**O que guardamos**

- Seus dados de cadastro, suas sessões e os valores delas.
- Os registros que você escreve. São dados sensíveis, tratados com o seu consentimento e usados só no seu atendimento.
- O sistema é mantido pela NoctusAI. Os textos que você escreve ficam guardados com criptografia.
- Nenhuma inteligência artificial lê os seus registros.

**Seus direitos**

- Você pode mudar e apagar seus registros quando quiser. Cópias de segurança podem levar alguns dias para serem renovadas.
- Você pode pedir uma cópia dos seus dados, a correção ou a exclusão deles, ou retirar este consentimento. Fale com a Mônica.

**Isto não é um atendimento de urgência**

A Mônica não acompanha os registros em tempo real. Se você estiver em perigo ou precisar de ajuda imediata, ligue 192
(SAMU) ou 188 (CVV, 24 horas).

Ao aceitar, você confirma que leu e concorda com o uso dos seus dados como descrito aqui.""",
)

__all__ = ["TERMS"]
