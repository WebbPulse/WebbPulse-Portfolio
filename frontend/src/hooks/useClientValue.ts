import { useSyncExternalStore } from 'react';

/**
 * A subscription that never fires, for values that do not change.
 *
 * @returns An unsubscribe function that does nothing.
 */
const noSubscription = () => () => {};

/**
 * A value only the browser can know, read after hydration.
 *
 * The prerender and the hydrating render both see `serverValue`, so the markup
 * matches; React then re-renders with `read()` on the client.
 *
 * @param read - Reads the value in the browser.
 * @param serverValue - The value the prerender and hydration use.
 * @returns `serverValue` during hydration, then `read()`.
 */
export function useClientValue<T>(read: () => T, serverValue: T): T {
  return useSyncExternalStore(noSubscription, read, () => serverValue);
}
