# Feature Specification: Resumen del catálogo en la API v2

**Feature Branch**: `spec/54-resumen-productos-v2` (spec) → `feat/54-resumen-productos-v2` (implementación)

**Created**: 2026-12-08

**Status**: Draft

**Issue**: #54

**Input**: User description: "Una ruta nueva en la API v2, `GET /api/v2/productos/resumen`, que devuelva un resumen del catálogo: cuántos productos hay y el precio mínimo, máximo y medio. Los precios usan el formato de v2 (importe como texto con dos decimales y la moneda del catálogo). El precio medio se redondea a dos decimales. La ruta aparece en el Swagger (`/docs`) con su descripción y un ejemplo de respuesta. `/api/v2/productos/{id}` sigue funcionando igual para los demás identificadores." Para quien gestiona el catálogo y para las aplicaciones que muestran un resumen sin descargar todos los productos.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ver el estado del catálogo con una sola consulta (Priority: P1)

Quien gestiona el catálogo, o una aplicación que muestra un resumen, consulta una única ruta y obtiene el número de productos y los precios mínimo, máximo y medio, sin descargar ni recorrer la lista completa.

**Why this priority**: Es el valor central de la petición.

**Independent Test**: Se consulta `GET /api/v2/productos/resumen` sin credenciales y se comprueba que responde 200 con el total y los tres precios correctos.

**Acceptance Scenarios**:

1. **Given** un catálogo con productos, **When** se consulta `GET /api/v2/productos/resumen`, **Then** responde 200 con el total de productos y los precios mínimo, máximo y medio.
2. **Given** un catálogo conocido, **When** se consulta el resumen, **Then** el total coincide con el número de productos de `GET /api/v2/productos`, y el mínimo y el máximo con el menor y el mayor precio de ese listado.
3. **Given** cualquier resumen, **When** se leen los tres precios, **Then** cada uno tiene la forma de precio de v2: `importe` como texto con exactamente 2 decimales (por ejemplo `"12.50"`) y `moneda` con la moneda del catálogo (por ejemplo `"EUR"`).
4. **Given** un catálogo cuya media exacta tiene más de 2 decimales (por ejemplo precios 10,00, 10,00 y 10,01 → 10,0033…), **When** se consulta el resumen, **Then** el importe medio se redondea a 2 decimales (`"10.00"`); una media en la mitad exacta se redondea hacia arriba (10,005 → `"10.01"`).
5. **Given** un catálogo con todos los productos al mismo precio, **When** se consulta el resumen, **Then** mínimo, máximo y medio son iguales.

---

### User Story 2 - Descubrir la ruta en la documentación (Priority: P2)

Quien integra la API abre el Swagger (`/docs`) y encuentra la ruta del resumen con su descripción y un ejemplo de respuesta, para usarla sin leer código.

**Why this priority**: Es un criterio de hecho de la petición, pero la ruta funciona sin él.

**Independent Test**: Se consulta la descripción de la API generada y se comprueba que incluye `/api/v2/productos/resumen` con descripción y ejemplo de respuesta.

**Acceptance Scenarios**:

1. **Given** el Swagger en `/docs`, **When** se consulta, **Then** aparece `GET /api/v2/productos/resumen` con una descripción en español.
2. **Given** esa entrada, **When** se abre, **Then** muestra un ejemplo de respuesta 200 con el total y los tres precios en formato v2.

---

### User Story 3 - No romper la consulta de un producto por id (Priority: P1)

Los clientes que consultan `GET /api/v2/productos/{id}` siguen recibiendo lo mismo que antes para cualquier identificador, y `resumen` deja de tratarse como identificador de producto.

**Why this priority**: Una versión publicada no puede cambiar de forma incompatible (anexo de la constitución); es el riesgo principal de añadir la ruta.

**Independent Test**: Se consultan identificadores existentes e inexistentes en `/api/v2/productos/{id}` y se comprueba que las respuestas son las de antes; `resumen` devuelve el resumen.

**Acceptance Scenarios**:

1. **Given** un identificador de producto existente, **When** se consulta `GET /api/v2/productos/{id}`, **Then** devuelve el mismo producto y formato que antes de este cambio.
2. **Given** un identificador inexistente distinto de `resumen`, **When** se consulta, **Then** responde 404 con el mismo cuerpo genérico que antes.
3. **Given** la ruta `GET /api/v2/productos/resumen`, **When** se consulta, **Then** devuelve siempre el resumen y nunca un 404 de producto.
4. **Given** el listado `GET /api/v2/productos` (con o sin `q`), **When** se consulta, **Then** su respuesta no cambia.

---

### Edge Cases

- **Catálogo vacío**: el catálogo exige al menos 5 productos y se rechaza al cargarlo si no los tiene (spec 001), así que el resumen nunca se calcula sobre cero productos. No se define respuesta especial.
- **Varias monedas**: la moneda es un atributo único del catálogo, común a todos sus productos (spec 004); los tres precios usan esa moneda y no se mezclan.
- **Productos inactivos o retirados**: el catálogo no tiene ese concepto; el resumen cuenta todos los productos.
- **Precios sin decimales en origen** (12 o 12,5): el importe siempre se muestra con 2 decimales (`"12.00"`, `"12.50"`).
- **Parámetros extra** (por ejemplo `?q=`): el resumen no filtra; se ignoran y siempre resume el catálogo completo.
- **Mayúsculas en la ruta** (`/Resumen`): no es la ruta del resumen; se trata como cualquier otro identificador (404 si no existe).
- **Privacidad y errores**: la respuesta no contiene datos personales ni detalles internos.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema DEBE ofrecer `GET /api/v2/productos/resumen`, público (sin autenticación), que responde 200 con el resumen del catálogo completo.
- **FR-002**: La respuesta DEBE contener exactamente cuatro campos: `total`, `precio_minimo`, `precio_maximo` y `precio_medio`.
- **FR-003**: `total` DEBE ser un número entero igual al número de productos del catálogo.
- **FR-004**: `precio_minimo` y `precio_maximo` DEBEN ser el menor y el mayor precio del catálogo, sin redondeo ni conversión.
- **FR-005**: `precio_medio` DEBE ser la media aritmética de los precios del catálogo, calculada sin pérdida de precisión y redondeada una sola vez a 2 decimales, con las mitades hacia arriba.
- **FR-006**: Los tres precios DEBEN usar el formato de precio de v2: objeto con `importe` (texto decimal con punto y exactamente 2 decimales, sin separador de miles ni símbolo) y `moneda` (código ISO 4217 del catálogo), como en la spec 004.
- **FR-007**: El resumen DEBE ser coherente con el listado: calculado sobre los mismos productos que `GET /api/v2/productos` sin `q`.
- **FR-008**: La ruta DEBE figurar en el Swagger (`/docs`) con una descripción y un ejemplo de respuesta 200.
- **FR-009**: `GET /api/v2/productos/{id}` DEBE comportarse igual que antes para todo identificador distinto de `resumen` (mismos códigos, cuerpos y mensajes de error genéricos). El identificador `resumen` queda reservado para el resumen.
- **FR-010**: Las respuestas de la ruta NO DEBEN cachearse, igual que el resto de la API (spec 001).
- **FR-011**: La ruta DEBE dejar métricas y logs estructurados de su uso, sin datos personales, y su tráfico DEBE contarse como v2 (anexo de la constitución; spec 004, FR-016 y FR-017).
- **FR-012**: La ruta NO DEBE exponer detalles internos en caso de error (constitución, principio I).
- **FR-013**: Las respuestas de la ruta NO DEBEN llevar las cabeceras de obsolescencia de v1 (`Deprecation`, `Sunset`, `Link` de sucesión).

### Key Entities

- **Resumen del catálogo**: `total` (entero) y tres precios (`precio_minimo`, `precio_maximo`, `precio_medio`) calculados sobre todos los productos del catálogo.
- **Precio (v2)**: pareja de `importe` (texto decimal con 2 decimales) y `moneda` (ISO 4217), ya definida en la spec 004.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Quien gestiona el catálogo conoce su número de productos y sus precios mínimo, máximo y medio con una sola consulta, sin descargar la lista.
- **SC-002**: El 100 % de las respuestas del resumen tiene los tres precios con importe de exactamente 2 decimales y una moneda ISO 4217 válida.
- **SC-003**: Para cualquier catálogo válido, el total, el mínimo y el máximo del resumen coinciden con los obtenidos del listado completo, y la media difiere de la media exacta en menos de un céntimo.
- **SC-004**: El 100 % de los identificadores de producto probados (existentes e inexistentes, distintos de `resumen`) da en `/api/v2/productos/{id}` la misma respuesta que antes del cambio.
- **SC-005**: La ruta aparece en `/docs` con descripción y ejemplo de respuesta.

## Assumptions

- **Nombres de campo** (propuesta del triage, pendiente de confirmar): `total`, `precio_minimo`, `precio_maximo`, `precio_medio`, en español como el resto de la API. Quedan fijados en una versión publicada: cambiarlos después sería incompatible.
- **Catálogo vacío**: no ocurre, porque el catálogo exige entre 5 y 10 productos (spec 001); no se define comportamiento especial.
- **Moneda única** (spec 004): todo el catálogo está en la misma moneda; varias monedas quedan fuera de esta petición.
- **Sin productos inactivos**: el modelo no los tiene; se cuentan todos.
- **Redondeo de la media**: mitades hacia arriba, aplicado una sola vez sobre la media exacta; la petición solo dice «a dos decimales».
- **Acceso público**: como el resto de la API v2 (spec 004, FR-008), no requiere autenticación.
- **Sin caché ni agregados en base de datos**: el catálogo es pequeño y se carga en memoria; el riesgo de coste del triage no aplica.
- **Fuera de alcance**: filtros (`q`), resúmenes por categoría o por moneda, paginación, autenticación, conversión de monedas, cambios en v1 y en `GET /health`, y cualquier cambio en el contenedor o el despliegue.
