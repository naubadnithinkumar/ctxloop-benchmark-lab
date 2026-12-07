// customers operation 10: deterministic fixture
export function operation10(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "customers"})); }
