from odoo import fields, Command
import traceback

if env.cr.dbname != "flores_test_v1_r2":
    raise RuntimeError("Base no autorizada para pruebas")

def verificar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)
    print("PASS | " + mensaje, flush=True)

def cantidad(producto, ubicacion):
    return env["stock.quant"]._get_available_quantity(
        producto, ubicacion, strict=True
    )

try:
    print("INICIO PRUEBAS LOGISTICAS", flush=True)

    company = env.company

    warehouse = env["stock.warehouse"].search([
        ("company_id", "=", company.id)
    ], limit=1)

    verificar(bool(warehouse), "Almacen disponible")

    # RF004: Producto y proveedor
    proveedor = env["res.partner"].create({
        "name": "TEST | Proveedor logistico",
        "supplier_rank": 1,
    })

    producto = env["product.product"].create({
        "name": "TEST | Lubricante",
        "type": "consu",
        "is_storable": True,
        "purchase_ok": True,
        "sale_ok": False,
        "standard_price": 20,
    })

    verificar(
        proveedor.exists() and producto.is_storable,
        "RF004 | Producto almacenable y proveedor creados"
    )

    # RF005: Compra y recepcion
    compra = env["purchase.order"].create({
        "partner_id": proveedor.id,
        "picking_type_id": warehouse.in_type_id.id,
        "order_line": [
            Command.create({
                "product_id": producto.id,
                "name": producto.name,
                "product_qty": 10,
                "product_uom": producto.uom_id.id,
                "price_unit": 20,
                "date_planned": fields.Datetime.now(),
            })
        ],
    })

    compra.button_confirm()

    verificar(
        compra.state == "purchase",
        "RF005 | Orden de compra confirmada"
    )

    recepcion = compra.picking_ids.filtered(
        lambda p: p.state not in ("done", "cancel")
    )

    verificar(
        len(recepcion) == 1,
        "RF005 | Recepcion generada"
    )

    recepcion.action_assign()

    for movimiento in recepcion.move_ids:
        movimiento.quantity = movimiento.product_uom_qty
        movimiento.picked = True

    recepcion.button_validate()

    verificar(
        recepcion.state == "done",
        "RF005 | Recepcion validada"
    )

    origen = recepcion.location_dest_id

    verificar(
        cantidad(producto, origen) == 10,
        "RF005 | Existencias correctas: 10 unidades"
    )

    # RF006: Transferencia interna
    destino = env["stock.location"].create({
        "name": "TEST | Almacen secundario",
        "usage": "internal",
        "location_id": warehouse.view_location_id.id,
        "company_id": company.id,
    })

    transferencia = env["stock.picking"].create({
        "picking_type_id": warehouse.int_type_id.id,
        "location_id": origen.id,
        "location_dest_id": destino.id,
        "move_ids": [
            Command.create({
                "name": producto.name,
                "product_id": producto.id,
                "product_uom_qty": 4,
                "product_uom": producto.uom_id.id,
                "location_id": origen.id,
                "location_dest_id": destino.id,
            })
        ],
    })

    transferencia.action_confirm()
    transferencia.action_assign()

    for movimiento in transferencia.move_ids:
        movimiento.quantity = 4
        movimiento.picked = True

    transferencia.button_validate()

    verificar(
        transferencia.state == "done",
        "RF006 | Transferencia interna validada"
    )

    saldo_origen = cantidad(producto, origen)
    saldo_destino = cantidad(producto, destino)

    verificar(
        saldo_origen == 6,
        "RF006 | Origen: 6 unidades"
    )

    verificar(
        saldo_destino == 4,
        "RF006 | Destino: 4 unidades"
    )

    verificar(
        saldo_origen + saldo_destino == 10,
        "RF006 | Conservacion total de existencias"
    )

    print("RESULTADO RF004: PASS", flush=True)
    print("RESULTADO RF005: PASS", flush=True)
    print("RESULTADO RF006: PASS", flush=True)
    print("PRUEBAS LOGISTICAS COMPLETADAS", flush=True)

except Exception:
    print("RESULTADO: ERROR", flush=True)
    traceback.print_exc()
    raise

finally:
    env.cr.rollback()
    print("ROLLBACK EJECUTADO", flush=True)
