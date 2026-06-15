"use client";

import { Plus, Trash2 } from "lucide-react";
import {
  PromotionPointsData,
  PromotionPointsRule,
  PromotionTemplateMode,
  PromotionValidityType,
} from "@/types/promocoesPontos";

interface PromocoesPontosFormProps {
  data: PromotionPointsData;
  onChange: (data: PromotionPointsData) => void;
}

const inputClass =
  "w-full rounded-xl border border-[#324156] bg-[#111C2E] px-3 py-2.5 text-sm text-slate-100 placeholder:text-[#7F91A8] transition-all duration-200 focus:border-[#38BDF8] focus:outline-none focus:ring-2 focus:ring-[#38BDF8]/25";
const labelClass = "mb-1 block text-xs font-semibold text-[#C7D2E1]";
const checkboxClass =
  "h-4 w-4 rounded border-[#324156] bg-[#111C2E] text-[#38BDF8] focus:ring-[#38BDF8]/25";
const sectionClass =
  "space-y-4 rounded-2xl border border-[#314158] bg-[#172338] p-5 shadow-[0_12px_35px_rgba(0,0,0,0.22)]";

export default function PromocoesPontosForm({
  data,
  onChange,
}: PromocoesPontosFormProps) {
  const update = <K extends keyof PromotionPointsData>(
    key: K,
    value: PromotionPointsData[K]
  ) => onChange({ ...data, [key]: value });

  const updateDataFim = (value: string) => {
    onChange({ ...data, dataFim: value, dataLimite: value });
  };

  const updateRule = (
    index: number,
    key: keyof PromotionPointsRule,
    value: string
  ) => {
    const nextRules = data.regrasPontuacao.map((rule, ruleIndex) =>
      ruleIndex === index ? { ...rule, [key]: value } : rule
    );
    update("regrasPontuacao", nextRules);
  };

  const addRule = () => {
    update("regrasPontuacao", [
      ...data.regrasPontuacao,
      { descricao: "", pontuacao: "" },
    ]);
  };

  const removeRule = (index: number) => {
    update(
      "regrasPontuacao",
      data.regrasPontuacao.filter((_, ruleIndex) => ruleIndex !== index)
    );
  };

  const updateObservations = (value: string) => {
    update(
      "observacoes",
      value
        .split(/\n+/)
        .map((line) => line.trim())
        .filter(Boolean)
    );
  };

  return (
    <div className="animate-fade-in space-y-5">
      <div className="mb-2 flex items-center gap-2">
        <div className="rounded-lg bg-[#38BDF8]/10 p-1.5">
          <svg
            className="h-4 w-4 text-[#38BDF8]"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
            />
          </svg>
        </div>
        <h3 className="text-base font-bold text-slate-100">
          Dados da promoção
        </h3>
      </div>

      <section className={sectionClass}>
        <h4 className="text-sm font-bold text-[#38BDF8]">Dados principais</h4>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className={labelClass}>Programa *</label>
            <input
              className={inputClass}
              onChange={(event) => update("programa", event.target.value)}
              placeholder="Livelo, Esfera, Smiles..."
              type="text"
              value={data.programa}
            />
          </div>
          <div>
            <label className={labelClass}>Parceiro / empresa *</label>
            <input
              className={inputClass}
              onChange={(event) => update("parceiro", event.target.value)}
              placeholder="Natura, Casas Bahia, Magalu..."
              type="text"
              value={data.parceiro}
            />
          </div>
          <div>
            <label className={labelClass}>Pontuação principal por real *</label>
            <input
              className={inputClass}
              onChange={(event) => update("pontuacaoMaxima", event.target.value)}
              placeholder="Ex: 15"
              type="text"
              value={data.pontuacaoMaxima}
            />
          </div>
          <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#324156] bg-[#111C2E] px-4 py-3 text-sm font-medium text-[#C7D2E1]">
            <input
              checked={data.usarAte}
              className={checkboxClass}
              onChange={(event) => update("usarAte", event.target.checked)}
              type="checkbox"
            />
            Usar expressão “até”
          </label>
          <div className="sm:col-span-2">
            <label className={labelClass}>Tipo de validade</label>
            <select
              className={inputClass}
              onChange={(event) =>
                update("validadeTipo", event.target.value as PromotionValidityType)
              }
              value={data.validadeTipo}
            >
              <option value="">Não identificado</option>
              <option value="single_date">Data única</option>
              <option value="date_range">Intervalo de datas</option>
              <option value="until_date">Até uma data</option>
            </select>
          </div>
          <div>
            <label className={labelClass}>Data início</label>
            <input
              className={inputClass}
              onChange={(event) => update("dataInicio", event.target.value)}
              placeholder="DD/MM/AAAA"
              type="text"
              value={data.dataInicio}
            />
          </div>
          <div>
            <label className={labelClass}>Data fim</label>
            <input
              className={inputClass}
              onChange={(event) => updateDataFim(event.target.value)}
              placeholder="DD/MM/AAAA"
              type="text"
              value={data.dataFim || data.dataLimite}
            />
          </div>
          <div className="sm:col-span-2">
            <label className={labelClass}>Link promocional</label>
            <input
              className={inputClass}
              onChange={(event) => update("link", event.target.value)}
              placeholder="https://..."
              type="url"
              value={data.link}
            />
          </div>
        </div>
      </section>

      <section className={sectionClass}>
        <div className="flex items-center justify-between gap-3">
          <h4 className="text-sm font-bold text-[#38BDF8]">
            Regras de pontuação secundárias
          </h4>
          <button
            className="inline-flex items-center gap-2 rounded-xl border border-[#2EA7F0] bg-[#123A68] px-3 py-2 text-xs font-bold text-white transition-colors hover:bg-[#0EA5E9]"
            onClick={addRule}
            type="button"
          >
            <Plus className="h-4 w-4" />
            Adicionar
          </button>
        </div>

        <div className="space-y-3">
          {data.regrasPontuacao.length === 0 ? (
            <p className="rounded-xl border border-dashed border-[#35506D] bg-[#111C2E] px-4 py-3 text-sm text-[#93A4B8]">
              Nenhuma regra secundária adicionada.
            </p>
          ) : (
            data.regrasPontuacao.map((rule, index) => (
              <div
                className="grid grid-cols-1 gap-3 rounded-xl border border-[#324156] bg-[#111C2E] p-3 sm:grid-cols-[1fr_160px_44px]"
                key={`${rule.descricao}-${index}`}
              >
                <div>
                  <label className={labelClass}>Descrição</label>
                  <input
                    className={inputClass}
                    onChange={(event) =>
                      updateRule(index, "descricao", event.target.value)
                    }
                    placeholder="Primeira compra, demais clientes..."
                    type="text"
                    value={rule.descricao}
                  />
                </div>
                <div>
                  <label className={labelClass}>Pontos/R$</label>
                  <input
                    className={inputClass}
                    onChange={(event) =>
                      updateRule(index, "pontuacao", event.target.value)
                    }
                    placeholder="15"
                    type="text"
                    value={rule.pontuacao}
                  />
                </div>
                <button
                  aria-label="Remover regra"
                  className="mt-5 inline-flex h-11 items-center justify-center rounded-xl border border-rose-400/30 bg-rose-500/10 text-rose-200 transition-colors hover:bg-rose-500/20"
                  onClick={() => removeRule(index)}
                  type="button"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className={labelClass}>Pontuação para assinantes de clube</label>
            <input
              className={inputClass}
              onChange={(event) => update("pontuacaoClube", event.target.value)}
              placeholder="Ex: 7"
              type="text"
              value={data.pontuacaoClube}
            />
          </div>
          <div>
            <label className={labelClass}>Nome do clube premium</label>
            <input
              className={inputClass}
              onChange={(event) => update("nomeClube", event.target.value)}
              placeholder="Clube Livelo"
              type="text"
              value={data.nomeClube}
            />
          </div>
          <div>
            <label className={labelClass}>Pontuação para demais clientes</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("pontuacaoDemaisClientes", event.target.value)
              }
              placeholder="Ex: 4"
              type="text"
              value={data.pontuacaoDemaisClientes}
            />
          </div>
          <div>
            <label className={labelClass}>Pontuação por categoria</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("pontuacaoCategoriaEspecifica", event.target.value)
              }
              placeholder="Ex: 1"
              type="text"
              value={data.pontuacaoCategoriaEspecifica}
            />
          </div>
          <div className="sm:col-span-2">
            <label className={labelClass}>Categoria específica</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("categoriaEspecifica", event.target.value)
              }
              placeholder="Marketplace, gift card..."
              type="text"
              value={data.categoriaEspecifica}
            />
          </div>
        </div>
      </section>

      <section className={sectionClass}>
        <h4 className="text-sm font-bold text-[#38BDF8]">Cupom</h4>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#324156] bg-[#111C2E] px-4 py-3 text-sm font-medium text-[#C7D2E1]">
            <input
              checked={data.cupomObrigatorio}
              className={checkboxClass}
              onChange={(event) =>
                update("cupomObrigatorio", event.target.checked)
              }
              type="checkbox"
            />
            Cupom obrigatório?
          </label>
          <div>
            <label className={labelClass}>Código do cupom</label>
            <input
              className={inputClass}
              onChange={(event) => update("cupom", event.target.value.toUpperCase())}
              placeholder="LIVELO"
              type="text"
              value={data.cupom}
            />
          </div>
        </div>
      </section>

      <section className={sectionClass}>
        <h4 className="text-sm font-bold text-[#38BDF8]">Regras importantes</h4>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#324156] bg-[#111C2E] px-4 py-3 text-sm font-medium text-[#C7D2E1]">
            <input
              checked={data.validoVendidosEntreguesParceiro}
              className={checkboxClass}
              onChange={(event) =>
                update("validoVendidosEntreguesParceiro", event.target.checked)
              }
              type="checkbox"
            />
            Apenas vendidos e entregues pela loja
          </label>
          <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#324156] bg-[#111C2E] px-4 py-3 text-sm font-medium text-[#C7D2E1]">
            <input
              checked={data.esvaziarCarrinho}
              className={checkboxClass}
              onChange={(event) => update("esvaziarCarrinho", event.target.checked)}
              type="checkbox"
            />
            Esvaziar carrinho antes da compra
          </label>
          <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#324156] bg-[#111C2E] px-4 py-3 text-sm font-medium text-[#C7D2E1]">
            <input
              checked={data.gravarProcesso}
              className={checkboxClass}
              onChange={(event) => update("gravarProcesso", event.target.checked)}
              type="checkbox"
            />
            Gravar o processo da compra
          </label>
          <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#324156] bg-[#111C2E] px-4 py-3 text-sm font-medium text-[#C7D2E1]">
            <input
              checked={data.conferirRegulamento}
              className={checkboxClass}
              onChange={(event) =>
                update("conferirRegulamento", event.target.checked)
              }
              type="checkbox"
            />
            Conferir regulamento
          </label>
          <div className="sm:col-span-2">
            <label className={labelClass}>Prazo de crédito</label>
            <input
              className={inputClass}
              onChange={(event) => update("prazoCredito", event.target.value)}
              placeholder="Até 30 dias corridos da entrega do produto"
              type="text"
              value={data.prazoCredito}
            />
          </div>
          <div className="sm:col-span-2">
            <label className={labelClass}>Formas de pagamento aceitas</label>
            <input
              className={inputClass}
              onChange={(event) => update("formasPagamento", event.target.value)}
              placeholder="Ex: cartão, Pix, boleto"
              type="text"
              value={data.formasPagamento}
            />
          </div>
          <div className="sm:col-span-2">
            <label className={labelClass}>Observações adicionais</label>
            <textarea
              className={`${inputClass} resize-none`}
              onChange={(event) => updateObservations(event.target.value)}
              placeholder="Uma observação por linha"
              rows={4}
              value={data.observacoes.join("\n")}
            />
          </div>
          <div className="sm:col-span-2">
            <label className={labelClass}>Notas livres do texto final</label>
            <textarea
              className={`${inputClass} resize-none`}
              onChange={(event) => update("observacoesExtras", event.target.value)}
              rows={3}
              value={data.observacoesExtras}
            />
          </div>
        </div>
      </section>

      <section className={sectionClass}>
        <h4 className="text-sm font-bold text-[#38BDF8]">Modelo textual</h4>
        <select
          className={inputClass}
          onChange={(event) =>
            update("templateMode", event.target.value as PromotionTemplateMode)
          }
          value={data.templateMode}
        >
          <option value="standard">Modelo padrão completo</option>
          <option value="simple">Modelo adaptado para promoção simples</option>
        </select>
      </section>

      <p className="text-center text-xs text-slate-400">* Campos obrigatórios</p>
    </div>
  );
}
