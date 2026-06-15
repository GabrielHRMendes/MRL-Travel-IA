export type IddasAirline = "LATAM" | "GOL" | "Azul" | "American Airlines";

export type IddasBuscarPayload = {
  url: string;
  company?: string;
};

export type IddasPassenger = {
  name: string;
  birthDate?: string;
  cpf?: string;
  phone?: string;
  email?: string;
  type?: "adult" | "child" | "infant";
  nome?: string;
  eticket?: string;
};

export type IddasFlight = {
  direction: "ida" | "volta" | "";
  airline: string;
  flightNumber: string;
  origin: string;
  originCity: string;
  destination: string;
  destinationCity: string;
  departureDate: string;
  departureTime: string;
  arrivalDate: string;
  arrivalTime: string;
  stops: string;
  locator: string;
  data?: string;
  origem?: string;
  origemNome?: string;
  destino?: string;
  destinoNome?: string;
  saida?: string;
  chegada?: string;
  voo?: string;
  trechos?: number;
};

export type IddasHotel = {
  name: string;
  checkIn: string;
  checkOut: string;
  address?: string;
  locator?: string;
  room?: string;
  mealPlan?: string;
};

export type IddasReservation = {
  title: string;
  company: string;
  sourceUrl: string;
  mainPassengerName: string;
  passengers: IddasPassenger[];
  passengersCount: number;
  passengersLabel: string;
  adultsCount: number;
  childrenCount: number;
  infantsCount: number;
  flights: IddasFlight[];
  hotels: IddasHotel[];
  cars: unknown[];
  paidValue: number;
  airlineValue: number;
};

export type IddasResult = {
  status: "success" | "partial";
  source: "iddas_html";
  reservation: IddasReservation;
  debug?: IddasDebug;
};

export type IddasHistoryEntry = {
  id: string;
  timestamp: string;
  title: string;
  company: string;
  sourceUrl: string;
  passenger: string;
  route: string;
  result: IddasResult;
};

export type IddasDebug = {
  urlValidated?: boolean;
  fetchMethod?: "requests" | "playwright" | "fixture";
  httpStatus?: number | null;
  htmlFetched?: boolean;
  usedPlaywright?: boolean;
  title?: string;
  visibleTextPreview?: string;
  sectionsFound?: string[];
  blocksFound?: {
    passenger_block?: boolean;
    flight_blocks?: number;
    hotel_blocks?: number;
  };
  missingFields?: string[];
  flightParsing?: {
    transportSectionFound?: boolean;
    rawFlightSectionTextLength?: number;
    flightLabelsFound?: string[];
    flightCardsFound?: number;
    flightCandidatesFound?: number;
    flightsExtractedCount?: number;
    extractedDirections?: string[];
    possibleMissingOutbound?: boolean;
    possibleMissingReturn?: boolean;
    discardedFlightCandidates?: unknown[];
  };
  passengerParsing?: {
    passengerBlockFound?: boolean;
    passengersExpectedCount?: number;
    passengerCardsFound?: number;
    passengerRegexMatches?: number;
    passengersExtractedCount?: number;
    passengerEmailMissingCount?: number;
    fallbackMainPassengerUsed?: boolean;
    passengersCountMismatch?: boolean;
  };
  hotelParsing?: {
    hotelSectionPresent?: boolean;
    hotelBlocksFound?: number;
    hotelsMissingIsCritical?: boolean;
  };
  validation?: {
    hasEnoughData?: boolean;
    validationReason?: string;
    nonCriticalMissingFields?: string[];
    criticalMissingFields?: string[];
  };
  errors?: string[];
};

export type IddasBuscarResponse = {
  success: boolean;
  data?: IddasResult;
  warning?: string | null;
  error?: string;
};
