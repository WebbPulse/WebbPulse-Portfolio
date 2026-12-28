/// <reference types="vite/client" />

/** The build time variables this app reads from `import.meta.env`. */
interface ImportMetaEnv {
  /** `true` on staging builds only, to add the fixture content under `content/staging`. */
  readonly VITE_STAGING_FIXTURES?: string;
}
