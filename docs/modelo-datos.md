# Modelo de datos (kta_yl)

Base: PostgreSQL 16 (local en Docker, producción en Supabase). Aprobado el 2026-10-23.

## Reglas generales

- Nombres de tablas y columnas en español, `snake_case`.
- **Nada se borra:** se anula o se desactiva cambiando `estado`.
- Auditoría en todas las tablas (salvo donde se indica):
  `usuario_registro` (FK a `usuarios.id`), `fecha_registro`,
  `usuario_actualizacion` (FK a `usuarios.id`, puede ser nulo), `fecha_actualizacion` (puede ser nulo).
  Las llena el backend automáticamente con el usuario que hizo la operación.
- Dinero y cantidades: `NUMERIC(12,2)`. Fechas del negocio: `DATE`. Fechas de auditoría: `TIMESTAMPTZ`.
- Zona horaria del negocio: `America/Lima`.

## Tablas

### usuarios
Quienes entran a la app.

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| usuario | varchar(50) | único |
| password_hash | varchar(255) | la contraseña nunca se guarda en texto |
| nombre, apellido | varchar(100) | |
| telefono | varchar(20) | opcional |
| email | varchar(150) | opcional |
| rol | varchar(20) | `ADMINISTRADOR` / `ENCARGADO` |
| estado | varchar(20) | `ACTIVO` / `INACTIVO` |
| ultimo_acceso | timestamptz | |
| intentos_fallidos | integer | contraseñas equivocadas seguidas (≥ 0); vuelve a 0 al entrar |
| bloqueado_hasta | timestamptz | al llegar a 5 intentos se bloquea 15 minutos |
| + auditoría | | `usuario_registro` nulo solo en el primer administrador (lo crea `scripts/crear_admin.py`) |

`ultimo_acceso`, `intentos_fallidos` y `bloqueado_hasta` no cuentan como edición para la auditoría.

### usuario_tokens
Sesiones abiertas. Se guarda la huella SHA-256 del token, nunca el token. Sin auditoría.

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| id_usuario | FK usuarios | |
| token_hash | char(64) | único; SHA-256 del token |
| fecha_expiracion | timestamptz | login + 8 horas |
| fecha_revocacion | timestamptz | se llena al cerrar sesión, cambiar contraseña o desactivar |
| ip | varchar(45) | desde dónde entró |
| user_agent | varchar(300) | navegador / celular |
| fecha_registro | timestamptz | |

Un token sirve si existe, no está revocado, no venció y su usuario está `ACTIVO`.

### clientes
Quienes nos dan el trabajo.

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| razon_social | varchar(200) | |
| tipo_documento | varchar(3) | `RUC` / `DNI` |
| numero_documento | varchar(11) | único |
| telefono, email | | opcionales |
| descripcion | text | opcional |
| estado | varchar(20) | `ACTIVO` / `INACTIVO` |
| + auditoría | | |

### unidades
Unidades de medida de los trabajos y cuántas piezas representa cada una. Se pueden agregar más
(ej. CIENTO = 100). La migración inicial crea `UNIDAD` = 1 y `MILLAR` = 1000.

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| nombre | varchar(30) | único: `UNIDAD`, `MILLAR`, … |
| equivalencia | integer | piezas que representa (> 0) |
| estado | varchar(20) | `ACTIVO` / `INACTIVO` |
| + auditoría | | `usuario_registro` nulo en las que crea la migración |

### trabajos
Lo que el cliente manda a hacer (armado de cajas, armado de bolsas, colocado de asas…).

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| id_cliente | FK clientes | |
| nombre | varchar(200) | ej. Armado de cajas |
| id_unidad | FK unidades | en qué se mide (ej. MILLAR) |
| cantidad | numeric(12,2) | lo pedido, en esa unidad (ej. 50 millares) |
| precio | numeric(12,2) | lo que paga el cliente por unidad (ej. 250 por millar); total = cantidad × precio |
| descripcion | text | opcional |
| estado | varchar(20) | `ACTIVO` / `INACTIVO` (terminado o cancelado: ya no se registran jornadas) |
| + auditoría | | |

Avance = piezas registradas en jornadas ÷ equivalencia, frente a `cantidad`.

### trabajo_fotos
Varias fotos por trabajo. El archivo vive en R2 (en local, en una carpeta); aquí solo su referencia.
El backend guarda cada foto como WEBP de hasta 1600 px, derecha y sin metadatos (sin GPS).

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| id_trabajo | FK trabajos | |
| url | varchar(500) | |
| nombre_archivo | varchar(255) | |
| estado | varchar(20) | `ACTIVO` / `ANULADO` |
| + auditoría | | |

### trabajadores
Quienes hacen los trabajos.

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| nombre, apellido | varchar(100) | |
| dni | varchar(8) | único |
| telefono, email | | opcionales |
| estado | varchar(20) | `ACTIVO` / `INACTIVO` |
| + auditoría | | |

### trabajo_trabajador
Asignación de un trabajador a un trabajo, con lo que se le paga por unidad del trabajo.

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| id_trabajo | FK trabajos | |
| id_trabajador | FK trabajadores | |
| precio_trabajador | numeric(12,2) | pago por unidad del trabajo (ej. 200 por millar) |
| estado | varchar(20) | `PENDIENTE` / `PAGADO` / `ANULADO` (ver abajo) |
| + auditoría | | |

- `PENDIENTE`: sigue en el trabajo; aparece en la jornada del día.
- `PAGADO`: lo marca el backend solo, cuando el trabajo pasa a `INACTIVO` y todas las jornadas de la
  asignación están pagadas (también al pagar la última jornada de un trabajo ya inactivo).
- `ANULADO`: asignación hecha por error o retirada; no aparece en la jornada del día.

Único: (`id_trabajo`, `id_trabajador`).

### jornadas
Lo que hizo cada trabajador en un día. Si no vino, no se registra nada.

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| id_trabajo_trabajador | FK trabajo_trabajador | |
| fecha | date | |
| piezas | integer | lo que hizo ese día, en piezas contadas (ej. 1500 cajas) |
| estado | varchar(20) | `PENDIENTE` / `PAGADA` / `ANULADA` |
| id_pago | FK pagos | nulo hasta que se paga |
| + auditoría | | |

Único: (`id_trabajo_trabajador`, `fecha`) entre las no anuladas. Una jornada `PAGADA` no se edita.

### pagos
Pago chapo de un rango de fechas.

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| fecha_inicio, fecha_fin | date | |
| monto_total | numeric(12,2) | |
| estado | varchar(20) | `CONFIRMADO` / `ANULADO` |
| + auditoría | | |

### pago_detalle
Cuánto le toca a cada trabajador por cada trabajo dentro de un pago. Sin auditoría de actualización (no se edita).

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| id_pago | FK pagos | |
| id_trabajo_trabajador | FK trabajo_trabajador | de aquí salen trabajador y trabajo |
| piezas_total | integer | suma de las piezas de sus jornadas en el pago |
| equivalencia | integer | piezas por unidad del trabajo al momento de pagar (ej. 1000) |
| precio | numeric(12,2) | `precio_trabajador` al momento de pagar (ej. 200) |
| monto | numeric(12,2) | ROUND(piezas_total ÷ equivalencia × precio, 2); ej. 1500 ÷ 1000 × 200 = 300.00 |
| usuario_registro, fecha_registro | | |

### log_cambios
Historial de cambios para el administrador. Lo llena el backend solo, después de cada guardado y en la
misma transacción. Sin auditoría propia.

| Columna | Tipo | Notas |
|---|---|---|
| id | serial PK | |
| fecha | timestamptz | cuándo |
| id_usuario | FK usuarios | quién |
| tabla | varchar(50) | ej. `trabajo_trabajador` |
| id_registro | integer | id del registro cambiado |
| accion | varchar(20) | `CREACION` / `EDICION` / `CAMBIO_ESTADO` (si solo cambió `estado`) |
| cambios | jsonb | `{"campo": {"antes": …, "despues": …}}`; solo campos que cambiaron |

No registra `usuario_tokens` ni campos de auditoría o de login (`ultimo_acceso`, intentos, bloqueo).
Las contraseñas se ven como `(contrasena)`.

## Reglas del backend

Además de las de la base:

- No se registran jornadas de fechas futuras, ni en trabajos inactivos, asignaciones no `PENDIENTE` o
  trabajadores desactivados. Una jornada `PAGADA` no se cambia.
- La planilla del día muestra trabajos `ACTIVO` con asignaciones `PENDIENTE` de trabajadores `ACTIVO`.
- Cliente con trabajos activos no se desactiva. Trabajo nuevo solo con cliente y unidad activos.
- La unidad de un trabajo no cambia si ya tiene jornadas; la equivalencia de una unidad no cambia si
  ya la usa algún trabajo.
- Asignación: no se anula con jornadas sin pagar; `PAGADO` no se toca a mano; si se reasigna un
  trabajador anulado, se reactiva con el precio nuevo. Cambiar el precio afecta solo lo que falta pagar.
- Usuarios: debe quedar un administrador activo; nadie se desactiva a sí mismo; desactivar o
  restablecer contraseña cierra las sesiones del usuario.

## Reglas que la base hace cumplir

Aunque el backend falle, PostgreSQL rechaza:

- `usuarios.usuario`, `clientes.numero_documento`, `trabajadores.dni` y `unidades.nombre` repetidos.
- Roles, estados o tipos de documento fuera de los valores de arriba.
- Unidades con equivalencia 0 o negativa; trabajos con una unidad que no existe.
- RUC que no sea de 11 dígitos, DNI que no sea de 8 (en clientes y trabajadores).
- El mismo trabajador dos veces en un trabajo.
- Dos jornadas no anuladas de la misma asignación el mismo día.
- Cantidades en cero o negativas; precios y montos negativos.
- Jornada `PAGADA` sin `id_pago`, o con `id_pago` sin estar `PAGADA`.
- Pago con `fecha_fin` antes de `fecha_inicio`.
- `pago_detalle.monto` distinto de `ROUND(piezas_total × precio ÷ equivalencia, 2)`.
- Registros sin `usuario_registro` (salvo el primer administrador y las unidades iniciales).

## Flujo del pago

1. Se elige el rango de fechas.
2. Vista previa: todas las jornadas `PENDIENTE` del rango, agrupadas por trabajo; total por trabajador
   (piezas ÷ equivalencia × precio_trabajador).
3. Se pueden **quitar trabajos** del pago: sus jornadas siguen `PENDIENTE` para un pago futuro.
4. Al confirmar: se crea `pagos` + `pago_detalle`, y las jornadas incluidas pasan a `PAGADA` con su `id_pago`.
   Las asignaciones de trabajos `INACTIVO` que ya no tienen jornadas pendientes pasan a `PAGADO`.
5. Anular un pago: `pagos.estado = ANULADO`, sus jornadas vuelven a `PENDIENTE` y `id_pago` a nulo;
   las asignaciones que estaban `PAGADO` por ese pago vuelven a `PENDIENTE`.

## Roles

| | ADMINISTRADOR | ENCARGADO |
|---|---|---|
| Usuarios | Todo | No ve la sección |
| Todo lo demás (unidades, clientes, trabajos, fotos, trabajadores, asignaciones, jornadas, pagos, anular) | Todo | Todo |
