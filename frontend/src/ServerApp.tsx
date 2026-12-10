import { StrictMode } from 'react';
import { StaticRouter } from 'react-router-dom';
import { AppRoutes } from './App';
import { DocumentMetaSink, type MetaSink } from './hooks';

/** Props for {@link ServerApp}. */
export interface ServerAppProps {
  /** The path being rendered. */
  url: string;
  /** Receives the metadata the rendered page sets. */
  sink: MetaSink;
}

/**
 * The app as the prerender renders it: routed statically to one path, with
 * page metadata reported to a sink instead of written to the document.
 *
 * @param props - The path to render and the sink that receives its metadata.
 * @returns The app tree for that path.
 */
export function ServerApp({ url, sink }: ServerAppProps) {
  return (
    <StrictMode>
      <StaticRouter location={url}>
        <DocumentMetaSink.Provider value={sink}>
          <AppRoutes />
        </DocumentMetaSink.Provider>
      </StaticRouter>
    </StrictMode>
  );
}
