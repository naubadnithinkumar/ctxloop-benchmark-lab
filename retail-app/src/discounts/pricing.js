export function total(cents, { employee = false, promo = false, loyalty = false } = {}) {
  return Math.round(cents * (employee ? 0.8 : promo ? 0.9 : 1));
}
