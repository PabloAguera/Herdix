import type { SVGProps } from "react";
import { getEspecieConfig } from "@/lib/especieConfig";
import { useGanaderiaStore } from "@/stores/ganaderiaStore";

/** Icono de Nacimientos: el animal de la especie de la ganadería actual con un «+» */
export function IconoNacimiento(props: SVGProps<SVGSVGElement>) {
  const tipo = useGanaderiaStore((s) => s.ganaderiaActual?.tipo);
  const Icono = getEspecieConfig(tipo).IconoNacimiento;
  return <Icono {...props} />;
}
