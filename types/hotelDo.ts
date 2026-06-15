export type EditableHotelPrice = string | number | null;

export type HotelDoData = {
  destino: string;
  periodo: string;
  quantidade_passageiros: number;
  adultsCount: number;
  childrenCount: number;
  infantsCount: number;
  passengersTotal: number;
  passengersCount: number;
  passengersLabel: string;
  carryOnBags: string;
  personalItems: string;
  airline: string;
  mainAirline?: string;
  airline_ida: string;
  data_ida: string;
  origem_ida: string;
  horario_saida_ida: string;
  destino_ida: string;
  horario_chegada_ida: string;
  tipo_voo_ida: string;
  flightNumber_ida?: string;
  airline_volta: string;
  data_volta: string;
  origem_volta: string;
  horario_saida_volta: string;
  destino_volta: string;
  horario_chegada_volta: string;
  tipo_voo_volta: string;
  flightNumber_volta?: string;
  hotel: string;
  alimentacao: string;
  quarto: string;
  checkInDate?: string;
  checkOutDate?: string;
  checkInTime?: string;
  checkOutTime?: string;
  originCommercial?: string;
  destinationCommercial?: string;
  nights?: number;
  transferDetected?: boolean;
  translado_incluso: boolean;
  transferIncluded?: boolean;
  transferIncludedSource?: "manual" | "parser" | "default";
  transferDescription?: string;
  transferOutboundDate?: string;
  transferOutboundTime?: string;
  transferReturnDate?: string;
  transferReturnTime?: string;
  transferDescriptionCandidate?: string;
  transferOutboundDateCandidate?: string;
  transferOutboundTimeCandidate?: string;
  transferReturnDateCandidate?: string;
  transferReturnTimeCandidate?: string;
  valor_total: EditableHotelPrice;
  totalPrice?: EditableHotelPrice;
  parcelas: number;
  isEventQuote?: boolean;
  eventDistanceValue?: number | null;
  eventDistanceUnit?: "m" | "km";
  eventDistanceLabel?: string;
  outboundFlight?: {
    date?: string;
    origin?: string;
    originTime?: string;
    destination?: string;
    destinationTime?: string;
    stops?: string;
    airline?: string;
    flightNumber?: string;
  };
  returnFlight?: {
    date?: string;
    origin?: string;
    originTime?: string;
    destination?: string;
    destinationTime?: string;
    stops?: string;
    airline?: string;
    flightNumber?: string;
  };
  destination?: string;
  period?: string;
  passengers?: string;
  mealPlan?: string;
  room?: string;
};

export type HotelDoExtractionResponse = {
  success: boolean;
  warning: string | null;
  raw_text: string;
  rawText?: string;
  data: HotelDoData;
};

export function createEmptyHotelDoData(): HotelDoData {
  return {
    destino: "",
    periodo: "",
    quantidade_passageiros: 0,
    adultsCount: 0,
    childrenCount: 0,
    infantsCount: 0,
    passengersTotal: 0,
    passengersCount: 0,
    passengersLabel: "",
    carryOnBags: "",
    personalItems: "",
    airline: "",
    mainAirline: "",
    airline_ida: "",
    data_ida: "",
    origem_ida: "",
    horario_saida_ida: "",
    destino_ida: "",
    horario_chegada_ida: "",
    tipo_voo_ida: "",
    flightNumber_ida: "",
    airline_volta: "",
    data_volta: "",
    origem_volta: "",
    horario_saida_volta: "",
    destino_volta: "",
    horario_chegada_volta: "",
    tipo_voo_volta: "",
    flightNumber_volta: "",
    hotel: "",
    alimentacao: "",
    quarto: "",
    checkInDate: "",
    checkOutDate: "",
    checkInTime: "",
    checkOutTime: "",
    originCommercial: "",
    destinationCommercial: "",
    transferDetected: false,
    translado_incluso: false,
    transferIncluded: false,
    transferIncludedSource: "default",
    transferDescription: "",
    transferOutboundDate: "",
    transferOutboundTime: "",
    transferReturnDate: "",
    transferReturnTime: "",
    transferDescriptionCandidate: "",
    transferOutboundDateCandidate: "",
    transferOutboundTimeCandidate: "",
    transferReturnDateCandidate: "",
    transferReturnTimeCandidate: "",
    valor_total: "",
    parcelas: 10,
    isEventQuote: false,
    eventDistanceValue: null,
    eventDistanceUnit: "m",
    eventDistanceLabel: "",
  };
}
