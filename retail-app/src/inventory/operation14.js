// inventory operation 14: deterministic fixture
export function operation14(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "inventory"})); }
