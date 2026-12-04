import ui from '../../../config/ui.json';
import { Select } from './Form.jsx';

const OPTIONS = ['1h', '6h', '24h', '7d', '30d'].map(value => ({ value, label: ui.obs.range_option.replace('{value}', value) }));

/** Relative range picker for the observability top bar; the value is one of 1h, 6h, 24h, 7d, 30d. */
export function TimeRangePicker({ value, onChange, custom = false }) {
  const options = custom ? [{ value: 'custom', label: ui.obs.custom_range }, ...OPTIONS] : OPTIONS;
  return <Select hideLabel label={ui.obs.range} value={custom ? 'custom' : value} options={options} onChange={event => event.target.value !== 'custom' && onChange(event.target.value)} />;
}

/** Turn a picker value into the from/to query the obs API expects. */
export function rangeQuery(value, now = Date.now()) {
  const unit = { h: 3600e3, d: 86400e3 }[value.slice(-1)];
  return { from: new Date(now - parseInt(value) * unit).toISOString(), to: new Date(now).toISOString() };
}
