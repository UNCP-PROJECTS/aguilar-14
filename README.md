# Product Service (`product_service`) — Microservicio Django + Docker

**UNCP FIS — Desarrollo de Aplicaciones Web (IS093A) | Guía Práctica Semana 14**  
**Estudiante:** José Pablo Osorio Mallqui (`2022200839H`)  
**Docente:** Ing. Miguel Aguilar  
**Repositorio:** [https://github.com/UNCP-PROJECTS/aguilar-14](https://github.com/UNCP-PROJECTS/aguilar-14)

---

## 1. Arquitectura de Contenedores y Segmentación de Red

```
                      [ Host / Navegador / Postman ]
                                    |
                            TCP :8000 (o :8000-8005 con --scale web=2)
                                    v
                   +---------------------------------+
                   |     Red: gateway_net (bridge)   |
                   +---------------------------------+
                                    |
                   +---------------------------------+
                   |   Servicio: web (proyecto-web)  |
                   |   Base: python:3.11-slim (325MB)|
                   |   Usuario: appuser (uid 10001)  |
                   |   App: Gunicorn (3 workers)     |
                   |   Django 5.2 + DRF + WhiteNoise |
                   |   HEALTHCHECK -> GET /health/   |
                   +---------------------------------+
                                    |
                   +---------------------------------+
                   | Red: internal_net (internal=true|
                   |      aislada del host/internet) |
                   +---------------------------------+
                                    |
                              TCP db:5432
                                    v
                   +---------------------------------+
                   |   Servicio: db                  |
                   |   Imagen: postgres:15-alpine    |
                   |   Sin puerto publicado al host  |
                   |   HEALTHCHECK: pg_isready       |
                   +---------------------------------+
                                    |
                                    v
                   [ Volumen persistente: postgres_data ]
```

---

## 2. Instalación y Despliegue

### A. Ejecución Local de Desarrollo (Paso 1 — `runserver`)
```powershell
git clone https://github.com/UNCP-PROJECTS/aguilar-14.git
cd aguilar-14
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe poblar_datos.py
.\.venv\Scripts\python.exe manage.py test api -v 2
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### B. Despliegue Contenedorizado con Docker Compose (Pasos 2 al 5)
1. Crear `.env` a partir de `.env.example` (nunca commitear `.env` real):
   ```powershell
   Copy-Item .env.example .env
   ```
2. Construir imagen multi-stage y levantar servicios `db` y `web`:
   ```powershell
   docker compose up -d --build
   ```
3. Validar estado de salud, usuario no-root y logs:
   ```powershell
   docker compose ps
   docker compose exec web id
   docker compose logs --tail=30 web
   ```
4. Probar escalado horizontal (`--scale web=2`) y métricas de recursos:
   ```powershell
   $env:WEB_PORTS = "8000-8005:8000"
   docker compose up -d --scale web=2
   docker compose ps
   docker stats --no-stream
   # Restaurar a 1 réplica determinista en puerto 8000
   Remove-Item Env:WEB_PORTS
   docker compose up -d --scale web=1
   ```

---

## 3. Lista de Endpoints Disponibles

| Método | Ruta | Descripción |
| :--- | :--- | :--- |
| `GET` | `/` | Consola web institucional UNCP FIS (consumo en vivo de `/health/` y `/api/products/`) |
| `GET` | `/health/` | Sonda JSON (`200 OK` si PostgreSQL responde a `SELECT 1`; `503` si falla) + metadatos de contenedor y UID no-root |
| `GET, POST` | `/api/products/` | Listado (filtrable por `?categoria=`, `?activo=`, `?search=`, `?ordering=`) y creación de productos |
| `GET, PUT, PATCH, DELETE` | `/api/products/{id}/` | Consulta, actualización y eliminación individual de producto |
| `GET` | `/api/products/resumen/` | Métricas agregadas en SQL (`COUNT`, `SUM`, `AVG`, valor total de inventario) |
| `POST` | `/api/products/{id}/ajustar-stock/` | Ajuste atómico de inventario con bloqueo de fila (`select_for_update`) |
| `GET` | `/api/docs/` | Documentación interactiva Swagger UI (OpenAPI 3.0) |
| `GET` | `/api/redoc/` | Referencia técnica ReDoc |
| `GET` | `/api/schema/` | Contrato OpenAPI 3.0 descargable |
| `GET` | `/admin/` | Consola administrativa Django Admin |

---

## 4. Decisiones Técnicas y Problemas Encontrados

1. **Multi-stage Build (`builder` + `runtime`):** Se compilaron los *wheels* en una etapa `builder` sobre `python:3.11-slim` copiando primero `requirements.txt` para maximizar el reuso de caché de capas Docker, logrando una imagen final de **`325MB`** sin herramientas de compilación ni caché de `pip` (`--no-cache-dir`).
2. **Seguridad No-Root (`appuser`, UID `10001`):** El contenedor crea explícitamente `appgroup`/`appuser` (`10001:10001`), transfiere la propiedad de `/app` y cambia a `USER appuser` antes de `EXPOSE` y `CMD`.
3. **Aislamiento de PostgreSQL (`internal_net`):** `db` (`postgres:15-alpine`) reside únicamente en la red `internal_net` (`internal: true`) sin directiva `ports:`, garantizando que solo `web` pueda comunicarse con `db:5432`.
4. **Guardia contra `db.sqlite3` en Producción:** En `product_service/settings.py`, si `DJANGO_DEBUG=False` y `DB_ENGINE != 'postgresql'`, la aplicación lanza `ImproperlyConfigured` de forma explícita.
5. **Servidor WSGI `gunicorn` y Estáticos:** Se usa `CMD ["gunicorn", ...]` (nunca `runserver` en contenedor) precedido por `entrypoint.sh` que ejecuta `migrate` y `exec "$@"` para propagar señales `SIGTERM` (graceful shutdown), junto con `WhiteNoiseMiddleware` para servir estáticos de Admin/DRF.
6. **Problemas encontrados y resueltos:**
   - **TLS Reset / EOF al descargar desde CloudFront CDN vía IPv6:** `docker pull` falló contra `production.cloudfront.docker.com`; se resolvió obteniendo las imágenes oficiales desde `mirror.gcr.io/library/postgres:15-alpine` y `mirror.gcr.io/library/python:3.11-slim` con re-etiquetado local.
   - **Colisión de puertos al escalar (`--scale web=2`):** Un mapeo fijo `8000:8000` o `container_name` fijo impide levantar 2 réplicas. Se omitió `container_name` en `web` y se parametrizó `${WEB_PORTS:-8000:8000}` para escalar con `8000-8005:8000`.
   - **Finales de línea CRLF en Windows (`entrypoint.sh`):** Normalizado a LF mediante `sed -i 's/\r$//'` en el `Dockerfile`.
   - **Ausencia de `curl` en `python:3.11-slim`:** Sonda `HEALTHCHECK` implementada con `python -c "import sys, urllib.request; ..."` validando HTTP `200`.
