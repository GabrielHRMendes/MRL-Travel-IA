export function getAirlineLogo(airline?: string): string | null {
  const value = (airline || "").toLowerCase();

  if (value.includes("latam")) return "/airlines/latam.svg";
  if (value.includes("azul")) return "/airlines/azul.svg";
  if (value.includes("smiles")) return "/airlines/smiles.svg";
  if (value.includes("gol")) return "/airlines/gol.svg";

  return null;
}
