import type React from 'react';
import {
  ContactLink,
  LegalPage,
  LegalSection,
} from '@webbpulse/app-shell/legal';
import { PublicShell } from '../components/layout';
import { MonoLabel, Sheet } from '../components/drawing';
import { getSiteContent } from '../content';
import { useDocumentMeta } from '../hooks';

/** The date the current wording took effect, shown at the top of the page. */
const EFFECTIVE_DATE = 'October 14, 2026';

/** {@link EFFECTIVE_DATE} as `YYYY-MM-DD`, for the `<time>` element. */
const EFFECTIVE_DATE_TIME = '2026-10-14';

/**
 * One numbered clause of the policy: a shared legal section with the
 * portfolio's two-column layout and a zero-padded clause number.
 *
 * @param props - The clause number, its heading and its paragraphs.
 * @returns The clause.
 */
const Clause: React.FC<{
  index: number;
  title: string;
  children: React.ReactNode;
}> = ({ index, title, children }) => (
  <LegalSection
    heading={title}
    marker={
      <span className="font-mono text-xs text-accent tabular-nums sm:row-span-2 sm:pt-1.5">
        {String(index).padStart(2, '0')}
      </span>
    }
    className="grid gap-3 border-t border-line pt-6 sm:grid-cols-[4rem_1fr]"
    headingClassName="text-xl font-semibold tracking-tight text-ink sm:col-start-2"
    bodyClassName="space-y-3 leading-relaxed text-ink-muted sm:col-start-2"
  >
    {children}
  </LegalSection>
);

/**
 * Wraps the legal article in the portfolio's public layout.
 *
 * @param article - The finished legal article.
 * @returns The article inside the site chrome and drawing sheet.
 */
const renderShell = (article: React.ReactNode): React.ReactNode => (
  <PublicShell>
    <main id="main" className="flex-1" data-testid="page-privacy">
      <Sheet className="py-16 sm:py-24">{article}</Sheet>
    </main>
  </PublicShell>
);

/**
 * The public privacy policy, rendered in the shared legal page frame.
 *
 * A plain public route. Update the wording whenever the data handling changes.
 *
 * @returns The privacy page.
 */
export const Privacy: React.FC = () => {
  useDocumentMeta({
    title: 'Privacy',
    description:
      'How portfolio.webbpulse.com handles visitor data: short-lived server logs, no cookies, no analytics and nothing sold.',
  });
  const data = getSiteContent();
  const email = data.email ?? 'tyler@webbpulse.com';

  return (
    <LegalPage
      title="Privacy Policy"
      effectiveDate={EFFECTIVE_DATE}
      effectiveDateTime={EFFECTIVE_DATE_TIME}
      contactEmail={email}
      kicker={<MonoLabel as="p">Policy</MonoLabel>}
      classNames={{
        article: 'mx-auto max-w-3xl',
        header: 'mb-12 border-b border-line-strong pb-8',
        title:
          'mt-4 text-4xl font-semibold tracking-[-0.02em] text-ink sm:text-5xl',
        effectiveDate: 'mt-4 font-mono text-xs text-ink-muted',
        body: 'space-y-10',
      }}
      shell={renderShell}
    >
      <Clause index={1} title="About this site">
        <p>
          portfolio.webbpulse.com is the personal portfolio site of Tyler Webb,
          a software engineer. It publishes writing and project information.
          There are no accounts and no sign in, so you can read every page
          without giving me any personal information.
        </p>
      </Clause>

      <Clause index={2} title="What is collected">
        <p>
          <strong className="text-ink">Server logs.</strong> The API records
          ordinary request information: the IP address the request came from,
          the time, the method and path, and the response status. Browser user
          agents are not recorded. These logs exist to keep the site running and
          to investigate errors and abuse.
        </p>
        <p>
          <strong className="text-ink">Cookies and browser storage.</strong> If
          you switch between the light and dark themes, that choice is saved in
          your browser&apos;s local storage and never leaves your device. Apart
          from that, nothing is stored in your browser. There are no cookies, no
          tracking pixels, and no analytics product on this site.
        </p>
      </Clause>

      <Clause index={3} title="How it is used">
        <p>
          Log data is used to operate, secure, and debug the site. That is all.
          Nothing here feeds profiling or advertising.
        </p>
      </Clause>

      <Clause index={4} title="What is not done">
        <p>
          Your information is never sold, rented, or traded. It is not shared
          with anyone for their own marketing, and there is no third-party
          analytics or advertising code on these pages.
        </p>
      </Clause>

      <Clause index={5} title="Service providers">
        <p>
          The site runs on Amazon Web Services, which hosts it and stores the
          data described above on my behalf. Page fonts are served from this
          site itself, so no font files are requested from Google or any other
          third party.
        </p>
      </Clause>

      <Clause index={6} title="How long it is kept">
        <p>
          Server logs are deleted automatically after 7 days, or up to 14 days
          for the test version of the site.
        </p>
      </Clause>

      <Clause index={7} title="Your choices">
        <p>
          You can ask about the log data held about your requests, or ask for it
          to be deleted, by emailing <ContactLink className="ink-link" />.
        </p>
      </Clause>

      <Clause index={8} title="Children">
        <p>
          This site is not directed at children under 13, and information is not
          knowingly collected from them.
        </p>
      </Clause>

      <Clause index={9} title="Changes">
        <p>
          If this policy changes, the new wording and a new effective date will
          be posted on this page.
        </p>
      </Clause>

      <Clause index={10} title="Contact">
        <p>
          Questions about this policy can go to{' '}
          <ContactLink className="ink-link" />.
        </p>
      </Clause>
    </LegalPage>
  );
};

export default Privacy;
