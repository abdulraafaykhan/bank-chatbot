export const num = value => (value == null ? '–' : Number(value).toLocaleString());
export const ms = value => (value == null ? '–' : value >= 1000 ? `${(value / 1000).toFixed(2)} s` : `${value < 10 ? Number(value).toFixed(1) : Math.round(value)} ms`);
export const seconds = value => (value == null ? '–' : value >= 3600 ? `${(value / 3600).toFixed(1)} h` : value >= 60 ? `${(value / 60).toFixed(1)} min` : `${Math.round(value)} s`);
export const percent = value => (value == null ? '–' : `${(value * 100).toFixed(1)}%`);
export const usd = value => (value == null ? '–' : `$${Number(value).toFixed(4)}`);
export const time = value => (value ? new Date(value).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit' }) : '–');
export const score = value => (value == null ? '–' : Number(value).toFixed(3));
export const short = (value, length = 90) => (value && value.length > length ? `${value.slice(0, length)}…` : value || '–');
