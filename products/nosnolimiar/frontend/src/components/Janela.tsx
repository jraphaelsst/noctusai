/** The kit's small dialog with its title on screen and a way out in sight (the kit's `title` is only the accessible name). */
import { WorkButton, WorkDialog } from "@noctusai/lib/components";

export function Janela({ title, onClose, semFechar, children }: { title: string; onClose: () => void; /** The body brings its own way out. */ semFechar?: boolean; children: React.ReactNode }) {
  return (
    <WorkDialog open onClose={onClose} title={title}>
      <div className="space-y-4">
        <h2 className="[overflow-wrap:anywhere]">{title}</h2>
        {children}
        {!semFechar && <WorkButton type="button" variant="outline" onClick={onClose}>Fechar</WorkButton>}
      </div>
    </WorkDialog>
  );
}
