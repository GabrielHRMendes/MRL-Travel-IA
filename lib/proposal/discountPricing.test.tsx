import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import PriceSection from "../../components/proposal/PriceSection";
import { createEmptyBudgetData, type BudgetData } from "../../types/budget";
import { generateCompactProposalText } from "../templates/compactProposalText";
import { mapBudgetToVisualProposal } from "./proposalMapper";

function proposal(overrides: Partial<BudgetData>) {
  const formData = {
    ...createEmptyBudgetData("ORÇAMENTO"),
    totalPrice: "R$ 6.809,55",
    ...overrides,
  };

  return mapBudgetToVisualProposal(formData);
}

function renderedPrice(overrides: Partial<BudgetData>) {
  return renderToStaticMarkup(
    <PriceSection price={proposal(overrides).price} />
  );
}

test("renderiza De e Por quando cupom possui desconto valido", () => {
  const data = proposal({
    usedDiscountCoupon: true,
    couponCode: "OFERTA10",
    dePrice: 7475.48,
    porPrice: 6809.55,
    adultsCount: 2,
    passengersCount: 2,
    passengersLabel: "2 adultos",
  });
  const markup = renderToStaticMarkup(<PriceSection price={data.price} />);
  const text = generateCompactProposalText(data);

  assert.equal(data.price.dePrice, 7475.48);
  assert.equal(data.price.porPrice, 6809.55);
  assert.equal(data.price.usedDiscountCoupon, true);
  assert.match(markup, /De:/);
  assert.match(markup, /7\.475,48/);
  assert.match(markup, /Por:/);
  assert.match(markup, /6\.809,55/);
  assert.match(markup, /Valor por pessoa/);
  assert.match(markup, /3\.404,78/);
  assert.match(markup, /Base: 2 pagantes/);
  assert.match(text, /De: R\$/);
  assert.match(text, /7\.475,48/);
  assert.match(text, /Por: R\$/);
  assert.match(text, /6\.809,55/);
  assert.match(text, /Valor por pessoa: R\$/);
  assert.match(text, /3\.404,78/);
});

test("renderiza De e Por quando alias usedCouponDiscount esta marcado", () => {
  const data = proposal({
    usedCouponDiscount: true,
    dePrice: 7475.48,
    porPrice: 6809.55,
  });
  const markup = renderToStaticMarkup(<PriceSection price={data.price} />);

  assert.equal(data.price.usedDiscountCoupon, true);
  assert.match(markup, /De:/);
  assert.match(markup, /7\.475,48/);
  assert.match(markup, /Por:/);
  assert.match(markup, /6\.809,55/);
});

test("nao renderiza bloco De quando cupom nao foi usado", () => {
  const markup = renderedPrice({
    usedDiscountCoupon: false,
    dePrice: 7475.48,
    porPrice: 6809.55,
  });

  assert.doesNotMatch(markup, /De:/);
  assert.match(markup, /VALOR TOTAL/);
  assert.match(markup, /6\.809,55/);
});

test("nao renderiza bloco De quando valor original nao existe", () => {
  const markup = renderedPrice({
    usedDiscountCoupon: true,
    porPrice: 6809.55,
  });

  assert.doesNotMatch(markup, /De:/);
  assert.match(markup, /6\.809,55/);
});

test("nao trata valor original igual ou menor como desconto visual", () => {
  for (const dePrice of [6809.55, 6500]) {
    const markup = renderedPrice({
      usedDiscountCoupon: true,
      dePrice,
      porPrice: 6809.55,
    });

    assert.doesNotMatch(markup, /De:/);
  }
});

test("mantem proposta antiga sem desconto exibindo apenas valor total", () => {
  const data = proposal({
    totalPrice: "R$ 2.000,00",
    porPrice: "",
    dePrice: "",
    usedDiscountCoupon: false,
  });
  const markup = renderToStaticMarkup(<PriceSection price={data.price} />);
  const text = generateCompactProposalText(data);

  assert.doesNotMatch(markup, /De:/);
  assert.match(markup, /2\.000,00/);
  assert.match(text, /Valor total: R\$/);
  assert.match(text, /2\.000,00/);
});

test("renderiza observacao de bebe nao pagante no valor por pessoa", () => {
  const data = proposal({
    totalPrice: "R$ 6.000,00",
    adultsCount: 2,
    childrenCount: 1,
    infantsCount: 1,
    passengersCount: 4,
    passengersLabel: "2 adultos, 1 crian\u00e7a e 1 beb\u00ea",
  });
  const markup = renderToStaticMarkup(<PriceSection price={data.price} />);
  const text = generateCompactProposalText(data);

  assert.equal(data.price.payingPassengers, 3);
  assert.equal(data.price.nonPayingInfants, 1);
  assert.match(markup, /2\.000,00/);
  assert.match(markup, /beb\u00ea n\u00e3o pagante/);
  assert.match(text, /beb\u00ea n\u00e3o pagante/);
});
