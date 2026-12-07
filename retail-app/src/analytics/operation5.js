// analytics operation 5: deterministic fixture
export function operation5(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "analytics"})); }
