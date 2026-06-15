from pydantic import BaseModel


class EmissoesVipData(BaseModel):
    companhia: str = ""
    origem: str = ""
    destino: str = ""
    cidade_destino: str = ""
    data_ida: str = ""
    data_volta: str = ""
    aeroporto_origem_ida: str = ""
    aeroporto_destino_ida: str = ""
    horario_ida_saida: str = ""
    horario_ida_chegada: str = ""
    tipo_ida: str = ""
    aeroporto_origem_volta: str = ""
    aeroporto_destino_volta: str = ""
    horario_volta_saida: str = ""
    horario_volta_chegada: str = ""
    tipo_volta: str = ""
    trip_type: str = ""
    milhas: int = 0
    taxa: float = 0
    cpm: float = 0
