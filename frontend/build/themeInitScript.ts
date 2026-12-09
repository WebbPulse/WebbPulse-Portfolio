import { themeBootScript } from '@webbpulse/app-shell/theme';
import type { Plugin } from 'vite';
import { THEME_OPTIONS } from '../src/theme.ts';

/** The part of the dev server's response the script is written through. */
interface ScriptResponse {
  setHeader: (name: string, value: string) => void;
  end: (body: string) => void;
}

/** The path index.html loads the boot script from. */
export const THEME_INIT_FILE = 'theme-init.js';

/**
 * The boot script body, painting the stored theme before the bundle loads with
 * the same rules as the site's theme store.
 *
 * @returns The script source.
 */
export function themeInitSource(): string {
  return `${themeBootScript(THEME_OPTIONS)}\n`;
}

/**
 * Serves and emits `/theme-init.js` from {@link themeInitSource}.
 *
 * The content security policy allows only same-origin scripts, so the boot
 * script ships as a file rather than inline in index.html. The client build
 * emits it at the root of dist; the server build has no use for it.
 *
 * @returns The Vite plugin.
 */
export function themeInitScript(): Plugin {
  let ssr = false;
  return {
    name: 'webbpulse:theme-init-script',
    configResolved(config) {
      ssr = Boolean(config.build.ssr);
    },
    configureServer(server) {
      server.middlewares.use(
        `/${THEME_INIT_FILE}`,
        (_req: unknown, res: ScriptResponse) => {
          res.setHeader('Content-Type', 'text/javascript; charset=utf-8');
          res.end(themeInitSource());
        }
      );
    },
    generateBundle() {
      if (ssr) return;
      this.emitFile({
        type: 'asset',
        fileName: THEME_INIT_FILE,
        source: themeInitSource(),
      });
    },
  };
}
