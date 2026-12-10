/**
 * The owner's "Arquivar" / "Desarquivar" row of the quiet menu. The server says who may (`pode.arquivar` / `pode.desarquivar`, owner only,
 * any state); the reason is required and goes as `motivo` (the server keeps it as a text row). Archiving sends the owner back to the list
 * (the case is in no list any more); unarchiving stays on the case.
 */
import { useId, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { useRodar } from "../../hooks";
import { Pergunta } from "../Gaveta";
import { Alerta, Btn, FOCO, Field, TEXTAREA, campoProps, cx } from "../ui";

const MSG_MOTIVO = "Escreva o motivo.";

export function ArquivarCaso({ processoId, desarquivar, voltarPara }: { processoId: string; desarquivar: boolean; voltarPara: string }) {
  const [aberto, setAberto] = useState(false);
  const [motivo, setMotivo] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const rodar = useRodar(processoId);
  const navegar = useNavigate();
  const id = useId();
  const evento = desarquivar ? "processo_desarquivado" : "processo_arquivado";
  const rotulo = desarquivar ? "Desarquivar" : "Arquivar";
  const fechar = () => { setAberto(false); setErro(null); rodar.limpar(); };

  function enviar() {
    if (!motivo.trim()) { setErro(MSG_MOTIVO); return; }
    setErro(null);
    rodar.run(evento, { motivo: motivo.trim() }, {
      onSuccess: () => {
        setAberto(false);
        setMotivo("");
        if (desarquivar) { toast.success("Processo desarquivado."); return; }
        toast.success("Processo arquivado.");
        navegar(voltarPara);
      },
    });
  }

  return (
    <>
      <button type="button" onClick={() => setAberto(true)}
        className={cx("flex min-h-11 w-full items-center rounded-md px-3 text-left text-base transition-colors duration-150 hover:bg-accent", FOCO, !desarquivar && "text-destructive")}>
        {rotulo}
      </button>
      <Pergunta aberta={aberto} aoFechar={fechar} titulo={desarquivar ? "Desarquivar este processo?" : "Arquivar este processo?"}>
        <form aria-label={rotulo} noValidate className="space-y-4" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
          <p className="text-base">
            {desarquivar ? "O processo volta para as listas como estava." : "O processo sai de todas as listas e dos números, e o imóvel fica livre. Nada é apagado."}
          </p>
          <Field id={`${id}-motivo`} label="Motivo" erro={erro}>
            <textarea {...campoProps(`${id}-motivo`, erro ?? undefined)} className={TEXTAREA} rows={3} value={motivo}
              onChange={(e) => { setMotivo(e.target.value); setErro(null); }} />
          </Field>
          {rodar.falha ? <Alerta onAtualizar={rodar.falha.desatualizado ? rodar.atualizar : undefined}>{rodar.falha.mensagem}</Alerta> : null}
          <div className="flex justify-end gap-3">
            <Btn type="button" variant="outline" onClick={fechar}>Cancelar</Btn>
            <Btn type="submit" variant="primary" busy={rodar.isPending}>{`Sim, ${rotulo.toLowerCase()}`}</Btn>
          </div>
        </form>
      </Pergunta>
    </>
  );
}
