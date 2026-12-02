# ==============================================================================
# Stage 1: Builder - Compila wheels optimizados aprovechando caché de capas
# ==============================================================================
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

# Copiar solo requirements.txt primero para maximizar aciertos de caché Docker
COPY requirements.txt .

# # IA: Paquetes de compilación inflaban la imagen final ->
# Solución manual: Multi-stage build generando wheels en builder con --no-cache-dir.
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

# ==============================================================================
# Stage 2: Runtime - Imagen mínima segura con usuario no-root y Gunicorn
# ==============================================================================
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=product_service.settings

# Crear grupo y usuario no-root dedicado (prohibido ejecutar como root)
RUN groupadd --gid 10001 appgroup \
    && useradd --uid 10001 --gid appgroup --shell /bin/bash --create-home appuser

WORKDIR /app

COPY requirements.txt .
COPY --from=builder /wheels /wheels

RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt \
    && rm -rf /wheels

# # IA: Scripts .sh creados en Windows fallan por CRLF en Linux ->
# Solución manual: Normalizar LF con sed y dar +x antes de USER appuser.
COPY --chown=appuser:appgroup entrypoint.sh /app/entrypoint.sh
RUN sed -i 's/\r$//' /app/entrypoint.sh && chmod +x /app/entrypoint.sh

COPY --chown=appuser:appgroup . .

RUN python manage.py collectstatic --noinput \
    && chown -R appuser:appgroup /app

USER appuser

EXPOSE 8000

# # IA: python:3.11-slim no incluye curl para HEALTHCHECK ->
# Solución manual: Sonda nativa Python urllib.request validando HTTP 200 en /health/.
HEALTHCHECK --interval=20s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import sys, urllib.request; r = urllib.request.urlopen('http://127.0.0.1:8000/health/', timeout=3); sys.exit(0 if r.status == 200 else 1)" || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["gunicorn", "product_service.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "60", "--access-logfile", "-", "--error-logfile", "-"]
