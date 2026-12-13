import type { ComponentType, SVGProps } from "react";
import type { TipoGanaderia } from "@/types";
import { IconoCaballo, IconoNacimientoCaballo, IconoNacimientoVaca, IconoVaca } from "@/components/icons/IconosEspecies";

export interface EspecieConfig {
  label: string;
  /** Icono de línea de la especie (vaca o caballo) */
  Icono: ComponentType<SVGProps<SVGSVGElement>>;
  /** Icono de Nacimientos: el mismo animal con un «+» */
  IconoNacimiento: ComponentType<SVGProps<SVGSVGElement>>;
  gestacion_meses: number;
  /** Regex que valida la parte numérica del crotal (sin prefijo) */
  crotal_regex: RegExp;
  crotal_placeholder: string;
  crotal_hint: string;
  /** Etiquetas de rol específicas de la especie */
  rol_padre: string;
  rol_madre: string;
  /** Nomenclatura de cría */
  cria_singular: string;   // "ternero" | "potro"
  cria_plural: string;     // "terneros" | "potros"
  cria_fem_singular: string; // "ternera" | "potra"
  /** Etiqueta para padre externo en formularios */
  padre_ext_label: string; // "Toro externo" | "Semental externo"
  /** Razas del desplegable (se muestran en orden alfabético; al final va "Otra") */
  razas: string[];
  /** Ejemplo de nombre para un animal que no está en el censo */
  ejemplo_nombre_animal: string;
}

export const ESPECIE_CONFIG: Record<TipoGanaderia, EspecieConfig> = {
  bovino: {
    label: "Bovino",
    Icono: IconoVaca,
    IconoNacimiento: IconoNacimientoVaca,
    gestacion_meses: 9,
    crotal_regex: /^\d{2}(0[1-9]|1[0-9])\d{8}$/,
    crotal_placeholder: "120456789012",
    crotal_hint: "Formato ES: 12 dígitos — XX + CC.AA. (01-19) + 8 dígitos",
    rol_padre: "Toro",
    rol_madre: "Vaca",
    cria_singular: "ternero",
    cria_plural: "terneros",
    cria_fem_singular: "ternera",
    padre_ext_label: "Toro externo",
    razas: [
      "Angus",
      "Asturiana de las Montañas",
      "Asturiana de los Valles",
      "Avileña",
      "Charolesa",
      "Frisona",
      "Limusina",
      "Ratina",
      "Rubia Gallega",
    ],
    ejemplo_nombre_animal: "Ej: Ternero de Romera, Novillo 2022…",
  },
  equino: {
    label: "Equino",
    Icono: IconoCaballo,
    IconoNacimiento: IconoNacimientoCaballo,
    gestacion_meses: 11,
    crotal_regex: /^\d{15}$/,
    crotal_placeholder: "724000000000000",
    crotal_hint: "UELN: 15 dígitos — 3 país + 3 base de datos + 9 individual",
    rol_padre: "Semental",
    rol_madre: "Yegua",
    cria_singular: "potro",
    cria_plural: "potros",
    cria_fem_singular: "potra",
    padre_ext_label: "Semental externo",
    razas: [
      "Appaloosa",
      "Árabe",
      "Asturcón",
      "Cuarto de Milla",
      "Frisón",
      "Hispano-Árabe",
      "Hispano-Bretón",
      "Jaca Navarra",
      "Losino",
      "Mallorquín",
      "Marismeño",
      "Menorquín",
      "Percherón",
      "Pottoka",
      "Pura Raza Española",
      "Pura Raza Gallega",
      "Pura Sangre Inglés",
    ],
    ejemplo_nombre_animal: "Ej: Potro de Lucera, Potra 2022…",
  },
};

export function getEspecieConfig(tipo?: TipoGanaderia | null): EspecieConfig {
  return ESPECIE_CONFIG[tipo ?? "bovino"];
}
