function parseBrazilianDate(value: string): Date | null {
  const match = value.match(/(\d{2})\/(\d{2})\/(\d{4})/);

  if (!match) {
    return null;
  }

  const [, day, month, year] = match;
  const date = new Date(Number(year), Number(month) - 1, Number(day));

  if (
    date.getFullYear() !== Number(year) ||
    date.getMonth() !== Number(month) - 1 ||
    date.getDate() !== Number(day)
  ) {
    return null;
  }

  return date;
}

export function calculateNightsFromPeriod(period: string): number | null {
  const dates = period.match(/\d{2}\/\d{2}\/\d{4}/g);

  if (!dates || dates.length < 2) {
    return null;
  }

  const start = parseBrazilianDate(dates[0]);
  const end = parseBrazilianDate(dates[1]);

  if (!start || !end) {
    return null;
  }

  const diffMs = end.getTime() - start.getTime();
  const nights = Math.round(diffMs / (1000 * 60 * 60 * 24));

  return nights > 0 ? nights : null;
}
