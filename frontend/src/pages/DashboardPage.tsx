import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { TrendingUp, ArrowRight, Dna, CalendarClock, Bell, RotateCcw, CheckCircle2 } from "lucide-react";
import { getEspecieConfig } from "@/lib/especieConfig";
import { IconoVaca } from "@/components/icons/IconosEspecies";
import { pushApi, type Aviso } from "@/api/push";
import { useGanaderiaStore } from "@/stores/ganaderiaStore";
import { usePermisos } from "@/hooks/use-permisos";
import { animalesApi } from "@/api/animales";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { Animal, AnimalHistorial, Prenez } from "@/types";
import { IconoNacimiento } from "@/components/icons/IconoNacimiento";

type Nivel = "urgente" | "atencion" | "info";
// Solo tres colores con significado: rojo = urgente, ámbar = atención, verde = información
const PUNTO: Record<Nivel, string> = { urgente: "bg-destructive", atencion: "bg-amber-500", info: "bg-primary/70" };
const ETIQUETA: Record<Nivel, string> = { urgente: "text-destructive", atencion: "text-amber-700", info: "text-muted-foreground" };

interface Stats {
  totalAnimales: number;
  hembras: number;
  machos: number;
  nacimientosAnio: number;
  ventasAnio: number;
  otrasSalidasAnio: number;
  prenyecesActivas: number;
}

function diasParaParto(fechaEsperada: string): number {
  const hoy = new Date();
  hoy.setHours(0, 0, 0, 0);
  const parto = new Date(fechaEsperada);
  parto.setHours(0, 0, 0, 0);
  return Math.round((parto.getTime() - hoy.getTime()) / (1000 * 60 * 60 * 24));
}

export function DashboardPage() {
  const { ganaderiaActual } = useGanaderiaStore();
  const { puedeEditar } = usePermisos();
  const [stats, setStats] = useState<Stats | null>(null);
  const [partosProximos, setPartosProximos] = useState<Prenez[]>([]);
  // Mismos avisos que se notifican por push (partos a 30/10/0 días, posibles celos…)
  const [todosAvisos, setAvisos] = useState<Aviso[]>([]);
  // Los partos de los próximos 10 días ya salen en su propio recuadro: no se repiten aquí
  const avisos = todosAvisos.filter((a) => !(a.tipo === "parto" && a.dias <= 10));
  const [nombrePorCrotal, setNombrePorCrotal] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);

  const anioActual = new Date().getFullYear();

  useEffect(() => {
    if (!ganaderiaActual) return;
    setLoading(true);
    setStats(null);
    const gid = ganaderiaActual.id;
    let cancelado = false; // evita pintar datos de otra ganadería si se cambia a mitad de carga

    // Cada cifra sale de los mismos datos que su página, para que siempre coincidan
    const cargarAvisos = () =>
      pushApi.avisos(gid).then((a) => { if (!cancelado) setAvisos(a); }).catch(() => {});
    setAvisos([]);
    cargarAvisos();

    const cargar = () => Promise.all([
      animalesApi.listar(gid),
      animalesApi.listarNacimientos(gid, anioActual),
      animalesApi.listarHistorial(gid),
      animalesApi.listarPrenyeces(gid),
    ])
      .then(([animales, nacimientos, historial, prenyeces]) => {
        if (cancelado) return;
        const salidas = historial.filter(
          (s: AnimalHistorial) => new Date(s.fecha_salida).getFullYear() === anioActual
        );
        const ventas = salidas.filter((s: AnimalHistorial) => s.motivo_salida === "venta");
        setStats({
          totalAnimales: animales.length,
          hembras: animales.filter((a: Animal) => a.sexo === "hembra").length,
          machos: animales.filter((a: Animal) => a.sexo === "macho").length,
          nacimientosAnio: nacimientos.length,
          ventasAnio: ventas.length,
          otrasSalidasAnio: salidas.length - ventas.length,
          prenyecesActivas: prenyeces.length,
        });
        const mapa: Record<string, string> = {};
        (animales as Animal[]).forEach((a) => { if (a.nombre) mapa[a.crotal] = a.nombre; });
        setNombrePorCrotal(mapa);
        const proximos = prenyeces.filter(
          (p: Prenez) => p.fecha_esperada_parto && diasParaParto(p.fecha_esperada_parto) <= 10
        );
        setPartosProximos(proximos);
      })
      .catch(() => { /* sin conexión: se mantiene lo que había */ })
      .finally(() => { if (!cancelado) setLoading(false); });

    cargar();

    // Al volver a la app se actualiza sin parpadeo: otro miembro puede haber registrado algo
    const alVolver = () => { if (document.visibilityState === "visible") { cargar(); cargarAvisos(); } };
    document.addEventListener("visibilitychange", alVolver);
    return () => {
      cancelado = true;
      document.removeEventListener("visibilitychange", alVolver);
    };
  }, [ganaderiaActual]);

  if (!ganaderiaActual) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-4 text-center">
        <IconoVaca className="h-16 w-16 text-primary" />
        <h2 className="text-2xl font-bold">Sin ganadería</h2>
        <p className="text-muted-foreground">Aún no tienes ninguna ganadería registrada.</p>
        <Button asChild size="lg" className="mt-2">
          <Link to="/ajustes">Crear ganadería</Link>
        </Button>
      </div>
    );
  }

  // Partos de los próximos 10 días + avisos de hoy, ordenados por urgencia
  type Pendiente = { clave: string; texto: string; etiqueta?: string; nivel: Nivel; url: string; Icono: typeof Bell; orden: number };
  const pendientes: Pendiente[] = [
    ...partosProximos.map((p): Pendiente => {
      const dias = diasParaParto(p.fecha_esperada_parto!);
      const nombre = nombrePorCrotal[p.crotal_madre] ?? p.crotal_madre;
      return {
        clave: `parto-${p.id}`, texto: `Parto de ${nombre}`, url: "/reproduccion", Icono: CalendarClock,
        nivel: dias <= 3 ? "urgente" : "atencion", orden: dias,
        etiqueta: dias < 0 ? `${Math.abs(dias)} ${Math.abs(dias) === 1 ? "día" : "días"} de retraso`
          : dias === 0 ? "hoy" : `en ${dias} ${dias === 1 ? "día" : "días"}`,
      };
    }),
    ...avisos.map((a): Pendiente => ({
      clave: a.clave, texto: a.mensaje, url: a.url, nivel: "info", orden: 100 + a.dias,
      Icono: a.tipo === "parto" ? CalendarClock : a.tipo === "fin_ciclo" ? RotateCcw : Dna,
    })),
  ].sort((a, b) => a.orden - b.orden);

  const statCards = stats ? [
    {
      label: "Animales en censo",
      value: stats.totalAnimales.toString(),
      sub: `${stats.hembras} hembras · ${stats.machos} machos`,
      icon: getEspecieConfig(ganaderiaActual.tipo).Icono,
      to: "/animales",
      accion: "Ver animales",
    },
    {
      label: `Nacimientos ${anioActual}`,
      value: stats.nacimientosAnio.toString(),
      sub: "este año",
      icon: IconoNacimiento,
      to: "/nacimientos",
      accion: puedeEditar ? "Registrar nacimiento" : "Ver nacimientos",
    },
    {
      label: "Preñeces activas",
      value: stats.prenyecesActivas.toString(),
      sub: "pendientes de parto",
      icon: Dna,
      to: "/reproduccion",
      accion: puedeEditar ? "Gestionar preñeces" : "Ver preñeces",
    },
    {
      label: `Bajas ${anioActual}`,
      value: (stats.ventasAnio + stats.otrasSalidasAnio).toString(),
      sub: stats.ventasAnio + stats.otrasSalidasAnio === 0
        ? "este año"
        : `${stats.ventasAnio} ${stats.ventasAnio === 1 ? "venta" : "ventas"} · ${stats.otrasSalidasAnio} por otros motivos`,
      icon: TrendingUp,
      to: "/bajas",
      accion: puedeEditar ? "Registrar baja" : "Ver bajas",
    },
  ] : [];

  return (
    <div className="flex h-full flex-col gap-6">
      {/* Cabecera */}
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">{ganaderiaActual.nombre}</h1>
        <p className="text-muted-foreground mt-1">Resumen general · {anioActual}</p>
      </div>

      {/* Hoy en tu ganadería: partos próximos y avisos en una sola lista, por urgencia */}
      {!loading && (
        <div className="rounded-xl border bg-card px-5 py-4 shadow-sm">
          <p className="flex items-center gap-2 text-sm font-semibold text-primary">
            <Bell className="h-4 w-4" /> Hoy en tu ganadería
          </p>
          {pendientes.length === 0 ? (
            <p className="mt-2 flex items-center gap-2 text-sm text-muted-foreground">
              <CheckCircle2 className="h-4 w-4 text-primary" /> Todo al día: no hay partos próximos ni avisos para hoy.
            </p>
          ) : (
            <ul className="mt-2 divide-y">
              {pendientes.map((p) => (
                <li key={p.clave}>
                  <Link to={p.url} className="group flex items-center gap-3 rounded-md py-2.5 text-sm hover:bg-muted/50">
                    <span className={cn("h-2.5 w-2.5 shrink-0 rounded-full", PUNTO[p.nivel])} aria-hidden="true" />
                    <p.Icono className="h-4 w-4 shrink-0 text-muted-foreground" />
                    <span className="min-w-0 flex-1">{p.texto}</span>
                    {p.etiqueta && <span className={cn("shrink-0 text-xs font-medium", ETIQUETA[p.nivel])}>{p.etiqueta}</span>}
                    <ArrowRight className="h-3.5 w-3.5 shrink-0 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100" />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-2 gap-5 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="rounded-xl border p-8 animate-pulse bg-muted/30">
              <div className="h-4 w-28 rounded bg-muted mb-6" />
              <div className="h-10 w-16 rounded bg-muted" />
            </div>
          ))}
        </div>
      ) : stats ? (
        <>
          {/* Tarjetas de estadísticas */}
          <div className="grid grid-cols-2 gap-5 lg:grid-cols-4">
            {statCards.map(({ label, value, sub, icon: Icon, to, accion }) => (
              <Link
                key={label}
                to={to}
                className="group flex flex-col justify-between rounded-xl border bg-card p-6 shadow-sm transition-all hover:border-primary/40 hover:shadow-md"
              >
                <div className="flex items-start justify-between gap-3">
                  <span className="text-sm font-medium text-muted-foreground leading-tight">{label}</span>
                  <div className="shrink-0 rounded-xl bg-secondary p-2.5 text-primary">
                    <Icon className="h-5 w-5" />
                  </div>
                </div>
                <div className="mt-4">
                  <div className="font-display text-4xl font-semibold leading-none tracking-tight text-primary tabular-nums">{value}</div>
                  <p className="text-xs text-muted-foreground mt-2">{sub}</p>
                </div>
                <div className="mt-4 flex items-center gap-1 text-xs font-medium text-muted-foreground group-hover:text-primary transition-colors">
                  {accion}
                  <ArrowRight className="h-3 w-3 group-hover:translate-x-1 transition-transform" />
                </div>
              </Link>
            ))}
          </div>

        </>
      ) : null}
    </div>
  );
}
