import unittest

from parsers.checkin_parser import parse_checkin_text
from parsers.layout import build_checkin_semantic_dom


CHECKIN_TEXT = """LATAM Airlines Brasil
Localizador ABC123
E-ticket 9571234567890
Passageiro: MARIA SILVA
LA 3456
CNF
GRU
20:10
19:30
19:50
Assento 12A
1 bagagem de mao"""


AZUL_MULTI_PASSENGER_BOARDING_PASS_TEXT = """Todos os clientes tem direito a uma bagagem de mão, desde que o peso não ultrapasse 10kg.

Belo Horizonte
Rio de Janeiro

Augusto De Campos Valadares
Azul Fidelidade
Quinta, 28/05/2026
Reserva: MGV8WY

CNF
Belo Horizonte
11:45
Voo
2905
SDU
Rio de Janeiro
12:50

Embraer 195-2 | Operado por Azul Linhas Aéreas

Terminal
-
Portão
-
Seção
3
Assento
27C
MGV8WY - SEQ#14
Início do Embarque
11:10
Fim do Embarque
11:25

Belo Horizonte
Rio de Janeiro

Nilceia Valadares
Quinta, 28/05/2026
Reserva: MGV8WY

CNF
Belo Horizonte
11:45
Voo
2905
SDU
Rio de Janeiro
12:50

Embraer 195-2 | Operado por Azul Linhas Aéreas

Terminal
-
Portão
-
Seção
3
Assento
27D
MGV8WY - SEQ#13
Início do Embarque
11:10
Fim do Embarque
11:25"""


class CheckinSemanticDomTest(unittest.TestCase):
    def test_checkin_semantic_dom_builds_document_passenger_flight_blocks(self):
        dom = build_checkin_semantic_dom(CHECKIN_TEXT)
        blocks = {block.role: block for block in dom.blocks}

        self.assertEqual(dom.source_type, "checkin")
        self.assertIn("document_block", blocks)
        self.assertIn("passenger_block", blocks)
        self.assertIn("flight_block", blocks)
        self.assertIn("service_block", blocks)
        self.assertEqual(blocks["document_block"].fields["locator"], "ABC123")
        self.assertEqual(blocks["document_block"].fields["ticketNumber"], "9571234567890")
        self.assertEqual(blocks["passenger_block"].fields["passengerName"], "MARIA SILVA")
        self.assertEqual(blocks["flight_block"].fields["origin"], "CNF")
        self.assertEqual(blocks["flight_block"].fields["destination"], "GRU")
        self.assertEqual(blocks["service_block"].fields["seat"], "12A")

        data = parse_checkin_text(CHECKIN_TEXT)

        self.assertEqual(data["passengerName"], "MARIA SILVA")
        self.assertEqual(data["flightNumber"], "LA 3456")
        self.assertEqual(data["origin"], "CNF")
        self.assertEqual(data["destination"], "GRU")
        self.assertEqual(data["_debug"]["semanticDom"]["sourceType"], "checkin")
        self.assertIn("flight_block", data["_debug"]["semanticDom"]["blocksBuilt"])

    def test_azul_multi_passenger_boarding_pass_semantic_dom(self):
        dom = build_checkin_semantic_dom(AZUL_MULTI_PASSENGER_BOARDING_PASS_TEXT)
        cards = [block for block in dom.blocks if block.role == "boarding_pass_card"]
        blocks = [block.role for block in dom.blocks]

        self.assertEqual(dom.source_type, "checkin_azul_boarding_pass")
        self.assertIn("baggage_notice_block", blocks)
        self.assertEqual(len(cards), 2)
        self.assertEqual(cards[0].fields["passengerName"], "Augusto De Campos Valadares")
        self.assertEqual(cards[0].fields["flightNumber"], "2905")
        self.assertEqual(cards[0].fields["origin"], "CNF")
        self.assertEqual(cards[0].fields["destination"], "SDU")
        self.assertEqual(cards[0].fields["departureTime"], "11:45")
        self.assertEqual(cards[0].fields["arrivalTime"], "12:50")
        self.assertEqual(cards[0].fields["boardingStartTime"], "11:10")
        self.assertEqual(cards[0].fields["boardingEndTime"], "11:25")
        self.assertEqual(cards[0].fields["seat"], "27C")
        self.assertEqual(cards[0].fields["sequence"], "14")
        self.assertEqual(cards[1].fields["passengerName"], "Nilceia Valadares")
        self.assertEqual(cards[1].fields["seat"], "27D")
        self.assertEqual(cards[1].fields["sequence"], "13")

    def test_azul_multi_passenger_boarding_pass_parser(self):
        data = parse_checkin_text(AZUL_MULTI_PASSENGER_BOARDING_PASS_TEXT)

        self.assertEqual(data["airline"], "Azul Linhas Aéreas")
        self.assertEqual(data["flightNumber"], "2905")
        self.assertEqual(data["flightType"], "Nacional")
        self.assertEqual(data["routeType"], "DIRETO")
        self.assertEqual(data["reservationCode"], "MGV8WY")
        self.assertEqual(data["locator"], "MGV8WY")
        self.assertEqual(data["origin"], "CNF")
        self.assertEqual(data["destination"], "SDU")
        self.assertEqual(data["originAirport"], "CNF")
        self.assertEqual(data["destinationAirport"], "SDU")
        self.assertEqual(data["originCity"], "Belo Horizonte")
        self.assertEqual(data["destinationCity"], "Rio de Janeiro")
        self.assertEqual(data["flightDate"], "28/05/2026")
        self.assertEqual(data["departureTime"], "11:45")
        self.assertEqual(data["arrivalTime"], "12:50")
        self.assertEqual(data["flightTime"], "11:45")
        self.assertEqual(data["boardingStartTime"], "11:10")
        self.assertEqual(data["boardingEndTime"], "11:25")
        self.assertEqual(data["aircraft"], "Embraer 195-2")
        self.assertEqual(data["operatedBy"], "Azul Linhas Aéreas")
        self.assertEqual(data["terminal"], "-")
        self.assertEqual(data["gate"], "-")
        self.assertEqual(data["section"], "3")
        self.assertEqual(data["seat"], "27C")
        self.assertEqual(data["sequence"], "14")
        self.assertEqual(data["checkedBaggage"], "")
        self.assertEqual(data["baggageDropEndTime"], "")
        self.assertEqual(data["baggage"]["carryOnIncluded"], True)
        self.assertEqual(data["baggage"]["carryOnText"], "Bagagem de mão até 10kg")
        self.assertEqual(len(data["passengers"]), 2)
        self.assertEqual(data["passengers"][0]["name"], "Augusto De Campos Valadares")
        self.assertEqual(data["passengers"][0]["seat"], "27C")
        self.assertEqual(data["passengers"][0]["sequence"], "14")
        self.assertEqual(data["passengers"][1]["name"], "Nilceia Valadares")
        self.assertEqual(data["passengers"][1]["seat"], "27D")
        self.assertEqual(data["passengers"][1]["sequence"], "13")
        self.assertNotIn("Todos os clientes", data["passengerName"])

        checkin_debug = data["_debug"]["checkinSemanticDom"]
        self.assertEqual(checkin_debug["boardingPassCardsFound"], 2)
        self.assertIn("Augusto De Campos Valadares", checkin_debug["passengersFound"])
        self.assertTrue(checkin_debug["rejectedPassengerCandidates"])
        self.assertTrue(checkin_debug["preventedInvalidAssignments"])


if __name__ == "__main__":
    unittest.main()
