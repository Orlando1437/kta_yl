from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.core.config import LOGIN_MAX_INTENTOS
from app.core.security import hash_token
from app.dependencies.auth import solo_administrador
from app.exceptions.auth import SinPermisoException
from app.models.usuario_token import UsuarioToken
from conftest import PASSWORD, bearer


def _hace(minutos=0):
    return datetime.now(timezone.utc) - timedelta(minutes=minutos)


# --- Login ---------------------------------------------------------------------------------


def test_login_correcto(client, db, crear_usuario):
    u = crear_usuario()
    r = client.post("/api/auth/login", json={"usuario": "admin", "password": PASSWORD})

    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-store"
    cuerpo = r.json()
    assert cuerpo["success"] is True
    assert cuerpo["message"] == "Sesión iniciada correctamente"
    data = cuerpo["data"]
    assert data["token_type"] == "Bearer"
    assert data["expires_in"] == 8 * 3600
    assert data["usuario"] == {
        "id": u.id, "usuario": "admin", "nombre": "Nombre", "apellido": "Apellido",
        "rol": "ADMINISTRADOR",
    }
    assert len(data["token"]) >= 43

    # En la base se guarda solo la huella del token, nunca el token.
    sesion = db.scalar(select(UsuarioToken).where(UsuarioToken.id_usuario == u.id))
    assert sesion.token_hash == hash_token(data["token"])
    assert data["token"] not in sesion.token_hash
    db.refresh(u)
    assert u.ultimo_acceso is not None


def test_login_ignora_mayusculas_y_espacios_del_usuario(client, crear_usuario):
    crear_usuario("orlando.solis")
    r = client.post("/api/auth/login", json={"usuario": " Orlando.Solis ", "password": PASSWORD})
    assert r.status_code == 200


def test_mismo_mensaje_si_el_usuario_no_existe_o_la_clave_esta_mal(client, crear_usuario):
    crear_usuario()
    clave_mal = client.post("/api/auth/login", json={"usuario": "admin", "password": "otra-cosa"})
    no_existe = client.post("/api/auth/login", json={"usuario": "nadie", "password": "otra-cosa"})

    assert clave_mal.status_code == no_existe.status_code == 401
    assert clave_mal.json() == no_existe.json() == {
        "success": False, "message": "Usuario o contraseña incorrectos.", "data": None,
    }


def test_bloqueo_tras_intentos_fallidos(client, db, crear_usuario):
    u = crear_usuario()
    for _ in range(LOGIN_MAX_INTENTOS - 1):
        r = client.post("/api/auth/login", json={"usuario": "admin", "password": "mal"})
        assert r.status_code == 401

    r = client.post("/api/auth/login", json={"usuario": "admin", "password": "mal"})
    assert r.status_code == 429
    assert r.json()["data"] == {"minutos_restantes": 15}

    # Bloqueado: ni con la clave correcta entra.
    r = client.post("/api/auth/login", json={"usuario": "admin", "password": PASSWORD})
    assert r.status_code == 429

    # Pasado el bloqueo entra y el contador queda en cero.
    u.bloqueado_hasta = _hace(1)
    db.commit()
    r = client.post("/api/auth/login", json={"usuario": "admin", "password": PASSWORD})
    assert r.status_code == 200
    db.refresh(u)
    assert u.intentos_fallidos == 0 and u.bloqueado_hasta is None


def test_usuario_inactivo_no_entra(client, crear_usuario):
    crear_usuario(estado="INACTIVO")
    r = client.post("/api/auth/login", json={"usuario": "admin", "password": PASSWORD})
    assert r.status_code == 403
    assert r.json()["message"] == "Tu usuario está desactivado. Habla con el administrador."


def test_login_sin_password_da_422_con_formato_comun(client):
    r = client.post("/api/auth/login", json={"usuario": "admin"})
    assert r.status_code == 422
    cuerpo = r.json()
    assert cuerpo["success"] is False
    assert cuerpo["message"].startswith("password:")


# --- Token -----------------------------------------------------------------------------------


def test_me_con_token(client, crear_usuario, login):
    crear_usuario()
    r = client.get("/api/auth/me", headers=bearer(login()))
    assert r.status_code == 200
    assert r.json()["data"]["usuario"]["usuario"] == "admin"


@pytest.mark.parametrize(
    "headers, mensaje",
    [
        ({}, "Token Bearer requerido."),
        (bearer("token-inventado"), "Sesión inválida o vencida. Vuelve a iniciar sesión."),
    ],
)
def test_me_sin_token_valido(client, headers, mensaje):
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 401
    assert r.json()["message"] == mensaje


def test_token_vencido(client, db, crear_usuario, login):
    crear_usuario()
    token = login()
    sesion = db.scalar(select(UsuarioToken).where(UsuarioToken.token_hash == hash_token(token)))
    sesion.fecha_expiracion = _hace(1)
    db.commit()
    assert client.get("/api/auth/me", headers=bearer(token)).status_code == 401


def test_logout_anula_el_token_al_instante(client, crear_usuario, login):
    crear_usuario()
    token = login()
    r = client.post("/api/auth/logout", headers=bearer(token))
    assert r.status_code == 200
    assert client.get("/api/auth/me", headers=bearer(token)).status_code == 401


def test_desactivar_usuario_corta_su_sesion(client, db, crear_usuario, login):
    u = crear_usuario()
    token = login()
    u.estado = "INACTIVO"
    db.commit()
    assert client.get("/api/auth/me", headers=bearer(token)).status_code == 401


# --- Cambio de contrasena ------------------------------------------------------------------


def test_cambiar_password(client, db, crear_usuario, login):
    u = crear_usuario()
    otra_sesion = login()
    token = login()

    r = client.patch(
        "/api/auth/password",
        headers=bearer(token),
        json={"password_actual": PASSWORD, "password_nueva": "nueva-clave-2"},
    )
    assert r.status_code == 200

    # La sesion actual sigue; las demas se cierran.
    assert client.get("/api/auth/me", headers=bearer(token)).status_code == 200
    assert client.get("/api/auth/me", headers=bearer(otra_sesion)).status_code == 401
    # Entra con la nueva, no con la vieja.
    assert client.post("/api/auth/login", json={"usuario": "admin", "password": PASSWORD}).status_code == 401
    assert login(password="nueva-clave-2")
    # La auditoria registra quien hizo el cambio.
    db.refresh(u)
    assert u.usuario_actualizacion == u.id and u.fecha_actualizacion is not None


@pytest.mark.parametrize(
    "actual, nueva, estado, mensaje",
    [
        ("incorrecta", "nueva-clave-2", 400, "La contraseña actual no es correcta."),
        (PASSWORD, PASSWORD, 400, "La nueva contraseña debe ser distinta de la actual."),
        (PASSWORD, "corta", 422, "password_nueva: La contraseña debe tener al menos 8 caracteres."),
        (PASSWORD, "ñ" * 40, 422, "password_nueva: La contraseña es demasiado larga."),
    ],
)
def test_cambiar_password_rechazos(client, crear_usuario, login, actual, nueva, estado, mensaje):
    crear_usuario()
    r = client.patch(
        "/api/auth/password",
        headers=bearer(login()),
        json={"password_actual": actual, "password_nueva": nueva},
    )
    assert r.status_code == estado
    assert r.json()["message"] == mensaje


# --- Roles -----------------------------------------------------------------------------------


def test_solo_administrador(crear_usuario):
    admin = crear_usuario("admin")
    encargado = crear_usuario("mama", rol="ENCARGADO")
    assert solo_administrador(admin) is admin
    with pytest.raises(SinPermisoException):
        solo_administrador(encargado)
