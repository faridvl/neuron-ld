"""capturar_pantalla(nombre): guarda una captura de la ventana principal y devuelve cliente, documento, total y líneas.
Sirve de punto de control entre pasos (evidencia de cómo quedó la venta). No cambia nada en el POS."""
from .. import base

NOMBRE = "capturar_pantalla"
PANTALLA = "Principal: captura con PrintWindow y lectura de lblDatos, lbl_Documento, Lbl_Monto_Total, ListaArt"


def ejecutar(pos, nombre="pantalla"):
    ruta = pos.captura(nombre)
    if not ruta:
        raise base.PasoFallido("No se pudo capturar la ventana principal")
    return {"captura": ruta, "cliente": pos.texto("lblDatos"), "documento": pos.texto("lbl_Documento"),
            "total": pos.total(), "filas": pos.filas()}
