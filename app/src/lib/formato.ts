/** Formatos para Peru: soles, numeros y fechas. Las fechas del negocio llegan como "AAAA-MM-DD". */

const soles = new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' })
const entero = new Intl.NumberFormat('es-PE', { maximumFractionDigits: 0 })
const decimal = new Intl.NumberFormat('es-PE', { maximumFractionDigits: 2 })

export function formatoSoles(valor: string | number) {
  return soles.format(Number(valor))
}

export function formatoEntero(valor: string | number) {
  return entero.format(Number(valor))
}

export function formatoDecimal(valor: string | number) {
  return decimal.format(Number(valor))
}

/** "AAAA-MM-DD" como fecha local (sin que la zona horaria la corra un dia). */
export function aFecha(iso: string) {
  const [a, m, d] = iso.slice(0, 10).split('-').map(Number)
  return new Date(a, m - 1, d)
}

export function aIso(fecha: Date) {
  const m = String(fecha.getMonth() + 1).padStart(2, '0')
  const d = String(fecha.getDate()).padStart(2, '0')
  return `${fecha.getFullYear()}-${m}-${d}`
}

export function hoyIso() {
  return aIso(new Date())
}

export function sumarDias(iso: string, dias: number) {
  const f = aFecha(iso)
  f.setDate(f.getDate() + dias)
  return aIso(f)
}

/** "lun 20 oct" */
export function formatoFechaCorta(iso: string) {
  return aFecha(iso)
    .toLocaleDateString('es-PE', { weekday: 'short', day: 'numeric', month: 'short' })
    .replaceAll('.', '')
}

/** "20 oct 2026" */
export function formatoFecha(iso: string) {
  return aFecha(iso)
    .toLocaleDateString('es-PE', { day: 'numeric', month: 'short', year: 'numeric' })
    .replaceAll('.', '')
}

/** "20 oct 2026, 8:15 a. m." para fechas con hora (auditoria, accesos). */
export function formatoFechaHora(iso: string) {
  const f = new Date(iso)
  // Los puntos se quitan solo del mes ("oct."), no de la hora ("a. m.").
  const fecha = f.toLocaleDateString('es-PE', { day: 'numeric', month: 'short', year: 'numeric' }).replaceAll('.', '')
  const hora = f.toLocaleTimeString('es-PE', { hour: 'numeric', minute: '2-digit' })
  return `${fecha}, ${hora}`
}

/** "Hoy", "Ayer" o la fecha corta. */
export function formatoDiaRelativo(iso: string) {
  const hoy = hoyIso()
  if (iso === hoy) return 'Hoy'
  if (iso === sumarDias(hoy, -1)) return 'Ayer'
  return formatoFechaCorta(iso)
}

/** "1 500 piezas = 1.5 MILLAR" -> texto corto de la cantidad en la unidad del trabajo. */
export function enUnidad(piezas: number, equivalencia: number, unidad: string) {
  if (equivalencia === 1) return `${formatoEntero(piezas)} ${unidad === 'UNIDAD' ? 'unid.' : unidad.toLowerCase()}`
  return `${formatoDecimal(piezas / equivalencia)} ${unidad.toLowerCase()}`
}

/** Lo que vale una cantidad de piezas: piezas / equivalencia x precio (igual que el backend). */
export function montoPiezas(piezas: number, precio: string | number, equivalencia: number) {
  return Math.round((piezas * Number(precio) * 100) / equivalencia) / 100
}
