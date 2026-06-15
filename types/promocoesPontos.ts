export type PromotionTemplateMode = "standard" | "simple";
export type PromotionValidityType =
  | "single_date"
  | "date_range"
  | "until_date"
  | "";

export type PromotionPointsRule = {
  descricao: string;
  pontuacao: string;
};

export type PromotionPointsData = {
  programa: string;
  parceiro: string;
  pontuacaoMaxima: string;
  usarAte: boolean;
  regrasPontuacao: PromotionPointsRule[];
  cupomObrigatorio: boolean;
  cupom: string;
  validadeTipo: PromotionValidityType;
  dataInicio: string;
  dataFim: string;
  dataLimite: string;
  prazoCredito: string;
  observacoes: string[];
  link: string;

  pontuacaoClube: string;
  nomeClube: string;
  pontuacaoDemaisClientes: string;
  pontuacaoCategoriaEspecifica: string;
  categoriaEspecifica: string;

  validoVendidosEntreguesParceiro: boolean;
  formasPagamento: string;
  esvaziarCarrinho: boolean;
  gravarProcesso: boolean;
  conferirRegulamento: boolean;
  observacoesExtras: string;

  templateMode: PromotionTemplateMode;
};

export type PromotionPointsExtractedData = {
  programa?: string;
  parceiro?: string;
  pontuacao_principal?: string;
  pontuacao_maxima?: string;
  pontuacaoMaxima?: string;
  usar_ate?: boolean;
  usarAte?: boolean;
  regras_pontuacao?: PromotionPointsRule[];
  regrasPontuacao?: PromotionPointsRule[];
  pontuacao_secundaria?: Array<{
    pontuacao: string;
    publico: string;
  }>;
  cupom_obrigatorio?: boolean;
  cupomObrigatorio?: boolean;
  cupom?: string;
  validade_tipo?: PromotionValidityType;
  validadeTipo?: PromotionValidityType;
  data_inicio?: string;
  dataInicio?: string;
  data_fim?: string;
  dataFim?: string;
  data_limite?: string;
  dataLimite?: string;
  prazo_credito?: string;
  prazoCredito?: string;
  observacoes?: string[];
  link?: string;
  pontuacao_clube?: string;
  pontuacaoClube?: string;
  nome_clube?: string;
  nomeClube?: string;
  pontuacao_demais_clientes?: string;
  pontuacaoDemaisClientes?: string;
  pontuacao_categoria_especifica?: string;
  pontuacaoCategoriaEspecifica?: string;
  categoria_especifica?: string;
  categoriaEspecifica?: string;
  valido_vendidos_entregues_parceiro?: boolean;
  validoVendidosEntreguesParceiro?: boolean;
  formas_pagamento?: string;
  formasPagamento?: string;
  esvaziar_carrinho?: boolean;
  esvaziarCarrinho?: boolean;
  gravar_processo?: boolean;
  gravarProcesso?: boolean;
  conferir_regulamento?: boolean;
  conferirRegulamento?: boolean;
  observacoes_extras?: string;
  observacoesExtras?: string;
  template_mode?: PromotionTemplateMode;
  templateMode?: PromotionTemplateMode;
};

export function createEmptyPromotionPointsData(): PromotionPointsData {
  return {
    programa: "",
    parceiro: "",
    pontuacaoMaxima: "",
    usarAte: true,
    regrasPontuacao: [],
    cupomObrigatorio: false,
    cupom: "",
    validadeTipo: "",
    dataInicio: "",
    dataFim: "",
    dataLimite: "",
    prazoCredito: "",
    observacoes: [],
    link: "",
    pontuacaoClube: "",
    nomeClube: "",
    pontuacaoDemaisClientes: "",
    pontuacaoCategoriaEspecifica: "",
    categoriaEspecifica: "",
    validoVendidosEntreguesParceiro: false,
    formasPagamento: "",
    esvaziarCarrinho: true,
    gravarProcesso: true,
    conferirRegulamento: true,
    observacoesExtras: "",
    templateMode: "simple",
  };
}

export function mergePromotionPointsExtraction(
  current: PromotionPointsData,
  extracted: PromotionPointsExtractedData
): PromotionPointsData {
  return {
    ...current,
    programa: extracted.programa ?? current.programa,
    parceiro: extracted.parceiro ?? current.parceiro,
    pontuacaoMaxima:
      extracted.pontuacaoMaxima ??
      extracted.pontuacao_principal ??
      extracted.pontuacao_maxima ??
      current.pontuacaoMaxima,
    usarAte: extracted.usarAte ?? extracted.usar_ate ?? current.usarAte,
    regrasPontuacao:
      extracted.regrasPontuacao ??
      extracted.regras_pontuacao ??
      extracted.pontuacao_secundaria?.map((rule) => ({
        descricao: rule.publico,
        pontuacao: rule.pontuacao,
      })) ??
      current.regrasPontuacao,
    cupomObrigatorio:
      extracted.cupomObrigatorio ??
      extracted.cupom_obrigatorio ??
      current.cupomObrigatorio,
    cupom: extracted.cupom ?? current.cupom,
    validadeTipo:
      extracted.validadeTipo ??
      extracted.validade_tipo ??
      current.validadeTipo,
    dataInicio:
      extracted.dataInicio ?? extracted.data_inicio ?? current.dataInicio,
    dataFim: extracted.dataFim ?? extracted.data_fim ?? current.dataFim,
    dataLimite:
      extracted.dataLimite ?? extracted.data_limite ?? current.dataLimite,
    prazoCredito:
      extracted.prazoCredito ??
      extracted.prazo_credito ??
      current.prazoCredito,
    observacoes: extracted.observacoes ?? current.observacoes,
    link: extracted.link ?? current.link,
    pontuacaoClube:
      extracted.pontuacaoClube ??
      extracted.pontuacao_clube ??
      current.pontuacaoClube,
    nomeClube:
      extracted.nomeClube ?? extracted.nome_clube ?? current.nomeClube,
    pontuacaoDemaisClientes:
      extracted.pontuacaoDemaisClientes ??
      extracted.pontuacao_demais_clientes ??
      current.pontuacaoDemaisClientes,
    pontuacaoCategoriaEspecifica:
      extracted.pontuacaoCategoriaEspecifica ??
      extracted.pontuacao_categoria_especifica ??
      current.pontuacaoCategoriaEspecifica,
    categoriaEspecifica:
      extracted.categoriaEspecifica ??
      extracted.categoria_especifica ??
      current.categoriaEspecifica,
    validoVendidosEntreguesParceiro:
      extracted.validoVendidosEntreguesParceiro ??
      extracted.valido_vendidos_entregues_parceiro ??
      current.validoVendidosEntreguesParceiro,
    formasPagamento:
      extracted.formasPagamento ??
      extracted.formas_pagamento ??
      current.formasPagamento,
    esvaziarCarrinho:
      extracted.esvaziarCarrinho ??
      extracted.esvaziar_carrinho ??
      current.esvaziarCarrinho,
    gravarProcesso:
      extracted.gravarProcesso ??
      extracted.gravar_processo ??
      current.gravarProcesso,
    conferirRegulamento:
      extracted.conferirRegulamento ??
      extracted.conferir_regulamento ??
      current.conferirRegulamento,
    observacoesExtras:
      extracted.observacoesExtras ??
      extracted.observacoes_extras ??
      current.observacoesExtras,
    templateMode:
      extracted.templateMode ?? extracted.template_mode ?? current.templateMode,
  };
}
