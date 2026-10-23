import { useEffect, type ReactNode } from 'react'
import { ThemeProvider, useTheme } from 'next-themes'
import { Monitor, Moon, Sun, type LucideIcon } from 'lucide-react'
import { cn } from 'cn'

export const OPCIONES_TEMA: { valor: string; titulo: string; icono: LucideIcon }[] = [
  { valor: 'light', titulo: 'Claro', icono: Sun },
  { valor: 'dark', titulo: 'Oscuro', icono: Moon },
  { valor: 'system', titulo: 'Automático', icono: Monitor },
]

const COLOR_BARRA = { light: '#ffffff', dark: '#0a0a0a' }

/** Pone el color de la barra del celular igual al de la cabecera, segun el tema activo. */
function ColorBarraEstado() {
  const { resolvedTheme } = useTheme()
  useEffect(() => {
    const color = COLOR_BARRA[resolvedTheme === 'dark' ? 'dark' : 'light']
    document.querySelectorAll('meta[name="theme-color"]').forEach((meta) => {
      meta.setAttribute('content', color)
    })
  }, [resolvedTheme])
  return null
}

/** Claro, oscuro o el del celular/PC (por defecto). Se recuerda en este navegador. */
export function ProveedorTema({ children }: { children: ReactNode }) {
  return (
    <ThemeProvider attribute="class" defaultTheme="system" enableSystem storageKey="kta_yl.tema" disableTransitionOnChange>
      <ColorBarraEstado />
      {children}
    </ThemeProvider>
  )
}

/** Tres botones para elegir el tema (pantalla de perfil). */
export function SelectorTema() {
  const { theme, setTheme } = useTheme()
  return (
    <div role="radiogroup" aria-label="Tema" className="grid grid-cols-3 gap-2">
      {OPCIONES_TEMA.map(({ valor, titulo, icono: Icono }) => {
        const activo = (theme ?? 'system') === valor
        return (
          <button
            key={valor}
            type="button"
            role="radio"
            aria-checked={activo}
            onClick={() => setTheme(valor)}
            className={cn(
              'flex h-16 flex-col items-center justify-center gap-1 rounded-lg border text-sm font-medium transition-colors duration-150 active:scale-[0.97]',
              activo
                ? 'border-primary bg-primary/10 text-primary'
                : 'text-muted-foreground hover:bg-muted hover:text-foreground',
            )}
          >
            <Icono className="size-5" aria-hidden />
            {titulo}
          </button>
        )
      })}
    </div>
  )
}
