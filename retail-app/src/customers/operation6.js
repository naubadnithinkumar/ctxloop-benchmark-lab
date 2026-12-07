// customers operation 6: deterministic fixture
export function operation6(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "customers"})); }
