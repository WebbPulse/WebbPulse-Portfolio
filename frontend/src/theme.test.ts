import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { createThemeStore, themeBootScript } from '@webbpulse/app-shell/theme';
import { THEME_OPTIONS } from './theme';

/**
 * Stubs `prefers-color-scheme` to report dark or light.
 *
 * @param dark - Whether the operating system prefers dark.
 */
function preferDark(dark: boolean): void {
  const matchMedia = vi.fn((query: string) => ({
    matches: dark && query === '(prefers-color-scheme: dark)',
    media: query,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }));
  Object.defineProperty(window, 'matchMedia', {
    configurable: true,
    writable: true,
    value: matchMedia,
  });
}

/** Removes the `prefers-color-scheme` stub. */
function clearPreference(): void {
  Reflect.deleteProperty(window, 'matchMedia');
}

describe('theme store', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.removeAttribute('data-theme');
  });

  afterEach(() => {
    clearPreference();
  });

  it('keeps the key saved choices already live under', () => {
    expect(THEME_OPTIONS.storageKey).toBe('cp-theme');
  });

  it('honours a raw dark value saved before the move', () => {
    preferDark(false);
    window.localStorage.setItem('cp-theme', 'dark');
    const store = createThemeStore(THEME_OPTIONS);

    expect(store.getSnapshot()).toEqual({
      preference: 'dark',
      resolved: 'dark',
    });
  });

  it('follows the operating system until a choice is saved', () => {
    preferDark(true);
    const store = createThemeStore(THEME_OPTIONS);

    expect(store.getSnapshot()).toEqual({
      preference: 'system',
      resolved: 'dark',
    });
  });

  it('toggles to the opposite of what is showing and saves a raw string', () => {
    preferDark(true);
    const store = createThemeStore(THEME_OPTIONS);

    store.toggle();
    expect(window.localStorage.getItem('cp-theme')).toBe('light');
    expect(document.documentElement.getAttribute('data-theme')).toBe('light');

    store.toggle();
    expect(window.localStorage.getItem('cp-theme')).toBe('dark');
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });

  it('draws light on the server and while hydrating', () => {
    const store = createThemeStore(THEME_OPTIONS);

    expect(store.getServerSnapshot()).toEqual({
      preference: 'system',
      resolved: 'light',
    });
  });
});

/** Runs the boot script index.html loads against the current document. */
function runBootScript(): void {
  const script = document.createElement('script');
  script.textContent = themeBootScript(THEME_OPTIONS);
  document.head.append(script);
  script.remove();
}

describe('theme boot script', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.removeAttribute('data-theme');
  });

  it('paints a raw saved choice under the existing key', () => {
    window.localStorage.setItem('cp-theme', 'dark');

    runBootScript();

    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });

  it('ignores a saved value that is not a theme', () => {
    window.localStorage.setItem('cp-theme', '"dark"');

    runBootScript();

    expect(document.documentElement.getAttribute('data-theme')).toBe('light');
  });
});
