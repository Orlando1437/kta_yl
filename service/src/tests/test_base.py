from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.database import CLAVE_USUARIO
from app.exceptions.handlers import integrity_error_handler
from app.models.cliente import Cliente


def test_raiz_y_health(client):
    assert client.get("/").json() == {"message": "kta_yl-service funcionando"}
    assert client.get("/health").json() == {"status": "ok", "database": "ok"}


def test_ruta_inexistente_usa_el_formato_comun(client):
    r = client.get("/api/no-existe")
    assert r.status_code == 404
    assert r.json() == {"success": False, "message": "La ruta solicitada no existe.", "data": None}


def _cliente(**datos):
    return Cliente(**{"razon_social": "Cli", "tipo_documento": "RUC",
                      "numero_documento": "20123456789", **datos})


def test_auditoria_llena_quien_crea_y_quien_edita(db, crear_usuario):
    creador = crear_usuario("admin")
    editor = crear_usuario("mama", rol="ENCARGADO")

    db.info[CLAVE_USUARIO] = creador.id
    c = _cliente()
    db.add(c)
    db.commit()
    assert c.usuario_registro == creador.id
    assert c.usuario_actualizacion is None

    db.info[CLAVE_USUARIO] = editor.id
    c.razon_social = "Cliente editado"
    db.commit()
    assert c.usuario_registro == creador.id
    assert c.usuario_actualizacion == editor.id
    assert c.fecha_actualizacion is not None


def test_ultimo_acceso_no_cuenta_como_edicion(db, crear_usuario):
    u = crear_usuario()
    db.info[CLAVE_USUARIO] = u.id
    u.ultimo_acceso = datetime.now(timezone.utc)
    db.commit()
    assert u.usuario_actualizacion is None


def test_sin_usuario_logueado_la_base_rechaza_el_registro(db):
    db.add(_cliente())
    with pytest.raises(IntegrityError):
        db.commit()


def test_error_de_duplicado_se_traduce_a_409(db, crear_usuario):
    u = crear_usuario()
    db.info[CLAVE_USUARIO] = u.id
    db.add(_cliente())
    db.commit()

    db.add(_cliente())
    with pytest.raises(IntegrityError) as e:
        db.commit()
    db.rollback()

    respuesta = integrity_error_handler(None, e.value)
    assert respuesta.status_code == 409
    assert respuesta.body == (
        b'{"success":false,"message":"Ya existe un registro con esos datos.",'
        b'"data":{"restriccion":"uq_clientes_numero_documento"}}'
    )
