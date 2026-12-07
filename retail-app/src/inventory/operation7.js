// inventory operation 7: deterministic fixture
export function operation7(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "inventory"})); }
