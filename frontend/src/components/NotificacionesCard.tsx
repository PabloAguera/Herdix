import { useEffect, useState } from "react";
import { Bell, BellOff, Loader2, Send } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useToast } from "@/hooks/use-toast";
import { mensajeError } from "@/lib/errores";
import { useConexionStore } from "@/stores/conexionStore";
import { pushApi } from "@/api/push";
import {
  activarNotificaciones, appInstalada, desactivarNotificaciones, esIOS, pushSoportado, suscripcionActual,
} from "@/lib/push";

type Estado = "cargando" | "instalar-ios" | "no-soportado" | "sin-sw" | "bloqueadas" | "activas" | "inactivas";

/** Activar o desactivar los avisos push (partos, celos) en este dispositivo */
export function NotificacionesCard() {
  const [estado, setEstado] = useState<Estado>("cargando");
  const [ocupado, setOcupado] = useState(false);
  const sinConexion = useConexionStore((s) => s.sinConexion);
  const { toast } = useToast();

  const comprobar = async () => {
    if (!pushSoportado()) return setEstado(esIOS() && !appInstalada() ? "instalar-ios" : "no-soportado");
    if (!(await navigator.serviceWorker.getRegistration())) return setEstado("sin-sw");
    if (Notification.permission === "denied") return setEstado("bloqueadas");
    setEstado((await suscripcionActual()) ? "activas" : "inactivas");
  };
  useEffect(() => { comprobar().catch(() => setEstado("no-soportado")); }, []);

  const accion = async (fn: () => Promise<void>) => {
    setOcupado(true);
    try { await fn(); } catch (err) {
      toast({ variant: "destructive", title: "No se pudo completar", description: mensajeError(err) });
    } finally {
      setOcupado(false);
      comprobar().catch(() => {});
    }
  };

  const activar = () => accion(async () => {
    const permiso = await activarNotificaciones();
    if (permiso === "granted") toast({ title: "Notificaciones activadas en este dispositivo" });
  });
  const desactivar = () => accion(async () => {
    await desactivarNotificaciones();
    toast({ title: "Notificaciones desactivadas en este dispositivo" });
  });
  const probar = () => accion(async () => {
    await pushApi.prueba();
    toast({ title: "Notificación de prueba enviada", description: "Debería llegarte en unos segundos." });
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <Bell className="h-4 w-4" /> Notificaciones
        </CardTitle>
        <CardDescription>
          Avisos en este móvil u ordenador de los partos previstos (a 30, 10 y 0 días) y de los posibles
          celos de todas tus ganaderías, seas administrador, colaborador o de solo lectura. Se activan por separado en cada dispositivo.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {estado === "cargando" && <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />}
        {estado === "instalar-ios" && (
          <p className="text-muted-foreground">
            En iPhone y iPad las notificaciones solo funcionan con la app instalada: en Safari pulsa
            <strong> Compartir → Añadir a pantalla de inicio</strong>, abre Herdix desde ese icono y vuelve aquí.
          </p>
        )}
        {estado === "no-soportado" && (
          <p className="text-muted-foreground">Este navegador no admite notificaciones. Prueba con Chrome, Edge, Firefox o Safari actualizados.</p>
        )}
        {estado === "sin-sw" && (
          <p className="text-muted-foreground">Las notificaciones solo están disponibles en la app publicada, no en desarrollo.</p>
        )}
        {estado === "bloqueadas" && (
          <p className="text-muted-foreground">
            Has bloqueado las notificaciones de Herdix en este navegador. Para recibirlas, permítelas en los
            ajustes del navegador (icono del candado junto a la dirección) o del móvil, y recarga la página.
          </p>
        )}
        {estado === "inactivas" && (
          <Button onClick={activar} disabled={ocupado || sinConexion}>
            {ocupado ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Bell className="mr-2 h-4 w-4" />}
            Activar en este dispositivo
          </Button>
        )}
        {estado === "activas" && (
          <>
            <p className="font-medium text-green-700">Activadas en este dispositivo.</p>
            <div className="flex flex-wrap gap-2">
              <Button variant="outline" onClick={probar} disabled={ocupado || sinConexion}>
                <Send className="mr-2 h-4 w-4" /> Enviar una prueba
              </Button>
              <Button variant="ghost" onClick={desactivar} disabled={ocupado || sinConexion}>
                <BellOff className="mr-2 h-4 w-4" /> Desactivar
              </Button>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}
