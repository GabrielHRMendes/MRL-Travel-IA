import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import CurrencyInput from "../components/shared/CurrencyInput";
import {
  formatCurrencyBRL,
  normalizeCurrencyValue,
  parseCurrencyInput,
} from "./currency";

function normalizedDisplay(value: string | number) {
  return formatCurrencyBRL(value).replace(/\u00a0/g, " ");
}

test("normaliza entrada monetaria inteira e exibe BRL", () => {
  assert.equal(normalizeCurrencyValue("2700"), 2700);
  assert.equal(normalizedDisplay(2700), "R$ 2.700,00");
});

test("normaliza entrada monetaria decimal com ponto", () => {
  assert.equal(parseCurrencyInput("6809.55"), 6809.55);
  assert.equal(parseCurrencyInput("2700,50"), 2700.5);
  assert.equal(parseCurrencyInput("2.700,50"), 2700.5);
  assert.equal(normalizedDisplay(6809.55), "R$ 6.809,55");
});

test("normaliza entrada monetaria previamente formatada", () => {
  assert.equal(parseCurrencyInput("R$ 7.475,48"), 7475.48);
  assert.equal(normalizedDisplay("R$ 7.475,48"), "R$ 7.475,48");
});

test("CurrencyInput apresenta moeda formatada para valor numerico", () => {
  const html = renderToStaticMarkup(
    <CurrencyInput onValueChange={() => undefined} value={2700} />
  );

  assert.match(html, /R\$/);
  assert.match(html, /2\.700,00/);
});
