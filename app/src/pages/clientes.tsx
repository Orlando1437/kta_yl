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
import { Textarea } from '@/components/ui/textarea'
import { mensajeError, useCambio, useConsulta } from '@/lib/consultas'
import type { Cliente, EstadoActivo, Pagina } from '@/lib/tipos'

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

const esquema = z
  .object({
    razon_social: z.string().trim().min(1, 'Escribe el nombre o la razón social').max(200),
    tipo_documento: z.enum(['RUC', 'DNI']),
    numero_documento: z.string().trim(),
    telefono: opcional.refine((v) => !v || /^[0-9+ ]{6,20}$/.test(v), 'Teléfono no válido'),
    email: opcional.refine((v) => !v || /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v), 'Correo no válido'),
    descripcion: opcional,
  })
  .superRefine((d, ctx) => {
    const digitos = d.tipo_documento === 'RUC' ? 11 : 8
    if (!new RegExp(`^[0-9]{${digitos}}$`).test(d.numero_documento)) {
      ctx.addIssue({
        code: 'custom',
        path: ['numero_documento'],
        message: `El ${d.tipo_documento} debe tener ${digitos} dígitos`,
      })
    }
  })

type Entrada = z.input<typeof esquema>
type Datos = z.output<typeof esquema>

function FormularioCliente({ cliente, alTerminar }: { cliente: Cliente | null; alTerminar: () => void }) {
  const [confirmarEstado, setConfirmarEstado] = useState(false)
  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<Entrada, unknown, Datos>({
    resolver: zodResolver(esquema),
    defaultValues: {
      razon_social: cliente?.razon_social ?? '',
      tipo_documento: cliente?.tipo_documento ?? 'RUC',
      numero_documento: cliente?.numero_documento ?? '',
      telefono: cliente?.telefono ?? '',
      email: cliente?.email ?? '',
      descripcion: cliente?.descripcion ?? '',
    },
  })
  const tipo = watch('tipo_documento')

  const guardar = useCambio<Datos>({
    metodo: cliente ? 'PUT' : 'POST',
    ruta: () => (cliente ? `/api/clientes/${cliente.id}` : '/api/clientes'),
    refrescar: ['/api/clientes'],
  })
  const cambiarEstado = useCambio<EstadoActivo>({
    metodo: 'PATCH',
    ruta: () => `/api/clientes/${cliente?.id}/estado`,
    cuerpo: (estado) => ({ estado }),
    refrescar: ['/api/clientes'],
  })
  const error = guardar.error ?? cambiarEstado.error

  return (
    <form
      id="form-cliente"
      onSubmit={handleSubmit((datos) => guardar.mutate(datos, { onSuccess: alTerminar }))}
      noValidate
      className="space-y-4 pb-2"
    >
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{mensajeError(error)}</AlertDescription>
        </Alert>
      )}

      <Campo id="razon_social" etiqueta="Nombre o razón social" error={errors.razon_social?.message}>
        <Input id="razon_social" className="h-11" autoComplete="organization" {...register('razon_social')} />
      </Campo>

      <Campo id="numero_documento" etiqueta="Documento" error={errors.numero_documento?.message}>
        <div className="flex gap-2">
          <Filtro
            opciones={[
              { valor: 'RUC', texto: 'RUC' },
              { valor: 'DNI', texto: 'DNI' },
            ]}
            valor={tipo}
            alCambiar={(v) => setValue('tipo_documento', v, { shouldValidate: !!errors.numero_documento })}
          />
          <Input
            id="numero_documento"
            className="h-11 flex-1"
            inputMode="numeric"
            maxLength={tipo === 'RUC' ? 11 : 8}
            placeholder={tipo === 'RUC' ? '11 dígitos' : '8 dígitos'}
            {...register('numero_documento')}
          />
        </div>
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

      <Campo id="descripcion" etiqueta="Notas" opcional ayuda="Ej. paga quincenal, recoger en Gamarra">
        <Textarea id="descripcion" rows={3} {...register('descripcion')} />
      </Campo>

      <div className="flex flex-col gap-2 pt-2">
        <Button type="submit" className="h-11" disabled={guardar.isPending}>
          {guardar.isPending && <Loader2 className="animate-spin" />}
          {cliente ? 'Guardar cambios' : 'Crear cliente'}
        </Button>
        {cliente && (
          <Button
            type="button"
            variant={cliente.estado === 'ACTIVO' ? 'destructive' : 'outline'}
            className="h-11"
            disabled={cambiarEstado.isPending}
            onClick={() => setConfirmarEstado(true)}
          >
            {cliente.estado === 'ACTIVO' ? 'Desactivar cliente' : 'Activar cliente'}
          </Button>
        )}
      </div>

      {cliente && (
        <Confirmar
          abierto={confirmarEstado}
          alCambiar={setConfirmarEstado}
          titulo={cliente.estado === 'ACTIVO' ? '¿Desactivar este cliente?' : '¿Activar este cliente?'}
          descripcion={
            cliente.estado === 'ACTIVO'
              ? 'Ya no aparecerá al crear trabajos. Sus trabajos anteriores se conservan.'
              : 'Volverá a aparecer al crear trabajos.'
          }
          textoConfirmar={cliente.estado === 'ACTIVO' ? 'Desactivar' : 'Activar'}
          peligroso={cliente.estado === 'ACTIVO'}
          alConfirmar={() =>
            cambiarEstado.mutate(cliente.estado === 'ACTIVO' ? 'INACTIVO' : 'ACTIVO', { onSuccess: alTerminar })
          }
        />
      )}
    </form>
  )
}

export function PaginaClientes() {
  const [busqueda, setBusqueda] = useState('')
  const [estado, setEstado] = useState<FiltroEstado>('ACTIVO')
  const [editando, setEditando] = useState<Cliente | 'nuevo' | null>(null)

  const consulta = useConsulta<Pagina<Cliente>>('/api/clientes', {
    search: busqueda,
    estado: estado === 'TODOS' ? undefined : estado,
    limit: 200,
  })
  const clientes = consulta.data?.items ?? []

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <EncabezadoLista
        resumen={consulta.data && `${consulta.data.total} cliente(s)`}
        accion={
          <Button className="h-11" onClick={() => setEditando('nuevo')}>
            <Plus /> Nuevo cliente
          </Button>
        }
      />
      <Buscador valor={busqueda} alCambiar={setBusqueda} placeholder="Buscar por nombre o documento" />
      <Filtro opciones={FILTROS} valor={estado} alCambiar={setEstado} />

      {consulta.isPending ? (
        <Cargando />
      ) : consulta.isError ? (
        <ErrorCarga error={consulta.error} reintentar={() => void consulta.refetch()} />
      ) : clientes.length === 0 ? (
        <Vacio
          titulo={busqueda ? 'No se encontraron clientes' : 'Aún no hay clientes'}
          detalle={busqueda ? 'Prueba con otro nombre o número.' : 'Los clientes son quienes te mandan los trabajos.'}
        />
      ) : (
        <ul className="space-y-2">
          {clientes.map((c) => (
            <li key={c.id}>
              <Fila onClick={() => setEditando(c)}>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">{c.razon_social}</p>
                  <p className="truncate text-sm text-muted-foreground">
                    {c.tipo_documento} {c.numero_documento}
                    {c.telefono && ` · ${c.telefono}`}
                  </p>
                </div>
                {c.estado !== 'ACTIVO' && <EstadoBadge estado={c.estado} />}
                <ChevronRight className="size-5 shrink-0 text-muted-foreground" aria-hidden />
              </Fila>
            </li>
          ))}
        </ul>
      )}
      {consulta.data && <MasResultados mostrados={clientes.length} total={consulta.data.total} />}

      <Panel
        abierto={editando !== null}
        alCambiar={(abierto) => !abierto && setEditando(null)}
        titulo={editando === 'nuevo' ? 'Nuevo cliente' : 'Editar cliente'}
      >
        {editando !== null && (
          <FormularioCliente
            key={editando === 'nuevo' ? 'nuevo' : editando.id}
            cliente={editando === 'nuevo' ? null : editando}
            alTerminar={() => setEditando(null)}
          />
        )}
      </Panel>
    </div>
  )
}
