from unittest import TestCase
from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError, UserError

class TestTransport(TransactionCase):
    def setUp(self):
        super().setUp()
        brand=self.env['fleet.vehicle.model.brand'].create({'name':'Marca demo'})
        model=self.env['fleet.vehicle.model'].create({'name':'Bus demo','brand_id':brand.id})
        vehicle=self.env['fleet.vehicle'].create({'model_id':model.id,'license_plate':'DEMO-001'})
        route=self.env['flores.route'].create({'name':'DEMO','origin':'Lima','destination':'Arequipa'})
        self.trip=self.env['flores.trip'].create({'name':'T-001','route_id':route.id,'vehicle_id':vehicle.id,'departure':'2030-01-01 12:00:00','capacity':2})
        self.partner=self.env['res.partner'].create({'name':'Persona ficticia'})
    def reserve(self,seat):
        return self.env['flores.booking'].create({'name':'R-demo','trip_id':self.trip.id,'partner_id':self.partner.id,'seat':seat,'amount':90})
    def test_closed_or_draft_rejected(self):
        with self.assertRaises(ValidationError), self.env.cr.savepoint(): self.reserve(1)
        self.trip.action_open(); self.trip.action_close()
        with self.assertRaises(ValidationError), self.env.cr.savepoint(): self.reserve(1)
    def test_capacity(self):
        self.trip.action_open(); self.reserve(1)
        self.assertEqual(self.trip.available,1)
        with self.assertRaises(ValidationError), self.env.cr.savepoint(): self.reserve(3)
    def test_programming_frozen(self):
        self.trip.action_open()
        with self.assertRaises(UserError): self.trip.write({'capacity':1})

    def test_duplicate_seat_rejected(self):
        from psycopg2 import IntegrityError
        self.trip.action_open()
        self.reserve(1)
        with TestCase.assertRaises(self, (IntegrityError, ValidationError)), self.env.cr.savepoint():
            self.reserve(1)
        self.assertEqual(self.trip.available, 1)

    def test_link_customer_and_protected_delete(self):
        self.trip.action_open()
        booking = self.reserve(1)
        stranger = self.env['res.partner'].create({'name': 'Otro cliente ficticio'})
        wrong = self.env['sale.order'].create({'partner_id': stranger.id})
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            booking.write({'sale_order_id': wrong.id})
        right = self.env['sale.order'].create({'partner_id': self.partner.id})
        booking.write({'sale_order_id': right.id})
        with self.assertRaises(UserError), self.env.cr.savepoint():
            booking.unlink()
        self.trip.action_close()
        with self.assertRaises(UserError), self.env.cr.savepoint():
            booking.write({'amount': 100})

    def test_roles(self):
        from odoo.tests.common import new_test_user
        from odoo.exceptions import AccessError
        operator = new_test_user(self.env, login='flores_test_operator', groups='base.group_user,flores_transport.group_operator')
        reader = new_test_user(self.env, login='flores_test_reader', groups='base.group_user,flores_transport.group_gerencia')
        outsider = new_test_user(self.env, login='flores_test_outsider', groups='base.group_user')
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            self.env['flores.route'].with_user(operator).create({'name':'X','origin':'A','destination':'B'})
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            self.trip.with_user(outsider).read(['name'])
        self.trip.action_open()
        booking = self.env['flores.booking'].with_user(operator).create({'name':'OP-01','trip_id':self.trip.id,'partner_id':self.partner.id,'seat':1})
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            booking.unlink()
        self.assertEqual(booking.with_user(reader).read(['name'])[0]['name'], 'OP-01')
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            booking.with_user(reader).write({'amount':1})

    def test_release_unlinked_seat(self):
        self.trip.action_open()
        booking = self.reserve(1)
        booking.unlink()
        self.assertEqual(self.trip.available, 2)
        self.reserve(1)
        self.trip.action_close()
        with self.assertRaises(UserError), self.env.cr.savepoint():
            self.trip.booking_ids.unlink()
