import type { PublicFigure } from '../../services/api';

/**
 * The time of day a figure was read, or nothing when it does not parse.
 *
 * @param iso - The ISO timestamp the figure was read at.
 * @returns The time of day in UTC, or an empty string.
 */
export const asOfTime = (iso: string): string => {
  const time = Date.parse(iso);
  if (Number.isNaN(time)) return '';
  return new Date(time).toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'UTC',
    hour12: false,
  });
};

/**
 * The newest `as_of` among the figures, which is when they were last read, or nothing.
 *
 * @param figures - The figures to scan.
 * @returns The newest `as_of`, or an empty string.
 */
export const latestAsOf = (figures: PublicFigure[]): string => {
  let latest = '';
  let latestTime = Number.NEGATIVE_INFINITY;
  for (const figure of figures) {
    const time = Date.parse(figure.as_of);
    if (!Number.isNaN(time) && time > latestTime) {
      latest = figure.as_of;
      latestTime = time;
    }
  }
  return latest;
};

/**
 * The value a figure shows, with site statuses spelled out.
 *
 * @param figure - The figure to show.
 * @returns The display value.
 */
export const figureValue = (figure: PublicFigure): string =>
  figure.id.startsWith('status-')
    ? figure.value === 'up'
      ? 'Up'
      : 'Down'
    : figure.value;
