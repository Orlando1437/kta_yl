import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { toast } from 'sonner'
import { Loader2, LogOut } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { SelectorTema } from '@/components/tema'
import { api, ApiError } from '@/lib/api'
import { useSesion } from '@/lib/sesion'

const esquema = z
  .object({
    password_actual: z.string().min(1, 'Escribe tu contraseña actual'),
    password_nueva: z.string().min(8, 'Mínimo 8 caracteres'),
    repetir: z.string(),
  })
  .refine((d) => d.password_nueva === d.repetir, {
    path: ['repetir'],
    message: 'No coincide con la nueva contraseña',
  })

type Datos = z.infer<typeof esquema>

const CAMPOS: { nombre: keyof Datos; etiqueta: string; autocompletar: string }[] = [
  { nombre: 'password_actual', etiqueta: 'Contraseña actual', autocompletar: 'current-password' },
  { nombre: 'password_nueva', etiqueta: 'Nueva contraseña', autocompletar: 'new-password' },
  { nombre: 'repetir', etiqueta: 'Repite la nueva contraseña', autocompletar: 'new-password' },
]

export function PaginaPerfil() {
  const { usuario, salir } = useSesion()
  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Datos>({ resolver: zodResolver(esquema) })

  if (!usuario) return null

  const cambiar = async ({ password_actual, password_nueva }: Datos) => {
    try {
      const { message } = await api('/api/auth/password', {
        method: 'PATCH',
        body: { password_actual, password_nueva },
      })
      toast.success(message)
      reset()
    } catch (e) {
      const mensaje = e instanceof ApiError ? e.message : 'No se pudo cambiar la contraseña.'
      if (mensaje.toLowerCase().includes('actual')) setError('password_actual', { message: mensaje })
      else toast.error(mensaje)
    }
  }

  return (
    <div className="mx-auto max-w-lg space-y-4">
      <Card>
        <CardHeader>
          <CardTitle>
            {usuario.nombre} {usuario.apellido}
          </CardTitle>
          <CardDescription>
            {usuario.usuario} · {usuario.rol === 'ADMINISTRADOR' ? 'Administrador' : 'Encargado'}
          </CardDescription>
        </CardHeader>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Cambiar contraseña</CardTitle>
          <CardDescription>Se cerrarán tus otras sesiones abiertas.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(cambiar)} noValidate className="space-y-4">
            {CAMPOS.map(({ nombre, etiqueta, autocompletar }) => (
              <div key={nombre} className="space-y-2">
                <Label htmlFor={nombre}>{etiqueta}</Label>
                <Input
                  id={nombre}
                  type="password"
                  className="h-11"
                  autoComplete={autocompletar}
                  aria-invalid={!!errors[nombre]}
                  {...register(nombre)}
                />
                {errors[nombre] && <p className="text-sm text-destructive">{errors[nombre]?.message}</p>}
              </div>
            ))}
            <Button type="submit" className="h-11 w-full" disabled={isSubmitting}>
              {isSubmitting && <Loader2 className="animate-spin" />}
              Guardar contraseña
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Apariencia</CardTitle>
          <CardDescription>Automático sigue el modo de tu celular o computadora.</CardDescription>
        </CardHeader>
        <CardContent>
          <SelectorTema />
        </CardContent>
      </Card>

      <Button variant="outline" className="h-11 w-full" onClick={() => void salir()}>
        <LogOut /> Cerrar sesión
      </Button>
    </div>
  )
}
