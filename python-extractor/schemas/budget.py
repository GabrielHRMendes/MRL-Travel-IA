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
    layout: str = ""
    sourceType: str = ""
    airline: str = ""
    destination: str = ""
    period: str = ""
    passengers: str = ""
    passengersCount: int = 0
    passengersLabel: str = ""
    adultsCount: int = 0
    childrenCount: int = 0
    infantsCount: int = 0
    passengersTotal: int = 0
    carryOnBags: str = ""
    personalItems: str = ""
    outboundFlight: FlightInfo = Field(default_factory=FlightInfo)
    returnFlight: FlightInfo = Field(default_factory=FlightInfo)
    hotel: str = ""
    mealPlan: str = ""
    room: str = ""
    transferDetected: bool = False
    transferIncluded: bool = False
    transferIncludedSource: str = "default"
    transferDescription: str = ""
    transferDescriptionCandidate: str = ""
    transferOutboundDateCandidate: str = ""
    transferOutboundTimeCandidate: str = ""
    transferReturnDateCandidate: str = ""
    transferReturnTimeCandidate: str = ""
    totalPrice: str = ""
    basePackagePrice: float | None = None
    chargesPrice: float | None = None
    boardingTaxPrice: float | None = None
    originalTotalPrice: float | None = None
    couponPercent: float | None = None
    couponDiscountValue: float | None = None
    promotionalBasePrice: float | None = None
    finalPrice: float | None = None
    pricePerPerson: float | None = None
    dePrice: float | None = None
    porPrice: float | None = None
    discountAmount: float | None = None
    usedDiscountCoupon: bool = False
    usedCouponDiscount: bool = False
    couponCode: str = ""
    postDate: str = ""
