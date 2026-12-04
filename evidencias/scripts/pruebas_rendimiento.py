from odoo import api
from odoo.tests.common import new_test_user
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import perf_counter
from statistics import mean, median
from math import ceil
from uuid import uuid4

if env.cr.dbname != "flores_test_v1_r2":
    raise RuntimeError("Base no autorizada")

codigo = uuid4().hex[:8]
registry = env.registry

print("INICIO RNF002", flush=True)

marca = env["fleet.vehicle.model.brand"].create({
    "name": "TEST Rendimiento " + codigo
})

modelo = env["fleet.vehicle.model"].create({
    "name": "TEST Bus rendimiento " + codigo,
    "brand_id": marca.id
})

vehiculo = env["fleet.vehicle"].create({
    "model_id": modelo.id,
    "license_plate": "PERF-" + codigo
})

ruta = env["flores.route"].create({
    "name": "TEST Rendimiento " + codigo,
    "origin": "Arequipa",
    "destination": "Lima"
})

pasajero = env["res.partner"].create({
    "name": "TEST Pasajero rendimiento " + codigo
})

reservas = []

inicio = perf_counter()

for i in range(10):

    salida = env["flores.trip"].create({
        "name": f"PERF-{codigo}-{i}",
        "route_id": ruta.id,
        "vehicle_id": vehiculo.id,
        "departure": f"2036-01-{i+1:02d} 12:00:00",
        "capacity": 50
    })

    salida.action_open()

    datos = [
        {
            "name": f"PERF-{codigo}-{i}-{asiento}",
            "trip_id": salida.id,
            "partner_id": pasajero.id,
            "seat": asiento,
            "amount": 90
        }
        for asiento in range(1, 51)
    ]

    creadas = env["flores.booking"].create(datos)
    reservas.extend(creadas.ids)

    print(
        f"Salida {i+1}/10: 50 reservas creadas",
        flush=True
    )

env.flush_all()

assert len(reservas) == 500

print("Reservas creadas:", len(reservas), flush=True)
print(
    "Tiempo de generacion:",
    round(perf_counter() - inicio, 3),
    "segundos",
    flush=True
)

usuarios = []

for i in range(5):
    usuario = new_test_user(
        env,
        login=f"test_perf_{codigo}_{i}",
        groups="base.group_user,flores_transport.group_operator"
    )
    usuarios.append(usuario.id)

env.cr.commit()

print("Usuarios de prueba:", len(usuarios), flush=True)

barrera = Barrier(5, timeout=60)

campos = [
    "name", "trip_id", "partner_id",
    "seat", "amount"
]

def medir(i):

    listas = []
    formularios = []

    barrera.wait()

    for intento in range(20):

        with registry.cursor() as cr:

            e = api.Environment(cr, usuarios[i], {})
            Booking = e["flores.booking"]

            inicio = perf_counter()

            registros = Booking.search_read(
                [("id", "in", reservas)],
                fields=campos,
                limit=80,
                order="id"
            )

            listas.append(perf_counter() - inicio)

            assert len(registros) == 80

        with registry.cursor() as cr:

            e = api.Environment(cr, usuarios[i], {})
            Booking = e["flores.booking"]

            reserva_id = reservas[
                (i * 100 + intento) % 500
            ]

            inicio = perf_counter()

            registro = Booking.browse(
                reserva_id
            ).read(campos)

            formularios.append(
                perf_counter() - inicio
            )

            assert len(registro) == 1

    return listas, formularios

with ThreadPoolExecutor(max_workers=5) as pool:
    resultados = list(pool.map(medir, range(5)))

listas = [
    t for resultado in resultados
    for t in resultado[0]
]

formularios = [
    t for resultado in resultados
    for t in resultado[1]
]

def resumen(nombre, tiempos):

    ordenados = sorted(tiempos)
    p95 = ordenados[ceil(len(ordenados) * 0.95) - 1]

    print(f"=== {nombre} ===", flush=True)
    print("Operaciones:", len(tiempos), flush=True)
    print("Minimo:", round(min(tiempos), 4), "s", flush=True)
    print("Promedio:", round(mean(tiempos), 4), "s", flush=True)
    print("Mediana:", round(median(tiempos), 4), "s", flush=True)
    print("P95:", round(p95, 4), "s", flush=True)
    print("Maximo:", round(max(tiempos), 4), "s", flush=True)

    return p95

p95_listas = resumen("LISTAS ORM", listas)
p95_formularios = resumen("FORMULARIOS ORM", formularios)

assert len(listas) == 100
assert len(formularios) == 100

assert p95_listas <= 3, "P95 listas supera limite"
assert p95_formularios <= 3, "P95 formularios supera limite"

print("RESULTADO RNF002 BACKEND: PASS", flush=True)
print("PRUEBAS COMPLETADAS", flush=True)
