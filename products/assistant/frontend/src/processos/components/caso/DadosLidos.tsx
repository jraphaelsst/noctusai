/**
 * What the platform READ off the parties' documents (2026-12-11): nobody types a party's data. When a document of a readable kind
 * is confirmed, the server reads it by itself; here the team only checks each field and confirms it, or corrects it. A correction
 * never erases the reading (the server keeps both). Readable kinds and field labels come from the server.
 */
import { useState } from "react";
import { toast } from "sonner";

import { falhaDoUsuario } from "../../errors";
import { fDataHora } from "../../format";
import { useConfirmarDadosParte, useDocumentos, useExtracao, useKeyFor, useLerDeNovo } from "../../hooks";
import { newKey } from "../../api";
import type { CampoLido, Documento } from "../../types";
import { Alerta, Btn, Chip, Estados, INPUT, Meta } from "../ui";
import { LADO } from "../CasoSecoes";

/** The checklist slots the server reads (the same stable `categoria` keys; the server is the authority, this only picks the cards). */
const LIDOS = ["identidade", "cpf", "certidao_estado_civil", "comprovante_endereco"];
export const ehLido = (d: Pick<Documento, "categoria" | "estado">): boolean =>
  d.estado === "confirmado" && !!d.categoria && LIDOS.some((p) => d.categoria === `${p}_comprador` || d.categoria === `${p}_vendedor`);

const CONFIANCA: Record<string, string> = { alta: "Lido com segurança", media: "Confira", baixa: "Confira com atenção" };
const FALHA: Record<string, string> = {
  arquivo_ausente: "O arquivo não foi encontrado.",
  ilegivel: "O documento não estava legível.",
  erro_do_leitor: "A leitura automática falhou.",
};

export function DadosLidos({ processoId }: { processoId: string }) {
  const docs = useDocumentos(processoId);
  return (
    <section aria-labelledby="lidos-h" className="space-y-3">
      <h2 id="lidos-h" className="text-base font-semibold">Dados lidos dos documentos</h2>
      <Meta>Os dados são lidos dos documentos enviados. Confira cada campo e confirme; corrija só o que estiver errado.</Meta>
      <Estados q={docs} isEmpty={(d) => !d.some(ehLido)} skeletonRows={1}
        vazio={<Meta>Envie o documento de identidade, a certidão ou o comprovante de endereço: os dados aparecem aqui.</Meta>}>
        {(d) => <div className="space-y-6">{d.filter(ehLido).map((doc) => <LeituraDocumento key={doc.documento_id} processoId={processoId} doc={doc} />)}</div>}
      </Estados>
    </section>
  );
}

function LeituraDocumento({ processoId, doc }: { processoId: string; doc: Documento }) {
  const q = useExtracao(processoId, doc.documento_id);
  const lerDeNovo = useLerDeNovo(processoId);
  const [erro, setErro] = useState<string | null>(null);
  async function reler() {
    setErro(null);
    try {
      await lerDeNovo.mutateAsync({ documentoId: doc.documento_id, key: newKey() });
    } catch (e) {
      setErro(falhaDoUsuario(e)?.mensagem ?? "Não foi possível pedir a leitura.");
    }
  }
  return (
    <article className="space-y-3 rounded-md border border-border p-4" data-testid="leitura-documento" aria-label={`Leitura de ${doc.nome}`}>
      <Estados q={q} skeletonRows={2} vazio={<Meta>Este documento ainda não foi lido.</Meta>}>
        {(x) => (
          <>
            <header className="flex flex-wrap items-baseline justify-between gap-2">
              <span><strong className="font-medium">{doc.nome}</strong>{x.parte ? <Meta> · {LADO[x.parte]}</Meta> : null}</span>
              {x.lida_em ? <Meta>Lido em {fDataHora(x.lida_em)}</Meta> : null}
            </header>
            {x.situacao === "em_andamento" ? (
              <p role="status" className="text-base">Lendo o documento… <Btn type="button" variant="outline" onClick={() => void q.refetch()}>Atualizar</Btn></p>
            ) : null}
            {x.situacao === "falhou" ? (
              <Alerta>{FALHA[x.motivo_falha ?? ""] ?? "A leitura automática falhou."} <Btn type="button" variant="outline" busy={lerDeNovo.isPending} onClick={() => void reler()}>Ler de novo</Btn></Alerta>
            ) : null}
            {x.situacao === "adiada" ? (
              <Alerta>A leitura automática deste mês já usou o limite da imobiliária: este documento não foi lido. Quando o limite for ampliado ou o mês virar, peça a leitura de novo. <Btn type="button" variant="outline" busy={lerDeNovo.isPending} onClick={() => void reler()}>Ler de novo</Btn></Alerta>
            ) : null}
            {x.situacao === "concluida" ? <ConferirCampos processoId={processoId} parte={x.parte ?? "comprador"} extracaoId={x.extracao_id ?? null} campos={x.campos} /> : null}
            {erro ? <Alerta>{erro}</Alerta> : null}
          </>
        )}
      </Estados>
    </article>
  );
}

function ConferirCampos({ processoId, parte, extracaoId, campos }: { processoId: string; parte: "comprador" | "vendedor"; extracaoId: string | null; campos: CampoLido[] }) {
  const confirmar = useConfirmarDadosParte(processoId);
  const [valores, setValores] = useState<Record<string, string>>(() => Object.fromEntries(campos.map((c) => [c.campo, c.valor_confirmado ?? c.valor_lido ?? ""])));
  const chaveDe = useKeyFor();
  const [erro, setErro] = useState<string | null>(null);
  const [feito, setFeito] = useState<string | null>(null);
  if (!campos.length) return <Meta>Nenhum dado foi encontrado neste documento.</Meta>;
  const todosConfirmados = campos.every((c) => c.valor_confirmado !== null && c.valor_confirmado === valores[c.campo]);

  async function enviar() {
    setErro(null);
    setFeito(null);
    try {
      const body = { extracao_id: extracaoId, campos: Object.fromEntries(campos.map((c) => [c.campo, valores[c.campo]?.trim() || null])) };
      await confirmar.mutateAsync({ parte, key: chaveDe({ parte, ...body }), body });
      const msg = `Dados do ${LADO[parte].toLowerCase()} confirmados.`;
      setFeito(msg);
      toast.success(msg);
    } catch (e) {
      setErro(falhaDoUsuario(e)?.mensagem ?? "Não foi possível confirmar os dados.");
    }
  }

  return (
    <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); void enviar(); }}>
      <dl className="grid gap-3 sm:grid-cols-2">
        {campos.map((c) => {
          const id = `lido-${parte}-${c.campo}-${extracaoId ?? "x"}`;
          const corrigido = c.valor_lido !== null && valores[c.campo] !== c.valor_lido;
          return (
            <div key={c.campo} className="space-y-1">
              <dt><label htmlFor={id} className="text-sm font-medium">{c.rotulo}</label></dt>
              <dd className="space-y-1">
                <input id={id} className={INPUT} value={valores[c.campo] ?? ""} onChange={(e) => setValores((v) => ({ ...v, [c.campo]: e.target.value }))} />
                <span className="flex flex-wrap gap-2">
                  {c.confianca ? <Chip tone={c.confianca === "alta" ? "ok" : "warn"}>{CONFIANCA[c.confianca] ?? "Confira"}</Chip> : null}
                  {corrigido ? <Meta>Lido no documento: {c.valor_lido}</Meta> : null}
                  {c.valor_confirmado !== null && !corrigido ? <Meta>Confirmado</Meta> : null}
                </span>
              </dd>
            </div>
          );
        })}
      </dl>
      <Btn type="submit" busy={confirmar.isPending} disabled={todosConfirmados}>{todosConfirmados ? "Dados confirmados" : "Confirmar dados"}</Btn>
      {feito ? <p role="status" className="text-base font-medium">{feito}</p> : null}
      {erro ? <Alerta>{erro}</Alerta> : null}
    </form>
  );
}
