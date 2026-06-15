from pydantic import BaseModel, Field
from typing import Any, Dict, List


class CheckinData(BaseModel):
    passengerName: str = ""
    airline: str = ""
    airlineNormalized: str = ""
    flightNumber: str = ""
    origin: str = ""
    destination: str = ""
    originAirport: str = ""
    destinationAirport: str = ""
    originCity: str = ""
    destinationCity: str = ""
    flightDate: str = ""
    departureTime: str = ""
    arrivalTime: str = ""
    flightTime: str = ""
    boardingStartTime: str = ""
    boardingEndTime: str = ""
    baggageDropEndTime: str = ""
    checkedBaggage: str = ""
    seat: str = ""
    reservationCode: str = ""
    locator: str = ""
    aircraft: str = ""
    operatedBy: str = ""
    terminal: str = ""
    gate: str = ""
    section: str = ""
    sequence: str = ""
    passengers: List[Dict[str, str]] = Field(default_factory=list)
    baggage: Dict[str, Any] = Field(default_factory=dict)
    flightType: str = "nacional"
    routeType: str = "DIRETO"
