from odoo import fields, Command
from math import isclose
import traceback

if env.cr.dbname != "flores_test_v1_r2":
    raise RuntimeError("Base no autorizada para pruebas")

def verificar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)
    print("PASS | " + mensaje, flush=True)

try:
    print("INICIO RF012", flush=True)

    cliente = env["res.partner"].create({
        "name": "TEST Cliente reportes"
    })

    servicio = env["product.product"].create({
        "name": "TEST Servicio transporte",
        "type": "service",
        "list_price": 90,
        "sale_ok": True,
    })

    pedido = env["sale.order"].create({
        "partner_id": cliente.id,
        "order_line": [
            Command.create({
                "product_id": servicio.id,
                "product_uom_qty": 3,
                "price_unit": 90,
                "tax_id": [Command.clear()],
            })
        ],
    })

    pedido.action_confirm()
    env.flush_all()

    verificar(
        pedido.state == "sale",
        "Pedido de venta confirmado"
    )

    reporte = env["sale.report"].search([
        ("partner_id", "=", cliente.id),
        ("product_id", "=", servicio.id),
        ("state", "=", "sale")
    ])

    verificar(bool(reporte), "Reporte de venta disponible")

    total_reporte = sum(reporte.mapped("price_subtotal"))
    unidades = sum(reporte.mapped("product_uom_qty"))

    verificar(
        isclose(total_reporte, pedido.amount_untaxed),
        "Reporte de ventas coincide con pedido"
    )

    verificar(
        isclose(total_reporte, 270),
        "Importe comercial sin impuestos: 270"
    )

    verificar(
        isclose(unidades, 3),
        "Cantidad vendida: 3 unidades"
    )

    almacen = env["stock.warehouse"].search([
        ("company_id", "=", env.company.id)
    ], limit=1)

    proveedor = env["res.partner"].create({
        "name": "TEST Proveedor reportes",
        "supplier_rank": 1,
    })

    producto = env["product.product"].create({
        "name": "TEST Suministro reportes",
        "type": "consu",
        "is_storable": True,
        "purchase_ok": True,
    })

    compra = env["purchase.order"].create({
        "partner_id": proveedor.id,
        "picking_type_id": almacen.in_type_id.id,
        "order_line": [
            Command.create({
                "product_id": producto.id,
                "name": producto.name,
                "product_qty": 20,
                "product_uom": producto.uom_id.id,
                "price_unit": 15,
                "date_planned": fields.Datetime.now(),
            })
        ],
    })

    compra.button_confirm()

    recepcion = compra.picking_ids.filtered(
        lambda p: p.state not in ("done", "cancel")
    )

    recepcion.action_assign()

    for movimiento in recepcion.move_ids:
        movimiento.quantity = movimiento.product_uom_qty
        movimiento.picked = True

    recepcion.button_validate()

    verificar(
        recepcion.state == "done",
        "Recepcion de inventario validada"
    )

    env.flush_all()
    env.invalidate_all()

    movimientos = env["stock.move"].search([
        ("product_id", "=", producto.id),
        ("state", "=", "done"),
        ("picking_id", "=", recepcion.id),
    ])

    cantidad_recibida = sum(movimientos.mapped("quantity"))

    quants = env["stock.quant"].search([
        ("product_id", "=", producto.id),
        ("location_id.usage", "=", "internal"),
    ])

    saldo = sum(quants.mapped("quantity"))

    verificar(
        isclose(cantidad_recibida, 20),
        "Reporte de movimientos: 20 unidades recibidas"
    )

    verificar(
        isclose(saldo, 20),
        "Reporte de existencias: 20 unidades"
    )

    verificar(
        isclose(producto.qty_available, saldo),
        "Existencias del producto coinciden con stock.quant"
    )

    verificar(
        isclose(saldo, cantidad_recibida),
        "Conciliacion entre movimientos y existencias"
    )

    print("RESULTADO RF012: PASS", flush=True)
    print("PRUEBAS COMPLETADAS", flush=True)

except Exception:
    print("RESULTADO RF012: ERROR", flush=True)
    traceback.print_exc()
    raise

finally:
    env.cr.rollback()
    print("ROLLBACK EJECUTADO", flush=True)
