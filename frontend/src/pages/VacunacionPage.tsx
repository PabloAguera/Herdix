import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2, Plus, Search, Syringe, Trash2 } from "lucide-react";
import { useGanaderiaStore } from "@/stores/ganaderiaStore";
import { usePermisos } from "@/hooks/use-permisos";
import { Paginacion, paginar, usePagina } from "@/components/Paginacion";
import { useToast } from "@/hooks/use-toast";
import { animalesApi } from "@/api/animales";
import { vacunacionesApi } from "@/api/vacunaciones";
import { mensajeError } from "@/lib/errores";
import type { Animal, Vacunacion } from "@/types";
import { SelectorAnimales } from "@/components/SelectorAnimales";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";

const ANIO_ACTUAL = new Date().getFullYear();
const ANIOS = Array.from({ length: 6 }, (_, i) => ANIO_ACTUAL - i);
const HOY = () => new Date().toISOString().split("T")[0];

const formatFecha = (iso: string) => new Date(`${iso}T00:00:00`).toLocaleDateString("es-ES");
const etiquetaAnimal = (v: Vacunacion) =>
  v.nombre_animal ? `${v.nombre_animal} (${v.crotal_animal})` : v.crotal_animal;

/** Minúsculas y sin acentos, para que "lengua" encuentre "Lengua" y "lucia" a "Lucía". */
const normalizar = (s: string) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

// ─── Formulario ───────────────────────────────────────────────────────────────

function ModalVacunacion({
  open, ganaderiaId, animales, onClose, onRegistrada,
}: {
  open: boolean; ganaderiaId: number; animales: Animal[];
  onClose: () => void; onRegistrada: (anio: number) => void;
}) {
  const [crotales, setCrotales] = useState<string[]>([]);
  const [vacuna, setVacuna] = useState("");
  const [fecha, setFecha] = useState(HOY());
  const [sugerencias, setSugerencias] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const { toast } = useToast();

  useEffect(() => {
    if (!open) return;
    setCrotales([]); setVacuna(""); setFecha(HOY()); setError("");
    vacunacionesApi.sugerencias(ganaderiaId).then(setSugerencias).catch(() => setSugerencias([]));
  }, [open, ganaderiaId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (crotales.length === 0) return setError("Selecciona al menos un animal.");
    if (!vacuna.trim()) return setError("Indica la vacuna o el tratamiento.");
    if (!fecha) return setError("Indica la fecha.");
    setLoading(true);
    setError("");
    try {
      await vacunacionesApi.crear(ganaderiaId, { crotales, vacuna: vacuna.trim(), fecha });
      toast({ title: crotales.length === 1 ? "Vacunación registrada" : `${crotales.length} vacunaciones registradas` });
      onRegistrada(new Date(`${fecha}T00:00:00`).getFullYear());
      onClose();
    } catch (err) {
      setError(mensajeError(err, "No se pudo registrar."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={(v) => !v && !loading && onClose()}>
      <DialogContent className="max-h-[92dvh] max-w-md overflow-y-auto">
        <DialogHeader><DialogTitle>Registrar vacunación</DialogTitle></DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4 py-1">
          <div className="space-y-1.5">
            <Label>Animales</Label>
            <SelectorAnimales animales={animales} seleccion={crotales} onChange={setCrotales} disabled={loading} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="vacuna">Vacuna / tratamiento</Label>
            <Input id="vacuna" list="vacunas-usadas" maxLength={150} placeholder="Ej.: Lengua azul, Ivermectina…"
              value={vacuna} onChange={(e) => setVacuna(e.target.value)} disabled={loading} />
            <datalist id="vacunas-usadas">
              {sugerencias.map((s) => <option key={s} value={s} />)}
            </datalist>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="fecha-vacuna">Fecha</Label>
            <Input id="fecha-vacuna" type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} disabled={loading} />
          </div>
          {error && <p className="text-sm text-destructive" role="alert">{error}</p>}
          <DialogFooter className="gap-2 sm:gap-0">
            <Button type="button" variant="outline" onClick={onClose} disabled={loading}>Cancelar</Button>
            <Button type="submit" disabled={loading}>
              {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              {crotales.length > 1 ? `Registrar ${crotales.length} vacunaciones` : "Registrar"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

// ─── Página ───────────────────────────────────────────────────────────────────

export function VacunacionPage() {
  const navigate = useNavigate();
  const { ganaderiaActual } = useGanaderiaStore();
  const { puedeEditar } = usePermisos();
  const { toast } = useToast();
  const [anio, setAnio] = useState(ANIO_ACTUAL);
  const [registros, setRegistros] = useState<Vacunacion[]>([]);
  const [animales, setAnimales] = useState<Animal[]>([]);
  const [busqueda, setBusqueda] = useState("");
  const [loading, setLoading] = useState(true);
  const [modalAbierto, setModalAbierto] = useState(false);
  const [eliminando, setEliminando] = useState<Vacunacion | null>(null);

  const gid = ganaderiaActual?.id;

  const cargar = () => {
    if (!gid) return;
    setLoading(true);
    vacunacionesApi.listar(gid, anio).then(setRegistros).catch(() => setRegistros([])).finally(() => setLoading(false));
  };

  useEffect(() => { cargar(); }, [gid, anio]);
  useEffect(() => { if (gid) animalesApi.listar(gid).then(setAnimales).catch(() => setAnimales([])); }, [gid]);

  const handleEliminar = async () => {
    if (!eliminando || !gid) return;
    try {
      await vacunacionesApi.eliminar(gid, eliminando.id);
      setRegistros((prev) => prev.filter((r) => r.id !== eliminando.id));
      toast({ title: "Registro eliminado" });
    } catch (err) {
      toast({ variant: "destructive", title: "No se pudo eliminar", description: mensajeError(err) });
    } finally {
      setEliminando(null);
    }
  };

  const [pagina, setPagina] = usePagina([gid, anio, busqueda]);

  if (!ganaderiaActual) return null;

  const q = normalizar(busqueda.trim());
  const visibles = q
    ? registros.filter((r) => normalizar(`${r.nombre_animal ?? ""} ${r.crotal_animal} ${r.vacuna}`).includes(q))
    : registros;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Vacunación</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {registros.length} {registros.length === 1 ? "registro" : "registros"} en {anio}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Select value={String(anio)} onValueChange={(v) => setAnio(Number(v))}>
            <SelectTrigger className="w-28" aria-label="Año"><SelectValue /></SelectTrigger>
            <SelectContent>
              {ANIOS.map((a) => <SelectItem key={a} value={String(a)}>{a}</SelectItem>)}
            </SelectContent>
          </Select>
          {puedeEditar && (
            <Button onClick={() => setModalAbierto(true)}>
              <Plus className="mr-2 h-4 w-4" />
              Registrar vacunación
            </Button>
          )}
        </div>
      </div>

      {registros.length > 0 && (
        <div className="relative">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input className="pl-9" placeholder="Buscar por animal o vacuna…" aria-label="Buscar"
            value={busqueda} onChange={(e) => setBusqueda(e.target.value)} />
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-muted-foreground" /></div>
      ) : visibles.length === 0 ? (
        <Card className="flex flex-col items-center justify-center gap-2 py-16 text-center text-muted-foreground">
          <Syringe className="h-10 w-10 opacity-30" />
          <p className="font-medium">{q ? "Ningún registro coincide" : `No hay vacunaciones registradas en ${anio}`}</p>
          {!q && puedeEditar && (
            <Button variant="outline" size="sm" onClick={() => setModalAbierto(true)}>Registrar la primera</Button>
          )}
        </Card>
      ) : (
        <div className="overflow-x-auto rounded-lg border">
          <table className="w-full">
            <thead className="border-b border-primary/20 bg-primary/10">
              <tr>
                <th className="px-3 py-3.5 text-left text-sm font-bold sm:px-5">Animal</th>
                <th className="px-3 py-3.5 text-left text-sm font-bold sm:px-5">Vacuna / tratamiento</th>
                <th className="px-3 py-3.5 text-left text-sm font-bold sm:px-5">Fecha</th>
                {puedeEditar && <th className="px-3 py-3.5 sm:px-5" />}
              </tr>
            </thead>
            <tbody className="divide-y">
              {paginar(visibles, pagina).visibles.map((r) => (
                <tr key={r.id} className="cursor-pointer transition-colors hover:bg-muted/20"
                  onClick={() => navigate(`/animales/${r.crotal_animal}`)}>
                  <td className="px-3 py-4 sm:px-5">
                    <span className="block text-base font-semibold">{r.nombre_animal ?? r.crotal_animal}</span>
                    {r.nombre_animal && <span className="font-mono text-xs text-muted-foreground">{r.crotal_animal}</span>}
                  </td>
                  <td className="px-3 py-4 sm:px-5 text-base">{r.vacuna}</td>
                  <td className="whitespace-nowrap px-3 py-4 sm:px-5 text-base">{formatFecha(r.fecha)}</td>
                  {puedeEditar && (
                    <td className="px-3 py-4 sm:px-5 text-right">
                      <Button variant="ghost" size="icon" aria-label="Eliminar"
                        className="h-8 w-8 text-muted-foreground hover:text-destructive"
                        onClick={(e) => { e.stopPropagation(); setEliminando(r); }}>
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Paginacion {...paginar(visibles, pagina)} onCambiar={setPagina} />

      <Dialog open={eliminando !== null} onOpenChange={(o) => !o && setEliminando(null)}>
        <DialogContent className="max-w-sm">
          <DialogHeader><DialogTitle>¿Eliminar registro?</DialogTitle></DialogHeader>
          {eliminando && (
            <p className="text-sm text-muted-foreground">
              {eliminando.vacuna} · {etiquetaAnimal(eliminando)} · {formatFecha(eliminando.fecha)}
            </p>
          )}
          <DialogFooter className="gap-2 sm:gap-0">
            <Button variant="outline" onClick={() => setEliminando(null)}>Cancelar</Button>
            <Button variant="destructive" onClick={handleEliminar}>Eliminar</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <ModalVacunacion
        open={modalAbierto}
        ganaderiaId={ganaderiaActual.id}
        animales={animales}
        onClose={() => setModalAbierto(false)}
        onRegistrada={(anioRegistro) => {
          if (anioRegistro === anio) cargar();
          else setAnio(anioRegistro);
        }}
      />
    </div>
  );
}
