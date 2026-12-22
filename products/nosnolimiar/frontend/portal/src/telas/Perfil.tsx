import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { formatPhone, isValidPhone, normalizePhone } from "@noctusai/lib/phone";
import { prepareImageForUpload } from "@noctusai/lib/imageUpload";
import { useConfirm } from "@noctusai/lib/components/confirm/ConfirmProvider";
import { ehAtiva, useMeAtiva, useSalvarFoto, useSalvarMe } from "../dados/useMe";
import type { MeAtiva } from "../dados/tipos";
import { useDependencias } from "../infra/dependencias";
import { useSaida } from "../infra/saida";
import { useAvisar } from "../componentes/avisos";
import { Campo, linkWhatsApp, Recusa, RecusaDe, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { FormularioSenhaNova } from "../componentes/FormularioSenhaNova";
import { perfil as t, saida } from "../textos/pendentes";
import "../infra/senhas";

export default function Perfil() {
  useTituloDaPagina(t.pagina);
  const me = useMeAtiva();
  const avisar = useAvisar();
  const { config } = useDependencias();
  if (!me) return null; // `Porta` renders this route only with `/me` loaded
  return (
    <div className="grade">
      <div className="grade__inteira"><Titulo>{t.titulo}</Titulo></div>
      <div className="pilha pilha--larga">
        <Foto me={me} />
        <Dados me={me} />
        <section className="pilha" aria-labelledby="senha">
          <h2 id="senha" className="titulo-secao">{t.senha.titulo}</h2>
          {config.google && <p>{t.senha.texto}</p>}
          <FormularioSenhaNova aoSalvar={() => avisar(t.senha.salva)} />
        </section>
      </div>
      <div className="pilha pilha--larga">
        <TelaInicial />
        <section className="pilha" aria-labelledby="termo">
          <h2 id="termo" className="titulo-secao">{t.termo.titulo}</h2>
          <Link to="/termo" className="link">{t.termo.ver}</Link>
        </section>
        <Acesso />
        <section className="pilha" aria-labelledby="encerrar">
          <h2 id="encerrar" className="titulo-secao">{t.encerrar.titulo}</h2>
          <p>{t.encerrar.texto}</p>
          <a className="botao botao--contorno" href={linkWhatsApp(t.encerrar.mensagem)} target="_blank" rel="noopener noreferrer">{t.encerrar.botao}</a>
          <p className="ajuda">{t.encerrar.ajuda}</p>
        </section>
      </div>
    </div>
  );
}

const TIPOS_DE_FOTO = ["image/jpeg", "image/png", "image/webp"];
const FOTO_MAX_BYTES = 5 * 1024 * 1024;

function Foto({ me }: { me: MeAtiva }) {
  const salvar = useSalvarFoto();
  const avisar = useAvisar();
  const entrada = useRef<HTMLInputElement>(null);
  const [recusa, setRecusa] = useState<string | null>(null);
  const [quebrada, setQuebrada] = useState(false);
  useEffect(() => setQuebrada(false), [me.photo_url]);

  const enviar = async (original: File) => {
    setRecusa(null);
    salvar.reset();
    if (!TIPOS_DE_FOTO.includes(original.type)) return setRecusa(t.foto.tipo);
    const foto = await prepareImageForUpload(original);
    if (foto.size > FOTO_MAX_BYTES) return setRecusa(t.foto.grande);
    salvar.mutate(foto, { onSuccess: () => avisar(t.foto.salva) });
  };
  const iniciais = me.name.trim().split(/\s+/).filter(Boolean).map((p) => p[0]).filter((_, i, a) => i === 0 || i === a.length - 1).join("").toUpperCase();
  return (
    <section className="pilha" aria-labelledby="foto">
      <h2 id="foto" className="titulo-secao">{t.foto.titulo}</h2>
      <div className="foto">
        {/* The address is signed and short-lived: when it lapses the initials take over. */}
        {me.photo_url && !quebrada ? (
          <img src={me.photo_url} alt={t.foto.alt} width={96} height={96} className="foto__imagem" onError={() => setQuebrada(true)} />
        ) : (
          <span className="foto__imagem foto__iniciais" aria-hidden="true">{iniciais}</span>
        )}
        <div className="pilha pilha--curta">
          <input
            ref={entrada}
            type="file"
            accept={TIPOS_DE_FOTO.join(",")}
            className="so-leitor"
            tabIndex={-1}
            aria-label={me.photo_url ? t.foto.trocar : t.foto.escolher}
            onChange={(e) => {
              const arquivo = e.target.files?.[0];
              e.target.value = "";
              if (arquivo) void enviar(arquivo);
            }}
          />
          <button type="button" className="botao botao--contorno botao--menor" disabled={salvar.isPending} onClick={() => entrada.current?.click()}>
            {salvar.isPending && salvar.variables ? t.foto.enviando : me.photo_url ? t.foto.trocar : t.foto.escolher}
          </button>
          {me.photo_url && (
            <button type="button" className="botao botao--texto botao--menor" disabled={salvar.isPending} onClick={() => salvar.mutate(null, { onSuccess: () => avisar(t.foto.removida) })}>
              {t.foto.remover}
            </button>
          )}
        </div>
      </div>
      <p className="ajuda">{t.foto.ajuda}</p>
      {recusa ? <Recusa>{recusa}</Recusa> : <RecusaDe erro={salvar.error} />}
    </section>
  );
}

const dadosSchema = z.object({
  name: z.string().trim().min(1, t.dados.nomeVazio),
  phone: z.string().trim().refine((v) => !v || isValidPhone(v), t.dados.telefoneInvalido),
  birth_date: z.string().refine((v) => !v || (v > "1900-01-01" && new Date(v) < new Date()), t.dados.nascimentoInvalido),
});
type DadosForm = z.infer<typeof dadosSchema>;

function Dados({ me }: { me: MeAtiva }) {
  const salvar = useSalvarMe();
  const avisar = useAvisar();
  const form = useForm<DadosForm>({
    resolver: zodResolver(dadosSchema),
    values: { name: me.name, phone: formatPhone(me.phone) ?? "", birth_date: me.birth_date ?? "" },
    resetOptions: { keepDirtyValues: true },
  });
  const { errors, dirtyFields, isDirty } = form.formState;
  const enviar = form.handleSubmit((v) =>
    // Only what she changed: the clinic is told which fields moved.
    salvar.mutate(
      {
        ...(dirtyFields.name && { name: v.name }),
        ...(dirtyFields.phone && { phone: v.phone ? normalizePhone(v.phone) : null }),
        ...(dirtyFields.birth_date && { birth_date: v.birth_date || null }),
      },
      {
        onSuccess: (novo) => {
          if (ehAtiva(novo)) form.reset({ name: novo.name, phone: formatPhone(novo.phone) ?? "", birth_date: novo.birth_date ?? "" });
          avisar(t.dados.salvos);
        },
      },
    ),
  );
  return (
    <section className="pilha" aria-labelledby="dados">
      <h2 id="dados" className="titulo-secao">{t.dados.titulo}</h2>
      <form className="pilha" noValidate onSubmit={enviar}>
        <Campo rotulo={t.dados.nome} autoComplete="name" registro={form.register("name")} erro={errors.name?.message} />
        <Campo rotulo={t.dados.telefone} type="tel" inputMode="tel" autoComplete="tel" registro={form.register("phone")} erro={errors.phone?.message} />
        <Campo rotulo={t.dados.nascimento} type="date" autoComplete="bday" registro={form.register("birth_date")} erro={errors.birth_date?.message} />
        <Campo rotulo={t.dados.email} type="email" value={me.email} readOnly ajuda={t.dados.emailAjuda} />
        <RecusaDe erro={salvar.error} />
        <button type="submit" className="botao" disabled={salvar.isPending || !isDirty}>{salvar.isPending ? t.dados.salvando : t.dados.salvar}</button>
      </form>
    </section>
  );
}

function TelaInicial() {
  return (
    <section className="pilha" aria-labelledby="tela">
      <h2 id="tela" className="titulo-secao">{t.tela.titulo}</h2>
      <p>{t.tela.texto}</p>
      {[t.tela.iphone, t.tela.android].map((a) => (
        <details key={a.nome} className="cartao">
          <summary>{a.nome}</summary>
          <ol className="passos-ajuda">{a.passos.map((p) => <li key={p}>{p}</li>)}</ol>
        </details>
      ))}
      <p className="ajuda">{t.tela.nota}</p>
    </section>
  );
}

function Acesso() {
  const { sair } = useSaida();
  const { config } = useDependencias();
  const confirmar = useConfirm();
  const [falhou, setFalhou] = useState(false);
  const sairDeTodos = async () => {
    const c = t.sessao.confirmar;
    if (!(await confirmar({ title: c.titulo, description: c.texto, confirmLabel: c.sim, cancelLabel: c.nao }))) return;
    setFalhou(false);
    await sair("todos").catch(() => setFalhou(true));
  };
  return (
    <section className="pilha" aria-labelledby="acesso">
      <h2 id="acesso" className="titulo-secao">{t.sessao.titulo}</h2>
      <p>{t.sessao.texto(config.minutosSemUso)}</p>
      <button type="button" className="botao botao--contorno" onClick={() => void sair()}>{t.sessao.sair}</button>
      <button type="button" className="botao botao--contorno" onClick={() => void sairDeTodos()}>{t.sessao.sairTodos}</button>
      {falhou && <Recusa>{saida.falhouTodos}</Recusa>}
    </section>
  );
}
