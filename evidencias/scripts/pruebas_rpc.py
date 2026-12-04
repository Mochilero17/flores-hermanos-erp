import xmlrpc.client
import json
import sys

url = "http://127.0.0.1:8069"
db = "flores_test_v1_r2"

credenciales = json.load(sys.stdin)

common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common")
models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object")

usuarios = {}

def verificar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)
    print("PASS | " + mensaje, flush=True)

for login, clave in credenciales.items():
    uid = common.authenticate(db, login, clave, {})
    verificar(bool(uid), "Autenticacion: " + login)
    usuarios[login] = (uid, clave)

def llamar(perfil, modelo, metodo, args, kwargs=None):
    login = "rpc_test_" + perfil
    uid, clave = usuarios[login]

    return models.execute_kw(
        db, uid, clave, modelo, metodo,
        args, kwargs or {}
    )

def denegar(perfil, modelo, metodo, args):
    try:
        llamar(perfil, modelo, metodo, args)
    except xmlrpc.client.Fault as error:
        print("CODIGO RPC:", error.faultCode, flush=True)
        print("RESPUESTA RPC:", error.faultString, flush=True)
        if not (
            "AccessError" in error.faultString
            or (
                error.faultCode == 4
                and "not allowed" in error.faultString.lower()
            )
        ):
            raise RuntimeError(
                "Rechazo por causa distinta a permisos"
            ) from None

        print(
            f"PASS | Acceso denegado: "
            f"{perfil} / {modelo} / {metodo}",
            flush=True
        )
    else:
        raise AssertionError("Acceso indebido")

print("INICIO VALIDACION RPC", flush=True)

for perfil in ["responsable", "operador", "gerencia"]:

    for modelo in [
        "flores.route",
        "flores.trip",
        "flores.booking"
    ]:
        cantidad = llamar(
            perfil, modelo, "search_count", [[]]
        )

        verificar(
            cantidad > 0,
            f"{perfil} consulta {modelo}"
        )

for modelo in [
    "flores.route",
    "flores.trip",
    "flores.booking"
]:
    denegar("externo", modelo, "search_read", [[]])

ruta = llamar(
    "responsable", "flores.route", "search",
    [[]], {"limit": 1}
)

reserva = llamar(
    "responsable", "flores.booking", "search",
    [[]], {"limit": 1}
)

denegar(
    "operador", "flores.route", "create",
    [{
        "name": "RPC NO AUTORIZADO",
        "origin": "Lima",
        "destination": "Ica"
    }]
)

denegar(
    "operador", "flores.booking", "unlink",
    [reserva]
)

denegar(
    "gerencia", "flores.booking", "write",
    [reserva, {"amount": 100}]
)

denegar(
    "gerencia", "flores.route", "write",
    [ruta, {"name": "RPC NO AUTORIZADO"}]
)

print("RESULTADO RNF003 RPC: PASS", flush=True)
print("PRUEBAS COMPLETADAS", flush=True)
