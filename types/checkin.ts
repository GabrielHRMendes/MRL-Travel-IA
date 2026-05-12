export type FlightType = "nacional" | "internacional";

export type RouteType = "DIRETO" | "COM CONEXÃO";

export type CheckinData = {
  passengerName: string;
  airline: string;
  flightNumber: string;
  origin: string;
  destination: string;
  originAirport: string;
  destinationAirport: string;
  flightTime: string;
  boardingStartTime: string;
  boardingEndTime: string;
  baggageDropEndTime: string;
  seat: string;
  flightType: FlightType;
  routeType: RouteType;
};

export function createEmptyCheckinData(): CheckinData {
  return {
    passengerName: "",
    airline: "",
    flightNumber: "",
    origin: "",
    destination: "",
    originAirport: "",
    destinationAirport: "",
    flightTime: "",
    boardingStartTime: "",
    boardingEndTime: "",
    baggageDropEndTime: "",
    seat: "",
    flightType: "nacional",
    routeType: "DIRETO",
  };
}
