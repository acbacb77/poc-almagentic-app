# Plan de implementación: Resumen del catálogo en la API v2

**Spec**: [spec.md](spec.md) · **Issue**: #54 · **Rama**: `feat/54-resumen-productos-v2`

## Resumen

Se añade `GET /api/v2/productos/resumen` en el router v2 existente, declarado antes de `/{id}` para que `resumen` no se capture como identificador. El resumen se calcula en memoria sobre `catalogo.productos` con `Decimal`.

## Contexto técnico

Python 3.12, FastAPI, Pydantic v2, pytest, ruff, mypy. Sin dependencias nuevas.

## Comprobación de la constitución

- I Seguridad: sin entrada externa (los parámetros se ignoran); sin errores nuevos ni detalles internos.
- II/III: cada escenario de aceptación tiene test.
- VI Simplicidad: una función en el router que reutiliza `Precio` y `CatalogoDep`.
- Anexo: `registrar_consulta` etiqueta por plantilla de ruta, así que `/api/v2/productos/resumen` se cuenta como v2 sin cambios; `Cache-Control: no-store` ya lo aplica el middleware a `/api/`.

## Decisiones

1. **Orden de rutas**: `/resumen` se registra antes de `/{id}`; `/Resumen` sigue siendo un id normal (404).
2. **Media**: suma de `Decimal` entre el total, cuantizada una sola vez a `0.01` con `ROUND_HALF_UP`.
3. **Mín/máx**: `min`/`max` de los precios, ya con 2 decimales, sin redondeo.
4. **Swagger**: `summary` y `description` en español y ejemplo en el esquema `ResumenCatalogo`.
5. **Cabeceras**: no se añaden `Deprecation` ni `Sunset`.

## Estructura

```
src/app/api/v2/productos.py        # ResumenCatalogo y ruta /resumen
tests/api/v2/test_resumen_v2.py
```
