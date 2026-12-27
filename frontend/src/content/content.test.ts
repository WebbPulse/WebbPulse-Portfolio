import { describe, expect, it } from 'vitest';
import {
  getCaseStudy,
  getCertifications,
  getEducation,
  getExperience,
  getProjectBySlug,
  getProjects,
  getSiteContent,
  getSkills,
} from '.';

describe('committed content', () => {
  it('carries every public section', () => {
    expect(getSiteContent().hero_subtitle).toBeTruthy();
    expect(getProjects().length).toBeGreaterThan(0);
    expect(getExperience().length).toBeGreaterThan(0);
    expect(getSkills().length).toBeGreaterThan(0);
    expect(getEducation().length).toBeGreaterThan(0);
    expect(getCertifications().length).toBeGreaterThan(0);
  });

  it('lists roles whose dates never overlap', () => {
    const roles = [...getExperience()].sort((a, b) =>
      a.start_date.localeCompare(b.start_date)
    );
    roles.slice(1).forEach((role, index) => {
      const previous = roles[index]!;
      expect(previous.end_date).toBeDefined();
      expect(previous.end_date! <= role.start_date).toBe(true);
    });
  });

  it('dates every certification by its year alone', () => {
    getCertifications().forEach((certification) => {
      expect(certification.issued_date).toMatch(/^\d{4}$/);
    });
  });

  it('gives every project a unique slug and a local image', () => {
    const slugs = getProjects().map((p) => p.slug);

    expect(slugs.every(Boolean)).toBe(true);
    expect(new Set(slugs).size).toBe(slugs.length);
    for (const project of getProjects()) {
      expect(project.image.startsWith('/projects/')).toBe(true);
    }
  });

  it('presents Omnissiah as an in-development project with a case study', () => {
    const project = getProjectBySlug('omnissiah');
    const study = getCaseStudy('omnissiah');

    expect(project?.title).toBe('Omnissiah');
    expect(project?.github_url).toBe('https://github.com/WebbPulse/Omnissiah');
    expect(project?.live_url).toBeUndefined();
    expect(project?.image).toBe('/projects/omnissiah.svg');
    expect(project?.facts).toContainEqual({
      label: 'Status',
      value: 'In development',
    });
    expect(study?.data['period']).toContain('in development');

    const copy = [
      project?.summary,
      project?.description,
      ...(project?.facts ?? []).map((fact) => fact.value),
      study?.body,
      ...Object.values(study?.data ?? {}),
    ]
      .join('\n')
      .toLowerCase();
    for (const banned of [
      'open source',
      'open-source',
      'production',
      'merges',
      'merging',
    ]) {
      expect(copy).not.toContain(banned);
    }
  });

  it('gives every project a title, a description and a stack', () => {
    for (const project of getProjects()) {
      expect(project.title.trim()).not.toBe('');
      expect(project.description.trim()).not.toBe('');
      expect(project.technologies.length).toBeGreaterThan(0);
    }
  });

  it.each([
    {
      slug: 'watchlamp',
      title: 'Watchlamp',
      description:
        'Multi-tenant uptime monitoring, synthetic checks and public status pages, built serverless on AWS: Lambda, DynamoDB, EventBridge, S3 and CloudFront.',
      live: 'https://watchlamp.dev',
      github: 'https://github.com/WebbPulse/Watchlamp',
    },
    {
      slug: 'spanwake',
      title: 'Spanwake',
      description:
        'Observability: traces, logs and metrics as a hosted service, built serverless on AWS: Lambda, DynamoDB, S3 and CloudFront.',
      live: 'https://spanwake.dev',
      github: 'https://github.com/WebbPulse/Spanwake',
    },
  ])(
    'shows $title with its approved copy and links',
    ({ slug, title, description, live, github }) => {
      const project = getProjectBySlug(slug);

      expect(project?.title).toBe(title);
      expect(project?.description).toBe(description);
      expect(project?.live_url).toBe(live);
      expect(project?.github_url).toBe(github);
      expect(project?.image).toBe(`/projects/${slug}.jpg`);
      expect(description).toContain(project?.summary?.replace(/\.$/, ''));
      expect(project?.facts).toContainEqual({
        label: 'Live',
        value: new URL(live).host,
      });
    }
  );

  it('keeps ids unique within each list', () => {
    for (const list of [
      getProjects(),
      getExperience(),
      getSkills(),
      getEducation(),
      getCertifications(),
    ]) {
      const ids = list.map((item) => item.id);
      expect(new Set(ids).size).toBe(ids.length);
    }
  });
});
