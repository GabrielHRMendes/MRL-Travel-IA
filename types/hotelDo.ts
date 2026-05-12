export type HotelDoData = {
  destino: string;
  periodo: string;
  quantidade_passageiros: number;
  airline: string;
  airline_ida: string;
  data_ida: string;
  origem_ida: string;
  horario_saida_ida: string;
  destino_ida: string;
  horario_chegada_ida: string;
  tipo_voo_ida: string;
  airline_volta: string;
  data_volta: string;
  origem_volta: string;
  horario_saida_volta: string;
  destino_volta: string;
  horario_chegada_volta: string;
  tipo_voo_volta: string;
  hotel: string;
  alimentacao: string;
  quarto: string;
  translado_incluso: boolean;
  valor_total: string;
  parcelas: number;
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
    airline: "",
    airline_ida: "",
    data_ida: "",
    origem_ida: "",
    horario_saida_ida: "",
    destino_ida: "",
    horario_chegada_ida: "",
    tipo_voo_ida: "",
    airline_volta: "",
    data_volta: "",
    origem_volta: "",
    horario_saida_volta: "",
    destino_volta: "",
    horario_chegada_volta: "",
    tipo_voo_volta: "",
    hotel: "",
    alimentacao: "",
    quarto: "",
    translado_incluso: false,
    valor_total: "",
    parcelas: 10,
  };
}
