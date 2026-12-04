from odoo.exceptions import ValidationError, UserError, AccessError
from odoo.tests.common import new_test_user
from psycopg2 import IntegrityError
import traceback

if env.cr.dbname != "flores_test_v1_r2":
    raise RuntimeError("Base no autorizada para pruebas")

def verificar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)
    print("PASS | " + mensaje, flush=True)

def rechazar(operacion, excepciones, mensaje):
    try:
        with env.cr.savepoint():
            operacion()
            env.flush_all()
    except excepciones:
        print("PASS | " + mensaje, flush=True)
    else:
        raise AssertionError("No se rechazo: " + mensaje)

try:
    print("INICIO PRUEBAS OPERACIONES", flush=True)

    Route = env["flores.route"]
    Trip = env["flores.trip"]
    Booking = env["flores.booking"]

    marca = env["fleet.vehicle.model.brand"].create({
        "name": "TEST Marca"
    })

    modelo = env["fleet.vehicle.model"].create({
        "name": "TEST Bus",
        "brand_id": marca.id
    })

    vehiculo = env["fleet.vehicle"].create({
        "model_id": modelo.id,
        "license_plate": "TEST-OPS-001"
    })

    ruta = Route.create({
        "name": "TEST Arequipa - Tacna",
        "origin": "Arequipa",
        "destination": "Tacna"
    })

    verificar(
        bool(vehiculo.exists() and ruta.exists()),
        "RF007 | Vehiculo y ruta creados"
    )

    rechazar(
        lambda: Route.create({
            "name": "Ruta invalida",
            "origin": "Arequipa",
            "destination": " arequipa "
        }),
        (ValidationError,),
        "RF007 | Rechazo de origen y destino iguales"
    )

    datos = {
        "name": "TEST-SAL-001",
        "route_id": ruta.id,
        "vehicle_id": vehiculo.id,
        "departure": "2035-01-01 12:00:00",
        "capacity": 40
    }

    rechazar(
        lambda: Trip.create(dict(datos, capacity=0)),
        (IntegrityError, ValidationError),
        "RF008 | Rechazo de capacidad cero"
    )

    rechazar(
        lambda: Trip.create(dict(datos, capacity=-5)),
        (IntegrityError, ValidationError),
        "RF008 | Rechazo de capacidad negativa"
    )

    salida = Trip.create(datos)

    verificar(
        salida.state == "draft",
        "RF008 | Estado inicial borrador"
    )

    rechazar(
        lambda: Trip.create(
            dict(datos, name="TEST-SAL-DUP")
        ),
        (IntegrityError, ValidationError),
        "RF008 | Rechazo de vehiculo y horario duplicados"
    )

    rechazar(
        lambda: salida.action_close(),
        (UserError,),
        "RF008 | Rechazo de cierre directo desde borrador"
    )

    salida.action_open()

    verificar(
        salida.state == "open",
        "RF008 | Apertura correcta"
    )

    # RF013: permisos efectivos

    responsable = new_test_user(
        env,
        login="test_ops_responsable",
        groups="base.group_user,flores_transport.group_manager"
    )

    operador = new_test_user(
        env,
        login="test_ops_operador",
        groups="base.group_user,flores_transport.group_operator"
    )

    gerencia = new_test_user(
        env,
        login="test_ops_gerencia",
        groups="base.group_user,flores_transport.group_gerencia"
    )

    externo = new_test_user(
        env,
        login="test_ops_externo",
        groups="base.group_user"
    )

    ruta_mgr = Route.with_user(responsable).create({
        "name": "TEST Ruta responsable",
        "origin": "Lima",
        "destination": "Ica"
    })

    ruta_mgr.write({"destination": "Nazca"})

    verificar(
        ruta_mgr.destination == "Nazca",
        "RF013 | Responsable crea y modifica rutas"
    )

    ruta_mgr.unlink()

    verificar(
        not ruta_mgr.exists(),
        "RF013 | Responsable elimina ruta sin dependencias"
    )

    rechazar(
        lambda: Route.with_user(operador).create({
            "name": "No autorizado",
            "origin": "Lima",
            "destination": "Ica"
        }),
        (AccessError,),
        "RF013/RNF003 | Operador no crea rutas"
    )

    pasajero = env["res.partner"].create({
        "name": "TEST Pasajero operaciones"
    })

    reserva = Booking.with_user(operador).create({
        "name": "TEST-RES-OPS",
        "trip_id": salida.id,
        "partner_id": pasajero.id,
        "seat": 1,
        "amount": 90
    })

    verificar(
        bool(reserva.exists()),
        "RF013 | Operador puede crear reservas"
    )

    rechazar(
        lambda: reserva.with_user(operador).unlink(),
        (AccessError,),
        "RF013/RNF003 | Operador no elimina reservas"
    )

    verificar(
        reserva.with_user(gerencia).read(["name"])[0]["name"]
        == "TEST-RES-OPS",
        "RF013 | Gerencia puede consultar reservas"
    )

    rechazar(
        lambda: reserva.with_user(gerencia).write({
            "amount": 100
        }),
        (AccessError,),
        "RF013 | Gerencia no modifica reservas"
    )

    for registro in (ruta, salida, reserva):
        rechazar(
            lambda r=registro:
                r.with_user(externo).read(["name"]),
            (AccessError,),
            "RNF003 | Sin grupo no lee " + registro._name
        )

    reserva.with_user(responsable).unlink()

    verificar(
        salida.available == 40,
        "RF013 | Responsable elimina reserva y libera asiento"
    )

    salida.action_close()

    verificar(
        salida.state == "closed",
        "RF008 | Cierre correcto"
    )

    rechazar(
        lambda: salida.action_open(),
        (UserError,),
        "RF008 | Rechazo de reapertura"
    )

    print("RESULTADO RF007: PASS", flush=True)
    print("RESULTADO RF008: PASS", flush=True)
    print("RESULTADO RF013: PASS", flush=True)
    print("RESULTADO RNF003: PASS", flush=True)
    print("PRUEBAS COMPLETADAS", flush=True)

except Exception:
    print("RESULTADO: ERROR", flush=True)
    traceback.print_exc()
    raise

finally:
    env.cr.rollback()
    print("ROLLBACK EJECUTADO", flush=True)
