# Ejecutar exclusivamente en la base académica desde odoo shell, no como Python independiente.
from datetime import datetime, timedelta
from odoo import Command
if env.cr.dbname != 'flores_demo':
    raise RuntimeError('Este script solo se admite en flores_demo.')
admin = env.ref('base.user_admin')
admin.write({'groups_id': [Command.link(env.ref('flores_transport.group_manager').id)], 'tz': 'America/Lima'})

def get_or_create(model, domain, vals):
    record = env[model].search(domain, limit=1)
    return record or env[model].create(vals)

partner = get_or_create('res.partner', [('name','=','DEMO | Pasajero 01')], {'name':'DEMO | Pasajero 01'})
supplier = get_or_create('res.partner', [('name','=','DEMO | Proveedor 01')], {'name':'DEMO | Proveedor 01'})
brand = get_or_create('fleet.vehicle.model.brand', [('name','=','DEMO Flores')], {'name':'DEMO Flores'})
model = get_or_create('fleet.vehicle.model', [('name','=','Bus académico'),('brand_id','=',brand.id)], {'name':'Bus académico','brand_id':brand.id})
vehicle = get_or_create('fleet.vehicle', [('license_plate','=','DEMO-001')], {'model_id':model.id,'license_plate':'DEMO-001'})
route = get_or_create('flores.route', [('name','=','DEMO | Arequipa - Lima')], {'name':'DEMO | Arequipa - Lima','origin':'Arequipa','destination':'Lima'})
trip = get_or_create('flores.trip', [('name','=','DEMO-SAL-001')], {'name':'DEMO-SAL-001','route_id':route.id,'vehicle_id':vehicle.id,'departure':(datetime.utcnow()+timedelta(days=2)).replace(minute=0,second=0,microsecond=0),'capacity':40})
if trip.state == 'draft':
    trip.action_open()
if trip.state == 'open' and not env['flores.booking'].search_count([('trip_id','=',trip.id),('seat','=',1)]):
    env['flores.booking'].create({'name':'DEMO-RES-001','trip_id':trip.id,'partner_id':partner.id,'seat':1,'amount':90})
get_or_create('product.template', [('name','=','DEMO | Servicio de transporte')], {'name':'DEMO | Servicio de transporte','type':'service','list_price':90,'sale_ok':True,'purchase_ok':False})
get_or_create('product.template', [('name','=','DEMO | Lubricante')], {'name':'DEMO | Lubricante','type':'consu','is_storable':True,'sale_ok':False,'purchase_ok':True,'standard_price':20})
get_or_create('crm.lead', [('name','=','DEMO | Consulta de viaje')], {'name':'DEMO | Consulta de viaje','type':'opportunity','partner_id':partner.id})
env.cr.commit()
print('Datos ficticios preparados; reinicie web y vuelva a iniciar sesión para actualizar permisos.')
