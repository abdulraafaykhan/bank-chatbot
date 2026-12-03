import { useEffect, useState } from 'react';
import { Moon, Sun } from 'lucide-react';
import ui from '../../../config/ui.json';
import { IconButton } from './Button.jsx';

const KEY = 'theme';
const system = () => (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');

/** Applies a remembered theme before first paint (called from main.jsx); with nothing stored the system preference applies. */
export function applyStoredTheme() {
  const stored = localStorage.getItem(KEY);
  if (stored) document.documentElement.dataset.theme = stored;
}

export function useTheme() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || system());
  useEffect(() => {
    // Follow the system until the user picks a theme explicitly.
    if (localStorage.getItem(KEY)) return;
    const query = matchMedia('(prefers-color-scheme: dark)'), follow = () => setTheme(system());
    query.addEventListener('change', follow);
    return () => query.removeEventListener('change', follow);
  }, []);
  const toggle = () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next; localStorage.setItem(KEY, next); setTheme(next);
  };
  return [theme, toggle];
}

export function ThemeToggle({ onToggle }) {
  const [theme, toggle] = useTheme();
  return <IconButton icon={theme === 'dark' ? Sun : Moon} label={theme === 'dark' ? ui.theme_to_light : ui.theme_to_dark} onClick={() => { toggle(); onToggle?.(theme === 'dark' ? 'light' : 'dark'); }} />;
}
