import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";

/**
 * Confirma el borrado de un nacimiento o una compra. Si el animal sigue en el censo,
 * permite eliminarlo también (para cuando el registro entero fue un error). Con
 * `siempreConAnimal` no se pregunta: el animal se elimina siempre (compras).
 */
export function DialogEliminarRegistro({
  open, titulo, animal, siempreConAnimal = false, onCancel, onConfirm,
}: {
  open: boolean;
  titulo: string;
  /** Nombre o crotal del animal si sigue en el censo; null si ya no está */
  animal: string | null;
  siempreConAnimal?: boolean;
  onCancel: () => void;
  onConfirm: (eliminarAnimal: boolean) => Promise<void>;
}) {
  const [eliminarAnimal, setEliminarAnimal] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => { if (open) setEliminarAnimal(false); }, [open]);

  const confirmar = async () => {
    setLoading(true);
    try {
      await onConfirm(animal !== null && (siempreConAnimal || eliminarAnimal));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={(o) => !o && !loading && onCancel()}>
      <DialogContent className="max-w-sm">
        <DialogHeader><DialogTitle>{titulo}</DialogTitle></DialogHeader>
        <p className="text-sm text-muted-foreground">Esta acción no se puede deshacer.</p>
        {animal !== null && siempreConAnimal && (
          <p className="text-sm">
            <span className="font-medium">{animal}</span> se eliminará también del censo.
          </p>
        )}
        {animal !== null && !siempreConAnimal && (
          <label className="flex cursor-pointer items-start gap-3 rounded-md border px-3 py-2.5 text-sm">
            <input type="checkbox" className="mt-0.5 h-4 w-4 shrink-0 accent-primary" checked={eliminarAnimal}
              onChange={(e) => setEliminarAnimal(e.target.checked)} disabled={loading} />
            <span className="min-w-0">
              <span className="font-medium">Eliminar también el animal del censo</span>
              <span className="block break-words text-xs text-muted-foreground">
                {eliminarAnimal ? `${animal} se borrará del censo.` : `Si no lo marcas, ${animal} seguirá en el censo.`}
              </span>
            </span>
          </label>
        )}
        <DialogFooter className="gap-2 sm:gap-0">
          <Button variant="outline" onClick={onCancel} disabled={loading}>Cancelar</Button>
          <Button variant="destructive" onClick={confirmar} disabled={loading}>
            {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Eliminar
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
