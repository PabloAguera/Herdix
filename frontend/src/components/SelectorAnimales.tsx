import { useMemo, useState } from "react";
import { Check, Search, X } from "lucide-react";
import type { Animal } from "@/types";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

/** Minúsculas y sin acentos, para que "lucia" encuentre "Lucía". */
const normalizar = (s: string) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

/** Selector de uno o varios animales del censo, con buscador por nombre o crotal. */
export function SelectorAnimales({
  animales, seleccion, onChange, disabled,
}: {
  animales: Animal[];
  /** Crotales seleccionados */
  seleccion: string[];
  onChange: (crotales: string[]) => void;
  disabled?: boolean;
}) {
  const [busqueda, setBusqueda] = useState("");

  // Primero los que tienen nombre, por orden alfabético
  const ordenados = useMemo(() => [...animales].sort((a, b) => {
    const na = a.nombre ?? "", nb = b.nombre ?? "";
    if (na && !nb) return -1;
    if (!na && nb) return 1;
    return na.localeCompare(nb) || a.crotal.localeCompare(b.crotal);
  }), [animales]);

  const q = normalizar(busqueda.trim());
  const visibles = q
    ? ordenados.filter((a) => normalizar(a.nombre ?? "").includes(q) || normalizar(a.crotal).includes(q))
    : ordenados;

  const elegidos = new Set(seleccion);
  const alternar = (crotal: string) =>
    onChange(elegidos.has(crotal) ? seleccion.filter((c) => c !== crotal) : [...seleccion, crotal]);

  const etiqueta = (crotal: string) => animales.find((a) => a.crotal === crotal)?.nombre || crotal;

  return (
    <div className="space-y-2">
      <div className="relative">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input className="pl-9" placeholder="Buscar por nombre o crotal…" aria-label="Buscar animal"
          value={busqueda} onChange={(e) => setBusqueda(e.target.value)} disabled={disabled} />
      </div>

      <div className="max-h-48 divide-y overflow-y-auto rounded-md border" role="group" aria-label="Animales del censo">
        {visibles.length === 0 ? (
          <p className="px-3 py-4 text-center text-sm text-muted-foreground">
            {q ? "Ningún animal coincide" : "No hay animales en el censo"}
          </p>
        ) : visibles.map((a) => {
          const marcado = elegidos.has(a.crotal);
          return (
            <button key={a.crotal} type="button" role="checkbox" aria-checked={marcado} disabled={disabled}
              onClick={() => alternar(a.crotal)}
              className={cn(
                "flex w-full items-center gap-3 px-3 py-2.5 text-left text-sm transition-colors",
                marcado ? "bg-primary/10" : "hover:bg-muted/50"
              )}>
              <span className={cn(
                "flex h-4 w-4 shrink-0 items-center justify-center rounded border",
                marcado ? "border-primary bg-primary text-primary-foreground" : "border-input"
              )}>
                {marcado && <Check className="h-3 w-3" />}
              </span>
              <span className="min-w-0 flex-1 truncate font-medium">
                {a.nombre ?? <span className="font-normal italic text-muted-foreground">Sin nombre</span>}
              </span>
              <span className="shrink-0 font-mono text-xs text-muted-foreground">{a.crotal}</span>
            </button>
          );
        })}
      </div>

      {seleccion.length > 0 && (
        <div className="space-y-1.5">
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold">
              {seleccion.length === 1 ? "1 animal seleccionado" : `${seleccion.length} animales seleccionados`}
            </span>
            <button type="button" className="text-muted-foreground hover:underline" disabled={disabled}
              onClick={() => onChange([])}>
              Quitar todos
            </button>
          </div>
          <div className="flex max-h-20 flex-wrap gap-1.5 overflow-y-auto">
            {seleccion.map((c) => (
              <button key={c} type="button" onClick={() => alternar(c)} disabled={disabled}
                aria-label={`Quitar ${etiqueta(c)}`}
                className="flex items-center gap-1 rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary hover:bg-primary/20">
                {etiqueta(c)}
                <X className="h-3 w-3" />
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
