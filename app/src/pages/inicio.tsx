import { Link, useNavigate } from 'react-router'
import { ArrowRight, ClipboardList, Wallet } from 'lucide-react'
import { Cargando, ErrorCarga, Fila, Vacio } from '@/components/comun/lista'
import { Avance } from '@/components/trabajos/avance'
import { Button } from '@/components/ui/button'
import { useConsulta } from '@/lib/consultas'
import { formatoEntero, formatoFechaCorta, formatoSoles } from '@/lib/formato'
import { useSesion } from '@/lib/sesion'
import type { Resumen } from '@/lib/tipos'

function saludo() {
  const hora = new Date().getHours()
  return hora < 12 ? 'Buenos días' : hora < 19 ? 'Buenas tardes' : 'Buenas noches'
}

export function PaginaInicio() {
  const { usuario } = useSesion()
  const navigate = useNavigate()
  const resumen = useConsulta<Resumen>('/api/inicio')

  if (resumen.isPending) return <Cargando filas={3} />
  if (resumen.isError) return <ErrorCarga error={resumen.error} reintentar={() => void resumen.refetch()} />
  const r = resumen.data

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <p className="text-lg font-semibold">
        {saludo()}, {usuario?.nombre}
      </p>

      <div className="grid gap-3 sm:grid-cols-2">
        <Link
          to="/jornada"
          className="group flex flex-col gap-1 rounded-xl border bg-background p-4 transition-[background-color,transform] duration-150 hover:bg-muted/60 active:scale-[0.99]"
        >
          <span className="flex items-center gap-2 text-sm text-muted-foreground">
            <ClipboardList className="size-4" /> Hoy
          </span>
          <span className="text-2xl font-semibold tabular-nums">{formatoEntero(r.hoy.piezas)} piezas</span>
          <span className="text-sm text-muted-foreground">
            {r.hoy.trabajadores > 0 ? `${r.hoy.trabajadores} trabajador(es) anotados` : 'Todavía no se anotó la jornada'}
          </span>
          <span className="mt-1 flex items-center gap-1 text-sm font-medium text-primary">
            Anotar jornada <ArrowRight className="size-4" />
          </span>
        </Link>

        <Link
          to="/pagos"
          className="group flex flex-col gap-1 rounded-xl border bg-background p-4 transition-[background-color,transform] duration-150 hover:bg-muted/60 active:scale-[0.99]"
        >
          <span className="flex items-center gap-2 text-sm text-muted-foreground">
            <Wallet className="size-4" /> Por pagar a los trabajadores
          </span>
          <span className="text-2xl font-semibold tabular-nums">{formatoSoles(r.por_pagar.monto)}</span>
          <span className="text-sm text-muted-foreground">
            {r.por_pagar.desde
              ? `${r.por_pagar.jornadas} jornada(s) desde el ${formatoFechaCorta(r.por_pagar.desde)}`
              : 'Todo está pagado'}
          </span>
          <span className="mt-1 flex items-center gap-1 text-sm font-medium text-primary">
            Ir a pagos <ArrowRight className="size-4" />
          </span>
        </Link>
      </div>

      <section className="space-y-2">
        <div className="flex min-h-11 items-center justify-between">
          <h2 className="font-semibold">Trabajos activos ({r.trabajos_activos})</h2>
          <Button asChild variant="ghost" className="h-11">
            <Link to="/trabajos">Ver todos</Link>
          </Button>
        </div>
        {r.trabajos.length === 0 ? (
          <Vacio
            titulo="No hay trabajos activos"
            detalle="Crea un trabajo cuando un cliente te mande algo para hacer."
            accion={
              <Button asChild className="h-11">
                <Link to="/trabajos">Ir a Trabajos</Link>
              </Button>
            }
          />
        ) : (
          <ul className="space-y-2">
            {r.trabajos.map((t) => (
              <li key={t.id}>
                <Fila onClick={() => navigate(`/trabajos/${t.id}`)} className="flex-col items-stretch gap-3">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{t.nombre}</p>
                    <p className="truncate text-sm text-muted-foreground">{t.cliente}</p>
                  </div>
                  <Avance trabajo={t} />
                </Fila>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
