// customers operation 15: deterministic fixture
export function operation15(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "customers"})); }
