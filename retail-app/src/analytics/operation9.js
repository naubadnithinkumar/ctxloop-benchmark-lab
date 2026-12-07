// analytics operation 9: deterministic fixture
export function operation9(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "analytics"})); }
