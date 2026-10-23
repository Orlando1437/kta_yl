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
import { Separator } from '@/components/ui/separator'
import { mensajeError, useCambio, useConsulta } from '@/lib/consultas'
import { formatoFechaHora } from '@/lib/formato'
import { useSesion } from '@/lib/sesion'
import type { EstadoActivo, Pagina, Usuario } from '@/lib/tipos'

type FiltroEstado = EstadoActivo | 'TODOS'
type Rol = Usuario['rol']

const FILTROS: { valor: FiltroEstado; texto: string }[] = [
  { valor: 'ACTIVO', texto: 'Activos' },
  { valor: 'INACTIVO', texto: 'Inactivos' },
  { valor: 'TODOS', texto: 'Todos' },
]

const ROLES: { valor: Rol; texto: string }[] = [
  { valor: 'ENCARGADO', texto: 'Encargado' },
  { valor: 'ADMINISTRADOR', texto: 'Administrador' },
]

const TEXTO_ROL: Record<Rol, string> = {
  ENCARGADO: 'Encargado',
  ADMINISTRADOR: 'Administrador',
}

const opcional = z
  .string()
  .trim()
  .transform((v) => v || null)

/** Mismas reglas que el backend: 8 caracteres o más, hasta 72 bytes, sin espacios al inicio ni al final. */
const password = z
  .string()
  .min(8, 'Mínimo 8 caracteres')
  .refine((v) => new TextEncoder().encode(v).length <= 72, 'Demasiado larga (máximo 72 caracteres)')
  .refine((v) => v === v.trim(), 'Sin espacios al inicio ni al final')

const datosPersona = {
  nombre: z.string().trim().min(1, 'Escribe el nombre').max(100),
  apellido: z.string().trim().min(1, 'Escribe el apellido').max(100),
  telefono: opcional.refine((v) => !v || /^[0-9+ ]{6,20}$/.test(v), 'Teléfono no válido'),
  email: opcional.refine((v) => !v || /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v), 'Correo no válido'),
  rol: z.enum(['ADMINISTRADOR', 'ENCARGADO']),
}

const esquemaNuevo = z.object({
  usuario: z
    .string()
    .trim()
    .min(1, 'Escribe el usuario')
    .max(50)
    .regex(/^\S+$/, 'Sin espacios'),
  password,
  ...datosPersona,
})

const esquemaEdicion = z.object(datosPersona)

const esquemaPassword = z
  .object({
    password_nueva: password,
    repetir: z.string(),
  })
  .refine((d) => d.password_nueva === d.repetir, {
    path: ['repetir'],
    message: 'No coincide con la nueva contraseña',
  })

type EntradaNuevo = z.input<typeof esquemaNuevo>
type DatosNuevo = z.output<typeof esquemaNuevo>
type DatosPassword = z.infer<typeof esquemaPassword>

function estaBloqueado(u: Usuario) {
  return !!u.bloqueado_hasta && new Date(u.bloqueado_hasta).getTime() > Date.now()
}

/** Crear (con usuario y contraseña) o editar (solo datos y rol). */
function FormularioUsuario({ usuario, alTerminar }: { usuario: Usuario | null; alTerminar: () => void }) {
  const { usuario: yo } = useSesion()
  const [confirmarEstado, setConfirmarEstado] = useState(false)
  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<EntradaNuevo, unknown, DatosNuevo>({
    // Al editar no se valida usuario ni contraseña (no se mandan).
    resolver: zodResolver(usuario ? esquemaEdicion.extend({ usuario: z.string(), password: z.string() }) : esquemaNuevo),
    defaultValues: {
      usuario: usuario?.usuario ?? '',
      password: '',
      nombre: usuario?.nombre ?? '',
      apellido: usuario?.apellido ?? '',
      telefono: usuario?.telefono ?? '',
      email: usuario?.email ?? '',
      rol: usuario?.rol ?? 'ENCARGADO',
    },
  })
  const rol = watch('rol')

  const guardar = useCambio<DatosNuevo>({
    metodo: usuario ? 'PUT' : 'POST',
    ruta: () => (usuario ? `/api/usuarios/${usuario.id}` : '/api/usuarios'),
    cuerpo: ({ usuario: nombreUsuario, password: clave, ...datos }) =>
      usuario ? datos : { usuario: nombreUsuario, password: clave, ...datos },
    refrescar: ['/api/usuarios'],
  })
  const cambiarEstado = useCambio<EstadoActivo>({
    metodo: 'PATCH',
    ruta: () => `/api/usuarios/${usuario?.id}/estado`,
    cuerpo: (estado) => ({ estado }),
    refrescar: ['/api/usuarios'],
  })
  const error = guardar.error ?? cambiarEstado.error
  const esYo = !!usuario && usuario.id === yo?.id

  return (
    <form
      id="form-usuario"
      onSubmit={handleSubmit((datos) => guardar.mutate(datos, { onSuccess: alTerminar }))}
      noValidate
      className="space-y-4 pb-2"
    >
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{mensajeError(error)}</AlertDescription>
        </Alert>
      )}

      {usuario ? (
        <Campo id="usuario" etiqueta="Usuario" ayuda="El usuario no se puede cambiar.">
          <Input id="usuario" className="h-11" value={usuario.usuario} readOnly disabled />
        </Campo>
      ) : (
        <>
          <Campo id="usuario" etiqueta="Usuario" error={errors.usuario?.message} ayuda="Con este nombre entrará. Sin espacios.">
            <Input
              id="usuario"
              className="h-11"
              autoComplete="off"
              autoCapitalize="none"
              autoCorrect="off"
              spellCheck={false}
              {...register('usuario')}
            />
          </Campo>
          <Campo id="password" etiqueta="Contraseña" error={errors.password?.message} ayuda="Mínimo 8 caracteres.">
            <Input
              id="password"
              type="password"
              className="h-11"
              autoComplete="new-password"
              autoCapitalize="none"
              {...register('password')}
            />
          </Campo>
        </>
      )}

      <Campo id="nombre" etiqueta="Nombre" error={errors.nombre?.message}>
        <Input id="nombre" className="h-11" autoComplete="off" {...register('nombre')} />
      </Campo>

      <Campo id="apellido" etiqueta="Apellido" error={errors.apellido?.message}>
        <Input id="apellido" className="h-11" autoComplete="off" {...register('apellido')} />
      </Campo>

      <Campo id="telefono" etiqueta="Teléfono" opcional error={errors.telefono?.message}>
        <Input id="telefono" type="tel" className="h-11" autoComplete="off" {...register('telefono')} />
      </Campo>

      <Campo id="email" etiqueta="Correo" opcional error={errors.email?.message}>
        <Input
          id="email"
          type="email"
          className="h-11"
          autoComplete="off"
          autoCapitalize="none"
          {...register('email')}
        />
      </Campo>

      <Campo id="rol" etiqueta="Rol" ayuda="Encargado: todo menos usuarios e historial. Administrador: todo.">
        <Filtro opciones={ROLES} valor={rol} alCambiar={(v) => setValue('rol', v)} />
      </Campo>

      <div className="flex flex-col gap-2 pt-2">
        <Button type="submit" className="h-11" disabled={guardar.isPending}>
          {guardar.isPending && <Loader2 className="animate-spin" />}
          {usuario ? 'Guardar cambios' : 'Crear usuario'}
        </Button>
        {usuario && !esYo && (
          <Button
            type="button"
            variant={usuario.estado === 'ACTIVO' ? 'destructive' : 'outline'}
            className="h-11"
            disabled={cambiarEstado.isPending}
            onClick={() => setConfirmarEstado(true)}
          >
            {usuario.estado === 'ACTIVO' ? 'Desactivar usuario' : 'Activar usuario'}
          </Button>
        )}
      </div>

      {usuario && !esYo && (
        <Confirmar
          abierto={confirmarEstado}
          alCambiar={setConfirmarEstado}
          titulo={usuario.estado === 'ACTIVO' ? '¿Desactivar este usuario?' : '¿Activar este usuario?'}
          descripcion={
            usuario.estado === 'ACTIVO'
              ? 'Se cerrarán sus sesiones al instante y no podrá entrar.'
              : 'Podrá volver a entrar con su usuario y contraseña.'
          }
          textoConfirmar={usuario.estado === 'ACTIVO' ? 'Desactivar' : 'Activar'}
          peligroso={usuario.estado === 'ACTIVO'}
          alConfirmar={() =>
            cambiarEstado.mutate(usuario.estado === 'ACTIVO' ? 'INACTIVO' : 'ACTIVO', { onSuccess: alTerminar })
          }
        />
      )}
    </form>
  )
}

/** Restablecer la contraseña de otro usuario (la olvidó o quedó bloqueado). */
function RestablecerPassword({ usuario, alTerminar }: { usuario: Usuario; alTerminar: () => void }) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<DatosPassword>({
    resolver: zodResolver(esquemaPassword),
    defaultValues: { password_nueva: '', repetir: '' },
  })

  const restablecer = useCambio<DatosPassword>({
    metodo: 'PATCH',
    ruta: () => `/api/usuarios/${usuario.id}/password`,
    cuerpo: ({ password_nueva }) => ({ password_nueva }),
    refrescar: ['/api/usuarios'],
  })

  return (
    <form
      id="form-password"
      onSubmit={handleSubmit((datos) => restablecer.mutate(datos, { onSuccess: alTerminar }))}
      noValidate
      className="space-y-4 pb-4"
    >
      <div className="space-y-1">
        <h3 className="font-medium">Restablecer contraseña</h3>
        <p className="text-sm text-muted-foreground">Para quien la olvidó. Cierra sus sesiones y lo desbloquea.</p>
      </div>

      {restablecer.error && (
        <Alert variant="destructive">
          <AlertDescription>{mensajeError(restablecer.error)}</AlertDescription>
        </Alert>
      )}

      <Campo id="password_nueva" etiqueta="Nueva contraseña" error={errors.password_nueva?.message}>
        <Input
          id="password_nueva"
          type="password"
          className="h-11"
          autoComplete="new-password"
          autoCapitalize="none"
          {...register('password_nueva')}
        />
      </Campo>

      <Campo id="repetir" etiqueta="Repite la nueva contraseña" error={errors.repetir?.message}>
        <Input
          id="repetir"
          type="password"
          className="h-11"
          autoComplete="new-password"
          autoCapitalize="none"
          {...register('repetir')}
        />
      </Campo>

      <Button type="submit" variant="outline" className="h-11 w-full" disabled={restablecer.isPending}>
        {restablecer.isPending && <Loader2 className="animate-spin" />}
        Restablecer contraseña
      </Button>
    </form>
  )
}

export function PaginaUsuarios() {
  const [busqueda, setBusqueda] = useState('')
  const [estado, setEstado] = useState<FiltroEstado>('ACTIVO')
  const [editando, setEditando] = useState<Usuario | 'nuevo' | null>(null)

  const consulta = useConsulta<Pagina<Usuario>>('/api/usuarios', {
    search: busqueda,
    estado: estado === 'TODOS' ? undefined : estado,
    limit: 200,
  })
  const usuarios = consulta.data?.items ?? []

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <EncabezadoLista
        resumen={consulta.data && `${consulta.data.total} usuario(s)`}
        accion={
          <Button className="h-11" onClick={() => setEditando('nuevo')}>
            <Plus /> Nuevo usuario
          </Button>
        }
      />
      <Buscador valor={busqueda} alCambiar={setBusqueda} placeholder="Buscar por nombre o usuario" />
      <Filtro opciones={FILTROS} valor={estado} alCambiar={setEstado} />

      {consulta.isPending ? (
        <Cargando />
      ) : consulta.isError ? (
        <ErrorCarga error={consulta.error} reintentar={() => void consulta.refetch()} />
      ) : usuarios.length === 0 ? (
        <Vacio
          titulo={busqueda ? 'No se encontraron usuarios' : 'No hay usuarios con ese filtro'}
          detalle={busqueda ? 'Prueba con otro nombre o usuario.' : undefined}
        />
      ) : (
        <ul className="space-y-2">
          {usuarios.map((u) => (
            <li key={u.id}>
              <Fila onClick={() => setEditando(u)}>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">
                    {u.nombre} {u.apellido}
                  </p>
                  <p className="truncate text-sm text-muted-foreground">
                    {u.usuario} · {TEXTO_ROL[u.rol]} · Último acceso:{' '}
                    {u.ultimo_acceso ? formatoFechaHora(u.ultimo_acceso) : 'nunca'}
                  </p>
                </div>
                {estaBloqueado(u) && (
                  <span className="inline-flex h-6 shrink-0 items-center rounded-full bg-destructive/10 px-2.5 text-xs font-medium text-destructive">
                    Bloqueado
                  </span>
                )}
                {u.estado !== 'ACTIVO' && <EstadoBadge estado={u.estado} />}
                <ChevronRight className="size-5 shrink-0 text-muted-foreground" aria-hidden />
              </Fila>
            </li>
          ))}
        </ul>
      )}
      {consulta.data && <MasResultados mostrados={usuarios.length} total={consulta.data.total} />}

      <Panel
        abierto={editando !== null}
        alCambiar={(abierto) => !abierto && setEditando(null)}
        titulo={editando === 'nuevo' ? 'Nuevo usuario' : 'Editar usuario'}
      >
        {editando !== null && (
          <FormularioUsuario
            key={editando === 'nuevo' ? 'nuevo' : editando.id}
            usuario={editando === 'nuevo' ? null : editando}
            alTerminar={() => setEditando(null)}
          />
        )}
        {editando !== null && editando !== 'nuevo' && (
          <>
            <Separator className="my-4" />
            <RestablecerPassword key={editando.id} usuario={editando} alTerminar={() => setEditando(null)} />
          </>
        )}
      </Panel>
    </div>
  )
}
