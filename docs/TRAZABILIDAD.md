# Matriz de comprobación y evidencias | informe Flores Hermanos
Fuente: INFORME_PROYECTO_FINAL_FLORES_HERMANOS.docx. Estado de cada prueba dinámica: pendiente; no se ha ejecutado Odoo en el entorno de generación. Conservar captura, fecha, versión y resultado real.

| ID | Implementación | Comprobación / evidencia |
|---|---|---|
| RF001 | CRM y Contactos nativos | Crear contacto y oportunidad asociada. |
| RF002 | Ventas nativo | Cotizar servicio y confirmar pedido. |
| RF003 | flores.booking.sale_order_id, _check_sale | Vincular pedido mismo cliente; rechazar cliente distinto. |
| RF004 | Compras e Inventario nativos | Crear producto almacenable y proveedor. |
| RF005 | purchase_stock | Confirmar compra, recepción y validar existencias. |
| RF006 | stock | Transferencia entre ubicaciones internas y comprobación cantidades. |
| RF007 | flores.route y fleet | Crear ruta y vehículo; rechazar origen igual a destino. |
| RF008 | flores.trip | Programar, abrir y cerrar; rechazar capacidad no positiva y vehículo/hora duplicados. |
| RF009 | flores.booking | Reservar asiento libre en salida abierta; rechazar fuera de rango y duplicado. |
| RF010 | occupied / available almacenados | Capacidad menos reservas; verificar tras alta y baja autorizada. |
| RF011 | pivot y graph | Contar reservas y sumar tarifas referenciales por salida. |
| RF012 | reportes de Ventas e Inventario | Comparar cifras con movimientos y pedidos. |
| RF013 | ACL, grupos y res.users | Validar operador, responsable, gerencia y usuario sin grupo; verificar permisos por RPC/ORM. |
| RF014 | trip.write, ondelete y booking | No reprogramar tras apertura; no eliminar cerrada o vinculada. |

| ID | Prueba pendiente y criterio del informe |
|---|---|
| RNF001 | Chrome y Firefox actuales, 1366×768; completar reserva sin error visual crítico. |
| RNF002 | 500 reservas ficticias, cinco usuarios de prueba; medir p95 apertura de lista/registro ≤ 3 s. |
| RNF003 | Sin grupo no lee; operador no crea ruta ni borra reserva. Tests automatizados incluidos, pendientes de ejecución. |
| RNF004 | Dos sesiones concurrentes reservando mismo asiento: una debe fallar; cero duplicados. SQL unique implementado; concurrencia real no medida. |
| RNF005 | Backup ZIP y restauración aislada con base y filestore; RPO 24 h, RTO 2 h como objetivos. |
| RNF006 | Cuatro de cinco participantes completan reserva sin ayuda en ≤ 3 min. |
| RNF007 | Confirmar puerto loopback y DB privada, secretos no versionados, TLS antes de publicación remota. |
| RNF008 | Instalar con Compose; ejecutar chequeo estático y pruebas Odoo. |
| RNF009 | Sonda cada minuto en ventana piloto: objetivo 99%, excluyendo mantenimiento acordado. |
| RNF010 | Registrar versión, datos, resultados, evidencias; revisar chatter y limitaciones de auditoría. |

## Modelo para los diagramas (sin diagramas adjuntos)
- `flores_route`: id, name, origin, destination.
- `flores_trip`: id, name, route_id FK, vehicle_id FK, departure, capacity, state (draft/open/closed), occupied, available. `booking_ids` es relación inversa 1:N, no columna física.
- `flores_booking`: id, name, trip_id FK, partner_id FK, seat, amount, sale_order_id FK opcional. unique(trip_id,seat).
- Referencias a tablas nativas `fleet_vehicle`, `res_partner`, `sale_order`. Cardinalidades N:1 para cada FK; pedido opcional y tarifa no equivale a facturación.
- Grupos: operador, responsable (hereda operador), gerencia de consulta. DB privada y Odoo local sobre Compose, persistencia `db-data` y `odoo-data`.
- Pantallas: CRM, Ventas, Compras, Inventario, Flota; Flores Transporte (Rutas, Salidas, Reservas, Análisis). Usar capturas reales del recorrido del README, no mockups como evidencia.

## Cambios respecto a la v0.1 del informe
Se conserva el modelo de tres entidades y las reglas principales. Se agrega ACL Gerencia de solo lectura en modelos Flores, trazabilidad chatter en campos críticos, bloqueo de eliminación de salidas abiertas/cerradas, vistas de búsqueda y gráfico, pruebas adicionales y scripts de preparación. Dependencia `purchase_stock` explícita para recepción de compras. Actualizar versión, conteo de pruebas y ACL del informe con evidencia de ejecución; no declarar pruebas superadas por anticipado.
