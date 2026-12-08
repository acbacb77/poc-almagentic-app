import json
import re
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from app.main import create_app

RUTA = "/api/v2/productos/resumen"


def _resumen(tmp_path: Path, precios: list[str]) -> dict[str, dict[str, str]]:
    productos = [
        {"id": f"p{i}", "nombre": f"Producto {i}", "precio": precio}
        for i, precio in enumerate(precios)
    ]
    ruta = tmp_path / "catalogo.json"
    ruta.write_text(json.dumps({"moneda": "EUR", "productos": productos}), encoding="utf-8")
    respuesta = TestClient(create_app(ruta)).get(RUTA)
    assert respuesta.status_code == 200
    resultado: dict[str, dict[str, str]] = respuesta.json()
    return resultado


@pytest.fixture
def cliente() -> TestClient:
    return TestClient(create_app())


# --- Historia 1 ---


def test_resumen_responde_200_con_los_cuatro_campos(cliente: TestClient) -> None:
    respuesta = cliente.get(RUTA)

    assert respuesta.status_code == 200
    assert set(respuesta.json()) == {"total", "precio_minimo", "precio_maximo", "precio_medio"}


def test_resumen_coincide_con_el_listado(cliente: TestClient) -> None:
    listado = cliente.get("/api/v2/productos").json()
    precios = [Decimal(p["precio"]["importe"]) for p in listado]
    resumen = cliente.get(RUTA).json()

    assert resumen["total"] == len(listado)
    assert Decimal(resumen["precio_minimo"]["importe"]) == min(precios)
    assert Decimal(resumen["precio_maximo"]["importe"]) == max(precios)
    exacta = sum(precios) / len(precios)
    assert abs(Decimal(resumen["precio_medio"]["importe"]) - exacta) < Decimal("0.01")


def test_los_tres_precios_tienen_formato_v2(cliente: TestClient) -> None:
    resumen = cliente.get(RUTA).json()
    moneda = cliente.get("/api/v2/productos").json()[0]["precio"]["moneda"]

    for campo in ("precio_minimo", "precio_maximo", "precio_medio"):
        assert set(resumen[campo]) == {"importe", "moneda"}
        assert re.fullmatch(r"\d+\.\d{2}", resumen[campo]["importe"])
        assert resumen[campo]["moneda"] == moneda


def test_media_con_mas_de_dos_decimales_se_redondea(tmp_path: Path) -> None:
    # 30,01 / 3 = 10,0033…; con 6 productos: 60,01 / 6 = 10,00166…
    resumen = _resumen(tmp_path, ["10.00", "10.00", "10.00", "10.00", "10.00", "10.01"])

    assert resumen["precio_medio"] == {"importe": "10.00", "moneda": "EUR"}


def test_media_por_encima_de_la_mitad_redondea_hacia_arriba(tmp_path: Path) -> None:
    # 10,00 x 4 + 10,04 + 10,03 = 60,07 / 6 = 10,01166…
    resumen = _resumen(tmp_path, ["10.00", "10.00", "10.00", "10.00", "10.04", "10.03"])

    assert resumen["precio_medio"] == {"importe": "10.01", "moneda": "EUR"}


def test_media_en_la_mitad_exacta_redondea_hacia_arriba(tmp_path: Path) -> None:
    # 0,05 / 10 = 0,005 exacto -> 0,01 (el redondeo bancario daría 0,00)
    precios = ["0.00"] * 8 + ["0.01", "0.04"]
    resumen = _resumen(tmp_path, precios)

    assert resumen["precio_medio"] == {"importe": "0.01", "moneda": "EUR"}


def test_todos_al_mismo_precio_dan_minimo_maximo_y_medio_iguales(tmp_path: Path) -> None:
    resumen = _resumen(tmp_path, ["7.50"] * 5)

    esperado = {"importe": "7.50", "moneda": "EUR"}
    assert resumen["precio_minimo"] == resumen["precio_maximo"] == resumen["precio_medio"]
    assert resumen["precio_medio"] == esperado


def test_minimo_y_maximo_sin_redondeo(tmp_path: Path) -> None:
    resumen = _resumen(tmp_path, ["12.00", "12.50", "13.00", "14.00", "15.05"])

    assert resumen["precio_minimo"] == {"importe": "12.00", "moneda": "EUR"}
    assert resumen["precio_maximo"] == {"importe": "15.05", "moneda": "EUR"}


def test_parametros_extra_se_ignoran(cliente: TestClient) -> None:
    assert cliente.get(RUTA, params={"q": "zzz"}).json() == cliente.get(RUTA).json()


# --- Historia 2 ---


def test_swagger_documenta_la_ruta_con_descripcion_y_ejemplo(cliente: TestClient) -> None:
    esquema = cliente.get("/openapi.json").json()
    operacion = esquema["paths"][RUTA]["get"]

    assert operacion["description"]
    ejemplo = esquema["components"]["schemas"]["ResumenCatalogo"]["example"]
    assert set(ejemplo) == {"total", "precio_minimo", "precio_maximo", "precio_medio"}
    assert cliente.get("/docs").status_code == 200


# --- Historia 3 ---


def test_detalle_de_productos_existentes_no_cambia(cliente: TestClient) -> None:
    for producto in cliente.get("/api/v2/productos").json():
        respuesta = cliente.get(f"/api/v2/productos/{producto['id']}")
        assert respuesta.status_code == 200
        assert respuesta.json() == producto


@pytest.mark.parametrize("id_", ["no-existe", "Resumen", "RESUMEN", "resumen2"])
def test_id_inexistente_distinto_de_resumen_da_404_generico(cliente: TestClient, id_: str) -> None:
    respuesta = cliente.get(f"/api/v2/productos/{id_}")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Producto no encontrado"}


def test_listado_no_cambia(cliente: TestClient) -> None:
    listado = cliente.get("/api/v2/productos").json()

    assert len(listado) == cliente.get(RUTA).json()["total"]
    assert cliente.get("/api/v2/productos", params={"q": ""}).json() == listado


# --- Requisitos transversales ---


def test_sin_cache_y_sin_cabeceras_de_obsolescencia(cliente: TestClient) -> None:
    respuesta = cliente.get(RUTA)

    assert respuesta.headers["Cache-Control"] == "no-store"
    for cabecera in ("Deprecation", "Sunset", "Link"):
        assert cabecera not in respuesta.headers


def test_la_consulta_se_cuenta_como_v2(cliente: TestClient) -> None:
    etiquetas = {"metodo": "GET", "ruta": RUTA, "estado": "200"}
    antes = REGISTRY.get_sample_value("app_consultas_total", etiquetas) or 0

    cliente.get(RUTA)

    assert REGISTRY.get_sample_value("app_consultas_total", etiquetas) == antes + 1
