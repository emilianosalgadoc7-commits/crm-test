import unittest
from lab.core import InputError
from lab.showcase import conversation


class ShowcaseTests(unittest.TestCase):
    def test_buyer_journey_in_spanish(self):
        replies=conversation("quote_desk",["nueva cotización","agrega 12 unidades de AX-10",
                "destino México","revisa mi solicitud","confirma solicitud"])
        self.assertIn("AX-10 | 12",replies[-2])
        self.assertIn("México",replies[-2])
        self.assertIn("queued",replies[-1])

    def test_reset_has_no_side_effects(self):
        conversation("stockroom",["reserve 4 FILTER"])
        self.assertIn("12",conversation("stockroom",["stock de FILTER"])[0])

    def test_large_session_is_rejected(self):
        with self.assertRaises(InputError):
            conversation("slot_book", ["mine"]*41)
