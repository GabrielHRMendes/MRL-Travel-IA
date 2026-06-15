export type FlightType = "nacional" | "internacional" | "Nacional" | "Internacional";

export type RouteType = "DIRETO" | "COM CONEXÃO";

export type CheckinPassenger = {
  name: string;
  seat?: string;
  sequence?: string;
};

export type CheckinData = {
  passengerName: string;
  airline: string;
  airlineNormalized?: string;
  flightNumber: string;
  origin: string;
  destination: string;
  originAirport: string;
  destinationAirport: string;
  originCity?: string;
  destinationCity?: string;
  flightDate?: string;
  departureTime?: string;
  arrivalTime?: string;
  flightTime: string;
  boardingStartTime: string;
  boardingEndTime: string;
  baggageDropEndTime: string;
  checkedBaggage?: string;
  seat: string;
  reservationCode?: string;
  locator?: string;
  aircraft?: string;
  operatedBy?: string;
  terminal?: string;
  gate?: string;
  section?: string;
  sequence?: string;
  passengers?: CheckinPassenger[];
  baggage?: {
    carryOnIncluded?: boolean;
    carryOnText?: string;
    checkedBaggage?: string;
  };
  flightType: FlightType;
  routeType: RouteType;
};

export function createEmptyCheckinData(): CheckinData {
  return {
    passengerName: "",
    airline: "",
    airlineNormalized: "",
    flightNumber: "",
    origin: "",
    destination: "",
    originAirport: "",
    destinationAirport: "",
    originCity: "",
    destinationCity: "",
    flightDate: "",
    departureTime: "",
    arrivalTime: "",
    flightTime: "",
    boardingStartTime: "",
    boardingEndTime: "",
    baggageDropEndTime: "",
    checkedBaggage: "",
    seat: "",
    reservationCode: "",
    locator: "",
    aircraft: "",
    operatedBy: "",
    terminal: "",
    gate: "",
    section: "",
    sequence: "",
    passengers: [],
    baggage: {
      carryOnIncluded: false,
      carryOnText: "",
      checkedBaggage: "",
    },
    flightType: "nacional",
    routeType: "DIRETO",
  };
}
