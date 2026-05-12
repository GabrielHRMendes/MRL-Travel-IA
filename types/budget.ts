export type BudgetMode = "ORÇAMENTO" | "GRUPO";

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
  airline: string;
  destination: string;
  period: string;
  passengers: string;
  carryOnBags: string;
  personalItems: string;
  outboundFlight: FlightInfo;
  returnFlight: FlightInfo;
  hotel: string;
  mealPlan: string;
  room: string;
  transferIncluded: boolean;
  totalPrice: string;
  postDate?: string;
};

export function createEmptyBudgetData(mode: BudgetMode): BudgetData {
  return {
    mode,
    airline: "",
    destination: "",
    period: "",
    passengers: "",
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
    transferIncluded: false,
    totalPrice: "",
    postDate: "",
  };
}
