from odoo import api
from odoo.exceptions import ValidationError
from odoo.tests.common import new_test_user
from psycopg2 import IntegrityError
from psycopg2.errors import SerializationFailure
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

if env.cr.dbname != "flores_test_v1_r2":
    raise RuntimeError("Base no autorizada")

codigo = uuid4().hex[:10]
registry = env.registry

print("INICIO RNF004", flush=True)

marca = env["fleet.vehicle.model.brand"].create({
    "name": "TEST Concurrencia " + codigo
})

modelo = env["fleet.vehicle.model"].create({
    "name": "TEST Bus " + codigo,
    "brand_id": marca.id
})

vehiculo = env["fleet.vehicle"].create({
    "model_id": modelo.id,
    "license_plate": "CON-" + codigo
})

ruta = env["flores.route"].create({
    "name": "TEST Ruta concurrencia " + codigo,
    "origin": "Arequipa",
    "destination": "Lima"
})

salida = env["flores.trip"].create({
    "name": "TEST-CON-" + codigo,
    "route_id": ruta.id,
    "vehicle_id": vehiculo.id,
    "departure": "2035-02-01 12:00:00",
    "capacity": 40
})

salida.action_open()

usuarios = []
pasajeros = []

for i in range(2):
    usuario = new_test_user(
        env,
        login=f"test_con_{codigo}_{i}",
        groups="base.group_user,flores_transport.group_operator"
    )

    pasajero = env["res.partner"].create({
        "name": f"TEST Pasajero {codigo}-{i}"
    })

    usuarios.append(usuario.id)
    pasajeros.append(pasajero.id)

salida_id = salida.id
env.cr.commit()

print("Datos de prueba confirmados", flush=True)

barrera = Barrier(2, timeout=30)

def reservar(i):

    for intento in range(2):

        try:
            with registry.cursor() as cr:

                cr.execute("SET LOCAL lock_timeout = '20s'")
                cr.execute("SET LOCAL statement_timeout = '30s'")

                e = api.Environment(cr, usuarios[i], {})

                if intento == 0:
                    barrera.wait()

                reserva = e["flores.booking"].create({
                    "name": f"CON-{codigo}-{i}",
                    "trip_id": salida_id,
                    "partner_id": pasajeros[i],
                    "seat": 1,
                    "amount": 90
                })

                reserva_id = reserva.id
                e.flush_all()
                cr.commit()

                return (i, "ACEPTADA", reserva_id)

        except SerializationFailure:
            if intento == 0:
                continue
            return (i, "CONFLICTO_SERIALIZACION", None)

        except (IntegrityError, ValidationError) as exc:
            return (i, "RECHAZADA", str(exc))

    raise RuntimeError("Resultado inesperado")

with ThreadPoolExecutor(max_workers=2) as pool:
    resultados = list(pool.map(reservar, range(2)))

for resultado in resultados:
    print("SESION:", resultado, flush=True)

aceptadas = sum(
    r[1] == "ACEPTADA" for r in resultados
)

with registry.cursor() as cr:

    e = api.Environment(cr, 1, {})

    reservas = e["flores.booking"].search_count([
        ("trip_id", "=", salida_id),
        ("seat", "=", 1)
    ])

    salida_final = e["flores.trip"].browse(salida_id)

    ocupados = salida_final.occupied
    disponibles = salida_final.available

print("Reservas aceptadas:", aceptadas, flush=True)
print("Reservas reales:", reservas, flush=True)
print("Asientos ocupados:", ocupados, flush=True)
print("Asientos disponibles:", disponibles, flush=True)

assert aceptadas == 1, "Cantidad incorrecta de reservas aceptadas"
assert reservas == 1, "Cantidad incorrecta de registros"
assert ocupados == 1, "Ocupacion incorrecta"
assert disponibles == 39, "Disponibilidad incorrecta"

print("RESULTADO RNF004: PASS", flush=True)
print("PRUEBAS COMPLETADAS", flush=True)
