// inventory operation 12: deterministic fixture
export function operation12(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "inventory"})); }
