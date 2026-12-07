// analytics operation 11: deterministic fixture
export function operation11(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "analytics"})); }
