// customers operation 13: deterministic fixture
export function operation13(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "customers"})); }
