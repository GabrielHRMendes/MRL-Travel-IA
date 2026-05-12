from pydantic import BaseModel, Field


class FlightInfo(BaseModel):
    date: str = ""
    origin: str = ""
    originTime: str = ""
    destination: str = ""
    destinationTime: str = ""
    stops: str = ""
    airline: str = ""
    flightNumber: str = ""


class BudgetData(BaseModel):
    mode: str = "ORÇAMENTO"
    airline: str = ""
    destination: str = ""
    period: str = ""
    passengers: str = ""
    carryOnBags: str = ""
    personalItems: str = ""
    outboundFlight: FlightInfo = Field(default_factory=FlightInfo)
    returnFlight: FlightInfo = Field(default_factory=FlightInfo)
    hotel: str = ""
    mealPlan: str = ""
    room: str = ""
    transferIncluded: bool = False
    totalPrice: str = ""
    postDate: str = ""
