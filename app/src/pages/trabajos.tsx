import { useState } from 'react'
import { useNavigate } from 'react-router'
import { Plus } from 'lucide-react'
import { EstadoBadge } from '@/components/comun/estado'
import {
  Buscador,
  Cargando,
  EncabezadoLista,
  ErrorCarga,
  Fila,
  Filtro,
  MasResultados,
  Vacio,
} from '@/components/comun/lista'
import { Panel } from '@/components/comun/panel'
import { Avance } from '@/components/trabajos/avance'
import { FormularioTrabajo } from '@/components/trabajos/formulario-trabajo'
import { Button } from '@/components/ui/button'
import { useConsulta } from '@/lib/consultas'
import { formatoSoles } from '@/lib/formato'
import type { EstadoActivo, Pagina, Trabajo } from '@/lib/tipos'

type FiltroEstado = EstadoActivo | 'TODOS'

const FILTROS: { valor: FiltroEstado; texto: string }[] = [
  { valor: 'ACTIVO', texto: 'Activos' },
  { valor: 'INACTIVO', texto: 'Terminados' },
  { valor: 'TODOS', texto: 'Todos' },
]

export function PaginaTrabajos() {
  const navigate = useNavigate()
  const [busqueda, setBusqueda] = useState('')
  const [estado, setEstado] = useState<FiltroEstado>('ACTIVO')
  const [creando, setCreando] = useState(false)

  const consulta = useConsulta<Pagina<Trabajo>>('/api/trabajos', {
    search: busqueda,
    estado: estado === 'TODOS' ? undefined : estado,
    limit: 200,
  })
  const trabajos = consulta.data?.items ?? []

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <EncabezadoLista
        resumen={consulta.data && `${consulta.data.total} trabajo(s)`}
        accion={
          <Button className="h-11" onClick={() => setCreando(true)}>
            <Plus /> Nuevo trabajo
          </Button>
        }
      />
      <Buscador valor={busqueda} alCambiar={setBusqueda} placeholder="Buscar por trabajo o cliente" />
      <Filtro opciones={FILTROS} valor={estado} alCambiar={setEstado} />

      {consulta.isPending ? (
        <Cargando />
      ) : consulta.isError ? (
        <ErrorCarga error={consulta.error} reintentar={() => void consulta.refetch()} />
      ) : trabajos.length === 0 ? (
        <Vacio
          titulo={busqueda ? 'No se encontraron trabajos' : estado === 'ACTIVO' ? 'No hay trabajos activos' : 'No hay trabajos'}
          detalle="Un trabajo es lo que un cliente manda a hacer: armado de cajas, colocado de asas…"
          accion={
            !busqueda && (
              <Button className="h-11" onClick={() => setCreando(true)}>
                <Plus /> Nuevo trabajo
              </Button>
            )
          }
        />
      ) : (
        <ul className="space-y-2">
          {trabajos.map((t) => (
            <li key={t.id}>
              <Fila onClick={() => navigate(`/trabajos/${t.id}`)} className="flex-col items-stretch gap-3">
                <div className="flex items-start gap-3">
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium">{t.nombre}</p>
                    <p className="truncate text-sm text-muted-foreground">{t.cliente}</p>
                  </div>
                  <div className="shrink-0 text-right">
                    <p className="text-sm font-medium tabular-nums">{formatoSoles(t.total)}</p>
                    {t.estado !== 'ACTIVO' && <EstadoBadge estado="INACTIVO" className="mt-1" />}
                  </div>
                </div>
                <Avance trabajo={t} />
              </Fila>
            </li>
          ))}
        </ul>
      )}
      {consulta.data && <MasResultados mostrados={trabajos.length} total={consulta.data.total} />}

      <Panel abierto={creando} alCambiar={setCreando} titulo="Nuevo trabajo">
        {creando && (
          <FormularioTrabajo
            trabajo={null}
            alTerminar={(nuevo) => {
              setCreando(false)
              navigate(`/trabajos/${nuevo.id}`)
            }}
          />
        )}
      </Panel>
    </div>
  )
}
