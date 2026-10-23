import { z } from 'zod'

/** Campo de dinero o cantidad escrito a mano: acepta "250", "0.5" o "0,5" (max 2 decimales). */
export function campoMonto(nombre: string, { positivo = false } = {}) {
  return z
    .string()
    .trim()
    .transform((v) => v.replace(',', '.'))
    .refine((v) => /^\d+(\.\d{1,2})?$/.test(v), `Escribe ${nombre} (ej. 250 o 0.50)`)
    .refine((v) => !positivo || Number(v) > 0, `${nombre[0].toUpperCase()}${nombre.slice(1)} debe ser mayor que 0`)
}
