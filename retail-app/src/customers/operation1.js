// customers operation 1: deterministic fixture
export function operation1(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "customers"})); }
