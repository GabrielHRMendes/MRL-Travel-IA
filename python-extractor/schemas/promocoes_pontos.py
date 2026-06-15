from typing import List

from pydantic import BaseModel, Field


class RegraPontuacao(BaseModel):
    descricao: str = ""
    pontuacao: str = ""


class PontuacaoSecundaria(BaseModel):
    pontuacao: str = ""
    publico: str = ""


class PromocoesPontosData(BaseModel):
    programa: str = ""
    parceiro: str = ""
    pontuacao_maxima: str = ""
    pontuacao_principal: str = ""
    usar_ate: bool = True
    regras_pontuacao: List[RegraPontuacao] = Field(default_factory=list)
    pontuacao_secundaria: List[PontuacaoSecundaria] = Field(default_factory=list)
    cupom_obrigatorio: bool = False
    cupom: str = ""
    validade_tipo: str = ""
    data_inicio: str = ""
    data_fim: str = ""
    data_limite: str = ""
    prazo_credito: str = ""
    observacoes: List[str] = Field(default_factory=list)
    link: str = ""
    pontuacao_clube: str = ""
    nome_clube: str = ""
    pontuacao_demais_clientes: str = ""
    pontuacao_categoria_especifica: str = ""
    categoria_especifica: str = ""
    valido_vendidos_entregues_parceiro: bool = False
    formas_pagamento: str = ""
    esvaziar_carrinho: bool = True
    gravar_processo: bool = True
    conferir_regulamento: bool = True
    observacoes_extras: str = ""
    template_mode: str = "simple"
