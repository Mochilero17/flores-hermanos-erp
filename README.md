# FLORES HERMANOS ERP | versión de entrega académica 1.0
Implementación propuesta, no sistema oficial ni conectado a la empresa real. Odoo Community 18.0 + PostgreSQL 16, con módulo propio `flores_transport` y aplicaciones nativas. El código se entrega para instalación local; la ejecución y las pruebas de aceptación aún no se han realizado. Los datos de ejemplo son ficticios.

## 1. Requisitos
- Windows 10/11 de 64 bits con virtualización y WSL 2 (según requisitos de Docker Desktop), o Linux/macOS con Docker compatible y Compose v2.
- Docker Desktop: https://www.docker.com/products/docker-desktop/ ; abrirlo antes de usar PowerShell. En Linux basta Docker Engine y Compose v2.
- Navegador Chrome, Edge o Firefox. Visual Studio Code (https://code.visualstudio.com/) y Git (https://git-scm.com/) recomendados para inspección y versionamiento, no necesarios para ejecutar la aplicación.
- Internet para descargar las imágenes oficiales. Recomendación orientativa: 8 GB RAM en equipo, 4 GB disponibles para Docker, 20 GB libres. Puede variar según módulos y carga. No instalar Python, Odoo ni PostgreSQL en Windows: están en las imágenes.

## 2. Inicio en Windows
1. Extraer el ZIP a una carpeta local, p. ej. `C:\Proyectos\FLORES_HERMANOS_ERP`. Evitar trabajar dentro del ZIP o carpeta sincronizada.
2. Abrir Docker Desktop y esperar que indique motor activo. Abrir la carpeta extraída en VS Code o PowerShell. Comprobar que contiene `compose.yaml`.
3. Ejecutar en PowerShell:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\INICIAR.ps1
   ```
   El bypass es solo para ese proceso, no cambia la política global. Si prefieres no usarlo, sigue el inicio manual debajo. El script genera dos claves aleatorias si no existen y levanta los servicios. No modifica claves existentes.
4. `docker compose logs --tail=100 web` muestra el arranque. Abrir http://localhost:8069 (o http://127.0.0.1:8069). Si aún no responde, revisar los logs y el estado `docker compose ps`.

### Alternativa manual (también válida)
Copiar `.env.example` a `.env` y `odoo.conf.example` a `odoo.conf` (`Copy-Item` en PowerShell, `cp` en Unix); sustituir los textos CAMBIAR_ por claves fuertes diferentes en ambos archivos, sin comillas ni espacios; guardar. Ejecutar:
```
docker compose config --quiet
docker compose up -d
docker compose ps
docker compose logs --tail=100 web
```
En Linux/macOS también se puede usar `sh scripts/iniciar.sh` (requiere openssl). No subir los archivos reales de configuración a Git.

## 3. Crear la base de datos y activar el módulo
En el navegador, pantalla de administración de bases (si no aparece, abrir http://localhost:8069/web/database/manager):
- Master Password: valor de `admin_passwd` dentro de `odoo.conf`. No es la contraseña de usuario ni la clave DB.
- Database Name: `flores_demo` (exacto para el script de ejemplos).
- Email: correo de prueba propio; Password: contraseña fuerte elegida por ti.
- Language: Español; Country: Perú; Demo data: desmarcar si usarás los ejemplos de este ZIP.
- Pulsar Create database y esperar a que concluya. Si aparece una pantalla para cambiar clave maestra, no usar la clave de ejemplo. Guardar credenciales solo localmente.
- Entrar a Apps (Aplicaciones). Si no aparece el módulo, activar modo desarrollador desde Ajustes o abrir http://localhost:8069/web?debug=1, actualizar lista de aplicaciones, confirmar. Buscar `Flores` e instalar `Flores | Gestión de transporte`. Las dependencias instalan CRM, Ventas, Inventario, Compras y Flota automáticamente. No instalar Enterprise.
- Ajustes > Usuarios y compañías > Usuarios > abrir el administrador > Derechos de acceso; asignar `Flores / Responsable`. Si no se muestra, en modo desarrollador entrar a Ajustes > Usuarios y compañías > Grupos y agregar el usuario al grupo correspondiente. Cerrar sesión y volver a entrar. El administrador debe tener los permisos nativos correspondientes; no otorgar superusuario a las cuentas operativas.

## 4. Cargar ejemplos ficticios (opcional, recomendado para demostración)
Después de instalar el módulo en `flores_demo`, desde la misma carpeta en PowerShell:
```powershell
Get-Content -Raw .\scripts\seed_demo.py | docker compose run --rm -T web odoo shell -d flores_demo --no-http
docker compose restart web
```
En Linux/macOS:
```
docker compose run --rm -T web odoo shell -d flores_demo --no-http < scripts/seed_demo.py
docker compose restart web
```
Revisar salida: el script crea una ruta, vehículo, salida abierta, reserva, contacto, proveedor, productos y oportunidad ficticios; también asigna el grupo Responsable al administrador. No genera ventas ni movimientos de almacén ficticios automáticamente. Si se interrumpe antes de commit no da por cargados los datos. Se puede volver a ejecutar para completar ejemplos faltantes. No ejecutar sobre una base real. Entrar de nuevo a Odoo después del reinicio.

## 5. Recorrido de la demostración y capturas para el informe
- CRM: abrir oportunidad DEMO o crear una nueva con contacto; captura del pipeline y ficha.
- Ventas: crear cotización con pasajero DEMO y servicio DEMO; confirmar pedido. Capturar lista y formulario.
- Inventario/Compras: crear o abrir producto almacenable DEMO (en Odoo 18, bien con seguimiento de inventario), crear proveedor y pedido de compra; confirmar, abrir recepción, registrar cantidad recibida y validar. Ver existencias. Activar ubicaciones de almacenamiento en configuración si hace falta y crear una ubicación interna secundaria; realizar transferencia interna y validar. Capturar pedido, recepción, transferencia y stock.
- Flota: registrar vehículo, marca, modelo y placa. Capturar ficha.
- Flores Transporte > Rutas: registrar origen y destino distintos. > Salidas: crear salida, vehículo, capacidad y fecha/hora; pulsar Abrir. Ver que los campos de programación quedan bloqueados. > Reservas: crear reserva de un asiento libre; asociar pasajero y tarifa; vincular pedido del mismo contacto; comprobar que rechaza asiento repetido y fuera de rango. Volver a Salidas y comprobar ocupados/disponibles; capturar listas, formularios y mensajes reales. Usar nuevo asiento si el 1 ya está reservado. Cerrar solo después de demostrar el flujo.
- Flores Transporte > Análisis de reservas: pivot y gráfico; agrupar por salida, comprobar conteo y suma de tarifas. Ventas/Inventario > informes nativos: reconciliar datos. Las tarifas NO son ingresos cobrados.
- Ajustes > Usuarios/Grupos: crear cuentas de prueba y validar permisos. Operador: leer rutas/salidas, crear/editar reservas, no borrar. Responsable: administrar rutas, salidas y reservas; solo elimina reservas de salida abierta no vinculadas. Gerencia (consulta): lectura de modelos Flores, sin escribir. Los permisos nativos de ventas, flota, inventario y compras se configuran aparte según necesidad (los roles nativos no garantizan solo lectura; comprobar antes de dar acceso). No asignar todos los grupos al mismo usuario al probar restricciones, pues los permisos son aditivos.

## 6. Operación habitual y diagnóstico
```
docker compose up -d       # encender
docker compose ps          # estado
docker compose logs --tail=100 web
docker compose stop        # detener conservando datos
docker compose down        # quitar contenedores, conserva volúmenes
```
No ejecutar `docker compose down -v` salvo que quieras borrar deliberadamente la base y el filestore (irreversible sin backup). Si puerto 8069 ocupado, detener la aplicación que lo usa o cambiar solo el puerto anfitrión en compose.yaml, p. ej. `127.0.0.1:8070:8069`; abrir el nuevo puerto. Si Docker no arranca, revisar WSL 2/virtualización. Si no aparece Flores, verificar montaje `addons`, modo desarrollador y actualización de apps. Si sale error de autenticación PostgreSQL después de cambiar `.env`, restaurar la clave original; cambiar el archivo no modifica un usuario existente en PostgreSQL. No publicar secretos ni logs con credenciales.

## 7. Validación técnica
Validación estática en Windows con Docker, sin instalar Python adicional:
```
docker compose run --rm -T --no-deps --entrypoint python3 -v "$($PWD.Path):/proyecto:ro" web /proyecto/validate_static.py
```
Alternativamente, con Python 3 instalado: `python validate_static.py`. Este chequeo solo cubre sintaxis XML/Python, rutas manifest y ACL. El reporte real incluido es `VALIDACION.txt`.
Pruebas de integración Odoo (base de prueba nueva y descartable; no usar `flores_demo`):
```
docker compose stop web
docker compose run --rm -T web odoo -d flores_test -i flores_transport --test-enable --test-tags /flores_transport --stop-after-init --without-demo=all --no-http
docker compose up -d web
```
Usar otro nombre de base si `flores_test` ya existe. Revisar logs y código de salida; no registrar pruebas como aprobadas si no se ejecutaron. Pruebas manuales RF/RNF en `docs/TRAZABILIDAD.md`; pruebas de rendimiento, concurrencia real, restauración y disponibilidad deben medirse aparte. Para backup local, usar el administrador de bases `/web/database/manager` > Backup, formato ZIP que incluya filestore, y restaurar con nombre diferente; no reemplazar la base activa. Objetivos de RPO/RTO y disponibilidad del informe no son resultados medidos.

## 8. Versionamiento y límites
`git init`, `git add .`, `git commit -m "Implementación académica Flores ERP"`; crear repo privado en tu cuenta, conectar remoto y subir. El ZIP no contiene historial fabricado, ni enlace publicado. Git ignora las claves. No contiene diagramas (los realizará el estudiante); los modelos, estados y tablas coinciden con la especificación del informe. No incluye emisión fiscal, pago, portal público, integración real, solapamiento de horarios por duración ni aislamiento multiempresa. Cancelación académica = eliminación autorizada de reserva no vinculada en salida abierta; no es una anulación contable. Los cambios críticos en registros conservados se rastrean con chatter; no es auditoría inmutable de eliminaciones. Solo uso local; DB sin puerto publicado, Odoo en loopback. Antes de exposición remota, configurar TLS, firewall, backups, roles y deshabilitar gestor de bases cuando proceda. Las etiquetas Docker 18.0 y 16 reciben parches; registrar digest real al ejecutar para reproducibilidad exacta. Esta entrega requiere instalación y aceptación real antes de declararla final validada.

Referencias: https://hub.docker.com/_/odoo ; https://www.odoo.com/documentation/18.0/developer/reference/backend/orm.html ; https://www.odoo.com/documentation/18.0/applications/general/users/access_rights.html
