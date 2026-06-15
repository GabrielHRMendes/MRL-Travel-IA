import unittest

from generators.iddas_pdf_generator import gerar_pdf_bilhete
from generators.iddas_whatsapp import gerar_mensagem_whatsapp
from parsers.voajet_parser import (
    normalize_airline,
    normalize_baggage,
    normalize_date,
    normalize_time,
    parse_voajet_response,
)


class VoajetParserTest(unittest.TestCase):
    def test_embedded_json_ticket_is_normalized(self):
        html = """
        <html>
          <script type="application/json">
            {
              "props": {
                "ticket": {
                  "locator": "ABC123",
                  "airline": "LATAM Airlines Group",
                  "purchaseNumber": "LA9570097DMAY",
                  "passengers": [
                    {"name": "MICHAEL AREDES", "ticketNumber": "9571234567890"}
                  ],
                  "outboundFlight": {
                    "date": "2026-07-27",
                    "originCode": "CNF",
                    "destinationCode": "POA",
                    "departureTime": "755",
                    "arrivalTime": "10:10",
                    "flightNumber": "3290",
                    "segments": 1
                  },
                  "returnFlight": {
                    "date": "31/07/2026",
                    "originCode": "POA",
                    "destinationCode": "CNF",
                    "departureTime": "17h35",
                    "arrivalTime": "1945",
                    "flightNumber": "3291",
                    "segments": 1
                  },
                  "baggage": {"outbound": "1 mala", "return": "2 malas"}
                }
              }
            }
          </script>
        </html>
        """

        ticket = parse_voajet_response(html, "LATAM", "LA9570097DMAY", "AREDES")

        self.assertEqual(ticket["companhia"], "LATAM")
        self.assertEqual(ticket["numeroCompra"], "LA9570097DMAY")
        self.assertEqual(ticket["localizador"], "ABC123")
        self.assertEqual(ticket["sobrenome"], "AREDES")
        self.assertEqual(ticket["passageiros"][0]["nome"], "MICHAEL AREDES")
        self.assertEqual(ticket["passageiros"][0]["eticket"], "9571234567890")
        self.assertEqual(ticket["ida"]["data"], "2026-07-27")
        self.assertEqual(ticket["ida"]["origem"], "CNF")
        self.assertEqual(ticket["ida"]["origemNome"], "Belo Horizonte")
        self.assertEqual(ticket["ida"]["destino"], "POA")
        self.assertEqual(ticket["ida"]["saida"], "07:55")
        self.assertEqual(ticket["ida"]["chegada"], "10:10")
        self.assertEqual(ticket["volta"]["data"], "2026-07-31")
        self.assertEqual(ticket["volta"]["saida"], "17:35")
        self.assertEqual(ticket["volta"]["chegada"], "19:45")
        self.assertEqual(ticket["bagagem"]["ida"], "1 bagagem despachada")
        self.assertEqual(ticket["bagagem"]["volta"], "2 bagagens despachadas")

    def test_text_fallback_extracts_core_fields(self):
        html = """
        <div>Localizador: ZZ9X8Y</div>
        <div>Numero da compra: G312345678</div>
        <div>Passageiro: ANA SILVA</div>
        <div>E-ticket: 1271234567890</div>
        <div>Data: 22/12/2026</div>
        <div>CNF 10:05 POA 13:45</div>
        <div>Data: 29/12/2026</div>
        <div>POA 19:00 CNF 23:35</div>
        """

        ticket = parse_voajet_response(html, "GOL", "G312345678", "SILVA")

        self.assertEqual(ticket["companhia"], "GOL")
        self.assertEqual(ticket["localizador"], "ZZ9X8Y")
        self.assertEqual(ticket["numeroCompra"], "G312345678")
        self.assertEqual(ticket["passageiros"][0]["nome"], "ANA SILVA")
        self.assertEqual(ticket["ida"]["origem"], "CNF")
        self.assertEqual(ticket["ida"]["saida"], "10:05")
        self.assertEqual(ticket["ida"]["destino"], "POA")
        self.assertEqual(ticket["volta"]["origem"], "POA")
        self.assertEqual(ticket["volta"]["chegada"], "23:35")

    def test_normalizers_cover_voajet_variations(self):
        self.assertEqual(normalize_airline("Azul Linhas Aereas"), "Azul")
        self.assertEqual(normalize_date("Data da ida 01/06/26"), "2026-06-01")
        self.assertEqual(normalize_time("1645"), "16:45")
        self.assertEqual(normalize_baggage("0"), "0 bagagens despachadas")

    def test_generators_return_shareable_outputs(self):
        ticket = {
            "companhia": "Azul",
            "numeroCompra": "AZ123456",
            "localizador": "XY123Z",
            "passageiros": [{"nome": "ANA SILVA", "eticket": "1234567890"}],
            "ida": {
                "data": "2026-06-01",
                "origem": "CNF",
                "destino": "POA",
                "saida": "08:00",
                "chegada": "10:00",
                "voo": "4001",
                "trechos": 1,
            },
            "volta": {
                "data": "2026-06-05",
                "origem": "POA",
                "destino": "CNF",
                "saida": "16:00",
                "chegada": "18:00",
                "voo": "4002",
                "trechos": 1,
            },
            "bagagem": {"ida": "1 bagagem despachada", "volta": "1 bagagem despachada"},
        }

        message = gerar_mensagem_whatsapp(ticket)
        pdf = gerar_pdf_bilhete(ticket)

        self.assertIn("Bilhete Azul", message)
        self.assertIn("*Localizador:* XY123Z", message)
        self.assertTrue(pdf.startswith(b"%PDF-1.4"))


if __name__ == "__main__":
    unittest.main()
