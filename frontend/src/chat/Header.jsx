import { Activity, Coins, Landmark, MoreVertical, Plus } from 'lucide-react';
import { useNavigate } from 'react-router';
import ui from '../../../config/ui.json';
import { LoginChip } from '../components/Badge.jsx';
import { IconButton } from '../components/Button.jsx';
import { Menu, Tooltip } from '../components/Overlay.jsx';
import { ThemeToggle } from '../components/ThemeToggle.jsx';
import styles from './Header.module.css';

/** Wordmark, login chip, live token counter, theme toggle and menu. */
export function Header({ session, onNewChat, onEvent }) {
  const navigate = useNavigate();
  const tokens = session?.tokens?.session || { in: 0, out: 0, total: 0 };
  const detail = ui.tokens.replace('{in}', tokens.in).replace('{out}', tokens.out).replace('{total}', tokens.total);
  return <header className={styles.header}>
    <div className={styles.brand}><span className={styles.mark} aria-hidden="true"><Landmark size={18} /></span><h1>{ui.title}</h1></div>
    <div className={styles.status}>
      <LoginChip verified={session?.auth_state === 'VERIFIED'} account={session?.auth_account} name={session?.auth_name} />
      <Tooltip label={detail}><span className={styles.tokens} aria-label={detail} data-testid="tokens"><Coins size={14} aria-hidden="true" />{tokens.total.toLocaleString()}</span></Tooltip>
    </div>
    <div className={styles.actions}>
      <ThemeToggle onToggle={theme => onEvent('theme_toggle', { theme })} />
      <Menu label={ui.menu} trigger={<IconButton icon={MoreVertical} label={ui.menu} onClick={() => onEvent('menu_open')} />}
        items={[{ label: ui.new_chat, icon: Plus, onSelect: onNewChat }, { label: ui.observability, icon: Activity, onSelect: () => { onEvent('open_observability'); navigate('/observability'); } }]} />
    </div>
  </header>;
}
