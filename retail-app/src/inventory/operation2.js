// inventory operation 2: deterministic fixture
export function operation2(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "inventory"})); }
