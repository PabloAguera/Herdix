import { useEffect, useState } from "react";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { getEspecieConfig } from "@/lib/especieConfig";
import { normalizarRaza } from "@/lib/utils";
import type { TipoGanaderia } from "@/types";

const SIN_INDICAR = "__sin_indicar__";
const OTRA = "__otra__";

interface RazaSelectProps {
  /** Texto de la raza (lo que se guarda); "" si no se indica */
  value: string;
  onChange: (raza: string) => void;
  tipo?: TipoGanaderia | null;
  id?: string;
}

/**
 * Desplegable con las razas de la especie en orden alfabético y, al final, "Otra",
 * que deja escribir la raza a mano (un cruce o una raza que no está en la lista).
 * Las razas se comparan normalizadas para reconocer valores guardados con otra
 * capitalización (p. ej. "Asturiana de los valles").
 */
export function RazaSelect({ value, onChange, tipo, id }: RazaSelectProps) {
  const razas = [...getEspecieConfig(tipo).razas].sort((a, b) => a.localeCompare(b, "es"));
  const deLaLista = (v: string) => razas.find((r) => normalizarRaza(r) === normalizarRaza(v));

  const [otra, setOtra] = useState(() => value.trim() !== "" && !deLaLista(value));

  // Si el valor cambia desde fuera (p. ej. al editar), ajusta el modo
  useEffect(() => {
    if (deLaLista(value)) setOtra(false);
    else if (value.trim() !== "") setOtra(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value, tipo]);

  const seleccion = otra ? OTRA : deLaLista(value) ?? SIN_INDICAR;

  const elegir = (v: string) => {
    if (v === OTRA) {
      setOtra(true);
      if (deLaLista(value)) onChange("");
    } else {
      setOtra(false);
      onChange(v === SIN_INDICAR ? "" : v);
    }
  };

  return (
    <div className="space-y-1.5">
      <Select value={seleccion} onValueChange={elegir}>
        <SelectTrigger id={id}>
          <SelectValue placeholder="Elige una raza" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={SIN_INDICAR} className="text-muted-foreground">Sin indicar</SelectItem>
          {razas.map((r) => (
            <SelectItem key={r} value={r}>{r}</SelectItem>
          ))}
          <SelectItem value={OTRA}>Otra…</SelectItem>
        </SelectContent>
      </Select>
      {otra && (
        <Input
          placeholder="Escribe la raza o el cruce"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          autoFocus={value === ""}
        />
      )}
    </div>
  );
}
