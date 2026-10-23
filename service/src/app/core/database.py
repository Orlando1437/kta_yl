from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import MetaData, create_engine, event, inspect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import DATABASE_URL

# Nombres fijos para indices y restricciones: asi Alembic genera migraciones estables.
CONVENCION_NOMBRES = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCION_NOMBRES)


engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=3600)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


# --- Auditoria automatica ---------------------------------------------------------------
# dependencies/auth.py guarda el id del usuario logueado en session.info[CLAVE_USUARIO].
# Antes de cada flush se llenan usuario_registro / usuario_actualizacion / fecha_actualizacion.

CLAVE_USUARIO = "id_usuario"

# Cambios que no cuentan como edicion del registro.
_CAMPOS_SIN_AUDITORIA = {
    "ultimo_acceso",
    "intentos_fallidos",
    "bloqueado_hasta",
    "usuario_actualizacion",
    "fecha_actualizacion",
}


def _cambios(obj) -> dict[str, tuple]:
    """Columnas cuyo valor cambió de verdad: {campo: (antes, después)}."""
    estado = inspect(obj)
    cambios = {}
    for col in estado.mapper.column_attrs:
        historia = estado.attrs[col.key].history
        if not historia.has_changes():
            continue
        antes = historia.deleted[0] if historia.deleted else None
        despues = historia.added[0] if historia.added else None
        if antes != despues:
            cambios[col.key] = (antes, despues)
    return cambios


@event.listens_for(Session, "before_flush")
def _auditar(session: Session, flush_context, instances) -> None:
    id_usuario = session.info.get(CLAVE_USUARIO)
    if id_usuario is None:
        return

    for obj in session.new:
        if hasattr(obj, "usuario_registro") and obj.usuario_registro is None:
            obj.usuario_registro = id_usuario

    ahora = datetime.now(timezone.utc)
    for obj in session.dirty:
        if not hasattr(obj, "usuario_actualizacion"):
            continue
        if set(_cambios(obj)) - _CAMPOS_SIN_AUDITORIA:
            obj.usuario_actualizacion = id_usuario
            obj.fecha_actualizacion = ahora


# --- Log de cambios -----------------------------------------------------------------------
# Despues de cada flush (misma transaccion) se escribe en log_cambios que cambio y quien.

_TABLAS_SIN_LOG = {"usuario_tokens", "log_cambios"}
_CAMPOS_SIN_LOG = _CAMPOS_SIN_AUDITORIA | {"id", "usuario_registro", "fecha_registro"}
_CAMPOS_OCULTOS = {"password_hash": "(contraseña)"}


def _valor_log(campo: str, valor):
    if campo in _CAMPOS_OCULTOS and valor is not None:
        return _CAMPOS_OCULTOS[campo]
    if isinstance(valor, Decimal):
        return str(valor)
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    return valor


@event.listens_for(Session, "after_flush")
def _registrar_log(session: Session, flush_context) -> None:
    id_usuario = session.info.get(CLAVE_USUARIO)
    if id_usuario is None:
        return

    filas = []
    for obj, accion in [(o, "CREACION") for o in session.new] + [(o, None) for o in session.dirty]:
        tabla = getattr(obj, "__tablename__", None)
        if tabla is None or tabla in _TABLAS_SIN_LOG:
            continue
        if accion == "CREACION":
            cambios = {
                c.key: (None, getattr(obj, c.key))
                for c in inspect(obj).mapper.column_attrs
                if getattr(obj, c.key) is not None
            }
        else:
            cambios = _cambios(obj)
        cambios = {
            k: {"antes": _valor_log(k, a), "despues": _valor_log(k, d)}
            for k, (a, d) in cambios.items()
            if k not in _CAMPOS_SIN_LOG
        }
        if not cambios:
            continue
        if accion is None:
            accion = "CAMBIO_ESTADO" if set(cambios) == {"estado"} else "EDICION"
        filas.append(
            {
                "id_usuario": id_usuario,
                "tabla": tabla,
                "id_registro": obj.id,
                "accion": accion,
                "cambios": cambios,
            }
        )

    if filas:
        session.connection().execute(Base.metadata.tables["log_cambios"].insert(), filas)
