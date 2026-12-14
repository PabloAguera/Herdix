import type { ComponentType } from "react";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  CalendarClock, ChevronLeft, ChevronRight, Dna, Loader2, ShoppingCart, Syringe,
  TrendingUp, Wallet,
} from "lucide-react";
import { useGanaderiaStore } from "@/stores/ganaderiaStore";
import { animalesApi } from "@/api/animales";
import { vacunacionesApi } from "@/api/vacunaciones";
import { gastosApi } from "@/api/gastos";
import { getEspecieConfig } from "@/lib/especieConfig";
import { categoriaGasto, eur } from "@/lib/gastos";
import { desdeISO, fechaISO, hoyISO, inicioSemana, sumarDias } from "@/lib/fechas";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { IconoNacimiento } from "@/components/icons/IconoNacimiento";

// ─── Tipos de evento ──────────────────────────────────────────────────────────

type TipoEvento = "nacimiento" | "compra" | "baja" | "vacuna" | "cubricion" | "parto_previsto" | "gasto";

interface Evento {
  id: string;
  fecha: string; // YYYY-MM-DD
  tipo: TipoEvento;
  titulo: string;
  detalle?: string;
  enlace?: string;
}

const TIPOS: Record<TipoEvento, { label: string; icono: ComponentType<{ className?: string }>; punto: string; chip: string }> = {
  parto_previsto: { label: "Partos previstos", icono: CalendarClock, punto: "bg-amber-500", chip: "border-amber-300 bg-amber-50 text-amber-900" },
  nacimiento:     { label: "Nacimientos", icono: IconoNacimiento, punto: "bg-green-700", chip: "border-green-200 bg-green-50 text-green-900" },
  cubricion:      { label: "Cubriciones", icono: Dna, punto: "bg-rose-400", chip: "border-rose-200 bg-rose-50 text-rose-900" },
  vacuna:         { label: "Vacunaciones", icono: Syringe, punto: "bg-sky-700", chip: "border-sky-200 bg-sky-50 text-sky-900" },
  compra:         { label: "Compras", icono: ShoppingCart, punto: "bg-teal-700", chip: "border-teal-200 bg-teal-50 text-teal-900" },
  baja:           { label: "Bajas", icono: TrendingUp, punto: "bg-orange-800", chip: "border-orange-200 bg-orange-50 text-orange-900" },
  gasto:          { label: "Gastos", icono: Wallet, punto: "bg-stone-500", chip: "border-stone-300 bg-stone-100 text-stone-800" },
};
const ORDEN_TIPOS = Object.keys(TIPOS) as TipoEvento[];

const MOTIVOS: Record<string, string> = {
  "venta": "Venta", "muerte natural": "Muerte", "depredador": "Depredador",
  "sacrificio": "Sacrificio", "cesión": "Cesión",
};

type Vista = "dia" | "semana" | "mes";
const DIAS_SEMANA = ["L", "M", "X", "J", "V", "S", "D"];

const capitalizar = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const fmt = (iso: string, opts: Intl.DateTimeFormatOptions) => desdeISO(iso).toLocaleDateString("es-ES", opts);

/** Día 1 del mes que queda a `meses` de distancia */
function sumarMeses(iso: string, meses: number): string {
  const d = desdeISO(iso);
  return fechaISO(new Date(d.getFullYear(), d.getMonth() + meses, 1));
}

// ─── Lista de eventos de un día ───────────────────────────────────────────────

function ListaEventos({ eventos, vacio = "Sin actividad" }: { eventos: Evento[]; vacio?: string }) {
  const navigate = useNavigate();
  if (eventos.length === 0) return <p className="px-1 py-2 text-sm text-muted-foreground">{vacio}</p>;
  return (
    <ul className="space-y-2">
      {eventos.map((e) => {
        const t = TIPOS[e.tipo];
        const Icono = t.icono;
        const previsto = e.tipo === "parto_previsto";
        return (
          <li key={e.id}>
            <button
              type="button"
              disabled={!e.enlace}
              onClick={() => e.enlace && navigate(e.enlace)}
              className={cn(
                "flex w-full items-start gap-3 rounded-lg border px-3 py-2.5 text-left transition-colors",
                t.chip, previsto && "border-dashed",
                e.enlace && "hover:brightness-95",
              )}
            >
              <Icono className="mt-0.5 h-4 w-4 shrink-0" />
              <span className="min-w-0 flex-1">
                <span className="flex flex-wrap items-center gap-x-2">
                  <span className="font-semibold">{e.titulo}</span>
                  {previsto && (
                    <span className="rounded-full border border-current px-1.5 text-[10px] font-semibold uppercase tracking-wide">
                      Previsto
                    </span>
                  )}
                </span>
                {e.detalle && <span className="block text-sm opacity-80">{e.detalle}</span>}
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

// ─── Página ───────────────────────────────────────────────────────────────────

export function CalendarioPage() {
  const { ganaderiaActual } = useGanaderiaStore();
  const gid = ganaderiaActual?.id;
  const cfg = getEspecieConfig(ganaderiaActual?.tipo);

  const [eventos, setEventos] = useState<Evento[]>([]);
  const [loading, setLoading] = useState(true);
  const [vista, setVista] = useState<Vista>("mes");
  const [fecha, setFecha] = useState(hoyISO());         // día de referencia
  const [activos, setActivos] = useState<Set<TipoEvento>>(new Set(ORDEN_TIPOS));
  const hoy = hoyISO();

  useEffect(() => {
    if (!gid) return;
    setLoading(true);
    // Cada fuente por separado: si una falla, el resto se sigue mostrando
    const vacio = <T,>(p: Promise<T[]>) => p.catch(() => [] as T[]);
    Promise.all([
      vacio(animalesApi.listar(gid)),
      vacio(animalesApi.listarHistorial(gid)),
      vacio(animalesApi.listarNacimientos(gid)),
      vacio(animalesApi.listarCompras(gid)),
      vacio(animalesApi.listarPrenyeces(gid, true)),
      vacio(vacunacionesApi.listar(gid)),
      vacio(gastosApi.listar(gid, {})),
    ]).then(([animales, historial, nacimientos, compras, prenyeces, vacunas, gastos]) => {
      const nombres = new Map<string, string>();
      historial.forEach((h) => h.nombre && nombres.set(h.crotal, h.nombre));
      animales.forEach((a) => a.nombre && nombres.set(a.crotal, a.nombre));
      const nombre = (c: string | null | undefined) => (c ? nombres.get(c) ?? c : "");

      const ev: Evento[] = [];
      nacimientos.forEach((n) => n.fecha_exacta && ev.push({
        id: `n${n.id}`, fecha: n.fecha_exacta, tipo: "nacimiento",
        titulo: `Parto de ${nombre(n.crotal_madre)}`,
        detalle: n.sexo === "hembra" ? capitalizar(cfg.cria_fem_singular) : n.sexo === "macho" ? capitalizar(cfg.cria_singular) : undefined,
        enlace: `/animales/${n.crotal_animal}`,
      }));
      compras.forEach((c) => c.fecha_exacta && ev.push({
        id: `c${c.id}`, fecha: c.fecha_exacta, tipo: "compra",
        titulo: `Compra · ${nombre(c.crotal_animal)}`,
        detalle: [eur(c.precio), c.vendedor].filter(Boolean).join(" · "),
        enlace: `/animales/${c.crotal_animal}`,
      }));
      historial.forEach((h) => ev.push({
        id: `b${h.id}`, fecha: h.fecha_salida, tipo: "baja",
        titulo: `${MOTIVOS[h.motivo_salida] ?? "Baja"} · ${h.nombre ?? h.crotal}`,
        detalle: [h.precio ? eur(h.precio) : h.pendiente_liquidar ? "pendiente de liquidar" : null, h.comprador]
          .filter(Boolean).join(" · ") || undefined,
        enlace: `/animales/${h.crotal}`,
      }));
      // Vacunas: una entrada por vacuna y día, aunque se pusiera a muchos animales
      const grupos = new Map<string, typeof vacunas>();
      vacunas.forEach((v) => {
        const k = `${v.fecha}|${v.vacuna}`;
        grupos.set(k, [...(grupos.get(k) ?? []), v]);
      });
      grupos.forEach((vs, k) => {
        const una = vs.length === 1;
        ev.push({
          id: `v${k}`, fecha: vs[0].fecha, tipo: "vacuna",
          titulo: vs[0].vacuna,
          detalle: una ? (vs[0].nombre_animal ?? vs[0].crotal_animal) : `${vs.length} animales`,
          enlace: una ? `/animales/${vs[0].crotal_animal}` : "/vacunacion",
        });
      });
      prenyeces.forEach((p) => {
        const padre = p.crotal_padre ? nombre(p.crotal_padre) : p.padre_desc;
        ev.push({
          id: `cu${p.id}`, fecha: p.fecha_cubricion, tipo: "cubricion",
          titulo: `Cubrición · ${nombre(p.crotal_madre)}`,
          detalle: padre ? `Con ${padre}` : undefined,
          enlace: "/reproduccion",
        });
        if (!p.confirmado) ev.push({
          id: `pp${p.id}`, fecha: p.fecha_esperada_parto, tipo: "parto_previsto",
          titulo: `Parto de ${nombre(p.crotal_madre)}`,
          detalle: p.fecha_esperada_parto < hoyISO()
            ? "Fecha pasada: pendiente de confirmar el parto"
            : `Cubierta el ${fmt(p.fecha_cubricion, { day: "numeric", month: "short", year: "numeric" })}`,
          enlace: "/reproduccion",
        });
      });
      gastos.forEach((g) => ev.push({
        id: `g${g.id}`, fecha: g.fecha, tipo: "gasto",
        titulo: `${categoriaGasto(g.categoria).label} · ${g.tipo}`,
        detalle: [eur(g.precio), g.vendedor].filter(Boolean).join(" · "),
        enlace: "/gastos",
      }));
      setEventos(ev);
    }).finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gid]);

  // Eventos visibles agrupados por día (ordenados por tipo dentro del día)
  const porDia = useMemo(() => {
    const m = new Map<string, Evento[]>();
    eventos
      .filter((e) => activos.has(e.tipo))
      .sort((a, b) => ORDEN_TIPOS.indexOf(a.tipo) - ORDEN_TIPOS.indexOf(b.tipo) || a.titulo.localeCompare(b.titulo, "es"))
      .forEach((e) => m.set(e.fecha, [...(m.get(e.fecha) ?? []), e]));
    return m;
  }, [eventos, activos]);
  const delDia = (iso: string) => porDia.get(iso) ?? [];

  if (!ganaderiaActual) return null;

  // ── Navegación ──
  const mover = (sentido: 1 | -1) =>
    setFecha((f) => (vista === "dia" ? sumarDias(f, sentido) : vista === "semana" ? sumarDias(f, 7 * sentido) : sumarMeses(f, sentido)));

  const lunes = inicioSemana(fecha);
  const titulo =
    vista === "mes"
      ? capitalizar(fmt(fecha, { month: "long", year: "numeric" }))
      : vista === "semana"
        ? `${fmt(lunes, { day: "numeric", month: "short" })} – ${fmt(sumarDias(lunes, 6), { day: "numeric", month: "short", year: "numeric" })}`
        : capitalizar(fmt(fecha, { weekday: "long", day: "numeric", month: "long", year: "numeric" }));

  // ── Mes: semanas completas de lunes a domingo ──
  const primeroMes = `${fecha.slice(0, 8)}01`;
  const inicioRejilla = inicioSemana(primeroMes);
  const mesActual = fecha.slice(0, 7);
  const celdas: string[] = [];
  for (let d = inicioRejilla; celdas.length < 42; d = sumarDias(d, 1)) {
    if (celdas.length % 7 === 0 && celdas.length > 0 && d.slice(0, 7) !== mesActual) break;
    celdas.push(d);
  }

  const toggleTipo = (t: TipoEvento) =>
    setActivos((prev) => {
      const s = new Set(prev);
      if (s.has(t)) s.delete(t); else s.add(t);
      return s;
    });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Calendario</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Lo que se ha hecho en la ganadería y lo que está previsto
        </p>
      </div>

      {/* Controles */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-1">
          <Button variant="outline" size="icon" aria-label="Anterior" onClick={() => mover(-1)}>
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <Button variant="outline" onClick={() => setFecha(hoy)}>Hoy</Button>
          <Button variant="outline" size="icon" aria-label="Siguiente" onClick={() => mover(1)}>
            <ChevronRight className="h-4 w-4" />
          </Button>
          <h2 className="ml-2 text-lg font-semibold">{titulo}</h2>
        </div>
        <div className="inline-flex rounded-lg border p-0.5" role="tablist" aria-label="Vista">
          {(["dia", "semana", "mes"] as Vista[]).map((v) => (
            <button
              key={v}
              type="button"
              role="tab"
              aria-selected={vista === v}
              onClick={() => setVista(v)}
              className={cn(
                "rounded-md px-3 py-1.5 text-sm font-medium transition-colors",
                vista === v ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted",
              )}
            >
              {v === "dia" ? "Día" : v === "semana" ? "Semana" : "Mes"}
            </button>
          ))}
        </div>
      </div>

      {/* Filtros por tipo */}
      <div className="flex flex-wrap gap-2">
        {ORDEN_TIPOS.map((t) => {
          const on = activos.has(t);
          return (
            <button
              key={t}
              type="button"
              onClick={() => toggleTipo(t)}
              aria-pressed={on}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-opacity",
                on ? TIPOS[t].chip : "border-border bg-background text-muted-foreground opacity-60",
              )}
            >
              <span className={cn("h-2 w-2 rounded-full", on ? TIPOS[t].punto : "bg-muted-foreground/40")} />
              {TIPOS[t].label}
            </button>
          );
        })}
      </div>

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-muted-foreground" /></div>
      ) : vista === "mes" ? (
        <div className="space-y-4">
          <Card className="overflow-hidden p-0">
            <div className="grid grid-cols-7 border-b bg-primary/10 text-center text-xs font-bold">
              {DIAS_SEMANA.map((d) => <div key={d} className="py-2">{d}</div>)}
            </div>
            <div className="grid grid-cols-7">
              {celdas.map((d) => {
                const evs = delDia(d);
                const fuera = d.slice(0, 7) !== mesActual;
                const sel = d === fecha;
                return (
                  <button
                    key={d}
                    type="button"
                    onClick={() => setFecha(d)}
                    aria-label={`${fmt(d, { day: "numeric", month: "long" })}: ${evs.length} eventos`}
                    className={cn(
                      "flex min-h-16 min-w-0 flex-col items-stretch gap-1 border-b border-r p-1 text-left transition-colors sm:min-h-24 sm:p-1.5",
                      fuera && "bg-muted/30 text-muted-foreground",
                      sel ? "bg-primary/10 ring-2 ring-inset ring-primary" : "hover:bg-muted/40",
                    )}
                  >
                    <span className={cn(
                      "flex h-6 w-6 items-center justify-center self-center rounded-full text-xs font-semibold sm:self-start",
                      d === hoy && "bg-primary text-primary-foreground",
                    )}>
                      {Number(d.slice(8))}
                    </span>
                    {/* Móvil: puntos de color */}
                    {evs.length > 0 && (
                      <span className="flex flex-wrap justify-center gap-0.5 sm:hidden">
                        {evs.slice(0, 4).map((e) => <span key={e.id} className={cn("h-1.5 w-1.5 rounded-full", TIPOS[e.tipo].punto)} />)}
                        {evs.length > 4 && <span className="text-[9px] leading-none">+</span>}
                      </span>
                    )}
                    {/* Pantallas mayores: etiquetas */}
                    <span className="hidden space-y-0.5 sm:block">
                      {evs.slice(0, 2).map((e) => (
                        <span key={e.id} className={cn(
                          "block truncate rounded border px-1 text-[11px] leading-4",
                          TIPOS[e.tipo].chip, e.tipo === "parto_previsto" && "border-dashed",
                        )}>
                          {e.titulo}
                        </span>
                      ))}
                      {evs.length > 2 && <span className="block px-1 text-[11px] text-muted-foreground">+{evs.length - 2} más</span>}
                    </span>
                  </button>
                );
              })}
            </div>
          </Card>

          {/* Día seleccionado */}
          <div className="space-y-2">
            <div className="flex items-center justify-between gap-2">
              <h3 className="font-semibold">{capitalizar(fmt(fecha, { weekday: "long", day: "numeric", month: "long" }))}</h3>
              <Button variant="ghost" size="sm" onClick={() => setVista("dia")}>Ver día</Button>
            </div>
            <ListaEventos eventos={delDia(fecha)} />
          </div>
        </div>
      ) : vista === "semana" ? (
        <div className="space-y-3">
          {Array.from({ length: 7 }, (_, i) => sumarDias(lunes, i)).map((d) => (
            <Card key={d} className={cn("p-3", d === hoy && "border-primary")}>
              <button type="button" className="mb-2 flex items-baseline gap-2 text-left"
                onClick={() => { setFecha(d); setVista("dia"); }}>
                <span className="font-semibold">{capitalizar(fmt(d, { weekday: "long" }))}</span>
                <span className="text-sm text-muted-foreground">{fmt(d, { day: "numeric", month: "long" })}</span>
                {d === hoy && <span className="rounded-full bg-primary px-2 text-xs font-semibold text-primary-foreground">Hoy</span>}
              </button>
              <ListaEventos eventos={delDia(d)} />
            </Card>
          ))}
        </div>
      ) : (
        <Card className="p-3">
          <ListaEventos eventos={delDia(fecha)} vacio="No hay nada registrado ni previsto este día" />
        </Card>
      )}
    </div>
  );
}
