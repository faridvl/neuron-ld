"""cambiar_documento(tipo, subtipo=None, esperado=None): Documento -> Tipos de Documentos -> botón del tipo -> subtipo -> Aceptar.
tipo: 'contado' | 'credito' (o el comienzo del texto del botón, p. ej. 'APARTADO').
Terminó cuando el campo Documento contiene `esperado` (por defecto, el tipo)."""
from pywinauto.controls.common_controls import ListViewWrapper

from .. import base

NOMBRE = "cambiar_documento"
PANTALLA = "Tipos de Documentos (modal); abre Bn_Documento"
# El botón de contado cambió de nombre entre versiones del POS: se prueban los dos.
BOTON_POR_TIPO = {"contado": ("FACTURA DE CONT", "VENTA DE CONT"), "credito": ("FACTURA DE CR",)}
TEXTO_ESPERADO = {"contado": "contado", "credito": "dito"}


class _ListaPorUia:
    """La lista de subtipos leída por UIA. ListViewWrapper lee la memoria del otro proceso y falla cuando el POS es
    de 32 bits y Python de 64 (POS compilado para x86, como el de los releases)."""

    def __init__(self, handle):
        self._filas = [hijo for hijo in base._envoltura(handle).children() if hijo.element_info.control_type == "ListItem"]

    def item_count(self):
        return len(self._filas)

    def texto(self, indice):
        return self._filas[indice].window_text()

    def select(self, indice):
        self._filas[indice].select()


class _ListaWin32:
    def __init__(self, handle):
        self._vista = ListViewWrapper(handle)

    def item_count(self):
        return self._vista.item_count()

    def texto(self, indice):
        return self._vista.get_item(indice).text()

    def select(self, indice):
        self._vista.select(indice)


def _lista_con_filas(dialogo):
    for h in base.descendientes(dialogo):
        if "SysListView32" in base.clase(h):
            for lector in (_ListaPorUia, _ListaWin32):
                try:
                    vista = lector(h)
                    if vista.item_count() > 0:
                        return vista
                except (OSError, RuntimeError):
                    continue
    return None


def _pulsar_tipo(dialogo, comienzos):
    for numero, comienzo in enumerate(comienzos, 1):
        try:
            base.clic_boton(dialogo, comienzo)
            return
        except base.PasoFallido:
            if numero == len(comienzos):
                raise


def ejecutar(pos, tipo="credito", subtipo=None, esperado=None):
    esperado = (esperado or TEXTO_ESPERADO.get(tipo, tipo)).lower()
    actual = pos.texto("lbl_Documento").lower()
    if esperado in actual and (not subtipo or subtipo.lower() in actual):
        return {"ya_estaba": True}
    pos.invocar("Bn_Documento")
    dialogo = base.esperar_ventana(pos.pid, "Tipos de Documentos")
    if not dialogo:
        raise base.PasoFallido("No abrió 'Tipos de Documentos'")
    _pulsar_tipo(dialogo, BOTON_POR_TIPO.get(tipo, (tipo,)))

    vista = base.esperar(lambda: _lista_con_filas(dialogo), 10)
    if vista is not None:
        fila = 0
        if subtipo:
            textos = [vista.texto(i) for i in range(vista.item_count())]
            fila = next((i for i, t in enumerate(textos) if subtipo.lower() in t.lower()), None)
            if fila is None:
                raise base.PasoFallido("No hay subtipo %r entre %s" % (subtipo, textos))
        vista.select(fila)
        base.clic_boton(dialogo, "Aceptar")
    if not base.esperar(lambda: esperado in pos.texto("lbl_Documento").lower(), 15):
        raise base.PasoFallido("Documento no dice %r (dice %r)" % (esperado, pos.texto("lbl_Documento")))
    return {"documento": pos.texto("lbl_Documento")}
