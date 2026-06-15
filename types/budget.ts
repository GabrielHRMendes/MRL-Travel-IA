export type BudgetMode = "ORÇAMENTO" | "GRUPO";

export type EditablePrice = string | number | null;

export type FlightInfo = {
  date: string;
  origin: string;
  originTime: string;
  destination: string;
  destinationTime: string;
  stops: string;
  airline?: string;
  flightNumber?: string;
};

export type BudgetData = {
  mode: BudgetMode;
  layout?: string;
  sourceType?: string;
  airline: string;
  destination: string;
  period: string;
  passengers: string;
  passengersCount: number;
  passengersLabel: string;
  adultsCount: number;
  childrenCount: number;
  infantsCount: number;
  passengersTotal: number;
  carryOnBags: string;
  personalItems: string;
  outboundFlight: FlightInfo;
  returnFlight: FlightInfo;
  hotel: string;
  mealPlan: string;
  room: string;
  transferDetected?: boolean;
  transferIncluded: boolean;
  transferIncludedSource?: "manual" | "parser" | "default";
  transferDescription?: string;
  transferDescriptionCandidate?: string;
  transferOutboundDateCandidate?: string;
  transferOutboundTimeCandidate?: string;
  transferReturnDateCandidate?: string;
  transferReturnTimeCandidate?: string;
  totalPrice: EditablePrice;
  basePackagePrice?: EditablePrice;
  chargesPrice?: EditablePrice;
  boardingTaxPrice?: EditablePrice;
  originalTotalPrice?: EditablePrice;
  couponPercent?: number | string | null;
  couponDiscountValue?: EditablePrice;
  promotionalBasePrice?: EditablePrice;
  finalPrice?: EditablePrice;
  pricePerPerson?: EditablePrice;
  dePrice: EditablePrice;
  porPrice: EditablePrice;
  discountAmount?: EditablePrice;
  usedDiscountCoupon: boolean;
  usedCouponDiscount?: boolean;
  couponCode: string;
  postDate?: string;
};

export function createEmptyBudgetData(mode: BudgetMode): BudgetData {
  return {
    mode,
    layout: "",
    sourceType: "",
    airline: "",
    destination: "",
    period: "",
    passengers: "",
    passengersCount: 0,
    passengersLabel: "",
    adultsCount: 0,
    childrenCount: 0,
    infantsCount: 0,
    passengersTotal: 0,
    carryOnBags: "",
    personalItems: "",
    outboundFlight: {
      date: "",
      origin: "",
      originTime: "",
      destination: "",
      destinationTime: "",
      stops: "",
      airline: "",
      flightNumber: "",
    },
    returnFlight: {
      date: "",
      origin: "",
      originTime: "",
      destination: "",
      destinationTime: "",
      stops: "",
      airline: "",
      flightNumber: "",
    },
    hotel: "",
    mealPlan: "",
    room: "",
    transferDetected: false,
    transferIncluded: false,
    transferIncludedSource: "default",
    transferDescription: "",
    transferDescriptionCandidate: "",
    transferOutboundDateCandidate: "",
    transferOutboundTimeCandidate: "",
    transferReturnDateCandidate: "",
    transferReturnTimeCandidate: "",
    totalPrice: "",
    basePackagePrice: "",
    chargesPrice: "",
    boardingTaxPrice: "",
    originalTotalPrice: "",
    couponPercent: "",
    couponDiscountValue: "",
    promotionalBasePrice: "",
    finalPrice: "",
    pricePerPerson: "",
    dePrice: "",
    porPrice: "",
    discountAmount: "",
    usedDiscountCoupon: false,
    usedCouponDiscount: false,
    couponCode: "",
    postDate: "",
  };
}
