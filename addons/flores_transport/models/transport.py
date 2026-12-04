from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class Route(models.Model):
    _name = 'flores.route'
    _description = 'Ruta interprovincial'
    _order = 'name'

    name = fields.Char(required=True, string='Ruta')
    origin = fields.Char(string='Origen', required=True)
    destination = fields.Char(string='Destino', required=True)

    @api.constrains('origin', 'destination')
    def _check_route(self):
        for rec in self:
            if not rec.origin.strip() or not rec.destination.strip() or rec.origin.strip().casefold() == rec.destination.strip().casefold():
                raise ValidationError(_('Origen y destino deben ser diferentes y no vacíos.'))


class Trip(models.Model):
    _name = 'flores.trip'
    _description = 'Salida programada'
    _inherit = ['mail.thread']
    _order = 'departure desc, id desc'

    name = fields.Char(required=True, string='Código de salida', tracking=True)
    route_id = fields.Many2one('flores.route', required=True, ondelete='restrict', string='Ruta', tracking=True)
    vehicle_id = fields.Many2one('fleet.vehicle', required=True, ondelete='restrict', string='Vehículo', tracking=True)
    departure = fields.Datetime(required=True, string='Salida', tracking=True)
    capacity = fields.Integer(required=True, default=40, string='Capacidad', tracking=True)
    state = fields.Selection([('draft', 'Borrador'), ('open', 'Abierta'), ('closed', 'Cerrada')], default='draft', required=True, tracking=True, copy=False, string='Estado')
    booking_ids = fields.One2many('flores.booking', 'trip_id', string='Reservas')
    occupied = fields.Integer(compute='_compute_occupied', store=True, string='Asientos ocupados')
    available = fields.Integer(compute='_compute_occupied', store=True, string='Disponibles')
    _sql_constraints = [
        ('capacity_positive', 'CHECK(capacity > 0)', 'Capacidad positiva requerida.'),
        ('vehicle_departure_unique', 'unique(vehicle_id,departure)', 'Vehículo ya programado a esa hora.'),
    ]

    @api.depends('capacity', 'booking_ids')
    def _compute_occupied(self):
        for rec in self:
            rec.occupied = len(rec.booking_ids)
            rec.available = rec.capacity - rec.occupied

    def _lock_schedule(self):
        if self.ids:
            self.flush_recordset(['state', 'capacity'])
            self.env.cr.execute('SELECT id FROM flores_trip WHERE id IN %s ORDER BY id FOR UPDATE', [tuple(self.ids)])
            self.invalidate_recordset(['state', 'capacity', 'booking_ids'])

    @api.model_create_multi
    def create(self, vals_list):
        if any(v.get('state', 'draft') != 'draft' for v in vals_list):
            raise UserError(_('Toda salida comienza en borrador.'))
        return super().create(vals_list)

    def write(self, vals):
        self.check_access('write')
        if {'capacity', 'vehicle_id', 'route_id', 'departure', 'state'} & vals.keys():
            self._lock_schedule()
            for rec in self:
                if {'capacity', 'vehicle_id', 'route_id', 'departure'} & vals.keys() and (rec.state != 'draft' or rec.booking_ids):
                    raise UserError(_('Solo se modifica la programación en borrador sin reservas.'))
                if 'state' in vals and (rec.state, vals['state']) not in [('draft', 'open'), ('open', 'closed'), (rec.state, rec.state)]:
                    raise UserError(_('Transición de estado no permitida.'))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _check_delete(self):
        self._lock_schedule()
        if any(r.state != 'draft' or r.booking_ids for r in self):
            raise UserError(_('Solo se puede eliminar una salida en borrador sin reservas.'))

    def action_open(self):
        self.write({'state': 'open'})

    def action_close(self):
        self.write({'state': 'closed'})


class Booking(models.Model):
    _name = 'flores.booking'
    _description = 'Reserva de asiento'
    _inherit = ['mail.thread']
    _order = 'id desc'

    name = fields.Char(required=True, string='Referencia', tracking=True)
    trip_id = fields.Many2one('flores.trip', required=True, ondelete='restrict', string='Salida', tracking=True)
    partner_id = fields.Many2one('res.partner', required=True, ondelete='restrict', string='Pasajero', tracking=True)
    seat = fields.Integer(required=True, string='Asiento', tracking=True)
    sale_order_id = fields.Many2one('sale.order', ondelete='restrict', string='Pedido de venta', tracking=True)
    amount = fields.Float(required=True, default=0, string='Tarifa referencial (PEN)', tracking=True)
    _sql_constraints = [
        ('seat_unique', 'unique(trip_id,seat)', 'El asiento ya está reservado.'),
        ('seat_positive', 'CHECK(seat > 0)', 'Asiento positivo requerido.'),
        ('amount_positive', 'CHECK(amount >= 0)', 'Tarifa no negativa requerida.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        vals_list = [dict(v) for v in vals_list]
        defaults = self.default_get(['trip_id'])
        for vals in vals_list:
            if 'trip_id' not in vals and defaults.get('trip_id'):
                vals['trip_id'] = defaults['trip_id']
        trips = self.env['flores.trip'].browse(sorted({v['trip_id'] for v in vals_list if v.get('trip_id')}))
        trips.check_access('read')
        trips._lock_schedule()
        return super().create(vals_list)

    def write(self, vals):
        self.check_access('write')
        self.mapped('trip_id')._lock_schedule()
        if {'trip_id', 'seat', 'partner_id'} & vals.keys():
            raise UserError(_('No se puede reasignar una reserva; solicite su eliminación autorizada y registre otra.'))
        if {'amount', 'sale_order_id', 'name'} & vals.keys() and any(r.trip_id.state != 'open' for r in self):
            raise UserError(_('No se modifican reservas de salidas cerradas.'))
        return super().write(vals)

    @api.constrains('trip_id', 'seat')
    def _check_seat(self):
        for rec in self:
            if rec.trip_id.state != 'open' or not 1 <= rec.seat <= rec.trip_id.capacity:
                raise ValidationError(_('La salida debe estar abierta y el asiento dentro de su capacidad.'))

    @api.constrains('sale_order_id', 'partner_id')
    def _check_sale(self):
        for rec in self:
            if rec.sale_order_id and rec.sale_order_id.partner_id.commercial_partner_id != rec.partner_id.commercial_partner_id:
                raise ValidationError(_('El pedido debe corresponder al cliente de la reserva.'))

    @api.ondelete(at_uninstall=False)
    def _check_delete(self):
        self.mapped('trip_id')._lock_schedule()
        for rec in self:
            if rec.trip_id.state != 'open' or rec.sale_order_id:
                raise UserError(_('No se elimina una reserva cerrada o vinculada a un pedido.'))
