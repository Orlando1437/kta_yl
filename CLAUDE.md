# kta_yl

App web para gestionar clientes, trabajos, trabajadores, jornadas diarias y pagos a trabajadores.
Uso interno (pocos usuarios), pensada sobre todo para el celular.

## Estructura

```
kta_yl/
├── app/        frontend: React + Vite + Tailwind CSS + shadcn/ui
├── service/    backend: Python + FastAPI + SQLAlchemy + Alembic
└── docs/
    └── modelo-datos.md   tablas, estados, flujo del pago y roles (fuente de verdad)
```

## Stack y despliegue

| Pieza | Local | Producción |
|---|---|---|
| Frontend (`app/`) | Vite dev server | Cloudflare Pages |
| Backend (`service/`) | uvicorn | Render |
| Base de datos | PostgreSQL 16 en Docker | Supabase (PostgreSQL) |
| Fotos | carpeta local | Cloudflare R2 |
| Código | — | GitHub privado `Orlando1437/kta_yl` (rama `main`) |

Login propio (tabla `usuarios`, token), no el de Supabase.

## Convenciones

- Todo en español: tablas, columnas, mensajes y commits.
- Antes de cambiar tablas, leer `docs/modelo-datos.md` y mantenerlo al día.
- Cambios de base solo con migraciones de Alembic (así se replican igual en Supabase).
- Nada se borra: se anula o desactiva con `estado`. La auditoría (`usuario_registro`, etc.) la llena el backend.
- Roles: `ADMINISTRADOR` (todo) y `ENCARGADO` (todo menos usuarios).
- Secretos solo en `.env` locales (ignorados por Git) o en el panel de cada servicio. Nunca en el repo.
- Todo en local y sin commit hasta que el dueño diga "súbelo".

## Backend (`service/`)

Misma estructura y convenciones que las APIs de Deltron (modelo: api-management-service).

```
service/
├── .venv/                    venv (Python 3.14; en esta PC `py` en vez de `python`)
└── src/
    ├── .env  .env.example    DATABASE_URL, CORS_ORIGINS, TOKEN_VALIDITY_HOURS, LOGIN_* , *_PAGE_LIMIT
    ├── requirements.txt  requirements-dev.txt   (versiones acotadas)
    ├── alembic.ini  migraciones/   una migración por cambio de tablas
    ├── pytest.ini  tests/          pytest contra la base kta_yl_test
    ├── scripts/crear_admin.py
    └── app/
        ├── main.py           FastAPI, CORS, manejadores, routers, GET / y GET /health
        ├── core/             config.py (os.getenv), database.py (Base + auditoría automática),
        │                     responses.py (ok / error), security.py (bcrypt, tokens)
        ├── dependencies/     database.py (get_db), auth.py (get_sesion_actual, get_usuario_actual, solo_administrador)
        ├── exceptions/       base.py (AppException, NotFound, Conflict…), auth.py, handlers.py
        ├── models/           un archivo por tabla; comun.py = mixins de auditoría y estados permitidos
        ├── schemas/          un archivo por recurso: <X>Create, <X>Update, <X>Out
        ├── routers/          un archivo por recurso
        ├── services/         <recurso>_service.py: lógica de negocio y consultas (sin capa repository)
        └── utils/            pagination.py (PaginationParams, paginated_result)
```

Convenciones (como Deltron):

- Rutas `/api/<recurso>` en plural y kebab-case, sin versión. En el router: `prefix="/api/clientes"` y las rutas de lista y creación con `""`.
- Métodos: `GET ""` lista paginada (`limit`/`offset`) · `GET "/{id}"` · `POST ""` (201) · `PUT "/{id}"` · `PATCH "/{id}/estado"`. **Sin DELETE.**
- Respuesta siempre `{success, message, data}` (`ok(data, "Cliente creado correctamente")`). Las listas: `ok(paginated_result(...))`.
- Errores: lanzar excepciones de `exceptions/` (crear una por dominio, ej. `ClienteNotFoundException`). Los manejadores dan el mismo formato con `success: false`. Un `IntegrityError` se convierte en 409 según el prefijo de la restricción (`uq_`, `fk_`, `ck_`).
- Cada ruta con `summary` y `description`; tags en español.
- **Todo texto que ve el usuario va en español correcto, con tildes y ñ** (mensajes de la API, descripciones de `/docs`, pantallas). Aquí NO aplica la costumbre de Deltron de escribir sin tildes. Los identificadores (variables, rutas como `/api/jornadas/dia`, claves JSON como `accion` o `despues`, nombres de `parametrize`) siguen sin tildes.
- Endpoints `def` síncronos. SQLAlchemy 2.0 (`select(...)`), nunca concatenar texto en SQL.
- Auditoría: `get_sesion_actual` guarda el usuario en `db.info`; antes de cada flush se llenan `usuario_registro`, `usuario_actualizacion` y `fecha_actualizacion`. Los services no las tocan.

Mejoras frente a Deltron: contraseñas con bcrypt, tokens guardados como huella SHA-256, Alembic, pruebas y versiones acotadas.

### Login

- `POST /api/auth/login` → token aleatorio de 256 bits; en `usuario_tokens` solo va su SHA-256. Vence en `TOKEN_VALIDITY_HOURS` (8).
- `LOGIN_MAX_INTENTOS` (5) fallos seguidos → bloqueo de `LOGIN_BLOQUEO_MINUTOS` (15). Mismo mensaje si el usuario no existe o la clave está mal.
- `POST /api/auth/logout`, `GET /api/auth/me`, `PATCH /api/auth/password` (cierra las demás sesiones).
- Al desactivar un usuario, sus tokens dejan de servir (se revisa `estado` en cada petición).
- Para pasar a JWT solo cambian `services/auth_service.py` y `dependencies/auth.py`.

### Endpoints

| Recurso | Rutas | Quién |
|---|---|---|
| Auth | `POST /api/auth/login`, `POST /logout`, `GET /me`, `PATCH /password` | todos |
| Inicio | `GET /api/inicio` (trabajos activos, hoy, por pagar) | todos |
| Usuarios | CRUD + `PATCH /{id}/estado`, `PATCH /{id}/password` (restablecer) | solo admin |
| Unidades, clientes, trabajadores, trabajos | CRUD + `PATCH /{id}/estado` | todos |
| Asignaciones | `GET/POST /api/trabajos/{id}/trabajadores`, `PUT /api/asignaciones/{id}` (precio), `PATCH /api/asignaciones/{id}/estado` | todos |
| Jornadas | `GET/PUT /api/jornadas/dia` (planilla del día), `GET /api/jornadas`, `PATCH /{id}/estado` (anular) | todos |
| Pagos | `GET /api/pagos/vista-previa`, `POST /api/pagos`, `GET`, `GET /{id}`, `PATCH /{id}/estado` (anular) | todos |
| Fotos | `GET/POST /api/trabajos/{id}/fotos` (multipart, campo `archivo`), `PATCH /api/fotos/{id}/estado` (quitar) | todos |
| Log de cambios | `GET /api/log-cambios` | solo admin |

- Dinero: `services/calculos.py` (`monto = ROUND(piezas × precio ÷ equivalencia, 2)`, igual que el CHECK de la base). Los schemas redondean montos de entrada a 2 decimales (`Monto` en `schemas/comun.py`).
- Pagos: `pago_service._calcular` es el mismo para vista previa y confirmación (la confirmación bloquea las jornadas con `FOR UPDATE`).
- Fotos (`services/foto_service.py`): se acepta JPG/PNG/WEBP hasta `FOTOS_MAX_MB`; Pillow la endereza (EXIF), la achica a 1600 px y la guarda como WEBP **sin metadatos** (las fotos del celular traen GPS). Nombre `trabajos/{id}/{uuid}.webp`. El almacén se elige con `FOTOS_ALMACEN`: `local` (carpeta `src/uploads`, publicada en `/uploads`, solo desarrollo) o `r2` (`core/almacenamiento.py`, variables `R2_*`; **todavía no probado contra R2 real**). Quitar una foto = `ANULADO`, el archivo queda.
- `log_cambios` lo llena el evento `after_flush` de `core/database.py` (no lo toquen los services). Solo registra si hay usuario logueado y solo campos que cambiaron de verdad; `password_hash` se muestra como `(contrasena)`.

## Frontend (`app/`)

React 19 + Vite + TypeScript + Tailwind CSS v4 + shadcn/ui (estilo `radix-nova`, iconos lucide).
Pensado primero para el celular.

```
app/src/
├── main.tsx  App.tsx       rutas (react-router), React Query, Toaster
├── index.css               tema (verde de marca en --primary) + base "mobile-native"
├── lib/api.ts              api<T>(ruta, {method, body, params}) → {data, message}; lanza ApiError
├── lib/consultas.ts        useConsulta<T>(ruta, params) (React Query) y useCambio({metodo, ruta, refrescar})
├── lib/tipos.ts            tipos de lo que devuelve la API (montos llegan como texto "12.50")
├── lib/formato.ts          formatoSoles, fechas (aFecha/hoyIso/formatoDiaRelativo…), enUnidad, montoPiezas
├── lib/sesion.tsx          ProveedorSesion / useSesion: usuario, esAdmin, entrar, salir
├── components/ui/          componentes de shadcn (agregar con npx shadcn@latest add <x>)
├── components/comun/       Panel (abajo en celular / ventana en PC), Campo, Confirmar, EstadoBadge,
│                           lista.tsx (Buscador, Filtro, Fila, Vacio, Cargando, ErrorCarga, MasResultados), montos.ts
├── components/layout/      app-shell (cabecera, barra de abajo en celular, menú lateral en PC), navegacion.ts
├── components/rutas.tsx    RutaProtegida, SoloAdmin
└── pages/                  inicio, jornada, trabajos, trabajo-detalle, pagos (+ PaginaPagoDetalle), clientes,
                            trabajadores, unidades, usuarios, historial, perfil, login
```

- Patrón de pantalla de lista: copiar `pages/clientes.tsx` (lista + Buscador + Filtro + Panel con formulario react-hook-form + zod + Confirmar para cambios de estado).
- Después de guardar, `useCambio` muestra el mensaje del backend y refresca las consultas cuyas rutas empiezan con lo indicado en `refrescar`.
- Listas: se piden con `limit: 200` y búsqueda en el backend (sin paginación en pantalla); `MasResultados` avisa si hay más.
- Fotos (`components/trabajos/fotos.tsx`): `lib/imagen.ts` achica en el navegador (1600 px, JPEG) antes de subir con `api(ruta, {method: 'POST', formulario})`; las URLs se muestran con `urlArchivo()` (antepone la API si empiezan con `/`).
- Jornada del día: guarda solo las casillas cambiadas (`PUT /api/jornadas/dia`); avisa si se cambia de día con cambios sin guardar.
- Fechas del negocio (`AAAA-MM-DD`): usar `aFecha`/`hoyIso` de `lib/formato.ts`, nunca `new Date("AAAA-MM-DD")` (la zona horaria corre el día).

- Sesión en `localStorage` (`kta_yl.sesion`); se cierra sola al vencer o con cualquier 401 del backend.
- Tema claro/oscuro con `next-themes` (`components/tema.tsx`): por defecto sigue al sistema; se elige en Mi perfil o en el menú de la cuenta (`kta_yl.tema`). Colores en `:root` y `.dark` de `index.css`; usar siempre los tokens (`bg-background`, `text-muted-foreground`, `text-primary`…), nunca colores fijos.
- Rutas solo de administrador (Usuarios, Historial de cambios): dentro de `<SoloAdmin>` en `App.tsx` y con `soloAdmin: true` en `navegacion.ts` (el backend también las protege).
- Utilidad de clases: `import { cn } from "cn"` (paquete de shadcn que reemplaza clsx + tailwind-merge).
- Celular (skill `mobile-native`): campos de 16px, toques de 44px (`h-11`), `100dvh`, `env(safe-area-inset-*)`,
  sin `user-scalable=no`, hover solo con `hover:` de Tailwind (ya va con `@media (hover: hover)`).
- Revisar en un celular real antes de dar algo por terminado: el emulador del navegador no muestra todo.
- Skills de diseño en `.claude/skills/`: `impeccable` (sin ganchos ni telemetría), `mobile-native`, `break-ui`,
  `emil-design-eng`. El `.exe` de Impeccable no va a Git (`npx impeccable install --providers=claude --scope=project --no-hooks` lo reinstala); `skills-lock.json` registra las de Emil.

```bash
cd app && npx tsc -b && npx oxlint src     # revisar tipos y código
```

## Comandos

Desde la raíz del proyecto (Docker Desktop abierto):

```bash
docker compose up -d --build         # base + API (http://localhost:8000/docs) + web (http://localhost:5173)
docker compose logs -f api           # ver lo que pasa en la API
docker compose down                  # apagar todo (los datos se conservan)
docker exec -it kta_yl-db psql -U kta_yl -d kta_yl   # consola SQL
```

- El contenedor `kta_yl-api` monta `service/src` y corre `alembic upgrade head` + `uvicorn --reload` (con `WATCHFILES_FORCE_POLLING`, necesario en Windows). Al cambiar `requirements.txt` hay que volver a `--build`.
- En desarrollo el frontend llama a `/api` y `/uploads` en su mismo origen y el **proxy de Vite** lo pasa al backend (`VITE_PROXY_API`, en Docker `http://api:8000`). Así se entra desde el celular con `http://<IP de la PC>:5173` sin tocar CORS. En producción se define `VITE_API_URL` con la URL de Render.
- El contenedor `kta_yl-web` monta `app/` y corre Vite con recarga en vivo (`VITE_POLLING=true`). Su `node_modules` es propio (volumen anónimo): al agregar paquetes, `npm install` en `app/` y luego `docker compose up -d --build web`.
- Dentro de Docker la base es `db:5432`; `DATABASE_URL` se arma en `docker-compose.yml` con los `DB_*` del `.env` de la raíz.

Desde `service/src` (venv local, para pruebas y migraciones):

```bash
py -3.14 -m venv ../.venv && ../.venv/Scripts/pip install -r requirements-dev.txt   # primera vez
../.venv/Scripts/python -m pytest                                         # pruebas (base kta_yl_test)
../.venv/Scripts/alembic upgrade head                                     # aplicar migraciones
../.venv/Scripts/alembic revision --autogenerate -m "descripcion"         # nueva migración tras cambiar models/
../.venv/Scripts/alembic check                                            # ¿modelos y base coinciden?
../.venv/Scripts/python -m scripts.crear_admin                            # crear administrador
../.venv/Scripts/python -m pyflakes app migraciones scripts tests         # revisar código
```

- Revisar cada migración generada antes de aplicarla. Autogenerate **no detecta CHECK nuevos**: agregarlos a mano (`op.create_check_constraint`).
- La base de pruebas `kta_yl_test` se crea una vez con `docker exec kta_yl-db psql -U kta_yl -d kta_yl -c "create database kta_yl_test"`; las pruebas la recrean con las migraciones y deshacen cada cambio.
- `--root-path` (si algún día va detrás de un prefijo) se pasa a uvicorn, no a `FastAPI()`.
