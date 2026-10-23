import { Suspense, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router'
import { LogOut, Menu, UserRound } from 'lucide-react'
import { cn } from 'cn'
import { Cargando } from '@/components/comun/lista'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useTheme } from 'next-themes'
import { OPCIONES_TEMA } from '@/components/tema'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { MENU_PRINCIPAL, MENU_SECUNDARIO, tituloDe, visibles, type ItemMenu } from './navegacion'
import { useSesion } from '@/lib/sesion'

function Iniciales({ nombre, apellido }: { nombre: string; apellido: string }) {
  return (
    <span className="grid size-8 place-items-center rounded-full bg-primary/10 text-xs font-semibold text-primary">
      {(nombre[0] ?? '') + (apellido[0] ?? '')}
    </span>
  )
}

function EnlaceLateral({ item, alElegir }: { item: ItemMenu; alElegir?: () => void }) {
  const Icono = item.icono
  return (
    <NavLink
      to={item.ruta}
      end={item.ruta === '/'}
      onClick={alElegir}
      className={({ isActive }) =>
        cn(
          'flex h-11 items-center gap-3 rounded-lg px-3 text-sm font-medium transition-colors duration-150',
          'active:bg-muted',
          isActive
            ? 'bg-primary/10 text-primary'
            : 'text-muted-foreground hover:bg-muted hover:text-foreground',
        )
      }
    >
      <Icono className="size-5 shrink-0" aria-hidden />
      {item.titulo}
    </NavLink>
  )
}

function MenuUsuario() {
  const { usuario, salir } = useSesion()
  const { theme, setTheme } = useTheme()
  if (!usuario) return null
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon-lg" className="rounded-full" aria-label="Mi cuenta">
          <Iniciales nombre={usuario.nombre} apellido={usuario.apellido} />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        <DropdownMenuLabel className="font-normal">
          <p className="truncate text-sm font-medium text-foreground">
            {usuario.nombre} {usuario.apellido}
          </p>
          <p className="text-xs text-muted-foreground">
            {usuario.rol === 'ADMINISTRADOR' ? 'Administrador' : 'Encargado'}
          </p>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem asChild>
          <NavLink to="/perfil">
            <UserRound /> Mi perfil
          </NavLink>
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuLabel className="text-xs font-normal text-muted-foreground">Tema</DropdownMenuLabel>
        <DropdownMenuRadioGroup value={theme ?? 'system'} onValueChange={setTheme}>
          {OPCIONES_TEMA.map(({ valor, titulo, icono: Icono }) => (
            <DropdownMenuRadioItem key={valor} value={valor}>
              <Icono /> {titulo}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem onSelect={() => void salir()}>
          <LogOut /> Cerrar sesión
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

export function AppShell() {
  const { esAdmin } = useSesion()
  const { pathname } = useLocation()
  const [masAbierto, setMasAbierto] = useState(false)
  const secundario = visibles(MENU_SECUNDARIO, esAdmin)
  const enSecundario = secundario.some((item) => item.ruta === pathname) || pathname === '/perfil'

  return (
    <div className="min-h-dvh bg-muted/40 md:grid md:grid-cols-[15rem_1fr]">
      {/* Menu lateral (PC y tablet) */}
      <aside className="sticky top-0 hidden h-dvh flex-col gap-1 border-r bg-background p-3 md:flex">
        <div className="mb-3 flex h-12 items-center px-3 text-lg font-semibold tracking-tight">kta_yl</div>
        {MENU_PRINCIPAL.map((item) => (
          <EnlaceLateral key={item.ruta} item={item} />
        ))}
        <div className="my-2 border-t" />
        {secundario.map((item) => (
          <EnlaceLateral key={item.ruta} item={item} />
        ))}
      </aside>

      <div className="flex min-h-dvh flex-col">
        {/* Cabecera */}
        <header className="sticky top-0 z-20 border-b bg-background/95 pt-[env(safe-area-inset-top)] backdrop-blur supports-[backdrop-filter]:bg-background/80">
          <div className="flex h-14 items-center justify-between gap-3 px-4 md:px-6">
            <h1 className="truncate text-base font-semibold md:text-lg">
              <span className="md:hidden">{tituloDe(pathname) ?? 'kta_yl'}</span>
              <span className="hidden md:inline">{tituloDe(pathname)}</span>
            </h1>
            <MenuUsuario />
          </div>
        </header>

        {/* Contenido. En el celular deja espacio para la barra de abajo. */}
        <main className="flex-1 px-4 pt-4 pb-[calc(5.5rem+env(safe-area-inset-bottom))] md:px-6 md:pb-8">
          <Suspense fallback={<Cargando filas={3} />}>
            <Outlet />
          </Suspense>
        </main>
      </div>

      {/* Barra de abajo (celular) */}
      <nav
        aria-label="Menú principal"
        className="fixed inset-x-0 bottom-0 z-30 border-t bg-background pb-[env(safe-area-inset-bottom)] md:hidden"
      >
        <div className="grid grid-cols-5">
          {MENU_PRINCIPAL.map((item) => {
            const Icono = item.icono
            return (
              <NavLink
                key={item.ruta}
                to={item.ruta}
                end={item.ruta === '/'}
                className={({ isActive }) =>
                  cn(
                    'flex h-16 flex-col items-center justify-center gap-1 text-[11px] font-medium transition-colors duration-150 active:bg-muted',
                    isActive ? 'text-primary' : 'text-muted-foreground',
                  )
                }
              >
                <Icono className="size-6" aria-hidden />
                {item.titulo}
              </NavLink>
            )
          })}
          <button
            type="button"
            onClick={() => setMasAbierto(true)}
            className={cn(
              'flex h-16 flex-col items-center justify-center gap-1 text-[11px] font-medium transition-colors duration-150 active:bg-muted',
              enSecundario ? 'text-primary' : 'text-muted-foreground',
            )}
          >
            <Menu className="size-6" aria-hidden />
            Más
          </button>
        </div>
      </nav>

      <Sheet open={masAbierto} onOpenChange={setMasAbierto}>
        <SheetContent side="bottom" className="rounded-t-2xl pb-[calc(1rem+env(safe-area-inset-bottom))]">
          <SheetHeader>
            <SheetTitle>Más opciones</SheetTitle>
            <SheetDescription className="sr-only">Otras secciones de la app</SheetDescription>
          </SheetHeader>
          <div className="grid gap-1 px-4">
            {secundario.map((item) => (
              <EnlaceLateral key={item.ruta} item={item} alElegir={() => setMasAbierto(false)} />
            ))}
            <EnlaceLateral
              item={{ ruta: '/perfil', titulo: 'Mi perfil', icono: UserRound }}
              alElegir={() => setMasAbierto(false)}
            />
          </div>
        </SheetContent>
      </Sheet>
    </div>
  )
}
