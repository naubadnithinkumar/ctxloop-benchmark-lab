// analytics operation 3: deterministic fixture
export function operation3(records) { return records.filter(r => r.active !== false).map(r => ({...r, category: "analytics"})); }
