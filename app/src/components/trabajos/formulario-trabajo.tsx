import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Loader2 } from 'lucide-react'
import { Campo } from '@/components/comun/campo'
import { campoMonto } from '@/components/comun/montos'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { mensajeError, useCambio, useConsulta } from '@/lib/consultas'
import { formatoSoles } from '@/lib/formato'
import type { Cliente, Pagina, Trabajo, Unidad } from '@/lib/tipos'

const esquema = z.object({
  id_cliente: z.string().min(1, 'Elige el cliente'),
  nombre: z.string().trim().min(1, 'Escribe qué trabajo es').max(200),
  id_unidad: z.string().min(1, 'Elige la unidad'),
  cantidad: campoMonto('la cantidad', { positivo: true }),
  precio: campoMonto('el precio'),
  descripcion: z
    .string()
    .trim()
    .transform((v) => v || null),
})

type Entrada = z.input<typeof esquema>
type Datos = z.output<typeof esquema>

/** Crear o editar un trabajo. Al crear, alTerminar recibe el trabajo nuevo. */
export function FormularioTrabajo({
  trabajo,
  alTerminar,
}: {
  trabajo: Trabajo | null
  alTerminar: (trabajo: Trabajo) => void
}) {
  const clientes = useConsulta<Pagina<Cliente>>('/api/clientes', { estado: 'ACTIVO', limit: 200 })
  const unidades = useConsulta<Pagina<Unidad>>('/api/unidades', { estado: 'ACTIVO', limit: 200 })

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<Entrada, unknown, Datos>({
    resolver: zodResolver(esquema),
    defaultValues: {
      id_cliente: trabajo ? String(trabajo.id_cliente) : '',
      nombre: trabajo?.nombre ?? '',
      id_unidad: trabajo ? String(trabajo.id_unidad) : '',
      cantidad: trabajo ? String(Number(trabajo.cantidad)) : '',
      precio: trabajo ? String(Number(trabajo.precio)) : '',
      descripcion: trabajo?.descripcion ?? '',
    },
  })

  const guardar = useCambio<Datos, Trabajo>({
    metodo: trabajo ? 'PUT' : 'POST',
    ruta: () => (trabajo ? `/api/trabajos/${trabajo.id}` : '/api/trabajos'),
    cuerpo: (d) => ({ ...d, id_cliente: Number(d.id_cliente), id_unidad: Number(d.id_unidad) }),
    refrescar: ['/api/trabajos', '/api/inicio', '/api/jornadas'],
  })

  // El cliente o la unidad actuales pueden estar inactivos: igual se muestran al editar.
  const opcionesCliente = [
    ...(clientes.data?.items ?? []).map((c) => ({ id: c.id, texto: c.razon_social })),
    ...(trabajo && !clientes.data?.items.some((c) => c.id === trabajo.id_cliente)
      ? [{ id: trabajo.id_cliente, texto: trabajo.cliente }]
      : []),
  ]
  const opcionesUnidad = [
    ...(unidades.data?.items ?? []),
    ...(trabajo && !unidades.data?.items.some((u) => u.id === trabajo.id_unidad)
      ? [{ id: trabajo.id_unidad, nombre: trabajo.unidad, equivalencia: trabajo.equivalencia, estado: 'INACTIVO' as const }]
      : []),
  ]
  const unidad = opcionesUnidad.find((u) => String(u.id) === watch('id_unidad'))
  const nombreUnidad = unidad?.nombre.toLowerCase() ?? 'unidad'
  const cantidad = Number(String(watch('cantidad')).replace(',', '.'))
  const precio = Number(String(watch('precio')).replace(',', '.'))
  const total = cantidad > 0 && precio >= 0 ? cantidad * precio : null

  return (
    <form
      onSubmit={handleSubmit((d) => guardar.mutate(d, { onSuccess: ({ data }) => alTerminar(data) }))}
      noValidate
      className="space-y-4 pb-2"
    >
      {guardar.error && (
        <Alert variant="destructive">
          <AlertDescription>{mensajeError(guardar.error)}</AlertDescription>
        </Alert>
      )}

      <Campo id="id_cliente" etiqueta="Cliente" error={errors.id_cliente?.message}>
        <Select
          value={watch('id_cliente')}
          onValueChange={(v) => setValue('id_cliente', v, { shouldValidate: true })}
        >
          <SelectTrigger id="id_cliente" className="h-11 w-full">
            <SelectValue placeholder={clientes.isPending ? 'Cargando…' : 'Elige el cliente'} />
          </SelectTrigger>
          <SelectContent>
            {opcionesCliente.map((c) => (
              <SelectItem key={c.id} value={String(c.id)}>
                {c.texto}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        {clientes.data?.total === 0 && (
          <p className="text-sm text-muted-foreground">Primero crea un cliente en Más → Clientes.</p>
        )}
      </Campo>

      <Campo id="nombre" etiqueta="Trabajo" error={errors.nombre?.message}>
        <Input id="nombre" className="h-11" placeholder="Ej. Armado de cajas" {...register('nombre')} />
      </Campo>

      <Campo
        id="id_unidad"
        etiqueta="Se cobra y se paga por"
        error={errors.id_unidad?.message}
        ayuda={trabajo ? 'No se puede cambiar si ya hay jornadas registradas.' : undefined}
      >
        <Select
          value={watch('id_unidad')}
          onValueChange={(v) => setValue('id_unidad', v, { shouldValidate: true })}
        >
          <SelectTrigger id="id_unidad" className="h-11 w-full">
            <SelectValue placeholder="Elige la unidad" />
          </SelectTrigger>
          <SelectContent>
            {opcionesUnidad.map((u) => (
              <SelectItem key={u.id} value={String(u.id)}>
                {u.nombre} {u.equivalencia > 1 && `(${u.equivalencia} piezas)`}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Campo>

      <div className="grid grid-cols-2 gap-3">
        <Campo id="cantidad" etiqueta={`Cantidad (${nombreUnidad})`} error={errors.cantidad?.message}>
          <Input id="cantidad" className="h-11" inputMode="decimal" placeholder="50" {...register('cantidad')} />
        </Campo>
        <Campo id="precio" etiqueta={`Precio por ${nombreUnidad}`} error={errors.precio?.message}>
          <Input id="precio" className="h-11" inputMode="decimal" placeholder="250" {...register('precio')} />
        </Campo>
      </div>
      <p className="-mt-2 text-sm text-muted-foreground">
        Lo que paga el cliente.{total !== null && <> Total del trabajo: <strong className="text-foreground">{formatoSoles(total)}</strong></>}
      </p>

      <Campo id="descripcion" etiqueta="Detalles" opcional ayuda="Ej. tallas, fecha de entrega">
        <Textarea id="descripcion" rows={3} {...register('descripcion')} />
      </Campo>

      <Button type="submit" className="h-11 w-full" disabled={guardar.isPending}>
        {guardar.isPending && <Loader2 className="animate-spin" />}
        {trabajo ? 'Guardar cambios' : 'Crear trabajo'}
      </Button>
    </form>
  )
}
