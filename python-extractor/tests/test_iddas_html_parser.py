import unittest

from parsers.iddas_html_parser import (
    IddasUrlError,
    parse_iddas_reservation_html,
    validate_iddas_url,
)


IDDAS_HTML = """
<html lang="pt-br">
<head><title>MRL TRAVEL LTDA - Comprovante da Reserva np8v6</title></head>
<body>
  <section>
    <p>Cliente</p>
    <h2>Cristiane Suelen de Campos Cordeiro</h2>
    <p>Passageiros: 1 Adulto</p>
    <span><strong>Cristiane Suelen de Campos Cordeiro</strong></span>
    <span>, 16/05/1991, CPF 110.405.416-74, (37) 99993-3043, criscamposdermato@gmail.com</span>
  </section>

  <section>
    <h2>Transporte Aéreo</h2>
    <p>Voo de Ida</p>
    <a href="https://b2c.voegol.com.br/minhas-viagens/encontrar-viagem?codigoReserva=ACZHMT&amp;origem=CNF&amp;sobrenome=Cordeiro">check-in</a>
    <span>ACZHMT</span>
    <span>20/05/2026</span>
    <span>20h40</span>
    <p>Belo Horizonte (CNF)</p>
    <p>01h25</p>
    <p>Voo direto 1321</p>
    <span>20/05/2026</span>
    <span>22h05</span>
    <p>São Paulo (CGH)</p>
  </section>

  <section>
    <h2>Transporte Aéreo</h2>
    <p>Voo de Volta</p>
    <span>ACZHMT</span>
    <span>22/05/2026</span>
    <span>06h30</span>
    <p>São Paulo (CGH)</p>
    <p>01h25</p>
    <p>Voo direto 1304</p>
    <span>22/05/2026</span>
    <span>07h55</span>
    <p>Belo Horizonte (CNF)</p>
  </section>

  <section>
    <h2>Hospedagem</h2>
    <h3>São Paulo Nações Unidas by Meliá</h3>
    <span>Rua Fernandes Moreira 1264, São Paulo, Brasil</span>
    <p><b>20/05/2026</b> 14h a <b>22/05/2026</b> 12h</p>
    <span>757734346600</span>
  </section>
</body>
</html>
"""


FLIGHT_ONLY_HTML = """
<html>
<head><title>Reserva IDDAS</title></head>
<body>
  <section>
    <p>Cliente</p>
    <h2>Juliana Brito Silva</h2>
    <p>Passageiros: 1 Adulto</p>
    <p>Juliana Brito Silva</p>
    <p>, 02/02/1990, CPF 12345678901, 037998154677</p>
  </section>
  <section>
    <h2>Transporte Aereo</h2>
    <p>Voo de Ida</p>
    <p>GOL 1440</p>
    <p>ACZHMT</p>
    <p>20/05/2026</p>
    <p>CNF</p>
    <p>20h40</p>
    <p>direto</p>
    <p>CGH</p>
    <p>22h05</p>
    <p>01h25</p>
  </section>
</body>
</html>
"""


MULTI_PASSENGER_HTML = """
<html>
<head><title>Reserva IDDAS</title></head>
<body>
  <section>
    <p>Cliente</p>
    <h2>Marcos Antonio Souza</h2>
    <p>Passageiros: 2 Adultos</p>
    <p>Marcos Antonio Souza</p>
    <p>, 10/01/1985, CPF 11122233344, (31) 99999-1111, marcos@email.com</p>
    <p>Natalia Alves Lima</p>
    <p>, 12/03/1988, CPF 55566677788, 31999887766</p>
  </section>
  <section>
    <h2>Transporte Aereo</h2>
    <p>Voo de Ida</p>
    <p>LATAM 3333</p>
    <p>01/07/2026</p>
    <p>CNF</p>
    <p>09h00</p>
    <p>Direto</p>
    <p>CGH</p>
    <p>10h20</p>
  </section>
</body>
</html>
"""


TEXTUAL_FLIGHTS_HTML = """
<html>
<head><title>Reserva IDDAS</title></head>
<body>
  <section>
    <p>Cliente</p>
    <h2>Ana Paula Rocha</h2>
    <p>Passageiros: 1 Adulto</p>
    <p>Ana Paula Rocha, 05/05/1995, CPF 22233344455, (31) 98888-7777, ana@email.com</p>
  </section>
  <section>
    <h2>Transporte Aereo</h2>
    <p>Voo de Volta</p>
    <p>Azul 2475</p>
    <p>24/08/2026</p>
    <p>REC</p>
    <p>19h10</p>
    <p>Direto</p>
    <p>CNF</p>
    <p>21h40</p>
    <p>02h30</p>
    <p>Voo de Ida</p>
    <p>Azul 2474</p>
    <p>20/08/2026</p>
    <p>CNF</p>
    <p>08h10</p>
    <p>Direto</p>
    <p>REC</p>
    <p>10h40</p>
    <p>02h30</p>
  </section>
</body>
</html>
"""


V2UOC_HTML = """
<html>
<head><title>Reserva IDDAS</title></head>
<body>
  <section>
    <p>Cliente</p>
    <h2>CLEBER JOSE ALVES FARIA (S & D)</h2>
    <p>Passageiros: 1 Adulto</p>
    <p>CLEBER JOSE ALVES FARIA (S & D)</p>
    <p>, 18/04/1986, CPF 015.579.866-90</p>
  </section>
  <section>
    <h2>Transporte Aereo</h2>
    <p>Voo de Ida</p>
    <p>Azul</p>
    <p>AL3EPJ</p>
    <p>29/06/2026</p>
    <p>19h05</p>
    <p>Montes Claros (MOC)</p>
    <p>17h05</p>
    <p>1 Parada</p>
    <p>29/06/2026</p>
    <p>02h</p>
    <p>Maceio (MCZ)</p>
    <p>Itinerario</p>
    <p>29/06/2026</p>
    <p>19h05</p>
    <p>Montes Claros (MOC)</p>
    <p>Azul</p>
    <p>Voo</p>
    <p>4471</p>
    <p>29/06/2026</p>
    <p>20h10</p>
    <p>Belo Horizonte (CNF)</p>
    <p>29/06/2026</p>
    <p>23h50</p>
    <p>Belo Horizonte (CNF)</p>
    <p>Azul</p>
    <p>Voo</p>
    <p>4259</p>
    <p>29/06/2026</p>
    <p>02h</p>
    <p>Maceio (MCZ)</p>
  </section>
  <section>
    <h2>Transporte Aereo</h2>
    <p>Voo de Volta</p>
    <p>Azul</p>
    <p>AL3EPJ</p>
    <p>03/07/2026</p>
    <p>18h05</p>
    <p>Maceio (MCZ)</p>
    <p>04h50</p>
    <p>1 Parada</p>
    <p>03/07/2026</p>
    <p>22h55</p>
    <p>Montes Claros (MOC)</p>
    <p>Voo</p>
    <p>2576</p>
  </section>
</body>
</html>
"""


class IddasHtmlParserTest(unittest.TestCase):
    def test_validates_iddas_url(self):
        self.assertEqual(
            validate_iddas_url("https://agencia.iddas.com.br/reserva/np8v6"),
            "https://agencia.iddas.com.br/reserva/np8v6",
        )

    def test_blocks_invalid_domain(self):
        with self.assertRaises(IddasUrlError):
            validate_iddas_url("http://localhost:3000")

    def test_extracts_passenger_counts_and_label(self):
        result = parse_iddas_reservation_html(IDDAS_HTML, "https://agencia.iddas.com.br/reserva/np8v6")
        reservation = result["reservation"]

        self.assertEqual(reservation["mainPassengerName"], "Cristiane Suelen de Campos Cordeiro")
        self.assertEqual(reservation["passengersCount"], 1)
        self.assertEqual(reservation["passengersLabel"], "1 adulto")
        self.assertEqual(reservation["passengers"][0]["cpf"], "110.405.416-74")
        self.assertEqual(reservation["passengers"][0]["birthDate"], "16/05/1991")

    def test_extracts_outbound_flight_without_using_duration_as_time(self):
        result = parse_iddas_reservation_html(IDDAS_HTML, "https://agencia.iddas.com.br/reserva/np8v6")
        outbound = result["reservation"]["flights"][0]

        self.assertEqual(outbound["direction"], "ida")
        self.assertEqual(outbound["airline"], "GOL")
        self.assertEqual(outbound["flightNumber"], "1321")
        self.assertEqual(outbound["origin"], "CNF")
        self.assertEqual(outbound["destination"], "CGH")
        self.assertEqual(outbound["departureTime"], "20:40")
        self.assertEqual(outbound["arrivalTime"], "22:05")
        self.assertEqual(outbound["stops"], "DIRETO")

    def test_extracts_return_flight(self):
        result = parse_iddas_reservation_html(IDDAS_HTML, "https://agencia.iddas.com.br/reserva/np8v6")
        inbound = result["reservation"]["flights"][1]

        self.assertEqual(inbound["direction"], "volta")
        self.assertEqual(inbound["airline"], "GOL")
        self.assertEqual(inbound["flightNumber"], "1304")
        self.assertEqual(inbound["origin"], "CGH")
        self.assertEqual(inbound["destination"], "CNF")
        self.assertEqual(inbound["departureTime"], "06:30")
        self.assertEqual(inbound["arrivalTime"], "07:55")

    def test_extracts_hotel_and_title(self):
        result = parse_iddas_reservation_html(IDDAS_HTML, "https://agencia.iddas.com.br/reserva/np8v6")
        reservation = result["reservation"]
        hotel = reservation["hotels"][0]

        self.assertEqual(hotel["name"], "São Paulo Nações Unidas by Meliá")
        self.assertEqual(hotel["checkIn"], "20/05/2026")
        self.assertEqual(hotel["checkOut"], "22/05/2026")
        self.assertEqual(reservation["title"], "CNF à CGH (20/05/2026)")


    def test_accepts_valid_reservation_without_hotel_and_optional_email(self):
        result = parse_iddas_reservation_html(FLIGHT_ONLY_HTML, "https://agencia.iddas.com.br/reserva/flight-only")
        reservation = result["reservation"]

        self.assertEqual(result["status"], "success")
        self.assertEqual(reservation["mainPassengerName"], "Juliana Brito Silva")
        self.assertEqual(reservation["passengersCount"], 1)
        self.assertEqual(reservation["passengers"][0]["email"], "")
        self.assertEqual(reservation["hotels"], [])
        self.assertEqual(reservation["flights"][0]["origin"], "CNF")
        self.assertEqual(reservation["flights"][0]["destination"], "CGH")

    def test_extracts_multiple_passengers_and_debug_counts(self):
        result = parse_iddas_reservation_html(MULTI_PASSENGER_HTML, "https://agencia.iddas.com.br/reserva/multi")
        reservation = result["reservation"]

        self.assertEqual(reservation["passengersCount"], 2)
        self.assertEqual(reservation["passengersLabel"], "2 adultos")
        self.assertEqual(len(reservation["passengers"]), 2)
        self.assertEqual(reservation["passengers"][1]["cpf"], "555.666.777-88")
        self.assertEqual(result["debug"]["passengerParsing"]["passengersExtractedCount"], 2)
        self.assertEqual(result["debug"]["passengerParsing"]["passengerEmailMissingCount"], 1)

    def test_extracts_ida_and_volta_from_textual_iata_blocks(self):
        result = parse_iddas_reservation_html(TEXTUAL_FLIGHTS_HTML, "https://agencia.iddas.com.br/reserva/textual")
        reservation = result["reservation"]
        outbound = next(flight for flight in reservation["flights"] if flight["direction"] == "ida")
        inbound = next(flight for flight in reservation["flights"] if flight["direction"] == "volta")

        self.assertEqual(len(reservation["flights"]), 2)
        self.assertEqual(outbound["airline"], "Azul")
        self.assertEqual(outbound["flightNumber"], "2474")
        self.assertEqual(outbound["origin"], "CNF")
        self.assertEqual(outbound["departureTime"], "08:10")
        self.assertEqual(outbound["destination"], "REC")
        self.assertEqual(outbound["arrivalTime"], "10:40")
        self.assertEqual(outbound["stops"], "DIRETO")
        self.assertEqual(inbound["origin"], "REC")
        self.assertEqual(inbound["departureTime"], "19:10")
        self.assertEqual(inbound["destination"], "CNF")
        self.assertEqual(inbound["arrivalTime"], "21:40")
        self.assertEqual(reservation["title"], "CNF \u00e0 REC (20/08/2026)")
        self.assertEqual(result["debug"]["flightParsing"]["flightsExtractedCount"], 2)

    def test_v2uoc_extracts_outbound_connection_and_passenger_without_contact(self):
        result = parse_iddas_reservation_html(V2UOC_HTML, "https://agencia.iddas.com.br/reserva/v2uoc")
        reservation = result["reservation"]
        outbound = reservation["flights"][0]
        inbound = reservation["flights"][1]
        flight_debug = result["debug"]["flightParsing"]

        self.assertEqual(result["status"], "success")
        self.assertEqual(len(reservation["passengers"]), 1)
        self.assertEqual(reservation["passengers"][0]["name"], "CLEBER JOSE ALVES FARIA (S & D)")
        self.assertEqual(reservation["passengers"][0]["cpf"], "015.579.866-90")
        self.assertEqual(reservation["passengers"][0]["phone"], "")
        self.assertEqual(reservation["passengers"][0]["email"], "")
        self.assertEqual(len(reservation["flights"]), 2)

        self.assertEqual(outbound["direction"], "ida")
        self.assertEqual(outbound["airline"], "Azul")
        self.assertEqual(outbound["origin"], "MOC")
        self.assertEqual(outbound["destination"], "MCZ")
        self.assertEqual(outbound["departureDate"], "29/06/2026")
        self.assertEqual(outbound["departureTime"], "19:05")
        self.assertEqual(outbound["arrivalTime"], "02:00")
        self.assertEqual(outbound["stops"], "1 PARADA")
        self.assertEqual(outbound["locator"], "AL3EPJ")

        self.assertEqual(inbound["direction"], "volta")
        self.assertEqual(inbound["airline"], "Azul")
        self.assertEqual(inbound["flightNumber"], "2576")
        self.assertEqual(inbound["origin"], "MCZ")
        self.assertEqual(inbound["destination"], "MOC")
        self.assertEqual(inbound["departureDate"], "03/07/2026")
        self.assertEqual(inbound["departureTime"], "18:05")
        self.assertEqual(inbound["arrivalTime"], "22:55")
        self.assertEqual(inbound["stops"], "1 PARADA")
        self.assertEqual(inbound["locator"], "AL3EPJ")

        self.assertEqual(reservation["title"], "MOC \u00e0 MCZ (29/06/2026)")
        self.assertEqual(flight_debug["flightCandidatesFound"], 2)
        self.assertEqual(flight_debug["flightsExtractedCount"], 2)
        self.assertEqual(set(flight_debug["extractedDirections"]), {"ida", "volta"})
        self.assertFalse(flight_debug["possibleMissingOutbound"])
        self.assertEqual(flight_debug["discardedFlightCandidates"], [])


if __name__ == "__main__":
    unittest.main()
