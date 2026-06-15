import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import HotelSummary from "../components/proposal/HotelSummary";
import { formatEventDistanceLabel } from "./hotelDoEvent";
import { mapHotelDoToVisualProposal } from "./proposal/proposalMapper";
import { generateCompactProposalText } from "./templates/compactProposalText";
import { generateHotelDoMessage } from "./templates/hotelDoTemplate";
import { createEmptyHotelDoData, type HotelDoData } from "../types/hotelDo";

function hotelDo(overrides: Partial<HotelDoData>) {
  return {
    ...createEmptyHotelDoData(),
    hotel: "Hotel Central",
    quarto: "Standard",
    alimentacao: "Cafe da manha",
    valor_total: 2700,
    quantidade_passageiros: 2,
    adultsCount: 2,
    passengersTotal: 2,
    passengersLabel: "2 adultos",
    passengers: "2 adultos",
    ...overrides,
  };
}

test("formata evento HOTEL DO em metros e inclui na proposta visual", () => {
  const data = hotelDo({
    isEventQuote: true,
    eventDistanceValue: 500,
    eventDistanceUnit: "m",
  });
  const visual = mapHotelDoToVisualProposal(data);
  const markup = renderToStaticMarkup(<HotelSummary hotel={visual.hotel!} />);
  const compactText = generateCompactProposalText(visual);

  assert.equal(formatEventDistanceLabel(data), "500 metros");
  assert.equal(visual.hotel?.eventDistanceLabel, "500 metros");
  assert.match(markup, /Distância até o evento:/);
  assert.match(markup, /500 metros/);
  assert.match(compactText, /Distância até o evento: 500 metros/);
});

test("formata evento HOTEL DO decimal em km no texto comercial", () => {
  const data = hotelDo({
    isEventQuote: true,
    eventDistanceValue: 2.5,
    eventDistanceUnit: "km",
  });

  assert.equal(formatEventDistanceLabel(data), "2,5 km");
  assert.match(generateHotelDoMessage(data), /Distância até o evento:\* 2,5 km/);
});

test("nao exibe distancia nem converte passageiros em moeda sem evento", () => {
  const data = hotelDo({
    isEventQuote: false,
    eventDistanceValue: 500,
    eventDistanceUnit: "m",
  });
  const visual = mapHotelDoToVisualProposal(data);
  const markup = renderToStaticMarkup(<HotelSummary hotel={visual.hotel!} />);
  const compactText = generateCompactProposalText(visual);

  assert.equal(formatEventDistanceLabel(data), "");
  assert.equal(visual.passengers, "2 adultos");
  assert.doesNotMatch(markup, /Distância até o evento:/);
  assert.doesNotMatch(compactText, /Distância até o evento:/);
  assert.doesNotMatch(compactText, /R\$ 2,00/);
});

test("hotel do calcula valor por pessoa com crianca pagante", () => {
  const data = hotelDo({
    valor_total: 4928.56,
    quantidade_passageiros: 3,
    adultsCount: 2,
    childrenCount: 1,
    passengersTotal: 3,
    passengersLabel: "2 adultos e 1 crian\u00e7a",
    passengers: "2 adultos e 1 crian\u00e7a",
  });
  const visual = mapHotelDoToVisualProposal(data);
  const compactText = generateCompactProposalText(visual);

  assert.equal(visual.price.payingPassengers, 3);
  assert.ok(
    Math.abs((visual.price.pricePerPerson || 0) - 1642.8533333333332) < 0.0001
  );
  assert.match(compactText, /Valor por pessoa: R\$/);
  assert.match(compactText, /1\.642,85/);
  assert.match(compactText, /Base: 3 pagantes/);
});
