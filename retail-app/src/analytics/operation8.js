// analytics operation 8: deterministic fixture
export function operation8(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "analytics"})); }
