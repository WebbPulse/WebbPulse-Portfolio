import { useEffect, useState } from 'react';
import {
  apiService,
  parsePublicFiguresResponse,
  type PublicFigure,
} from '../services/api';

/** How long the figures request may take before the strip gives up. */
const FIGURES_TIMEOUT_MS = 6000;

/**
 * The well-formed figures in a `GET /public/figures` body.
 *
 * Uses the API service's response parser for the row checks; a body that is
 * not an object with a `figures` array yields an empty list.
 *
 * @param body - The parsed response body.
 * @returns The valid figures.
 */
export function parseFigures(body: unknown): PublicFigure[] {
  try {
    return parsePublicFiguresResponse(body).figures;
  } catch {
    return [];
  }
}

/** The slice of the API service the figures fetch needs. */
export interface FiguresSource {
  getPublicFigures: () => Promise<{ data: unknown }>;
}

/**
 * Fetches the live public figures once through the API service.
 *
 * A failed request, a malformed body or no answer within a few seconds all
 * give an empty list, so the strip simply stays hidden.
 *
 * @param source - The API service to fetch through.
 * @param timeoutMs - The longest to wait, in milliseconds.
 * @returns The figures, or an empty list.
 */
export async function fetchFigures(
  source: FiguresSource = apiService,
  timeoutMs: number = FIGURES_TIMEOUT_MS
): Promise<PublicFigure[]> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const timeout = new Promise<PublicFigure[]>((resolve) => {
    timer = setTimeout(() => resolve([]), timeoutMs);
  });
  const request = source
    .getPublicFigures()
    .then((response) => parseFigures(response.data))
    .catch((): PublicFigure[] => []);
  try {
    return await Promise.race([request, timeout]);
  } finally {
    clearTimeout(timer);
  }
}

/**
 * The live figures by id, empty until they arrive or when the fetch fails.
 *
 * @returns The figures keyed by id.
 */
export function useLiveFigures(): Map<string, PublicFigure> {
  const [figures, setFigures] = useState<Map<string, PublicFigure>>(
    () => new Map()
  );

  useEffect(() => {
    let active = true;
    void fetchFigures().then((list) => {
      if (active && list.length) {
        setFigures(new Map(list.map((figure) => [figure.id, figure])));
      }
    });
    return () => {
      active = false;
    };
  }, []);

  return figures;
}
