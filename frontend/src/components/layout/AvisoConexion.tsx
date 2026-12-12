import { RefreshCw, Wifi, WifiOff, X } from "lucide-react";
import { useConexionStore } from "@/stores/conexionStore";
import { Button } from "@/components/ui/button";

const fechaHora = (ms: number) => {
  const d = new Date(ms);
  return `${d.toLocaleDateString("es-ES")} a las ${d.toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" })}`;
};

/** Aviso del modo sin conexión (y de cuando vuelve la conexión) */
export function AvisoConexion() {
  const { sinConexion, recuperada, datosDe, ocultarRecuperada } = useConexionStore();

  if (sinConexion) {
    return (
      <div role="status" className="mb-4 flex items-start gap-3 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
        <WifiOff className="mt-0.5 h-4 w-4 shrink-0" />
        <p>
          <span className="font-semibold">Sin conexión.</span>{" "}
          Estás viendo los datos guardados en este dispositivo
          {datosDe ? ` (del ${fechaHora(datosDe)})` : ""}. Puedes consultarlos, pero no registrar
          ni modificar nada hasta que vuelva la conexión.
        </p>
      </div>
    );
  }

  if (recuperada) {
    return (
      <div role="status" className="mb-4 flex flex-wrap items-center gap-3 rounded-lg border border-green-300 bg-green-50 px-4 py-2.5 text-sm text-green-900">
        <Wifi className="h-4 w-4 shrink-0" />
        <p className="flex-1">Vuelves a tener conexión.</p>
        <Button size="sm" variant="outline" className="border-green-300 bg-white" onClick={() => window.location.reload()}>
          <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
          Actualizar datos
        </Button>
        <Button size="icon" variant="ghost" className="h-7 w-7" aria-label="Cerrar aviso" onClick={ocultarRecuperada}>
          <X className="h-4 w-4" />
        </Button>
      </div>
    );
  }
  return null;
}
