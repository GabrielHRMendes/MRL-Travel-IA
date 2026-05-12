import { CheckinData } from "@/types/checkin";

export function getEmptyCheckinData(): CheckinData {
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
