export type AirlineMilesMode = "LATAM" | "AZUL" | "SMILES_GOL";

export type AirlineMilesSelection = AirlineMilesMode | "AUTO";

export type EmissoesVipData = {
  companhia: AirlineMilesMode | "";
  origem: string;
  destino: string;
  cidadeDestino: string;

  dataIda: string;
  dataVolta: string;

  aeroportoOrigemIda: string;
  aeroportoDestinoIda: string;
  horarioIdaSaida: string;
  horarioIdaChegada: string;
  tipoIda: string;

  aeroportoOrigemVolta: string;
  aeroportoDestinoVolta: string;
  horarioVoltaSaida: string;
  horarioVoltaChegada: string;
  tipoVolta: string;
  tripType: "one_way" | "round_trip" | "";

  milhas: number;
  taxa: number;

  cpm: number;
  lucroPercentual: number;
  divisorMaquininha: number;
  adicionalAzulValor: number;

  aplicarAdicionalAzul: boolean;
  parcelamentoPermitido: boolean;
};

export type EmissoesVipCalculations = {
  custoMilhas: number;
  subtotal: number;
  valorComLucro: number;
  valorComMaquininha: number;
  adicionalAzulAplicado: number;
  valorFinal: number;
  valorParcela: number | null;
  diasAteIda: number | null;
};

export type EmissoesVipExtractedData = {
  companhia?: AirlineMilesMode | "";
  origem?: string;
  destino?: string;
  cidade_destino?: string;
  cidadeDestino?: string;
  data_ida?: string;
  dataIda?: string;
  data_volta?: string;
  dataVolta?: string;
  aeroporto_origem_ida?: string;
  aeroportoOrigemIda?: string;
  aeroporto_destino_ida?: string;
  aeroportoDestinoIda?: string;
  horario_ida_saida?: string;
  horarioIdaSaida?: string;
  horario_ida_chegada?: string;
  horarioIdaChegada?: string;
  tipo_ida?: string;
  tipoIda?: string;
  aeroporto_origem_volta?: string;
  aeroportoOrigemVolta?: string;
  aeroporto_destino_volta?: string;
  aeroportoDestinoVolta?: string;
  horario_volta_saida?: string;
  horarioVoltaSaida?: string;
  horario_volta_chegada?: string;
  horarioVoltaChegada?: string;
  tipo_volta?: string;
  tipoVolta?: string;
  trip_type?: "one_way" | "round_trip" | "";
  tripType?: "one_way" | "round_trip" | "";
  milhas?: number;
  taxa?: number;
  cpm?: number;
};

export const AIRLINE_LABELS: Record<AirlineMilesMode, string> = {
  LATAM: "LATAM",
  AZUL: "AZUL",
  SMILES_GOL: "SMILES / GOL",
};

export const DEFAULT_CPM_BY_AIRLINE: Record<AirlineMilesMode, number> = {
  LATAM: 27,
  AZUL: 16,
  SMILES_GOL: 17,
};

export function createEmptyEmissoesVipData(): EmissoesVipData {
  return {
    companhia: "",
    origem: "",
    destino: "",
    cidadeDestino: "",
    dataIda: "",
    dataVolta: "",
    aeroportoOrigemIda: "",
    aeroportoDestinoIda: "",
    horarioIdaSaida: "",
    horarioIdaChegada: "",
    tipoIda: "",
    aeroportoOrigemVolta: "",
    aeroportoDestinoVolta: "",
    horarioVoltaSaida: "",
    horarioVoltaChegada: "",
    tipoVolta: "",
    tripType: "",
    milhas: 0,
    taxa: 0,
    cpm: 0,
    lucroPercentual: 12,
    divisorMaquininha: 0.8952,
    adicionalAzulValor: 120,
    aplicarAdicionalAzul: false,
    parcelamentoPermitido: false,
  };
}

export function isAirlineMilesMode(value: string): value is AirlineMilesMode {
  return value === "LATAM" || value === "AZUL" || value === "SMILES_GOL";
}

export function mergeEmissoesVipExtraction(
  current: EmissoesVipData,
  extracted: EmissoesVipExtractedData
): EmissoesVipData {
  const companhia =
    extracted.companhia && isAirlineMilesMode(extracted.companhia)
      ? extracted.companhia
      : current.companhia;

  return {
    ...current,
    companhia,
    origem: extracted.origem ?? current.origem,
    destino: extracted.destino ?? current.destino,
    cidadeDestino:
      extracted.cidadeDestino ??
      extracted.cidade_destino ??
      current.cidadeDestino,
    dataIda: extracted.dataIda ?? extracted.data_ida ?? current.dataIda,
    dataVolta:
      extracted.dataVolta ?? extracted.data_volta ?? current.dataVolta,
    aeroportoOrigemIda:
      extracted.aeroportoOrigemIda ??
      extracted.aeroporto_origem_ida ??
      current.aeroportoOrigemIda,
    aeroportoDestinoIda:
      extracted.aeroportoDestinoIda ??
      extracted.aeroporto_destino_ida ??
      current.aeroportoDestinoIda,
    horarioIdaSaida:
      extracted.horarioIdaSaida ??
      extracted.horario_ida_saida ??
      current.horarioIdaSaida,
    horarioIdaChegada:
      extracted.horarioIdaChegada ??
      extracted.horario_ida_chegada ??
      current.horarioIdaChegada,
    tipoIda: extracted.tipoIda ?? extracted.tipo_ida ?? current.tipoIda,
    aeroportoOrigemVolta:
      extracted.aeroportoOrigemVolta ??
      extracted.aeroporto_origem_volta ??
      current.aeroportoOrigemVolta,
    aeroportoDestinoVolta:
      extracted.aeroportoDestinoVolta ??
      extracted.aeroporto_destino_volta ??
      current.aeroportoDestinoVolta,
    horarioVoltaSaida:
      extracted.horarioVoltaSaida ??
      extracted.horario_volta_saida ??
      current.horarioVoltaSaida,
    horarioVoltaChegada:
      extracted.horarioVoltaChegada ??
      extracted.horario_volta_chegada ??
      current.horarioVoltaChegada,
    tipoVolta:
      extracted.tipoVolta ?? extracted.tipo_volta ?? current.tipoVolta,
    tripType:
      extracted.tripType ?? extracted.trip_type ?? current.tripType,
    milhas:
      typeof extracted.milhas === "number" ? extracted.milhas : current.milhas,
    taxa: typeof extracted.taxa === "number" ? extracted.taxa : current.taxa,
    cpm: typeof extracted.cpm === "number" ? extracted.cpm : current.cpm,
  };
}
