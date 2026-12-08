# POS14 - Ventas de sacos al WMS (campo a campo)

Fuente de verdad: `POS14.json` (de ahi sale la hoja del Excel). Esta pagina resume el payload del aviso.
Envio: `POST https://usw3-gw.dm-us.informaticacloud.com/devapi.dospinos.com/agv/v1/p_POS14_VentasSacos (desarrollo; hoy no hay URL de produccion)`. Sentido: LDCOM -> Dos Pinos. Es distinta de LDP10 (granel a SAP).

Forma del cuerpo: `Estructura.LgfData.Header` + `Estructura.LgfData.ListOfOrders.order.order_hdr` + `order_dtl[]`.

## Cuando se envia

El hecho PREVENTA_CREADA de LDCOM (evento WAREHOUSE_ORDER), solo cuando el id del tipo de preventa esta en el parametro del evento TIPO_PREVENTA_SACOS_IDS (lista de TipoPreventa_Id separados por coma).

Al instante, cuando se guarda la preventa de sacos. No hay deteccion de duplicados en el WMS, por eso el evento nace con un solo intento y sin reintento automatico.


## Control (Header)

| Campo | Origen | Regla | Ejemplo | Estado |
|---|---|---|---|---|
| `DocumentVersion` | Parametro del evento DOCUMENT_VERSION (26C si no esta). | Es la version del contrato que pide el WMS. Aceptado por el desarrollo de Dos Pinos en las pruebas del 2026-12-07. | `26C` | Confirmado |
| `OriginSystem` | Parametro del evento ORIGIN_SYSTEM (LDCOM si no esta). | Identifica a LDCOM como el sistema que origina la orden. | `LDCOM` | Confirmado |
| `ClientEnvCode` | Parametro del evento CLIENT_ENV_CODE (CODP si no esta). | Es el codigo de cliente y ambiente que usa el WMS. | `CODP` | Confirmado |
| `Entity` | Fijo en el codigo: order. | El contrato define una sola entidad, la orden. | `order` | Confirmado |
| `TimeStamp` | Fecha y hora de Costa Rica del momento en que se arma el mensaje, formato yyyy-MM-ddTHH:mm:ss. | Es el formato del ejemplo del contrato. | `2026-12-07T10:15:30` | Confirmado |
| `MessageId` | POS14-<order_nbr sin guiones>-<yyyyMMddHHmmss>. La marca es la hora de Costa Rica de la creacion del aviso (CreatedAt), asi que un reintento manda el mismo valor. | El WMS pide un identificador unico por mensaje; con el numero de orden y la marca queda legible y estable. Probado en DEV: 41 caracteres se rechazan ('maximo 40'). Con order_nbr de 13 el MessageId mide 34. Si algun dia excede 40, el aviso no se arma y el motivo queda en Events. | `POS14-10010112345-20261207101530` | Confirmado |

## Encabezado de la orden (order_hdr)

| Campo | Origen | Regla | Ejemplo | Estado |
|---|---|---|---|---|
| `facility_code` | Sucursal que factura: codigo externo del STORE en el catalogo de sucursales, mas la bodega BodegaId de la preventa (PV_Preventa_Encabezado.Bodega_Id) como WAREHOUSE compuesto '<store>:'. Se quitan los dos puntos y los ceros a la izquierda. | El WMS identifica el almacen que despacha con un solo codigo. El ejemplo del contrato es 11001100. | `11001100` | Pregunta a Dos Pinos |
| `company_code` | Parametro del evento COMPANY_CODE (CODP si no esta). | Es el codigo de compania del WMS. | `CODP` | Confirmado |
| `order_nbr` | COMPACT (por defecto): empresa + sucursal en 3 digitos + tipo de documento en 2 digitos + numero de preventa, sin ceros a la izquierda en la empresa y la preventa. Con el parametro ORDER_NUMBER_FORMAT = WITH_DASHES va como emp-suc-tipoDoc-id. | El WMS acepta 13 caracteres y la llave de la preventa tiene cuatro partes; con ancho fijo el numero se puede descomponer y no choca entre sucursales. Probado en DEV: de 10 a 13 caracteres aceptados, 14 rechazado ('maximo 13'). Ejemplo 1-20-1-99999 sale 10200199999. Una sucursal mayor a 999 o un tipo mayor a 99 no cabe: el aviso no se arma. El tipo de documento real de las preventas es 1. Cada numero se registra en la tabla WarehouseOrderNumber para que POS-15 vuelva a la preventa; un numero que ya uso otra preventa no se reutiliza. | `10010112345` | Confirmado |
| `order_type` | Catalogo WAREHOUSE_ORDER_TYPE (48): TipoPreventa_Id de la preventa a codigo externo; si el tipo no esta mapeado, el default del catalogo (ZRCL). | El WMS clasifica las ordenes por tipo. ZRCL es el tipo del ejemplo del contrato y significa reclamos. | `ZRCL` | Pregunta a Dos Pinos |
| `ord_date` | Fecha de despacho de la preventa; si no tiene, la fecha de la preventa. | El WMS necesita la fecha en que se prepara la orden. | `2026-12-07` | Decidido por nosotros |
| `dest_facility_code` | Sucursal de origen de la preventa (SucursalOrigen) con el mismo armado que facility_code, usando la bodega BodegaOrigenId (Parametro_Sucursal.Bodega_Facturacion de Suc_Id_Origen). | Es el almacen que pide los sacos. El ejemplo del contrato es 11001211. | `11001211` | Pregunta a Dos Pinos |
| `action_code` | Fijo en el codigo: CREATE. | Solo se avisa la creacion de la preventa. UPDATE y CANCEL existen en el contrato pero LDCOM no los manda. | `CREATE` | Pregunta a Dos Pinos |

## Detalle (una por articulo)

| Campo | Origen | Regla | Ejemplo | Estado |
|---|---|---|---|---|
| `item_alternate_code` | Codigo principal del articulo de la linea (ArticuloCodigoPrincipal), sin ceros a la izquierda. | El WMS identifica el material por su codigo SAP, igual que el ejemplo del contrato. Las lineas van ordenadas por posicion. Sin codigo, el aviso no se arma. | `17001888` | Decidido por nosotros |
| `ord_qty` | Cantidad de la linea de la preventa, formato invariante (punto decimal, sin ceros de mas). | Es lo que se pide despachar. Una cantidad menor o igual a 0 no se arma. | `10` | Provisional |
| `cost` | Costo unitario con impuesto de la linea (CostoUnitarioConImpuesto del SDK 1.5.12; sale de Detalle_Costo_Unitario, Detalle_Impuesto_Porc y Detalle_Impuesto_Monto de PV_Preventa_Detalle; formula pendiente de decision del usuario). | El contrato lo lleva en el detalle. LDCOM todavia no manda este dato; sin el, el aviso no se arma. | `1250.5` | Provisional |
| `sale_price` | Precio unitario con impuesto de la linea (PrecioUnitarioConImpuesto del SDK 1.5.12; sale de Detalle_Precio_Unitario, Detalle_Impuesto_Porc y Detalle_Impuesto_Monto de PV_Preventa_Detalle; formula pendiente de decision del usuario). | El contrato lo lleva en el detalle. LDCOM todavia no manda este dato; sin el, el aviso no se arma. | `1600` | Provisional |
| `action_code` | Fijo en el codigo: CREATE. | Solo se avisa la creacion. | `CREATE` | Pregunta a Dos Pinos |

Los ejemplos de `ord_qty`, `cost` y `sale_price` son ilustrativos.

## Reglas

- **Cuando se envia**: Solo las preventas cuyo tipo esta en TIPO_PREVENTA_SACOS_IDS, al crearlas (editar una preventa no vuelve a avisar). Se decide por TipoPreventa_Id, no por el nombre. Con la lista vacia no se envia ninguna.
- **Que es exito**: HTTP 2xx con success 'True' y status_code '200' ('Stage table processing complete'). Un rechazo de validacion llega con HTTP 200, success 'False' y status_code '400': se toma como rechazado, no como enviado. Un cuerpo que no es JSON tambien es rechazo.
- **Errores tecnicos**: HTTP 401, 403, 408, 429, 5xx o sin respuesta se toman como fallo transitorio; cualquier otro 4xx es rechazo definitivo.
- **Que significa el exito**: 'Stage table processing complete' solo dice que la orden entro al staging del WMS; un codigo invalido puede fallar despues dentro del WMS sin que la respuesta lo diga.
- **Duplicados**: El WMS no controla duplicados: cada envio crea una orden. Por eso el evento nace con RetryMax 1 e IsRetryable 0.
- **Largos probados**: order_nbr maximo 13 caracteres (10 a 13 aceptados, 14 rechazado) y Header.MessageId maximo 40 (41 rechazado), probado en DEV el 2026-12-07.
- **Numero de orden y POS-15**: Cada order_nbr se guarda en la tabla WarehouseOrderNumber (unico por inquilino). El WMS puede llamar a POS-15 (PUT de la preventa) con ese numero sin guiones: si es solo digitos se busca ahi. Sin coincidencia responde 404 WAREHOUSE_ORDER_NUMBER_NOT_FOUND; con mas de una preventa, 409 WAREHOUSE_ORDER_NUMBER_AMBIGUOUS.
- **Formato del numero**: COMPACT por defecto. WITH_DASHES (emp-suc-tipoDoc-id) se activa con el parametro ORDER_NUMBER_FORMAT del evento. Un valor vacio o desconocido se toma como COMPACT.
- **Fallas**: Una falla nunca detiene ni revierte la preventa en el POS. Los fallos llegan al Monitor 360.

## Preguntas abiertas a Dos Pinos

1. facility_code y dest_facility_code: son los centros de SAP o codigos propios del WMS (como 11001100 y 11001211)? Hoy los armamos con la sucursal y la bodega del catalogo. (campos: facility_code, dest_facility_code)
2. Cual es el order_type real para una venta de sacos? ZRCL es de reclamos. (campos: order_type)
3. Funcionan UPDATE y CANCEL en el WMS? Hoy LDCOM solo manda CREATE. (campos: action_code)
4. El WMS acepta cantidades con decimales? (campos: ord_qty)
5. El WMS usa cost y sale_price, y deben ir con impuesto? (campos: cost, sale_price)
6. La orden que entra al staging queda creada en el WMS? Como se confirma? (campos: order_nbr)
