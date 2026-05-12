from pydantic import BaseModel


class HotelDoData(BaseModel):
    destino: str = ""
    periodo: str = ""
    quantidade_passageiros: int = 0
    airline: str = ""
    airline_ida: str = ""
    data_ida: str = ""
    origem_ida: str = ""
    horario_saida_ida: str = ""
    destino_ida: str = ""
    horario_chegada_ida: str = ""
    tipo_voo_ida: str = ""
    airline_volta: str = ""
    data_volta: str = ""
    origem_volta: str = ""
    horario_saida_volta: str = ""
    destino_volta: str = ""
    horario_chegada_volta: str = ""
    tipo_voo_volta: str = ""
    hotel: str = ""
    alimentacao: str = ""
    quarto: str = ""
    translado_incluso: bool = False
    valor_total: str = ""
    parcelas: int = 10
