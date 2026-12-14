import { useEffect, useState, type MouseEvent } from "react";
import { TrendingUp, Loader2, Plus, Trash2, Clock } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useGanaderiaStore } from "@/stores/ganaderiaStore";
import { getEspecieConfig } from "@/lib/especieConfig";
import { mensajeError } from "@/lib/errores";
import { textoDeshacerSalida } from "@/lib/salidas";
import { usePermisos } from "@/hooks/use-permisos";
import { Paginacion, paginar, usePagina } from "@/components/Paginacion";
import { animalesApi } from "@/api/animales";
import type { Animal, AnimalHistorial, DestinoVenta, MotivoSalida, Sexo, Venta } from "@/types";
import { eur } from "@/lib/gastos";
import { SelectorAnimales } from "@/components/SelectorAnimales";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Label } from "@/components/ui/label";
import { useToast } from "@/hooks/use-toast";

import { hoyISO } from "@/lib/fechas";
const ANIO_ACTUAL = new Date().getFullYear();
const ANIOS = Array.from({ length: 6 }, (_, i) => ANIO_ACTUAL - i);

// ─── Formulario de registro de baja ──────────────────────────────────────────

interface FormVenta {
  motivo: MotivoSalida;
  crotales: string[];        // animales del censo que se dan de baja (uno o varios)
  esOtro: boolean;           // venta de un animal que no está en el censo
  // Campos extra solo cuando esOtro
  otro_crotal: string;
  otro_nombre: string;
  otro_sexo: Sexo;
  otro_fecha_nac: string;
  // Campos comunes
  fecha_venta: string;
  precio: string;
  destino: DestinoVenta;
  /** Venta a carne cuyo importe llegará en la liquidación del matadero */
  pendiente: boolean;
  comprador: string;
  notas: string;
}

const formInicial = (): FormVenta => ({
  motivo: "venta",
  crotales: [],
  esOtro: false,
  otro_crotal: "",
  otro_nombre: "",
  otro_sexo: "hembra",
  otro_fecha_nac: "",
  fecha_venta: hoyISO(),
  precio: "",
  destino: "carne",
  pendiente: false,
  comprador: "",
  notas: "",
});

function ModalRegistrarBaja({
  open,
  ganaderiaId,
  animales,
  onClose,
  onRegistrada,
}: {
  open: boolean;
  ganaderiaId: number;
  animales: Animal[];
  onClose: () => void;
  onRegistrada: () => void;
}) {
  const [form, setForm] = useState<FormVenta>(formInicial());
  const cfg = getEspecieConfig(useGanaderiaStore((s) => s.ganaderiaActual)?.tipo);
  const { toast } = useToast();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const set = <K extends keyof FormVenta>(k: K, v: FormVenta[K]) =>
    setForm((prev) => ({ ...prev, [k]: v }));

  const { esOtro } = form;
  const esVenta = form.motivo === "venta";
  const cantidad = esOtro ? 1 : form.crotales.length;
  const precioUnidad = parseFloat(form.precio);
  // Solo una venta a carne puede quedar con el precio pendiente de liquidar
  const pendiente = esVenta && form.destino === "carne" && form.pendiente;
  // En una venta el precio es obligatorio (salvo pendiente); en el resto de bajas, la indemnización es opcional
  const sinPrecio = pendiente || (!esVenta && form.precio.trim() === "");
  const unidad = cantidad === 1 ? (esVenta ? "venta" : "baja") : (esVenta ? "ventas" : "bajas");

  const handleSubmit = async () => {
    if (cantidad === 0) { setError("Selecciona al menos un animal."); return; }
    if (esOtro && !form.otro_nombre.trim()) { setError("Indica el nombre del animal."); return; }
    if (!form.fecha_venta) { setError("Indica la fecha."); return; }
    if (!sinPrecio && (isNaN(precioUnidad) || precioUnidad < 0)) {
      setError(esVenta ? "Indica un precio válido." : "Indica una indemnización válida o déjala vacía."); return;
    }

    // Fecha de venta debe ser posterior al nacimiento
    if (!esOtro) {
      const malos = animales.filter(
        (a) => form.crotales.includes(a.crotal) && form.fecha_venta <= a.fecha_nacimiento
      );
      if (malos.length > 0) {
        setError(`La fecha debe ser posterior al nacimiento de: ${malos.map((a) => a.nombre ?? a.crotal).join(", ")}.`);
        return;
      }
    } else if (esOtro && form.otro_fecha_nac && form.fecha_venta <= form.otro_fecha_nac) {
      setError("La fecha debe ser posterior a la fecha de nacimiento indicada."); return;
    }

    setLoading(true);
    setError("");

    const comunes = {
      precio: sinPrecio ? undefined : precioUnidad.toFixed(2),
      destino: form.destino,
      pendiente_liquidar: pendiente || undefined,
      comprador: esVenta ? form.comprador.trim() || undefined : undefined,
      notas: form.notas.trim() || undefined,
    };

    try {
      if (esOtro) {
        // Generamos un crotal interno único — el usuario nunca lo ve
        const crotal = `HIST-${Date.now()}`;
        await animalesApi.crear(ganaderiaId, {
          crotal,
          nombre: form.otro_nombre.trim(),
          sexo: form.otro_sexo,
          fecha_nacimiento: form.otro_fecha_nac || "2000-01-01",
          rol: "recría",
          composicion_racial: {},
          ganaderia_id: ganaderiaId,
        });
        await animalesApi.registrarSalida(ganaderiaId, crotal, {
          crotal, fecha_salida: form.fecha_venta, motivo_salida: "venta", ...comunes,
        });
      } else {
        await animalesApi.venderLote(ganaderiaId, {
          crotales: form.crotales, motivo_salida: form.motivo, fecha_venta: form.fecha_venta, ...comunes,
        });
      }

      toast({ title: cantidad === 1 ? `${esVenta ? "Venta" : "Baja"} registrada` : `${cantidad} ${unidad} registradas` });
      setForm(formInicial());
      onRegistrada();
      onClose();
    } catch (e) {
      setError(mensajeError(e, "Error al registrar la baja."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (open) { setForm(formInicial()); setError(""); }
  }, [open]);

  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent className="max-h-[92dvh] max-w-md overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Registrar baja</DialogTitle>
        </DialogHeader>

        <div className="space-y-4 py-2">
          {/* Motivo */}
          <div className="space-y-1.5">
            <Label>Motivo</Label>
            <Select value={form.motivo} disabled={loading}
              onValueChange={(v) => setForm((prev) => ({
                ...prev, motivo: v as MotivoSalida,
                // "¿No está en el censo?" solo tiene sentido en una venta
                esOtro: v === "venta" ? prev.esOtro : false,
              }))}>
              <SelectTrigger aria-label="Motivo de la baja"><SelectValue /></SelectTrigger>
              <SelectContent>
                {Object.entries(MOTIVO_CONFIG).map(([valor, { label }]) => (
                  <SelectItem key={valor} value={valor}>{label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Animales */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <Label>{esOtro ? "Animal no registrado" : "Animales"}</Label>
              {esVenta && (
                <button type="button" className="text-xs font-medium text-primary hover:underline" disabled={loading}
                  onClick={() => setForm((prev) => ({ ...prev, esOtro: !prev.esOtro, crotales: [] }))}>
                  {esOtro ? "Elegir del censo" : "¿No está en el censo?"}
                </button>
              )}
            </div>
            {!esOtro && (
              <SelectorAnimales animales={animales} seleccion={form.crotales}
                onChange={(c) => set("crotales", c)} disabled={loading} />
            )}
          </div>

          {/* Datos del animal que no está en el censo */}
          {esOtro && (
            <div className="rounded-lg border border-dashed border-primary/40 bg-primary/5 p-4 space-y-3">
              <p className="text-xs font-semibold text-primary uppercase tracking-wide">
                Identificación del animal
              </p>
              <div className="space-y-1.5">
                <Label htmlFor="otro-nombre">Nombre *</Label>
                <Input
                  id="otro-nombre"
                  placeholder={cfg.ejemplo_nombre_animal}
                  value={form.otro_nombre}
                  onChange={(e) => set("otro_nombre", e.target.value)}
                  autoFocus
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label>Sexo <span className="font-normal text-muted-foreground">(Opcional)</span></Label>
                  <Select value={form.otro_sexo} onValueChange={(v) => set("otro_sexo", v as Sexo)}>
                    <SelectTrigger><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="hembra">Hembra</SelectItem>
                      <SelectItem value="macho">Macho</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="otro-fecha">
                    F. nacimiento <span className="font-normal text-muted-foreground">(Opcional)</span>
                  </Label>
                  <Input
                    id="otro-fecha"
                    type="date"
                    value={form.otro_fecha_nac}
                    onChange={(e) => set("otro_fecha_nac", e.target.value)}
                  />
                </div>
              </div>
            </div>
          )}

          {/* Fecha */}
          <div className="space-y-1.5">
            <Label htmlFor="fecha-venta">{esVenta ? "Fecha de venta" : "Fecha de la baja"}</Label>
            <Input
              id="fecha-venta"
              type="date"
              value={form.fecha_venta}
              onChange={(e) => set("fecha_venta", e.target.value)}
            />
          </div>

          {/* Destino: solo en ventas (antes del precio, que depende de él) */}
          {esVenta && (
            <div className="space-y-1.5">
              <Label>Destino</Label>
              <Select value={form.destino} onValueChange={(v) => set("destino", v as DestinoVenta)}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="carne">Carne</SelectItem>
                  <SelectItem value="vida">Vida</SelectItem>
                </SelectContent>
              </Select>
            </div>
          )}

          {/* Venta a carne sin precio cerrado: se liquida días después */}
          {esVenta && form.destino === "carne" && (
            <label className="flex items-start gap-2.5 rounded-lg border bg-muted/30 p-3 text-sm cursor-pointer">
              <input type="checkbox" className="mt-0.5 h-4 w-4 accent-primary" checked={form.pendiente}
                onChange={(e) => set("pendiente", e.target.checked)} disabled={loading} />
              <span>
                <span className="font-medium">Precio pendiente de liquidar</span>
                <span className="block text-xs text-muted-foreground">
                  El animal sale al matadero y el importe (kg de canal × €/kg) llega después en la liquidación.
                </span>
              </span>
            </label>
          )}

          {/* Precio */}
          {!pendiente && (
          <div className="space-y-1.5">
            <Label htmlFor="precio">
              {esVenta ? "Precio" : "Indemnización"}{cantidad > 1 ? " por animal" : ""} (€)
              {!esVenta && <span className="font-normal text-muted-foreground"> (Opcional)</span>}
            </Label>
            <Input
              id="precio"
              type="number"
              min="0"
              step="0.01"
              placeholder={esVenta ? "1200.00" : "Si la hay, p. ej. del seguro"}
              value={form.precio}
              onChange={(e) => set("precio", e.target.value)}
            />
            {cantidad > 1 && !sinPrecio && precioUnidad >= 0 && (
              <p className="text-sm text-muted-foreground">
                Total: {cantidad} × {eur(precioUnidad)} ={" "}
                <span className="font-semibold text-foreground">{eur(precioUnidad * cantidad)}</span>
              </p>
            )}
          </div>
          )}

          {/* Comprador: solo en ventas */}
          {esVenta && (<>
          <div className="space-y-1.5">
            <Label htmlFor="comprador">
              Comprador <span className="font-normal text-muted-foreground">(Opcional)</span>
            </Label>
            <Input
              id="comprador"
              placeholder="Nombre o empresa"
              value={form.comprador}
              onChange={(e) => set("comprador", e.target.value)}
            />
          </div>
          </>)}

          {/* Notas */}
          <div className="space-y-1.5">
            <Label htmlFor="notas-venta">
              Notas <span className="font-normal text-muted-foreground">(Opcional)</span>
            </Label>
            <Input
              id="notas-venta"
              placeholder="Observaciones adicionales"
              value={form.notas}
              onChange={(e) => set("notas", e.target.value)}
            />
          </div>

          {error && <p className="text-sm text-destructive">{error}</p>}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={loading}>
            Cancelar
          </Button>
          <Button onClick={handleSubmit} disabled={loading}>
            {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            {cantidad > 1 ? `Registrar ${cantidad} ${unidad}` : `Registrar ${unidad}`}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── Liquidación de una venta a carne ────────────────────────────────────────

function ModalLiquidar({
  venta,
  animal,
  ganaderiaId,
  onClose,
  onLiquidada,
}: {
  venta: Venta | null;
  animal: string;
  ganaderiaId: number;
  onClose: () => void;
  onLiquidada: () => void;
}) {
  const { toast } = useToast();
  const [porKg, setPorKg] = useState(true);
  const [kg, setKg] = useState("");
  const [precioKg, setPrecioKg] = useState("");
  const [total, setTotal] = useState("");
  const [fecha, setFecha] = useState(hoyISO());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Al abrir: si ya estaba liquidada (corrección), se parte de sus datos
  useEffect(() => {
    if (!venta) return;
    const conKg = venta.peso_canal_kg !== null || venta.precio === null;
    setPorKg(conKg);
    setKg(venta.peso_canal_kg ? String(parseFloat(venta.peso_canal_kg)) : "");
    setPrecioKg(venta.precio_kg ? String(parseFloat(venta.precio_kg)) : "");
    setTotal(!conKg && venta.precio ? String(parseFloat(venta.precio)) : "");
    setFecha(venta.fecha_liquidacion ?? hoyISO());
    setError("");
  }, [venta]);

  const kgNum = parseFloat(kg);
  const precioKgNum = parseFloat(precioKg);
  const calculado = kgNum > 0 && precioKgNum > 0 ? Math.round(kgNum * precioKgNum * 100) / 100 : null;

  const handleGuardar = async () => {
    if (!venta) return;
    if (porKg && calculado === null) { setError("Indica los kg de canal y el precio por kg."); return; }
    const totalNum = parseFloat(total);
    if (!porKg && (isNaN(totalNum) || totalNum < 0)) { setError("Indica un importe válido."); return; }
    setLoading(true);
    setError("");
    try {
      await animalesApi.liquidarVenta(ganaderiaId, venta.id, {
        ...(porKg
          ? { peso_canal_kg: kgNum.toFixed(2), precio_kg: precioKgNum.toFixed(3) }
          : { precio: totalNum.toFixed(2) }),
        fecha_liquidacion: fecha || undefined,
      });
      toast({ title: "Venta liquidada", description: animal });
      onLiquidada();
      onClose();
    } catch (e) {
      setError(mensajeError(e, "No se pudo guardar la liquidación."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={venta !== null} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[92dvh] max-w-sm overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Liquidación de {animal}</DialogTitle>
        </DialogHeader>
        <div className="space-y-4 py-2">
          <div className="grid grid-cols-2 gap-1 rounded-lg bg-muted p-1 text-sm">
            {([[true, "Por kg de canal"], [false, "Importe total"]] as const).map(([valor, texto]) => (
              <button key={texto} type="button" disabled={loading}
                className={`rounded-md px-2 py-1.5 font-medium transition-colors ${
                  porKg === valor ? "bg-background shadow-sm text-foreground" : "text-muted-foreground"}`}
                onClick={() => { setPorKg(valor); setError(""); }}>
                {texto}
              </button>
            ))}
          </div>

          {porKg ? (
            <>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label htmlFor="kg-canal">Peso canal (kg)</Label>
                  <Input id="kg-canal" type="number" min="0" step="0.1" inputMode="decimal" placeholder="310"
                    value={kg} onChange={(e) => setKg(e.target.value)} autoFocus />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="precio-kg">Precio (€/kg)</Label>
                  <Input id="precio-kg" type="number" min="0" step="0.001" inputMode="decimal" placeholder="4.85"
                    value={precioKg} onChange={(e) => setPrecioKg(e.target.value)} />
                </div>
              </div>
              <p className="text-sm text-muted-foreground">
                Importe:{" "}
                <span className="font-semibold text-foreground">{calculado !== null ? eur(calculado) : "—"}</span>
              </p>
            </>
          ) : (
            <div className="space-y-1.5">
              <Label htmlFor="importe-total">Importe (€)</Label>
              <Input id="importe-total" type="number" min="0" step="0.01" inputMode="decimal" placeholder="1500.00"
                value={total} onChange={(e) => setTotal(e.target.value)} autoFocus />
            </div>
          )}

          <div className="space-y-1.5">
            <Label htmlFor="fecha-liquidacion">
              Fecha de la liquidación <span className="font-normal text-muted-foreground">(Opcional)</span>
            </Label>
            <Input id="fecha-liquidacion" type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} />
            <p className="text-xs text-muted-foreground">La venta sigue contando en el año en que salió el animal.</p>
          </div>

          {error && <p className="text-sm text-destructive">{error}</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={loading}>Cancelar</Button>
          <Button onClick={handleGuardar} disabled={loading}>
            {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Guardar liquidación
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

/** Precio de una baja: importe, o "Pendiente" con botón para liquidar las ventas a carne */
function CeldaPrecio({ baja, venta, puedeEditar, onLiquidar }: {
  baja: AnimalHistorial; venta: Venta | undefined; puedeEditar: boolean; onLiquidar: () => void;
}) {
  const parar = (e: MouseEvent) => { e.stopPropagation(); onLiquidar(); };
  if (baja.pendiente_liquidar && venta) {
    return (
      <div className="flex flex-col items-end gap-1.5">
        <Badge variant="warning" className="gap-1"><Clock className="h-3 w-3" />Pendiente</Badge>
        {puedeEditar && (
          <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={parar}>Liquidar</Button>
        )}
      </div>
    );
  }
  if (!baja.precio) return <>—</>;
  const liquidada = venta && (venta.peso_canal_kg !== null || venta.fecha_liquidacion !== null);
  return (
    <div className="flex flex-col items-end">
      <span>{eur(parseFloat(baja.precio))}</span>
      {venta?.peso_canal_kg && venta.precio_kg && (
        <span className="text-xs font-normal text-muted-foreground whitespace-nowrap">
          {parseFloat(venta.peso_canal_kg).toLocaleString("es-ES")} kg × {parseFloat(venta.precio_kg).toLocaleString("es-ES", { maximumFractionDigits: 3 })} €/kg
        </span>
      )}
      {liquidada && puedeEditar && (
        <button type="button" className="text-xs font-normal text-primary hover:underline" onClick={parar}>
          Corregir
        </button>
      )}
    </div>
  );
}

// ─── Página principal ─────────────────────────────────────────────────────────

// Etiquetas por motivo de salida
const MOTIVO_CONFIG: Record<string, { label: string }> = {
  "venta":          { label: "Venta" },
  "muerte natural": { label: "Muerte natural" },
  "depredador":     { label: "Depredador" },
  "sacrificio":     { label: "Sacrificio" },
  "cesión":         { label: "Cesión" },
};

export function BajasPage() {
  const navigate = useNavigate();
  const { ganaderiaActual } = useGanaderiaStore();
  const { puedeEditar } = usePermisos();
  const [salidas, setSalidas] = useState<AnimalHistorial[]>([]);
  // Venta de cada baja (por id de baja): destino y datos de la liquidación
  const [ventaMap, setVentaMap] = useState<Record<number, Venta>>({});
  const [liquidando, setLiquidando] = useState<AnimalHistorial | null>(null);
  const [animales, setAnimales] = useState<Animal[]>([]);
  const [anio, setAnio] = useState(ANIO_ACTUAL);
  const [filtroMotivo, setFiltroMotivo] = useState<"todos" | "pendiente" | MotivoSalida>("todos");
  const [loading, setLoading] = useState(true);
  const [modalAbierto, setModalAbierto] = useState(false);
  const [eliminandoId, setEliminandoId] = useState<number | null>(null);
  const { toast } = useToast();

  const cargarDatos = async () => {
    if (!ganaderiaActual) return;
    setLoading(true);
    try {
      // Cargamos historial completo (todos los motivos) + ventas (para saber destino carne/vida)
      const [hist, ventas] = await Promise.all([
        animalesApi.listarHistorial(ganaderiaActual.id),
        animalesApi.listarVentas(ganaderiaActual.id),
      ]);
      setSalidas(hist);
      // Por baja: un mismo animal puede haberse vendido varias veces
      const vm: Record<number, Venta> = {};
      ventas.forEach((v: Venta) => { if (v.historial_id !== null) vm[v.historial_id] = v; });
      setVentaMap(vm);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { cargarDatos(); }, [ganaderiaActual]);

  useEffect(() => {
    if (!ganaderiaActual) return;
    animalesApi.listar(ganaderiaActual.id).then(setAnimales);
  }, [ganaderiaActual]);

  const eliminando = salidas.find((s) => s.id === eliminandoId);

  const handleEliminar = async () => {
    if (eliminandoId === null || !ganaderiaActual) return;
    try {
      const { devuelto_al_censo } = await animalesApi.eliminarHistorial(ganaderiaActual.id, eliminandoId);
      setSalidas((prev) => prev.filter((s) => s.id !== eliminandoId));
      cargarDatos();
      animalesApi.listar(ganaderiaActual.id).then(setAnimales);
      toast({
        title: eliminando?.motivo_salida === "venta" ? "Venta deshecha" : "Salida deshecha",
        description: devuelto_al_censo ? `${eliminando?.nombre ?? eliminando?.crotal} vuelve a estar en el censo.` : undefined,
      });
    } catch (err) {
      toast({ variant: "destructive", title: "No se pudo deshacer", description: mensajeError(err) });
    } finally {
      setEliminandoId(null);
    }
  };

  const [pagina, setPagina] = usePagina([ganaderiaActual?.id, anio, filtroMotivo]);

  if (!ganaderiaActual) return null;

  // Ventas a carne que esperan la liquidación del matadero (de cualquier año)
  const pendientes = salidas.filter((s) => s.pendiente_liquidar);

  // Filtrar por año y motivo (client-side). Las pendientes se ven todas, sea cual sea el año:
  // una venta de finales de diciembre se suele liquidar ya en enero.
  const salidasAnio = filtroMotivo === "pendiente"
    ? pendientes.slice().sort((a, b) => b.fecha_salida.localeCompare(a.fecha_salida))
    : salidas.filter(
      (s) => new Date(s.fecha_salida).getFullYear() === anio
        && (filtroMotivo === "todos" || s.motivo_salida === filtroMotivo)
    );
  const pendientesAnio = salidasAnio.filter((s) => s.pendiente_liquidar).length;

  // Total: suma todos los precios registrados (ventas + indemnizaciones)
  const total = salidasAnio
    .filter((s) => s.precio)
    .reduce((acc, s) => acc + parseFloat(s.precio!), 0);

  // Nombre para mostrar en tabla
  const animalLabel = (s: AnimalHistorial) => {
    const nombre = s.nombre;
    if (!nombre) return s.crotal;
    if (s.crotal.startsWith("HIST-")) return nombre;
    return `${nombre} (${s.crotal})`;
  };

  // Texto del motivo: para ventas muestra solo destino (Carne/Vida), para el resto el motivo
  const motivoTexto = (s: AnimalHistorial): string => {
    if (s.motivo_salida === "venta") {
      const dest = ventaMap[s.id]?.destino;
      if (dest === "vida") return "Vida";
      if (dest === "carne") return "Carne";
      return "Venta";
    }
    return MOTIVO_CONFIG[s.motivo_salida]?.label ?? s.motivo_salida;
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Bajas</h1>
          <p className="text-sm text-muted-foreground mt-1">
            {filtroMotivo === "pendiente"
              ? `${salidasAnio.length} ${salidasAnio.length === 1 ? "venta pendiente" : "ventas pendientes"} de liquidar`
              : `${salidasAnio.length} ${salidasAnio.length === 1 ? "baja" : "bajas"} en ${anio} · ventas, muertes y otras salidas`}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Select value={filtroMotivo} onValueChange={(v) => setFiltroMotivo(v as typeof filtroMotivo)}>
            <SelectTrigger className="w-44" aria-label="Motivo"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="todos">Todos los motivos</SelectItem>
              {Object.entries(MOTIVO_CONFIG).map(([valor, { label }]) => (
                <SelectItem key={valor} value={valor}>{label}</SelectItem>
              ))}
              <SelectItem value="pendiente">Pendientes de liquidar</SelectItem>
            </SelectContent>
          </Select>
          <Select value={String(anio)} disabled={filtroMotivo === "pendiente"} onValueChange={(v) => setAnio(Number(v))}>
            <SelectTrigger className="w-28" aria-label="Año"><SelectValue /></SelectTrigger>
            <SelectContent>
              {ANIOS.map((a) => <SelectItem key={a} value={String(a)}>{a}</SelectItem>)}
            </SelectContent>
          </Select>
          {puedeEditar && (
            <Button onClick={() => setModalAbierto(true)}>
              <Plus className="mr-2 h-4 w-4" />
              Registrar baja
            </Button>
          )}
        </div>
      </div>

      {/* Aviso de ventas sin liquidar, para no olvidarlas */}
      {pendientes.length > 0 && filtroMotivo !== "pendiente" && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-yellow-300 bg-yellow-50 px-4 py-3 text-sm text-yellow-900">
          <span className="flex items-center gap-2">
            <Clock className="h-4 w-4 shrink-0" />
            {pendientes.length === 1
              ? "Tienes 1 venta a carne pendiente de liquidar."
              : `Tienes ${pendientes.length} ventas a carne pendientes de liquidar.`}
          </span>
          <Button variant="outline" size="sm" className="h-8 bg-white" onClick={() => setFiltroMotivo("pendiente")}>
            Ver pendientes
          </Button>
        </div>
      )}

      {filtroMotivo !== "pendiente" && salidasAnio.some((s) => s.precio || s.pendiente_liquidar) && (
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total ingresado en {anio}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">
              {total.toLocaleString("es-ES", { style: "currency", currency: "EUR" })}
            </p>
            {pendientesAnio > 0 && (
              <p className="mt-1 text-sm text-muted-foreground">
                Sin contar {pendientesAnio === 1 ? "1 venta pendiente" : `${pendientesAnio} ventas pendientes`} de liquidar
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {loading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      ) : salidasAnio.length === 0 ? (
        <Card className="flex flex-col items-center justify-center py-16 text-center text-muted-foreground gap-2">
          <TrendingUp className="h-10 w-10 opacity-30" />
          <p className="font-medium">
            {filtroMotivo === "pendiente"
              ? "No hay ventas pendientes de liquidar"
              : filtroMotivo === "todos"
              ? `No hay bajas registradas en ${anio}`
              : `No hay bajas por "${MOTIVO_CONFIG[filtroMotivo].label.toLowerCase()}" en ${anio}`}
          </p>
          {puedeEditar && filtroMotivo === "todos" && (
            <p className="text-xs">
              Usa "Registrar baja" o hazlo desde la ficha del animal.
            </p>
          )}
        </Card>
      ) : (
        <div className="rounded-lg border overflow-x-auto">
          <table className="w-full">
            <thead className="bg-primary/10 border-b border-primary/20">
              <tr>
                <th className="px-5 py-3.5 text-left text-sm font-bold text-foreground">Fecha</th>
                <th className="px-5 py-3.5 text-left text-sm font-bold text-foreground">Animal</th>
                <th className="px-5 py-3.5 text-left text-sm font-bold text-foreground">Motivo</th>
                <th className="px-5 py-3.5 text-left text-sm font-bold text-foreground">Comprador</th>
                <th className="px-5 py-3.5 text-right text-sm font-bold text-foreground">Precio / Indem.</th>
                <th className="px-5 py-3.5 text-left text-sm font-bold text-foreground">Notas</th>
                <th className="px-5 py-3.5" />
              </tr>
            </thead>
            <tbody className="divide-y">
              {paginar(salidasAnio, pagina).visibles.map((s) => (
                <tr key={s.id} className="hover:bg-muted/20 transition-colors cursor-pointer"
                  onClick={() => navigate(`/animales/${s.crotal}`)}>
                  <td className="px-5 py-4 text-base text-foreground">
                    {new Date(s.fecha_salida).toLocaleDateString("es-ES")}
                  </td>
                  <td className="px-5 py-4 text-base font-semibold text-foreground">
                    {animalLabel(s)}
                  </td>
                  <td className="px-5 py-4 text-base text-foreground">
                    {motivoTexto(s)}
                  </td>
                  <td className="px-5 py-4 text-base text-foreground">{s.comprador ?? "—"}</td>
                  <td className="px-5 py-4 text-right text-base font-semibold text-foreground">
                    <CeldaPrecio baja={s} venta={ventaMap[s.id]} puedeEditar={puedeEditar}
                      onLiquidar={() => setLiquidando(s)} />
                  </td>
                  <td className="px-5 py-4 text-base text-foreground">{s.notas ?? "—"}</td>
                  <td className="px-5 py-4 text-right">
                    {puedeEditar && (
                      <Button variant="ghost" size="icon" className="h-8 w-8 text-muted-foreground hover:text-destructive"
                        onClick={(e) => { e.stopPropagation(); setEliminandoId(s.id); }}>
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Paginacion {...paginar(salidasAnio, pagina)} onCambiar={setPagina} />

      <Dialog open={eliminandoId !== null} onOpenChange={(o) => !o && setEliminandoId(null)}>
        <DialogContent className="max-w-sm">
          <DialogHeader>
            <DialogTitle>{eliminando?.motivo_salida === "venta" ? "¿Deshacer esta venta?" : "¿Deshacer esta salida?"}</DialogTitle>
          </DialogHeader>
          {eliminando && <p className="text-sm text-muted-foreground">{textoDeshacerSalida(eliminando)}</p>}
          <DialogFooter className="gap-2 sm:gap-0">
            <Button variant="outline" onClick={() => setEliminandoId(null)}>Cancelar</Button>
            <Button variant="destructive" onClick={handleEliminar}>Deshacer</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <ModalLiquidar
        venta={liquidando ? ventaMap[liquidando.id] ?? null : null}
        animal={liquidando ? animalLabel(liquidando) : ""}
        ganaderiaId={ganaderiaActual.id}
        onClose={() => setLiquidando(null)}
        onLiquidada={cargarDatos}
      />

      <ModalRegistrarBaja
        open={modalAbierto}
        ganaderiaId={ganaderiaActual.id}
        animales={animales}
        onClose={() => setModalAbierto(false)}
        onRegistrada={() => {
          cargarDatos();
          animalesApi.listar(ganaderiaActual.id).then(setAnimales);
        }}
      />
    </div>
  );
}
