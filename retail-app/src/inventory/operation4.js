// inventory operation 4: deterministic fixture
export function operation4(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "inventory"})); }
