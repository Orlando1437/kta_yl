import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { ChevronRight, Loader2, Plus } from 'lucide-react'
import { Campo } from '@/components/comun/campo'
import { Confirmar } from '@/components/comun/confirmar'
import { EstadoBadge } from '@/components/comun/estado'
import {
  Cargando,
  EncabezadoLista,
  ErrorCarga,
  Fila,
  Filtro,
  MasResultados,
  Vacio,
} from '@/components/comun/lista'
import { Panel } from '@/components/comun/panel'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { mensajeError, useCambio, useConsulta } from '@/lib/consultas'
import { formatoEntero } from '@/lib/formato'
import type { EstadoActivo, Pagina, Unidad } from '@/lib/tipos'

type FiltroEstado = EstadoActivo | 'TODOS'

const FILTROS: { valor: FiltroEstado; texto: string }[] = [
  { valor: 'ACTIVO', texto: 'Activas' },
  { valor: 'INACTIVO', texto: 'Inactivas' },
  { valor: 'TODOS', texto: 'Todas' },
]

const esquema = z.object({
  nombre: z.string().trim().min(1, 'Escribe el nombre').max(50),
  equivalencia: z
    .string()
    .trim()
    .regex(/^[0-9]+$/, 'Escribe un número entero')
    .transform(Number)
    .refine((v) => v > 0, 'Debe ser mayor que 0'),
})

type Entrada = z.input<typeof esquema>
type Datos = z.output<typeof esquema>

function FormularioUnidad({ unidad, alTerminar }: { unidad: Unidad | null; alTerminar: () => void }) {
  const [confirmarEstado, setConfirmarEstado] = useState(false)
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<Entrada, unknown, Datos>({
    resolver: zodResolver(esquema),
    defaultValues: {
      nombre: unidad?.nombre ?? '',
      equivalencia: unidad ? String(unidad.equivalencia) : '',
    },
  })

  const guardar = useCambio<Datos>({
    metodo: unidad ? 'PUT' : 'POST',
    ruta: () => (unidad ? `/api/unidades/${unidad.id}` : '/api/unidades'),
    refrescar: ['/api/unidades'],
  })
  const cambiarEstado = useCambio<EstadoActivo>({
    metodo: 'PATCH',
    ruta: () => `/api/unidades/${unidad?.id}/estado`,
    cuerpo: (estado) => ({ estado }),
    refrescar: ['/api/unidades'],
  })
  const error = guardar.error ?? cambiarEstado.error

  return (
    <form
      id="form-unidad"
      onSubmit={handleSubmit((datos) => guardar.mutate(datos, { onSuccess: alTerminar }))}
      noValidate
      className="space-y-4 pb-2"
    >
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{mensajeError(error)}</AlertDescription>
        </Alert>
      )}

      <Campo id="nombre" etiqueta="Nombre" error={errors.nombre?.message}>
        <Input
          id="nombre"
          className="h-11 uppercase"
          autoComplete="off"
          autoCapitalize="characters"
          placeholder="Ej. MILLAR"
          {...register('nombre')}
        />
      </Campo>

      <Campo
        id="equivalencia"
        etiqueta="Equivalencia en piezas"
        error={errors.equivalencia?.message}
        ayuda="Cuántas piezas representa. Ej. MILLAR = 1000, CIENTO = 100"
      >
        <Input
          id="equivalencia"
          className="h-11"
          inputMode="numeric"
          autoComplete="off"
          placeholder="1000"
          {...register('equivalencia')}
        />
      </Campo>

      <div className="flex flex-col gap-2 pt-2">
        <Button type="submit" className="h-11" disabled={guardar.isPending}>
          {guardar.isPending && <Loader2 className="animate-spin" />}
          {unidad ? 'Guardar cambios' : 'Crear unidad'}
        </Button>
        {unidad && (
          <Button
            type="button"
            variant={unidad.estado === 'ACTIVO' ? 'destructive' : 'outline'}
            className="h-11"
            disabled={cambiarEstado.isPending}
            onClick={() => setConfirmarEstado(true)}
          >
            {unidad.estado === 'ACTIVO' ? 'Desactivar unidad' : 'Activar unidad'}
          </Button>
        )}
      </div>

      {unidad && (
        <Confirmar
          abierto={confirmarEstado}
          alCambiar={setConfirmarEstado}
          titulo={unidad.estado === 'ACTIVO' ? '¿Desactivar esta unidad?' : '¿Activar esta unidad?'}
          descripcion={
            unidad.estado === 'ACTIVO'
              ? 'Ya no aparecerá al crear trabajos. Los trabajos que ya la usan se conservan.'
              : 'Volverá a aparecer al crear trabajos.'
          }
          textoConfirmar={unidad.estado === 'ACTIVO' ? 'Desactivar' : 'Activar'}
          peligroso={unidad.estado === 'ACTIVO'}
          alConfirmar={() =>
            cambiarEstado.mutate(unidad.estado === 'ACTIVO' ? 'INACTIVO' : 'ACTIVO', { onSuccess: alTerminar })
          }
        />
      )}
    </form>
  )
}

export function PaginaUnidades() {
  const [estado, setEstado] = useState<FiltroEstado>('ACTIVO')
  const [editando, setEditando] = useState<Unidad | 'nuevo' | null>(null)

  const consulta = useConsulta<Pagina<Unidad>>('/api/unidades', {
    estado: estado === 'TODOS' ? undefined : estado,
    limit: 200,
  })
  const unidades = consulta.data?.items ?? []

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <EncabezadoLista
        resumen={consulta.data && `${consulta.data.total} unidad(es)`}
        accion={
          <Button className="h-11" onClick={() => setEditando('nuevo')}>
            <Plus /> Nueva unidad
          </Button>
        }
      />
      <p className="text-sm text-muted-foreground">
        Las jornadas se anotan en piezas; la unidad convierte a lo que se cobra y se paga.
      </p>
      <Filtro opciones={FILTROS} valor={estado} alCambiar={setEstado} />

      {consulta.isPending ? (
        <Cargando />
      ) : consulta.isError ? (
        <ErrorCarga error={consulta.error} reintentar={() => void consulta.refetch()} />
      ) : unidades.length === 0 ? (
        <Vacio
          titulo={estado === 'ACTIVO' ? 'Aún no hay unidades' : 'No hay unidades con ese filtro'}
          detalle="Ej. MILLAR = 1000 piezas, CIENTO = 100 piezas."
        />
      ) : (
        <ul className="space-y-2">
          {unidades.map((u) => (
            <li key={u.id}>
              <Fila onClick={() => setEditando(u)}>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">{u.nombre}</p>
                  <p className="truncate text-sm text-muted-foreground">
                    = {formatoEntero(u.equivalencia)} {u.equivalencia === 1 ? 'pieza' : 'piezas'}
                  </p>
                </div>
                {u.estado !== 'ACTIVO' && <EstadoBadge estado={u.estado} />}
                <ChevronRight className="size-5 shrink-0 text-muted-foreground" aria-hidden />
              </Fila>
            </li>
          ))}
        </ul>
      )}
      {consulta.data && <MasResultados mostrados={unidades.length} total={consulta.data.total} />}

      <Panel
        abierto={editando !== null}
        alCambiar={(abierto) => !abierto && setEditando(null)}
        titulo={editando === 'nuevo' ? 'Nueva unidad' : 'Editar unidad'}
      >
        {editando !== null && (
          <FormularioUnidad
            key={editando === 'nuevo' ? 'nuevo' : editando.id}
            unidad={editando === 'nuevo' ? null : editando}
            alTerminar={() => setEditando(null)}
          />
        )}
      </Panel>
    </div>
  )
}
