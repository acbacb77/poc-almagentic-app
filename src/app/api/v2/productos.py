from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from app.catalogo import Catalogo, Producto
from app.observabilidad import registrar_busqueda

router = APIRouter(prefix="/api/v2/productos", tags=["productos"])

LONGITUD_MAXIMA_Q = 200


def _catalogo(request: Request) -> Catalogo:
    catalogo: Catalogo = request.app.state.catalogo
    return catalogo


CatalogoDep = Annotated[Catalogo, Depends(_catalogo)]


class Precio(BaseModel):
    importe: str
    moneda: str


class ProductoV2(BaseModel):
    id: str
    nombre: str
    precio: Precio


class ResumenCatalogo(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total": 6,
                "precio_minimo": {"importe": "4.50", "moneda": "EUR"},
                "precio_maximo": {"importe": "99.90", "moneda": "EUR"},
                "precio_medio": {"importe": "35.17", "moneda": "EUR"},
            }
        }
    )

    total: int
    precio_minimo: Precio
    precio_maximo: Precio
    precio_medio: Precio


def a_v2(producto: Producto, moneda: str) -> ProductoV2:
    # El catálogo ya garantiza exactamente 2 decimales: el importe es ese valor, sin redondeo.
    precio = Precio(importe=format(producto.precio, "f"), moneda=moneda)
    return ProductoV2(id=producto.id, nombre=producto.nombre, precio=precio)


# Reglas de `q` y de errores de las specs 002 y 003 (FR-006, FR-007).
@router.get("", responses={422: {"description": "Parámetro q no válido"}})
def listar_productos(catalogo: CatalogoDep, q: str | None = None) -> list[ProductoV2]:
    texto = (q or "").strip()
    if not texto:
        return [a_v2(p, catalogo.moneda) for p in catalogo.productos]
    if len(texto) > LONGITUD_MAXIMA_Q:
        raise HTTPException(status_code=422, detail="Parámetro q no válido")
    encontrados = catalogo.buscar_por_nombre(texto)
    registrar_busqueda(len(texto), len(encontrados))
    return [a_v2(p, catalogo.moneda) for p in encontrados]


# Debe ir antes de `/{id}`: `resumen` es un identificador reservado.
@router.get(
    "/resumen",
    summary="Resumen del catálogo",
    description=(
        "Devuelve cuántos productos hay en el catálogo y sus precios mínimo, máximo y medio, "
        "con el importe como texto de 2 decimales y la moneda del catálogo. El precio medio "
        "se redondea a 2 decimales (mitades hacia arriba). No admite filtros."
    ),
)
def resumen_catalogo(catalogo: CatalogoDep) -> ResumenCatalogo:
    precios = [p.precio for p in catalogo.productos]
    medio = (sum(precios, Decimal(0)) / len(precios)).quantize(Decimal("0.01"), ROUND_HALF_UP)

    def precio(importe: Decimal) -> Precio:
        return Precio(importe=format(importe, "f"), moneda=catalogo.moneda)

    return ResumenCatalogo(
        total=len(precios),
        precio_minimo=precio(min(precios)),
        precio_maximo=precio(max(precios)),
        precio_medio=precio(medio),
    )


@router.get("/{id}", responses={404: {"description": "Producto no encontrado"}})
def consultar_producto(id: str, catalogo: CatalogoDep) -> ProductoV2:
    producto = catalogo.buscar(id)
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return a_v2(producto, catalogo.moneda)
