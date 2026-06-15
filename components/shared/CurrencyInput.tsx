"use client";

import {
  useState,
  type FocusEvent,
  type InputHTMLAttributes,
} from "react";
import {
  currencyEditingValue,
  formatCurrencyBRL,
  normalizeCurrencyValue,
  type CurrencyValue,
} from "@/lib/currency";

type Props = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "inputMode" | "onChange" | "type" | "value"
> & {
  value: CurrencyValue;
  onValueChange: (value: number | null) => void;
};

export default function CurrencyInput({
  value,
  onValueChange,
  onBlur,
  onFocus,
  ...inputProps
}: Props) {
  const [focused, setFocused] = useState(false);
  const [draft, setDraft] = useState(() => currencyEditingValue(value));

  const normalizedNonNegative = (input: string) => {
    const amount = normalizeCurrencyValue(input);
    return amount !== null && amount >= 0 ? amount : null;
  };

  const handleFocus = (event: FocusEvent<HTMLInputElement>) => {
    setDraft(currencyEditingValue(value));
    setFocused(true);
    onFocus?.(event);
  };

  const handleBlur = (event: FocusEvent<HTMLInputElement>) => {
    onValueChange(normalizedNonNegative(draft));
    setFocused(false);
    onBlur?.(event);
  };

  return (
    <input
      {...inputProps}
      inputMode="decimal"
      onBlur={handleBlur}
      onChange={(event) => {
        setDraft(event.target.value);
        onValueChange(normalizedNonNegative(event.target.value));
      }}
      onFocus={handleFocus}
      type="text"
      value={focused ? draft : formatCurrencyBRL(value)}
    />
  );
}
