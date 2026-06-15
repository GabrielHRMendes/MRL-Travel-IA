import assert from "node:assert/strict";
import test from "node:test";
import {
  calculatePerPersonPrice,
  selectBudgetTotalForPerPerson,
  selectHotelDoTotalForPerPerson,
} from "./perPersonPricing";

function display(value: string) {
  return value.replace(/\u00a0/g, " ");
}

test("calcula valor por pessoa para dois adultos", () => {
  const result = calculatePerPersonPrice({
    totalPrice: 6000,
    adultsCount: 2,
    childrenCount: 0,
    infantsCount: 0,
  });

  assert.equal(result.payingPassengers, 2);
  assert.equal(result.pricePerPerson, 3000);
  assert.equal(display(result.pricePerPersonLabel), "R$ 3.000,00");
});

test("criancas entram como pagantes", () => {
  const result = calculatePerPersonPrice({
    totalPrice: 6000,
    adultsCount: 2,
    childrenCount: 1,
    infantsCount: 0,
  });

  assert.equal(result.payingPassengers, 3);
  assert.equal(result.pricePerPerson, 2000);
  assert.equal(
    result.passengerBreakdownLabel,
    "Valor dividido entre 2 adultos e 1 crian\u00e7a"
  );
});

test("bebes nao entram no calculo", () => {
  const result = calculatePerPersonPrice({
    totalPrice: 6000,
    adultsCount: 2,
    childrenCount: 1,
    infantsCount: 1,
  });

  assert.equal(result.payingPassengers, 3);
  assert.equal(result.nonPayingInfants, 1);
  assert.equal(result.pricePerPerson, 2000);
  assert.match(result.passengerBreakdownLabel, /beb\u00ea n\u00e3o pagante/);
});

test("formata centavos com arredondamento padrao", () => {
  const result = calculatePerPersonPrice({
    totalPrice: 6809.55,
    adultsCount: 2,
  });

  assert.equal(result.pricePerPerson, 3404.775);
  assert.equal(display(result.pricePerPersonLabel), "R$ 3.404,78");
});

test("nao divide por zero quando so ha bebe", () => {
  const result = calculatePerPersonPrice({
    totalPrice: 6000,
    adultsCount: 0,
    childrenCount: 0,
    infantsCount: 1,
  });

  assert.equal(result.payingPassengers, 0);
  assert.equal(result.pricePerPerson, null);
  assert.ok(result.warning);
});

test("azul usa valor Por para calculo por pessoa", () => {
  const selected = selectBudgetTotalForPerPerson({
    porPrice: 6809.55,
    totalPrice: 7475.48,
  });
  const result = calculatePerPersonPrice({
    totalPrice: selected,
    adultsCount: 2,
  });

  assert.equal(result.pricePerPerson, 3404.775);
});

test("hotel do usa total editado no formulario", () => {
  const selected = selectHotelDoTotalForPerPerson({
    totalPrice: 4928.56,
  });
  const result = calculatePerPersonPrice({
    totalPrice: selected,
    adultsCount: 2,
    childrenCount: 1,
  });

  assert.equal(result.payingPassengers, 3);
  assert.ok(Math.abs((result.pricePerPerson || 0) - 1642.8533333333332) < 0.0001);
  assert.equal(display(result.pricePerPersonLabel), "R$ 1.642,85");
});
