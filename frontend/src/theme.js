// Light, dark or follow the device. localStorage paints before sign-in; the account copy is applied at sign-in.
const KEY = 'medlab_theme';
const device = window.matchMedia('(prefers-color-scheme: dark)');

export const getTheme = () => localStorage.getItem(KEY) || 'light';

const paint = () => {
  const choice = getTheme();
  document.documentElement.classList.toggle('dark', choice === 'dark' || (choice === 'system' && device.matches));
};

export const setTheme = (choice) => { localStorage.setItem(KEY, choice); paint(); };

device.addEventListener('change', paint);
paint();
