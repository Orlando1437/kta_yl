import { formatoDecimal, formatoSoles } from '@/lib/formato'
import type { TrabajadorPago } from '@/lib/tipos'

/** Lo que se le paga a cada trabajador, con el detalle por trabajo. Se usa en la vista previa y en el detalle. */
export function PorTrabajador({ trabajadores }: { trabajadores: TrabajadorPago[] }) {
  return (
    <ul className="space-y-2">
      {trabajadores.map((t) => (
        <li key={t.id_trabajador} className="rounded-xl border bg-background p-4">
          <div className="flex items-baseline justify-between gap-3">
            <p className="font-medium">{t.trabajador}</p>
            <p className="text-lg font-semibold tabular-nums">{formatoSoles(t.monto)}</p>
          </div>
          <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
            {t.trabajos.map((l) => (
              <li key={l.id_trabajo_trabajador} className="flex justify-between gap-3">
                <span className="min-w-0">
                  {l.trabajo}: {formatoDecimal(l.cantidad_en_unidad)} {l.unidad.toLowerCase()} × {formatoSoles(l.precio)}
                </span>
                <span className="shrink-0 tabular-nums">{formatoSoles(l.monto)}</span>
              </li>
            ))}
          </ul>
        </li>
      ))}
    </ul>
  )
}
