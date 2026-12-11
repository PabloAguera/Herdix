import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/button";

/** Filas por página en todas las tablas de la app */
export const FILAS_POR_PAGINA = 25;

/**
 * Página actual de una tabla. Vuelve a la primera cuando cambia algo de `reinicio`
 * (año, filtros, búsqueda, orden…), para no quedarse en una página que ya no existe.
 */
export function usePagina(reinicio: unknown[]) {
  const [pagina, setPagina] = useState(1);
  useEffect(() => setPagina(1), reinicio); // eslint-disable-line react-hooks/exhaustive-deps
  return [pagina, setPagina] as const;
}

export interface Paginado<T> {
  visibles: T[];
  pagina: number;
  totalPaginas: number;
  total: number;
}

/** Filas de la página pedida (si al borrar se queda vacía, devuelve la última que haya). */
export function paginar<T>(items: T[], pagina: number): Paginado<T> {
  const totalPaginas = Math.max(1, Math.ceil(items.length / FILAS_POR_PAGINA));
  const actual = Math.min(Math.max(pagina, 1), totalPaginas);
  const inicio = (actual - 1) * FILAS_POR_PAGINA;
  return { visibles: items.slice(inicio, inicio + FILAS_POR_PAGINA), pagina: actual, totalPaginas, total: items.length };
}

/** Controles de página. No se muestra si todo cabe en una página. */
export function Paginacion({ pagina, totalPaginas, total, onCambiar }: Omit<Paginado<unknown>, "visibles"> & {
  onCambiar: (pagina: number) => void;
}) {
  if (totalPaginas <= 1) return null;
  const desde = (pagina - 1) * FILAS_POR_PAGINA + 1;
  const hasta = Math.min(pagina * FILAS_POR_PAGINA, total);

  const ir = (p: number) => {
    onCambiar(p);
    // El scroll de la app está en <main>: sube al principio para ver la página nueva desde arriba
    document.querySelector("main")?.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <nav className="flex items-center justify-between gap-3 pt-1" aria-label="Paginación">
      <p className="text-sm text-muted-foreground">
        {desde}–{hasta} de {total}
      </p>
      <div className="flex items-center gap-2">
        <Button variant="outline" size="sm" onClick={() => ir(pagina - 1)} disabled={pagina === 1}
          aria-label="Página anterior">
          <ChevronLeft className="h-4 w-4" />
          <span className="hidden sm:inline">Anterior</span>
        </Button>
        <span className="whitespace-nowrap text-sm font-medium">
          {pagina} / {totalPaginas}
        </span>
        <Button variant="outline" size="sm" onClick={() => ir(pagina + 1)} disabled={pagina === totalPaginas}
          aria-label="Página siguiente">
          <span className="hidden sm:inline">Siguiente</span>
          <ChevronRight className="h-4 w-4" />
        </Button>
      </div>
    </nav>
  );
}
