# kta_yl — Sistema de gestión para negocio familiar

> Aplicación web **full-stack** para gestionar clientes, trabajos, trabajadores, jornadas diarias y pagos. En uso real en el día a día de un negocio familiar, **pensada primero para el celular**.

![React](https://img.shields.io/badge/React-61DAFB?style=flat&logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat&logo=tailwindcss&logoColor=white)

---

## 📌 ¿Qué es?

Una herramienta interna que digitaliza la operación de un pequeño negocio: registra clientes y trabajos, lleva la **planilla diaria** de producción por trabajador y **calcula automáticamente los pagos**. Diseñada mobile-first porque se usa sobre todo desde el teléfono.

## ✨ Características

- 👥 **Gestión completa** de clientes, trabajadores, unidades y trabajos.
- 📅 **Planilla diaria** de jornadas: se guarda solo lo que cambió.
- 💰 **Cálculo automático de pagos** (piezas × precio ÷ equivalencia), con vista previa antes de confirmar.
- 📷 **Fotos de trabajos** optimizadas en el navegador y en el servidor (se reorientan por EXIF, se reducen a 1600 px y se guardan **sin metadatos GPS**).
- 🔐 **Autenticación propia** con bcrypt y tokens guardados como huella SHA-256, con bloqueo tras varios intentos fallidos.
- 🧾 **Auditoría e historial de cambios** automáticos (quién y cuándo), sin borrar datos (se anulan por estado).
- 👤 **Roles** de Administrador y Encargado.
- 🌓 **Modo claro/oscuro** que sigue al sistema.

## 🏗️ Arquitectura

| Pieza | Tecnología | Local | Producción |
|---|---|---|---|
| **Frontend** | React 19 + Vite + TypeScript + Tailwind + shadcn/ui | Vite dev server | Cloudflare Pages |
| **Backend** | Python + FastAPI + SQLAlchemy 2.0 + Alembic | uvicorn | Render |
| **Base de datos** | PostgreSQL 16 | Docker | Supabase |
| **Fotos** | — | carpeta local | Cloudflare R2 |

Backend con **arquitectura por capas** (routers → services → models), respuestas estándar `{success, message, data}`, manejo de errores centralizado, **migraciones con Alembic** y **pruebas con pytest**.

## 🚀 Cómo ejecutarlo en local

```bash
docker compose up -d --build
# API  → http://localhost:8000/docs
# Web  → http://localhost:5173
```

## 📱 Capturas

> _Agregar aquí 2–3 capturas de la app (inicio, planilla del día, pagos). Es lo que más llama la atención al abrir el repo._

---

Proyecto personal · Desarrollado por [Jean Orlando Solis](https://github.com/Orlando1437)
