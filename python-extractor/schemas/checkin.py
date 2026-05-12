from pydantic import BaseModel


class CheckinData(BaseModel):
    passengerName: str = ""
    airline: str = ""
    flightNumber: str = ""
    origin: str = ""
    destination: str = ""
    originAirport: str = ""
    destinationAirport: str = ""
    flightTime: str = ""
    boardingStartTime: str = ""
    boardingEndTime: str = ""
    baggageDropEndTime: str = ""
    seat: str = ""
    flightType: str = "nacional"
    routeType: str = "DIRETO"
