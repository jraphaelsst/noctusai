import { useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { MarkdownRenderer } from "@noctusai/lib/components/markdown/MarkdownRenderer";
import { acessoChaves, useAceitarTermo, useTermo } from "../dados/useAcesso";
import { codigoDe } from "../infra/api";
import { diaCurto } from "../infra/formatos";
import { Carregando, Falha, RecusaDe, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { Moldura } from "../componentes/moldura";
import { geral, termo as t } from "../textos/pendentes";

export default function Termo() {
  useTituloDaPagina(t.pagina);
  const termo = useTermo();
  const aceitar = useAceitarTermo();
  const navegar = useNavigate();
  const consultas = useQueryClient();
  const dado = termo.data;
  return (
    <Moldura sair>
      <div className="pilha leitura">
        {!dado ? (
          termo.isError ? <Falha erro={termo.error} aoTentar={() => void termo.refetch()} tentando={termo.isFetching} /> : <Carregando linhas={5} />
        ) : (
          <>
            <Titulo>{dado.title}</Titulo>
            <MarkdownRenderer content={dado.body_md} className="termo" />
            {dado.accepted_at ? (
              <>
                <p className="nota">{t.aceitoEm} {diaCurto(dado.accepted_at)}.</p>
                <button type="button" className="botao" onClick={() => navegar("/", { replace: true })}>{geral.voltarInicio}</button>
              </>
            ) : (
              <>
                <RecusaDe erro={aceitar.error} />
                <button
                  type="button"
                  className="botao"
                  disabled={aceitar.isPending || termo.isFetching}
                  onClick={() =>
                    aceitar.mutate(dado.version, {
                      onSuccess: () => navegar("/", { replace: true }),
                      onError: (erro) => {
                        if (codigoDe(erro) === "TERMO_DESATUALIZADO") void consultas.invalidateQueries({ queryKey: acessoChaves.termo });
                      },
                    })
                  }
                >
                  {aceitar.isPending ? t.salvando : t.aceitar}
                </button>
                <p className="ajuda">{t.recusar}</p>
              </>
            )}
          </>
        )}
      </div>
    </Moldura>
  );
}
