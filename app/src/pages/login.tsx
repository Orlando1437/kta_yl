import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ApiError } from '@/lib/api'
import { useSesion } from '@/lib/sesion'

const esquema = z.object({
  usuario: z.string().trim().min(1, 'Escribe tu usuario'),
  password: z.string().min(1, 'Escribe tu contraseña'),
})

type Datos = z.infer<typeof esquema>

export function PaginaLogin() {
  const { usuario, entrar, vencida } = useSesion()
  const navigate = useNavigate()
  const location = useLocation()
  const [error, setError] = useState<string | null>(null)
  const [verPassword, setVerPassword] = useState(false)
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<Datos>({ resolver: zodResolver(esquema) })

  if (usuario) return <Navigate to="/" replace />

  const enviar = async (datos: Datos) => {
    setError(null)
    try {
      await entrar(datos.usuario, datos.password)
      const desde = (location.state as { desde?: string } | null)?.desde
      navigate(desde && desde !== '/login' ? desde : '/', { replace: true })
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'No se pudo iniciar sesión.')
    }
  }

  return (
    <main className="grid min-h-dvh place-items-center bg-muted/40 px-4 pt-[env(safe-area-inset-top)] pb-[env(safe-area-inset-bottom)]">
      <div className="w-full max-w-sm">
        <div className="mb-8 text-center">
          <p className="text-3xl font-semibold tracking-tight">kta_yl</p>
          <p className="mt-1 text-sm text-muted-foreground">Trabajos, jornadas y pagos</p>
        </div>

        <form
          onSubmit={handleSubmit(enviar)}
          noValidate
          className="space-y-5 rounded-2xl border bg-background p-6 shadow-sm"
        >
          {vencida && !error && (
            <Alert>
              <AlertDescription>Tu sesión se cerró. Vuelve a entrar.</AlertDescription>
            </Alert>
          )}
          {error && (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <div className="space-y-2">
            <Label htmlFor="usuario">Usuario</Label>
            <Input
              id="usuario"
              className="h-11"
              autoComplete="username"
              autoCapitalize="none"
              autoCorrect="off"
              spellCheck={false}
              enterKeyHint="next"
              aria-invalid={!!errors.usuario}
              {...register('usuario')}
            />
            {errors.usuario && <p className="text-sm text-destructive">{errors.usuario.message}</p>}
          </div>

          <div className="space-y-2">
            <Label htmlFor="password">Contraseña</Label>
            <div className="relative">
              <Input
                id="password"
                type={verPassword ? 'text' : 'password'}
                className="h-11 pr-11"
                autoComplete="current-password"
                enterKeyHint="go"
                aria-invalid={!!errors.password}
                {...register('password')}
              />
              <button
                type="button"
                onClick={() => setVerPassword((v) => !v)}
                className="absolute inset-y-0 right-0 grid w-11 place-items-center rounded-r-lg text-muted-foreground active:text-foreground"
                aria-label={verPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}
              >
                {verPassword ? <EyeOff className="size-5" /> : <Eye className="size-5" />}
              </button>
            </div>
            {errors.password && <p className="text-sm text-destructive">{errors.password.message}</p>}
          </div>

          <Button type="submit" className="h-11 w-full text-base" disabled={isSubmitting}>
            {isSubmitting && <Loader2 className="animate-spin" />}
            Entrar
          </Button>
        </form>
      </div>
    </main>
  )
}
