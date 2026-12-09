import {
  createThemeStore,
  type ThemeStore,
  type ThemeStoreOptions,
} from '@webbpulse/app-shell/theme';

/**
 * How the site's theme is stored and painted, shared by the store and the
 * boot script that paints the first frame.
 *
 * The key is the one the site has always used, so a saved choice survives.
 * Until the visitor picks a theme the site follows `prefers-color-scheme`, and
 * the switch flips between light and dark from whatever is showing.
 */
export const THEME_OPTIONS = {
  storageKey: 'cp-theme',
  defaultPreference: 'system',
} as const satisfies ThemeStoreOptions;

/** The site's one theme store, read by every control that shows or sets it. */
export const themeStore: ThemeStore = createThemeStore(THEME_OPTIONS);
