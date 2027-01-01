# Frontend source

How the application code is organized. Setup, scripts and deploys are in
[../README.md](../README.md).

```
src/
├── App.tsx            The route table and the browser router
├── main.tsx           The browser entry point
├── ServerApp.tsx      The app as the build-time prerender renders it
├── entry-server.ts    What scripts/prerender.js imports
├── theme.ts           Light and dark theme
├── content/           Everything the site says, as typed data
│   ├── work/          Case studies, one Markdown file per project
│   ├── blog/          Published posts (none yet)
│   └── staging/       Fixture posts that only staging builds include
├── pages/             Home, CaseStudy, Privacy, NotFound, UnderConstruction
├── routing/           Lazily loaded, preloadable route pages
├── components/
│   ├── sections/      Hero, Projects, Experience, Skills, Blog, Contact
│   ├── map/           The interactive system map and live figures strip
│   ├── drawing/       Shared drawing primitives
│   ├── layout/        Header, footer, command menu, page shell
│   └── common/        Markdown renderer and error fallbacks
├── hooks/             Scroll, motion, document metadata and live figures
├── services/          api.ts, the client for the public API
├── types/             Shared types
├── utils/             Markdown, social links, validation
└── styles/            Global styles and Tailwind setup
```

## Changing content

Edit the typed files in `content/`: `projects.ts`, `experience.ts`, `skills.ts`,
`site.ts` and so on. `content/types.ts` defines their shapes, and components read
them through the selectors that `content/index.ts` exports. A Markdown file in
`work/` or `blog/` takes its metadata from frontmatter, and its slug too, falling
back to the file name.

`App.tsx` has an `UNDER_CONSTRUCTION` switch that replaces the home and blog
pages with a holding page.
