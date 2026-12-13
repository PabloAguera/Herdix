import { useEffect, useState } from "react";
import { Loader2, RotateCcw, Trash2 } from "lucide-react";
import { ganaderiasApi } from "@/api/ganaderias";
import { useGanaderiaStore } from "@/stores/ganaderiaStore";
import { useConexionStore } from "@/stores/conexionStore";
import { useToast } from "@/hooks/use-toast";
import { mensajeError } from "@/lib/errores";
import { getEspecieConfig } from "@/lib/especieConfig";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import type { GanaderiaPapelera } from "@/types";

const DIAS_PAPELERA = 30;
const fecha = (iso: string) => new Date(iso).toLocaleDateString("es-ES");
const coincide = (a: string, b: string) => a.trim().toLocaleLowerCase("es") === b.trim().toLocaleLowerCase("es");

// ─── Eliminar la ganadería actual (solo admin) ────────────────────────────────

export function EliminarGanaderiaCard({ ganaderiaId, nombre, onEliminada }: {
  ganaderiaId: number;
  nombre: string;
  onEliminada: () => void;
}) {
  const { fetchGanaderias } = useGanaderiaStore();
  const [abierto, setAbierto] = useState(false);
  const [confirmacion, setConfirmacion] = useState("");
  const [loading, setLoading] = useState(false);
  const { toast } = useToast();

  const cerrar = () => { setAbierto(false); setConfirmacion(""); };

  const eliminar = async () => {
    if (!coincide(confirmacion, nombre)) return;
    setLoading(true);
    try {
      const { borrado_definitivo } = await ganaderiasApi.eliminar(ganaderiaId, confirmacion);
      cerrar();
      toast({
        title: `«${nombre}» se ha movido a la papelera`,
        description: `Puedes restaurarla desde Ajustes hasta el ${fecha(borrado_definitivo)}.`,
      });
      await fetchGanaderias();
      onEliminada();
    } catch (err) {
      toast({ variant: "destructive", title: "No se pudo eliminar", description: mensajeError(err) });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card className="border-destructive/40">
      <CardHeader>
        <CardTitle className="text-base text-destructive">Eliminar ganadería</CardTitle>
        <CardDescription>
          La ganadería deja de verse para todos sus miembros y pasa a la papelera. Durante {DIAS_PAPELERA} días
          puedes restaurarla con todos sus datos; después se borra definitivamente.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <Button variant="destructive" onClick={() => setAbierto(true)}>
          <Trash2 className="mr-2 h-4 w-4" /> Eliminar «{nombre}»
        </Button>
      </CardContent>

      <Dialog open={abierto} onOpenChange={(o) => !o && cerrar()}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>¿Eliminar «{nombre}»?</DialogTitle>
            <DialogDescription>
              Todos los miembros perderán el acceso y la ganadería irá a la papelera. Podrás restaurarla
              durante {DIAS_PAPELERA} días; pasado ese plazo se borrarán definitivamente sus animales,
              partos, compras, bajas, vacunas y gastos.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-1.5">
            <Label htmlFor="confirmar-nombre">
              Para confirmar, escribe el nombre de la ganadería: <strong>{nombre}</strong>
            </Label>
            <Input
              id="confirmar-nombre"
              value={confirmacion}
              onChange={(e) => setConfirmacion(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && eliminar()}
              autoComplete="off"
              autoFocus
            />
          </div>
          <DialogFooter className="gap-2 sm:gap-0">
            <Button variant="outline" onClick={cerrar} disabled={loading}>Cancelar</Button>
            <Button variant="destructive" onClick={eliminar} disabled={loading || !coincide(confirmacion, nombre)}>
              {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Eliminar ganadería
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </Card>
  );
}

// ─── Papelera: ganaderías eliminadas que aún se pueden restaurar ──────────────

export function PapeleraCard({ recargar }: { recargar: number }) {
  const { fetchGanaderias, seleccionarGanaderia } = useGanaderiaStore();
  const sinConexion = useConexionStore((s) => s.sinConexion);
  const [items, setItems] = useState<GanaderiaPapelera[]>([]);
  const [restaurando, setRestaurando] = useState<number | null>(null);
  const { toast } = useToast();

  const cargar = () => ganaderiasApi.listarPapelera().then(setItems).catch(() => setItems([]));
  useEffect(() => { cargar(); }, [recargar]);

  const restaurar = async (g: GanaderiaPapelera) => {
    setRestaurando(g.id);
    try {
      const restaurada = await ganaderiasApi.restaurar(g.id);
      await fetchGanaderias();
      seleccionarGanaderia(restaurada);
      toast({ title: `«${g.nombre}» se ha restaurado`, description: "Sus miembros vuelven a tener acceso." });
      cargar();
    } catch (err) {
      toast({ variant: "destructive", title: "No se pudo restaurar", description: mensajeError(err) });
    } finally {
      setRestaurando(null);
    }
  };

  if (items.length === 0) return null;

  return (
    <section className="space-y-3">
      <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">Papelera</h2>
      <Card>
        <CardContent className="divide-y p-0">
          {items.map((g) => (
            <div key={g.id} className="flex flex-wrap items-center gap-3 px-5 py-4">
              {(() => { const I = getEspecieConfig(g.tipo).Icono; return <I className="h-7 w-7 shrink-0 text-muted-foreground" />; })()}
              <div className="min-w-0 flex-1">
                <p className="font-semibold">{g.nombre}</p>
                <p className="text-xs text-muted-foreground">
                  Eliminada el {fecha(g.eliminada_en)} · se borrará definitivamente el {fecha(g.borrado_definitivo)}
                  {" "}({g.dias_restantes === 1 ? "queda 1 día" : `quedan ${g.dias_restantes} días`})
                </p>
              </div>
              <Button variant="outline" size="sm" onClick={() => restaurar(g)} disabled={restaurando !== null || sinConexion}>
                {restaurando === g.id ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <RotateCcw className="mr-2 h-4 w-4" />}
                Restaurar
              </Button>
            </div>
          ))}
        </CardContent>
      </Card>
    </section>
  );
}
