import { describe, expect, it } from 'vitest';
import { getProjects } from '.';
import {
  MAP_EDGES,
  MAP_NODES,
  MAP_VIEWBOX,
  NODE_HALF,
  connectedTo,
  edgeGeometry,
  edgeTouches,
  findNode,
  nearestInDirection,
  nodeCaseStudySlug,
  nodeDescription,
  nodesBetween,
  sameRowBetween,
  ARC_DEPTH,
  type MapEdge,
  type MapNode,
} from './map';

const LABEL_CHAR = 7.5;
const LABEL_PAD = 8;
const LABEL_HALF_HEIGHT = 8.5;

/** Where an edge's label sits once drawn, in map units. */
interface LabelBox {
  name: string;
  product: boolean;
  left: number;
  right: number;
  top: number;
  bottom: number;
}

/**
 * The box an edge's label covers at its midpoint.
 *
 * @param edge - The edge whose label to measure.
 * @returns The label's box.
 * @throws Error when either end is not a node.
 */
function labelBox(edge: MapEdge): LabelBox {
  const from = findNode(edge.from);
  const to = findNode(edge.to);
  if (!from || !to) throw new Error('missing node');
  const [x, y] = edgeGeometry(from, to).mid;
  const halfWidth = (edge.label.length * LABEL_CHAR + LABEL_PAD) / 2;
  return {
    name: `${edge.from} ${edge.label} ${edge.to}`,
    product: isProductEdge(edge),
    left: x - halfWidth,
    right: x + halfWidth,
    top: y - LABEL_HALF_HEIGHT,
    bottom: y + LABEL_HALF_HEIGHT,
  };
}

/**
 * True when both ends of the edge are products.
 *
 * @param edge - The edge to test.
 * @returns True for a product-to-product edge.
 */
function isProductEdge(edge: MapEdge): boolean {
  return (
    findNode(edge.from)?.tier === 'products' &&
    findNode(edge.to)?.tier === 'products'
  );
}

const PROJECTS_WITHOUT_MAP_NODE = new Set([
  'webbpulse-inventory-management',
  'multi-source-web-data-crawler',
  'cross-platform-diagnostic-utility',
]);

describe('map data', () => {
  it('has unique node ids and edges between real nodes', () => {
    const ids = MAP_NODES.map((node) => node.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const edge of MAP_EDGES) {
      expect(findNode(edge.from)).toBeDefined();
      expect(findNode(edge.to)).toBeDefined();
    }
  });

  it('links the shared nodes to their case studies', () => {
    const slug = (id: string) => {
      const node = findNode(id);
      return node ? nodeCaseStudySlug(node) : undefined;
    };
    expect(slug('standupless')).toBe('standupless');
    expect(slug('control-plane')).toBe('webbpulse-terraform');
    expect(slug('platform-modules')).toBe('platform-packages');
    expect(slug('aws-org')).toBe('aws-organisation');
  });
});

describe('connectedTo', () => {
  it('lists neighbours in both directions without repeats', () => {
    const edges = [
      { from: 'a', to: 'b', label: 'x' },
      { from: 'c', to: 'a', label: 'y' },
      { from: 'a', to: 'b', label: 'z' },
    ];
    expect(connectedTo('a', edges).sort()).toEqual(['b', 'c']);
    expect(connectedTo('d', edges)).toEqual([]);
  });
});

describe('nearestInDirection', () => {
  const at = (id: string, x: number, y: number): MapNode => ({
    id,
    label: id,
    kind: 'k',
    tier: 'products',
    x,
    y,
    facts: [],
  });
  const nodes = [
    at('o', 0, 0),
    at('r', 100, 0),
    at('d', 30, 100),
    at('dr', 60, 60),
  ];

  it('prefers the node straight ahead', () => {
    expect(nearestInDirection('o', 'right', nodes)?.id).toBe('r');
    expect(nearestInDirection('o', 'down', nodes)?.id).toBe('d');
  });

  it('returns undefined at the edge of the map', () => {
    expect(nearestInDirection('o', 'left', nodes)).toBeUndefined();
    expect(nearestInDirection('o', 'up', nodes)).toBeUndefined();
    expect(nearestInDirection('missing', 'up', nodes)).toBeUndefined();
  });
});

describe('edgeGeometry', () => {
  const at = (id: string, x: number, y: number): MapNode => ({
    id,
    label: id,
    kind: 'k',
    tier: 'products',
    x,
    y,
    facts: [],
  });

  it('draws a straight run between nodes in one tier', () => {
    const a = at('a', 100, 90);
    const b = at('b', 400, 90);
    expect(edgeGeometry(a, b, [a, b]).path).toBe('M 188 90 L 312 90');
  });

  it('curves between tiers when nothing sits between them', () => {
    const a = at('a', 100, 80);
    const b = at('b', 300, 380);
    expect(edgeGeometry(a, b, [a, b]).path).toBe(
      'M 100 130 C 100 230 300 230 300 330'
    );
  });

  it('arcs under the row when neighbours sit between two nodes', () => {
    const a = at('a', 100, 80);
    const c = at('c', 300, 80);
    const b = at('b', 500, 80);
    const geometry = edgeGeometry(a, b, [a, b, c]);
    expect(geometry.path).toBe(
      `M 100 130 C 100 ${130 + ARC_DEPTH} 500 ${130 + ARC_DEPTH} 500 130`
    );
    expect(geometry.mid).toEqual([300, 130 + (ARC_DEPTH * 3) / 4]);
  });

  it('runs straight between neighbours in one row', () => {
    const a = at('a', 100, 80);
    const b = at('b', 300, 80);
    expect(sameRowBetween(a, b, [a, b])).toEqual([]);
    expect(edgeGeometry(a, b, [a, b]).path).toBe('M 188 80 L 212 80');
  });

  it('drops past a row in between before it curves', () => {
    const a = at('a', 100, 80);
    const c = at('c', 300, 190);
    const b = at('b', 300, 380);
    const geometry = edgeGeometry(a, b, [a, b, c]);
    expect(geometry.path).toBe('M 100 130 L 100 246 C 100 288 300 288 300 330');
    expect(geometry.mid).toEqual([200, 288]);
  });
});

describe('map layout', () => {
  it('keeps every node inside the drawing and clear of the others', () => {
    for (const node of MAP_NODES) {
      expect(node.x - NODE_HALF.width).toBeGreaterThanOrEqual(0);
      expect(node.x + NODE_HALF.width).toBeLessThanOrEqual(MAP_VIEWBOX.width);
      expect(node.y - NODE_HALF.height).toBeGreaterThanOrEqual(0);
      expect(node.y + NODE_HALF.height).toBeLessThanOrEqual(MAP_VIEWBOX.height);
    }
    MAP_NODES.forEach((a, index) => {
      for (const b of MAP_NODES.slice(index + 1)) {
        const apart =
          Math.abs(a.x - b.x) >= NODE_HALF.width * 2 ||
          Math.abs(a.y - b.y) >= NODE_HALF.height * 2;
        expect(apart, `${a.id} overlaps ${b.id}`).toBe(true);
      }
    });
  });

  it('drops every edge through a gap, never through a node', () => {
    for (const edge of MAP_EDGES) {
      const from = findNode(edge.from);
      const to = findNode(edge.to);
      if (!from || !to) throw new Error('missing node');
      for (const node of nodesBetween(from, to)) {
        expect(
          Math.abs(node.x - from.x),
          `${edge.from} to ${edge.to} crosses ${node.id}`
        ).toBeGreaterThan(NODE_HALF.width);
      }
    }
  });

  it('never draws a straight edge through another node', () => {
    for (const edge of MAP_EDGES) {
      const from = findNode(edge.from);
      const to = findNode(edge.to);
      if (!from || !to) throw new Error('missing node');
      const path = edgeGeometry(from, to).path;
      if (sameRowBetween(from, to).length) {
        expect(path, `${edge.from} to ${edge.to}`).toContain(' C ');
      }
    }
  });

  it('links products to each other where one reads from another', () => {
    const between = MAP_EDGES.filter(isProductEdge).map(
      (edge) => `${edge.from} ${edge.label} ${edge.to}`
    );
    expect(between).toEqual([
      'portfolio checks standupless',
      'portfolio checks carmodpicker',
      'omnissiah plans on control-plane',
      'standupless plans on control-plane',
    ]);
  });

  it('shows each product edge label clear of the labels beside it', () => {
    for (const node of MAP_NODES) {
      const boxes = MAP_EDGES.filter((edge) => edgeTouches(edge, node.id)).map(
        labelBox
      );
      boxes.forEach((a, index) => {
        for (const b of boxes.slice(index + 1)) {
          if (!a.product && !b.product) continue;
          const apart =
            a.right <= b.left ||
            b.right <= a.left ||
            a.bottom <= b.top ||
            b.bottom <= a.top;
          expect(apart, `${a.name} overlaps ${b.name}`).toBe(true);
        }
      });
    }
  });

  it('keeps every product edge label clear of the node boxes', () => {
    for (const edge of MAP_EDGES.filter(isProductEdge)) {
      const label = labelBox(edge);
      for (const node of MAP_NODES) {
        const clear =
          label.right <= node.x - NODE_HALF.width ||
          label.left >= node.x + NODE_HALF.width ||
          label.bottom <= node.y - NODE_HALF.height ||
          label.top >= node.y + NODE_HALF.height;
        expect(clear, `${label.name} under ${node.id}`).toBe(true);
      }
    }
  });

  it('gives every product with a project card a node on the map', () => {
    const mapped = new Set(
      MAP_NODES.map((node) => nodeCaseStudySlug(node)).filter(Boolean)
    );
    const missing = getProjects()
      .map((project) => project.slug)
      .filter(
        (slug): slug is string =>
          Boolean(slug) && !PROJECTS_WITHOUT_MAP_NODE.has(slug ?? '')
      )
      .filter((slug) => !mapped.has(slug));
    expect(missing).toEqual([]);
  });
});

describe('nodeDescription', () => {
  it('names the node, its facts and its connections', () => {
    const node = findNode('aws-org');
    if (!node) throw new Error('missing node');
    const text = nodeDescription(node);
    expect(text.startsWith(`${node.label}, ${node.kind}.`)).toBe(true);
    expect(text).toContain('Connections:');
  });

  it('reads a product edge from both ends', () => {
    const portfolio = findNode('portfolio');
    const standupless = findNode('standupless');
    if (!portfolio || !standupless) throw new Error('missing node');
    expect(nodeDescription(portfolio)).toContain('checks Standupless');
    expect(nodeDescription(standupless)).toContain('Portfolio checks it');
  });
});
