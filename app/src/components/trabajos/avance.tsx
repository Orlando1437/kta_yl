import { Progress } from '@/components/ui/progress'
import { formatoDecimal } from '@/lib/formato'
import type { Trabajo } from '@/lib/tipos'

/** Barra de avance: "1.5 de 50 millar · 3 %". */
export function Avance({ trabajo }: { trabajo: Trabajo }) {
  const porcentaje = Math.min(Number(trabajo.porcentaje_avance), 100)
  return (
    <div className="space-y-1.5">
      <Progress value={porcentaje} className="h-2" aria-label="Avance del trabajo" />
      <p className="text-sm text-muted-foreground">
        {formatoDecimal(trabajo.avance)} de {formatoDecimal(trabajo.cantidad)} {trabajo.unidad.toLowerCase()}
        <span className="text-foreground"> · {formatoDecimal(trabajo.porcentaje_avance)} %</span>
      </p>
    </div>
  )
}
