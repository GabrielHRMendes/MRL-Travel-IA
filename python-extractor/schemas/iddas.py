from pydantic import BaseModel, Field
from typing import Any, Dict, List, Literal, Optional


class IddasBuscarPayload(BaseModel):
    url: str
    company: str = "MRL TRAVEL"


class IddasPassenger(BaseModel):
    name: str = ""
    birthDate: str = ""
    cpf: str = ""
    phone: str = ""
    email: str = ""
    type: Literal["adult", "child", "infant"] = "adult"


class IddasFlight(BaseModel):
    direction: str = ""
    airline: str = ""
    flightNumber: str = ""
    origin: str = ""
    originCity: str = ""
    destination: str = ""
    destinationCity: str = ""
    departureDate: str = ""
    departureTime: str = ""
    arrivalDate: str = ""
    arrivalTime: str = ""
    stops: str = ""
    locator: str = ""


class IddasHotel(BaseModel):
    name: str = ""
    checkIn: str = ""
    checkOut: str = ""
    address: str = ""
    locator: str = ""
    room: str = ""
    mealPlan: str = ""


class IddasReservation(BaseModel):
    title: str = ""
    company: str = "MRL TRAVEL"
    sourceUrl: str = ""
    mainPassengerName: str = ""
    passengers: List[IddasPassenger] = Field(default_factory=list)
    passengersCount: int = 0
    passengersLabel: str = ""
    adultsCount: int = 0
    childrenCount: int = 0
    infantsCount: int = 0
    flights: List[IddasFlight] = Field(default_factory=list)
    hotels: List[IddasHotel] = Field(default_factory=list)
    cars: List[Any] = Field(default_factory=list)
    paidValue: float = 0.0
    airlineValue: float = 0.0


class IddasDebug(BaseModel):
    urlValidated: bool = False
    fetchMethod: str = "requests"
    httpStatus: Optional[int] = None
    htmlFetched: bool = False
    usedPlaywright: bool = False
    title: str = ""
    visibleTextPreview: str = ""
    sectionsFound: List[str] = Field(default_factory=list)
    blocksFound: Dict[str, Any] = Field(default_factory=dict)
    missingFields: List[str] = Field(default_factory=list)
    flightParsing: Dict[str, Any] = Field(default_factory=dict)
    passengerParsing: Dict[str, Any] = Field(default_factory=dict)
    hotelParsing: Dict[str, Any] = Field(default_factory=dict)
    validation: Dict[str, Any] = Field(default_factory=dict)
    errors: List[str] = Field(default_factory=list)


class IddasResult(BaseModel):
    status: Literal["success", "partial"] = "success"
    source: Literal["iddas_html"] = "iddas_html"
    reservation: IddasReservation = Field(default_factory=IddasReservation)
    debug: IddasDebug = Field(default_factory=IddasDebug)
