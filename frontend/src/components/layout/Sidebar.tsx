import { useEffect, useState, type ComponentType } from "react";
import { NavLink } from "react-router-dom";
import {
  LayoutDashboard, TrendingUp, ShoppingCart, Settings, Dna, Bot, Wallet, Syringe, X,
  PanelLeftClose, PanelLeftOpen, CalendarDays,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { IconoVaca } from "@/components/icons/IconosEspecies";
import { getEspecieConfig } from "@/lib/especieConfig";
import { useGanaderiaStore } from "@/stores/ganaderiaStore";
import { Separator } from "@/components/ui/separator";
import { IconoNacimiento } from "@/components/icons/IconoNacimiento";

// `separado`: deja un pequeño hueco encima (Ajustes va aparte del resto)
// El icono de Animales se sustituye por el de la especie de la ganadería (vaca o caballo)
const navItems: { to: string; label: string; icon: ComponentType<{ className?: string }>; separado?: boolean }[] = [
  { to: "/dashboard", label: "Inicio", icon: LayoutDashboard },
  { to: "/animales", label: "Animales", icon: IconoVaca },
  { to: "/reproduccion", label: "Reproducción", icon: Dna },
  { to: "/nacimientos", label: "Nacimientos", icon: IconoNacimiento },
  { to: "/vacunacion", label: "Vacunación", icon: Syringe },
  { to: "/bajas", label: "Bajas", icon: TrendingUp },
  { to: "/gastos", label: "Gastos", icon: Wallet },
  { to: "/compras", label: "Compras", icon: ShoppingCart },
  { to: "/calendario", label: "Calendario", icon: CalendarDays },
  { to: "/agente", label: "Asistente IA", icon: Bot },
  { to: "/ajustes", label: "Ajustes", icon: Settings, separado: true },
];

const CLAVE_PLEGADO = "herdly-menu-plegado";

/**
 * Menú plegado (solo iconos) en pantallas medianas y grandes. Se recuerda en el
 * navegador; la primera vez sale plegado si la pantalla es muy baja (móvil en horizontal).
 */
function useMenuPlegado() {
  const [plegado, setPlegado] = useState(() => {
    try {
      const guardado = localStorage.getItem(CLAVE_PLEGADO);
      if (guardado !== null) return guardado === "1";
    } catch { /* sin almacenamiento */ }
    return window.innerHeight < 500;
  });
  useEffect(() => {
    try { localStorage.setItem(CLAVE_PLEGADO, plegado ? "1" : "0"); } catch { /* sin almacenamiento */ }
  }, [plegado]);
  return [plegado, setPlegado] as const;
}

interface SidebarProps {
  /** En móvil, controla si el panel está desplegado. Se ignora en escritorio (siempre visible). */
  open?: boolean;
  /** Se llama al cerrar el panel en móvil (fondo, X, o al navegar). */
  onClose?: () => void;
}

export function Sidebar({ open = false, onClose }: SidebarProps) {
  const { ganaderiaActual, ganaderias, seleccionarGanaderia } = useGanaderiaStore();
  const [plegadoGuardado, setPlegado] = useMenuPlegado();
  // El panel desplegable del móvil en vertical siempre va completo
  const plegado = plegadoGuardado && !open;

  // Textos que se ocultan con el menú plegado (solo en md+, donde existe esa opción)
  const texto = plegado ? "md:hidden" : "";

  return (
    <>
      {/* Fondo oscuro tras el panel en móvil */}
      {open && (
        <div
          className="fixed inset-0 z-40 bg-black/40 md:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={cn(
          // dvh: la altura visible real en el móvil (100vh incluye la barra del navegador y corta el final)
          "fixed inset-y-0 left-0 z-50 flex h-dvh w-64 shrink-0 flex-col overflow-y-auto border-r bg-[#F3EFE4] transition-[transform,width] duration-300 ease-in-out",
          "md:static md:z-auto md:translate-x-0",
          plegado && "md:w-16",
          open ? "translate-x-0" : "-translate-x-full"
        )}
      >
        {/* Logo y botones de cerrar / plegar */}
        <div className={cn("relative flex shrink-0 items-center justify-center px-4", plegado ? "md:h-14 md:px-2" : "h-24", "max-md:h-16")}>
          <img src="/logo.png" alt="Herdix"
            className={cn("h-20 w-auto object-contain max-md:h-12", plegado && "md:hidden")} />
          {/* Con el menú plegado: solo el emblema, sin el nombre */}
          {plegado && <img src="/emblema.png" alt="Herdix" className="hidden h-9 w-auto object-contain md:block" />}
          <button
            onClick={onClose}
            aria-label="Cerrar menú"
            className="absolute right-3 top-3 rounded-lg p-1.5 text-muted-foreground hover:bg-accent hover:text-accent-foreground md:hidden"
          >
            <X className="h-5 w-5" />
          </button>
          <button
            onClick={() => setPlegado(!plegado)}
            aria-label={plegado ? "Mostrar el menú completo" : "Plegar el menú"}
            title={plegado ? "Mostrar el menú completo" : "Plegar el menú"}
            className={cn(
              "hidden rounded-lg p-1.5 text-muted-foreground hover:bg-accent hover:text-accent-foreground md:block",
              !plegado && "absolute right-2 top-2"
            )}
          >
            {plegado ? <PanelLeftOpen className="h-5 w-5" /> : <PanelLeftClose className="h-5 w-5" />}
          </button>
        </div>

        <Separator />

        {/* Selector de ganadería */}
        <div className={cn("shrink-0 px-4 py-4 max-md:py-3", plegado && "md:px-2 md:py-3")}>
          <p className={cn("mb-2 px-1 text-xs font-semibold uppercase tracking-wider text-muted-foreground", texto)}>
            Ganadería
          </p>
          <div className="space-y-1">
            {ganaderias.map((g) => (
              <button
                key={g.id}
                title={g.nombre}
                onClick={() => {
                  seleccionarGanaderia(g);
                  onClose?.();
                }}
                className={cn(
                  "flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm font-medium transition-colors",
                  plegado && "md:justify-center md:px-0",
                  ganaderiaActual?.id === g.id
                    ? "bg-primary text-primary-foreground"
                    : "hover:bg-accent hover:text-accent-foreground"
                )}
              >
                {(() => { const I = getEspecieConfig(g.tipo).Icono; return <I className="h-4 w-4 shrink-0" />; })()}
                <span className={cn("truncate", texto)}>{g.nombre}</span>
              </button>
            ))}
          </div>
        </div>

        <Separator />

        {/* Navegación (Ajustes incluido, justo después del resto: en el móvil siempre queda a la vista) */}
        <nav className={cn("px-4 py-4 max-md:py-3", plegado && "md:px-2")}>
          <p className={cn("mb-2 px-1 text-xs font-semibold uppercase tracking-wider text-muted-foreground", texto)}>
            Gestión
          </p>
          <ul className="space-y-1">
            {navItems.map(({ to, label, icon, separado }) => {
              const Icon = to === "/animales" ? getEspecieConfig(ganaderiaActual?.tipo).Icono : icon;
              return (
              <li key={to} className={cn(separado && "mt-4 border-t pt-3")}>
                <NavLink
                  to={to}
                  onClick={onClose}
                  title={plegado ? label : undefined}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors max-md:py-2",
                      plegado && "md:justify-center md:px-0",
                      isActive
                        ? "bg-accent text-accent-foreground"
                        : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                    )
                  }
                >
                  <Icon className="h-5 w-5 shrink-0" />
                  <span className={texto}>{label}</span>
                </NavLink>
              </li>
              );
            })}
          </ul>
        </nav>
      </aside>
    </>
  );
}
