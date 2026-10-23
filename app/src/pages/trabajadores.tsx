import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { ChevronRight, Loader2, Plus } from 'lucide-react'
import { Campo } from '@/components/comun/campo'
import { Confirmar } from '@/components/comun/confirmar'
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
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { mensajeError, useCambio, useConsulta } from '@/lib/consultas'
import type { EstadoActivo, Pagina, Trabajador } from '@/lib/tipos'

type FiltroEstado = EstadoActivo | 'TODOS'

const FILTROS: { valor: FiltroEstado; texto: string }[] = [
  { valor: 'ACTIVO', texto: 'Activos' },
  { valor: 'INACTIVO', texto: 'Inactivos' },
  { valor: 'TODOS', texto: 'Todos' },
]

const opcional = z
  .string()
  .trim()
  .transform((v) => v || null)

const esquema = z.object({
  nombre: z.string().trim().min(1, 'Escribe el nombre').max(100),
  apellido: z.string().trim().min(1, 'Escribe el apellido').max(100),
  dni: z
    .string()
    .trim()
    .regex(/^[0-9]{8}$/, 'El DNI debe tener 8 dígitos'),
  telefono: opcional.refine((v) => !v || /^[0-9+ ]{6,20}$/.test(v), 'Teléfono no válido'),
  email: opcional.refine((v) => !v || /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v), 'Correo no válido'),
})

type Entrada = z.input<typeof esquema>
type Datos = z.output<typeof esquema>

function FormularioTrabajador({
  trabajador,
  alTerminar,
}: {
  trabajador: Trabajador | null
  alTerminar: () => void
}) {
  const [confirmarEstado, setConfirmarEstado] = useState(false)
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<Entrada, unknown, Datos>({
    resolver: zodResolver(esquema),
    defaultValues: {
      nombre: trabajador?.nombre ?? '',
      apellido: trabajador?.apellido ?? '',
      dni: trabajador?.dni ?? '',
      telefono: trabajador?.telefono ?? '',
      email: trabajador?.email ?? '',
    },
  })

  const guardar = useCambio<Datos>({
    metodo: trabajador ? 'PUT' : 'POST',
    ruta: () => (trabajador ? `/api/trabajadores/${trabajador.id}` : '/api/trabajadores'),
    refrescar: ['/api/trabajadores'],
  })
  const cambiarEstado = useCambio<EstadoActivo>({
    metodo: 'PATCH',
    ruta: () => `/api/trabajadores/${trabajador?.id}/estado`,
    cuerpo: (estado) => ({ estado }),
    refrescar: ['/api/trabajadores'],
  })
  const error = guardar.error ?? cambiarEstado.error

  return (
    <form
      id="form-trabajador"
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
        <Input id="nombre" className="h-11" autoComplete="given-name" {...register('nombre')} />
      </Campo>

      <Campo id="apellido" etiqueta="Apellido" error={errors.apellido?.message}>
        <Input id="apellido" className="h-11" autoComplete="family-name" {...register('apellido')} />
      </Campo>

      <Campo id="dni" etiqueta="DNI" error={errors.dni?.message}>
        <Input
          id="dni"
          className="h-11"
          inputMode="numeric"
          maxLength={8}
          placeholder="8 dígitos"
          autoComplete="off"
          {...register('dni')}
        />
      </Campo>

      <Campo id="telefono" etiqueta="Teléfono" opcional error={errors.telefono?.message}>
        <Input id="telefono" type="tel" className="h-11" autoComplete="tel" {...register('telefono')} />
      </Campo>

      <Campo id="email" etiqueta="Correo" opcional error={errors.email?.message}>
        <Input
          id="email"
          type="email"
          className="h-11"
          autoComplete="email"
          autoCapitalize="none"
          {...register('email')}
        />
      </Campo>

      <div className="flex flex-col gap-2 pt-2">
        <Button type="submit" className="h-11" disabled={guardar.isPending}>
          {guardar.isPending && <Loader2 className="animate-spin" />}
          {trabajador ? 'Guardar cambios' : 'Crear trabajador'}
        </Button>
        {trabajador && (
          <Button
            type="button"
            variant={trabajador.estado === 'ACTIVO' ? 'destructive' : 'outline'}
            className="h-11"
            disabled={cambiarEstado.isPending}
            onClick={() => setConfirmarEstado(true)}
          >
            {trabajador.estado === 'ACTIVO' ? 'Desactivar trabajador' : 'Activar trabajador'}
          </Button>
        )}
      </div>

      {trabajador && (
        <Confirmar
          abierto={confirmarEstado}
          alCambiar={setConfirmarEstado}
          titulo={trabajador.estado === 'ACTIVO' ? '¿Desactivar este trabajador?' : '¿Activar este trabajador?'}
          descripcion={
            trabajador.estado === 'ACTIVO'
              ? 'Ya no aparecerá en la jornada del día. Lo que se le debe se sigue pagando.'
              : 'Volverá a aparecer al asignar trabajos y en la jornada del día.'
          }
          textoConfirmar={trabajador.estado === 'ACTIVO' ? 'Desactivar' : 'Activar'}
          peligroso={trabajador.estado === 'ACTIVO'}
          alConfirmar={() =>
            cambiarEstado.mutate(trabajador.estado === 'ACTIVO' ? 'INACTIVO' : 'ACTIVO', { onSuccess: alTerminar })
          }
        />
      )}
    </form>
  )
}

export function PaginaTrabajadores() {
  const [busqueda, setBusqueda] = useState('')
  const [estado, setEstado] = useState<FiltroEstado>('ACTIVO')
  const [editando, setEditando] = useState<Trabajador | 'nuevo' | null>(null)

  const consulta = useConsulta<Pagina<Trabajador>>('/api/trabajadores', {
    search: busqueda,
    estado: estado === 'TODOS' ? undefined : estado,
    limit: 200,
  })
  const trabajadores = consulta.data?.items ?? []

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <EncabezadoLista
        resumen={consulta.data && `${consulta.data.total} trabajador(es)`}
        accion={
          <Button className="h-11" onClick={() => setEditando('nuevo')}>
            <Plus /> Nuevo trabajador
          </Button>
        }
      />
      <Buscador valor={busqueda} alCambiar={setBusqueda} placeholder="Buscar por nombre, apellido o DNI" />
      <Filtro opciones={FILTROS} valor={estado} alCambiar={setEstado} />

      {consulta.isPending ? (
        <Cargando />
      ) : consulta.isError ? (
        <ErrorCarga error={consulta.error} reintentar={() => void consulta.refetch()} />
      ) : trabajadores.length === 0 ? (
        <Vacio
          titulo={busqueda ? 'No se encontraron trabajadores' : 'Aún no hay trabajadores'}
          detalle={busqueda ? 'Prueba con otro nombre o DNI.' : 'Los trabajadores son quienes hacen las piezas.'}
        />
      ) : (
        <ul className="space-y-2">
          {trabajadores.map((t) => (
            <li key={t.id}>
              <Fila onClick={() => setEditando(t)}>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">
                    {t.nombre} {t.apellido}
                  </p>
                  <p className="truncate text-sm text-muted-foreground">
                    DNI {t.dni}
                    {t.telefono && ` · ${t.telefono}`}
                  </p>
                </div>
                {t.estado !== 'ACTIVO' && <EstadoBadge estado={t.estado} />}
                <ChevronRight className="size-5 shrink-0 text-muted-foreground" aria-hidden />
              </Fila>
            </li>
          ))}
        </ul>
      )}
      {consulta.data && <MasResultados mostrados={trabajadores.length} total={consulta.data.total} />}

      <Panel
        abierto={editando !== null}
        alCambiar={(abierto) => !abierto && setEditando(null)}
        titulo={editando === 'nuevo' ? 'Nuevo trabajador' : 'Editar trabajador'}
      >
        {editando !== null && (
          <FormularioTrabajador
            key={editando === 'nuevo' ? 'nuevo' : editando.id}
            trabajador={editando === 'nuevo' ? null : editando}
            alTerminar={() => setEditando(null)}
          />
        )}
      </Panel>
    </div>
  )
}
