export function formatCents(cents: number): string {
  const dollars = Math.abs(cents) / 100;
  const formatted = `$${dollars.toFixed(2)}`;
  return cents < 0 ? `-${formatted}` : formatted;
}

export function dollarsToCents(dollars: string): number | null {
  const parsed = parseFloat(dollars);
  if (isNaN(parsed) || parsed <= 0) return null;
  return Math.round(parsed * 100);
}
