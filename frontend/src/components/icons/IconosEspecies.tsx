import type { SVGProps } from "react";

/**
 * Iconos de las especies, para el menú, las listas y las tarjetas (toman el color del texto):
 * - Vaca: Phosphor Icons, peso "regular" (https://phosphoricons.com, licencia MIT, © 2023 Phosphor Icons).
 * - Caballo: Tabler Icons, "horse" (https://tabler.io/icons, licencia MIT, © 2020-2024 Paweł Kuna).
 * Las variantes "Nacimiento" son el mismo animal más pequeño con un «+» abajo a la derecha,
 * como los iconos *-plus de lucide. Sustituyen al filete, a los emojis 🐄🐴 y al bebé.
 */
type Props = SVGProps<SVGSVGElement>;

const VACA =
  "M104,192a8,8,0,0,1-8,8H80a8,8,0,0,1,0-16H96A8,8,0,0,1,104,192Zm72-8H160a8,8,0,0,0,0,16h16a8,8,0,0,0,0-16Zm-76-48a12,12,0,1,0-12-12A12,12,0,0,0,100,136Zm56,0a12,12,0,1,0-12-12A12,12,0,0,0,156,136Zm88.39-13.88A16,16,0,0,1,232,128H200v32a40,40,0,0,1-24,72H80a40,40,0,0,1-24-72V128H24A16,16,0,0,1,8.31,109,56.13,56.13,0,0,1,63.22,64h1.64A55.83,55.83,0,0,1,48,24a8,8,0,0,1,16,0,40,40,0,0,0,40,40h48a40,40,0,0,0,40-40,8,8,0,0,1,16,0,55.83,55.83,0,0,1-16.86,40h1.64a56.13,56.13,0,0,1,54.91,45A15.82,15.82,0,0,1,244.39,122.12ZM72,152.8a40.57,40.57,0,0,1,8-.8h96a40.57,40.57,0,0,1,8,.8V104a24,24,0,0,0-24-24H96a24,24,0,0,0-24,24ZM56,112v-8a39.81,39.81,0,0,1,8-24h-.8A40.09,40.09,0,0,0,24,112Zm144,80a24,24,0,0,0-24-24H80a24,24,0,0,0,0,48h96A24,24,0,0,0,200,192Zm32-80a40.08,40.08,0,0,0-39.2-32H192a39.81,39.81,0,0,1,8,24v8Z";

const CABALLO = "M7 10l-.85 8.507a1.357 1.357 0 0 0 1.35 1.493h.146a2 2 0 0 0 1.857 -1.257l.994 -2.486a2 2 0 0 1 1.857 -1.257h1.292a2 2 0 0 1 1.857 1.257l.994 2.486a2 2 0 0 0 1.857 1.257h.146a1.37 1.37 0 0 0 1.364 -1.494l-.864 -9.506h-8c0 -3 -3 -5 -6 -5l-3 6l2 2l3 -2";
const CABALLO_COLA = "M22 14v-2a3 3 0 0 0 -3 -3";

// La vaca es un icono relleno (viewBox 256): se ignora strokeWidth si alguien lo pasa
export function IconoVaca({ strokeWidth: _sw, ...props }: Props) {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" width={24} height={24} viewBox="0 0 256 256" fill="currentColor" aria-hidden="true" {...props}>
      <path d={VACA} />
    </svg>
  );
}

function SvgTrazo({ children, strokeWidth = 2, ...props }: Props & { children: React.ReactNode }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={24}
      height={24}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...props}
    >
      {children}
    </svg>
  );
}

export function IconoCaballo(props: Props) {
  return (
    <SvgTrazo {...props}>
      <path d={CABALLO} />
      <path d={CABALLO_COLA} />
    </SvgTrazo>
  );
}

export function IconoNacimientoVaca({ strokeWidth: _sw, ...props }: Props) {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" width={24} height={24} viewBox="0 0 256 256" fill="currentColor" aria-hidden="true" {...props}>
      <path d={VACA} transform="scale(0.78)" />
      <path d="M213 168v80M173 208h80" fill="none" stroke="currentColor" strokeWidth={21} strokeLinecap="round" />
    </svg>
  );
}

export function IconoNacimientoCaballo(props: Props) {
  return (
    <SvgTrazo {...props}>
      {/* caballo al 78 % con el trazo compensado para que siga midiendo 2 px */}
      <g transform="translate(0 -1) scale(0.78)" strokeWidth={2.56}>
        <path d={CABALLO} />
        <path d={CABALLO_COLA} />
      </g>
      <path d="M20 16v6M17 19h6" />
    </SvgTrazo>
  );
}
