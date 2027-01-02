/** The drawing space the map's coordinates are measured in. */
export const MAP_VIEWBOX = { width: 1000, height: 600 } as const;

/** The three bands of the map, from top to bottom. */
export type MapTier = 'products' | 'shared' | 'aws';

/** One box on the system map. */
export interface MapNode {
  id: string;
  label: string;
  kind: string;
  tier: MapTier;
  x: number;
  y: number;
  facts: string[];
  href?: string;
  figureId?: string;
}

/** One labelled connection between two nodes. */
export interface MapEdge {
  from: string;
  to: string;
  label: string;
}

/** The label and vertical centre of each band. */
export const MAP_TIERS: { id: MapTier; label: string; y: number }[] = [
  { id: 'products', label: 'Products', y: 90 },
  { id: 'shared', label: 'Shared packages', y: 370 },
  { id: 'aws', label: 'AWS organisation', y: 520 },
];

/** Every node on the map, in reading order. */
export const MAP_NODES: MapNode[] = [
  {
    id: 'standupless',
    label: 'Standupless',
    kind: 'Issue tracker',
    tier: 'products',
    x: 400,
    y: 80,
    facts: ['294 routes', '22 tables', '~300 MCP tools'],
    href: '/work/standupless',
    figureId: 'status-standupless',
  },
  {
    id: 'carmodpicker',
    label: 'CarModPicker',
    kind: 'Build tracker',
    tier: 'products',
    x: 600,
    y: 80,
    facts: ['150 routes', '27 tables', 'MV3 extension'],
    href: '/work/carmodpicker',
    figureId: 'status-carmodpicker',
  },
  {
    id: 'portfolio',
    label: 'Portfolio',
    kind: 'This site',
    tier: 'products',
    x: 500,
    y: 220,
    facts: ['React on CloudFront', 'FastAPI on Lambda'],
    href: '/work/webbpulse-portfolio',
    figureId: 'status-portfolio',
  },
  {
    id: 'control-plane',
    label: 'Terraform plane',
    kind: 'Control plane',
    tier: 'products',
    x: 800,
    y: 80,
    facts: ['27 workspaces', '25 Fargate runners'],
    href: '/work/webbpulse-terraform',
  },
  {
    id: 'omnissiah',
    label: 'Omnissiah',
    kind: 'Agent orchestrator',
    tier: 'products',
    x: 200,
    y: 80,
    facts: ['In development', 'Claude Agent SDK'],
    href: '/work/omnissiah',
  },
  {
    id: 'watchlamp',
    label: 'Watchlamp',
    kind: 'Uptime monitoring',
    tier: 'products',
    x: 700,
    y: 220,
    facts: ['HTTP checks', 'Status pages'],
    href: '/work/watchlamp',
  },
  {
    id: 'spanwake',
    label: 'Spanwake',
    kind: 'Observability',
    tier: 'products',
    x: 100,
    y: 220,
    facts: ['Traces', 'Logs and metrics'],
    href: '/work/spanwake',
  },
  {
    id: 'webbpulse-site',
    label: 'WebbPulse Site',
    kind: 'Company site',
    tier: 'products',
    x: 300,
    y: 220,
    facts: ['Static React', 'CloudFront'],
  },
  {
    id: 'webbpulse-python',
    label: 'webbpulse',
    kind: 'Python package',
    tier: 'shared',
    x: 220,
    y: 380,
    facts: ['21 modules', '14 subpackages'],
    href: '/work/platform-packages',
    figureId: 'release-webbpulse-python',
  },
  {
    id: 'webbpulse-typescript',
    label: '@webbpulse/*',
    kind: 'TS packages',
    tier: 'shared',
    x: 450,
    y: 380,
    facts: ['14 packages', 'ESM only'],
    href: '/work/platform-packages',
    figureId: 'release-webbpulse-typescript',
  },
  {
    id: 'platform-modules',
    label: 'platform-modules',
    kind: 'TF modules',
    tier: 'shared',
    x: 680,
    y: 380,
    facts: ['32 modules', '48 examples'],
    href: '/work/platform-packages',
    figureId: 'release-terraform-aws-platform-modules',
  },
  {
    id: 'artifacts',
    label: 'Artifacts',
    kind: 'CodeArtifact, ECR',
    tier: 'aws',
    x: 300,
    y: 530,
    facts: ['5 repositories', '1 base image'],
    href: '/work/aws-organisation',
  },
  {
    id: 'aws-org',
    label: 'AWS organisation',
    kind: 'Accounts, guardrails',
    tier: 'aws',
    x: 700,
    y: 530,
    facts: ['22 accounts', '6 OUs', 'Cost kill switch'],
    href: '/work/aws-organisation',
  },
];

/** Every connection on the map. */
export const MAP_EDGES: MapEdge[] = [
  { from: 'standupless', to: 'webbpulse-python', label: 'imports' },
  { from: 'standupless', to: 'webbpulse-typescript', label: 'imports' },
  { from: 'standupless', to: 'platform-modules', label: 'uses modules' },
  { from: 'carmodpicker', to: 'webbpulse-python', label: 'imports' },
  { from: 'carmodpicker', to: 'webbpulse-typescript', label: 'imports' },
  { from: 'carmodpicker', to: 'platform-modules', label: 'uses modules' },
  { from: 'portfolio', to: 'standupless', label: 'checks' },
  { from: 'portfolio', to: 'carmodpicker', label: 'checks' },
  { from: 'omnissiah', to: 'control-plane', label: 'plans on' },
  { from: 'standupless', to: 'control-plane', label: 'plans on' },
  { from: 'portfolio', to: 'webbpulse-python', label: 'imports' },
  { from: 'portfolio', to: 'webbpulse-typescript', label: 'imports' },
  { from: 'portfolio', to: 'platform-modules', label: 'uses modules' },
  { from: 'control-plane', to: 'webbpulse-python', label: 'imports' },
  { from: 'control-plane', to: 'webbpulse-typescript', label: 'imports' },
  { from: 'control-plane', to: 'platform-modules', label: 'serves registry' },
  { from: 'watchlamp', to: 'webbpulse-python', label: 'imports' },
  { from: 'watchlamp', to: 'webbpulse-typescript', label: 'imports' },
  { from: 'watchlamp', to: 'platform-modules', label: 'uses modules' },
  { from: 'spanwake', to: 'webbpulse-python', label: 'imports' },
  { from: 'spanwake', to: 'webbpulse-typescript', label: 'imports' },
  { from: 'spanwake', to: 'platform-modules', label: 'uses modules' },
  { from: 'webbpulse-site', to: 'webbpulse-typescript', label: 'imports' },
  { from: 'webbpulse-site', to: 'platform-modules', label: 'uses modules' },
  { from: 'webbpulse-python', to: 'artifacts', label: 'publishes to' },
  { from: 'webbpulse-typescript', to: 'artifacts', label: 'publishes to' },
  { from: 'platform-modules', to: 'aws-org', label: 'provisions' },
  { from: 'control-plane', to: 'aws-org', label: 'applies to' },
  { from: 'artifacts', to: 'aws-org', label: 'runs in' },
];

/**
 * The node with `id`, if there is one.
 *
 * @param id - The node id.
 * @returns The node, or undefined.
 */
export function findNode(id: string): MapNode | undefined {
  return MAP_NODES.find((node) => node.id === id);
}

/**
 * The ids of every node one edge away from `id`.
 *
 * @param id - The node id.
 * @param edges - The edges to follow.
 * @returns The neighbouring node ids.
 */
export function connectedTo(
  id: string,
  edges: MapEdge[] = MAP_EDGES
): string[] {
  const ids = new Set<string>();
  for (const edge of edges) {
    if (edge.from === id) ids.add(edge.to);
    if (edge.to === id) ids.add(edge.from);
  }
  return [...ids];
}

/**
 * True when the edge touches the node `id`.
 *
 * @param edge - The edge to test.
 * @param id - The node id, or null for none.
 * @returns True when either end is `id`.
 */
export function edgeTouches(edge: MapEdge, id: string | null): boolean {
  return id !== null && (edge.from === id || edge.to === id);
}

/** The arrow keys the map moves focus with. */
export type MapDirection = 'up' | 'down' | 'left' | 'right';

/**
 * The nearest node from `fromId` in `direction`, or undefined at an edge.
 *
 * Distance along the direction counts fully and sideways drift counts double,
 * so a node straight ahead wins over a closer one off to the side.
 *
 * @param fromId - The node to move from.
 * @param direction - The arrow key direction.
 * @param nodes - The nodes to choose among.
 * @returns The nearest node id that way, or undefined.
 */
export function nearestInDirection(
  fromId: string,
  direction: MapDirection,
  nodes: MapNode[] = MAP_NODES
): MapNode | undefined {
  const from = nodes.find((node) => node.id === fromId);
  if (!from) return undefined;
  let best: MapNode | undefined;
  let bestScore = Infinity;
  for (const node of nodes) {
    if (node.id === from.id) continue;
    const dx = node.x - from.x;
    const dy = node.y - from.y;
    const along =
      direction === 'right'
        ? dx
        : direction === 'left'
          ? -dx
          : direction === 'down'
            ? dy
            : -dy;
    const across = direction === 'left' || direction === 'right' ? dy : dx;
    if (along <= 0) continue;
    const score = along + Math.abs(across) * 2;
    if (score < bestScore) {
      bestScore = score;
      best = node;
    }
  }
  return best;
}

/** Half the width and height of a node box, in map units. */
export const NODE_HALF = { width: 88, height: 50 } as const;

/** The gap kept between a straight drop and the node it passes. */
export const DROP_CLEARANCE = 6;

/** How far below its row an arc between non-neighbours dips, in map units. */
export const ARC_DEPTH = 40;

/** Where an edge is drawn: its path, both endpoints and its midpoint. */
export interface EdgeGeometry {
  path: string;
  start: [number, number];
  end: [number, number];
  mid: [number, number];
}

/**
 * The nodes an edge has to pass between: every node, other than its ends,
 * that sits wholly between the two ends' rows.
 *
 * @param from - The edge's source node.
 * @param to - The edge's target node.
 * @param nodes - The nodes on the map.
 * @returns The nodes between the two ends.
 */
export function nodesBetween(
  from: MapNode,
  to: MapNode,
  nodes: MapNode[] = MAP_NODES
): MapNode[] {
  const top = Math.min(from.y, to.y) + NODE_HALF.height;
  const bottom = Math.max(from.y, to.y) - NODE_HALF.height;
  return nodes.filter(
    (node) =>
      node.id !== from.id &&
      node.id !== to.id &&
      node.y - NODE_HALF.height >= top &&
      node.y + NODE_HALF.height <= bottom
  );
}

/**
 * The nodes in the same row as an edge's two ends that sit between them.
 *
 * @param from - The edge's source node.
 * @param to - The edge's target node.
 * @param nodes - The nodes on the map.
 * @returns The nodes a straight run between the two ends would cross.
 */
export function sameRowBetween(
  from: MapNode,
  to: MapNode,
  nodes: MapNode[] = MAP_NODES
): MapNode[] {
  const left = Math.min(from.x, to.x);
  const right = Math.max(from.x, to.x);
  return nodes.filter(
    (node) =>
      node.id !== from.id &&
      node.id !== to.id &&
      Math.abs(node.y - from.y) < NODE_HALF.height * 2 &&
      node.x > left &&
      node.x < right
  );
}

/**
 * The drawing for an edge: a vertical S-curve between rows, a straight run
 * between the facing sides of two neighbours in one row, or an arc under the
 * row when other nodes sit between them. When other nodes sit
 * between the two rows, the edge first drops straight past them, through the
 * gap the layout leaves under its source, and curves only after.
 *
 * @param from - The edge's source node.
 * @param to - The edge's target node.
 * @param nodes - The nodes on the map, to route around.
 * @returns The SVG path with its start, end and midpoint.
 */
export function edgeGeometry(
  from: MapNode,
  to: MapNode,
  nodes: MapNode[] = MAP_NODES
): EdgeGeometry {
  if (from.y === to.y && sameRowBetween(from, to, nodes).length) {
    const y = from.y + NODE_HALF.height;
    const dip = y + ARC_DEPTH;
    return {
      path: `M ${from.x} ${y} C ${from.x} ${dip} ${to.x} ${dip} ${to.x} ${y}`,
      start: [from.x, y],
      end: [to.x, y],
      mid: [(from.x + to.x) / 2, y + (ARC_DEPTH * 3) / 4],
    };
  }
  if (from.y === to.y) {
    const right = to.x > from.x;
    const x1 = from.x + (right ? NODE_HALF.width : -NODE_HALF.width);
    const x2 = to.x + (right ? -NODE_HALF.width : NODE_HALF.width);
    return {
      path: `M ${x1} ${from.y} L ${x2} ${to.y}`,
      start: [x1, from.y],
      end: [x2, to.y],
      mid: [(x1 + x2) / 2, from.y],
    };
  }
  const down = to.y > from.y;
  const sign = down ? 1 : -1;
  const y1 = from.y + sign * NODE_HALF.height;
  const y2 = to.y - sign * NODE_HALF.height;
  const between = nodesBetween(from, to, nodes);
  const bend = between.length
    ? (down ? Math.max : Math.min)(
        ...between.map(
          (node) => node.y + sign * (NODE_HALF.height + DROP_CLEARANCE)
        )
      )
    : y1;
  const mid = (bend + y2) / 2;
  const drop = bend === y1 ? '' : ` L ${from.x} ${bend}`;
  return {
    path: `M ${from.x} ${y1}${drop} C ${from.x} ${mid} ${to.x} ${mid} ${to.x} ${y2}`,
    start: [from.x, y1],
    end: [to.x, y2],
    mid: [(from.x + to.x) / 2, mid],
  };
}

/**
 * The sentence a screen reader hears for a node, connections included.
 *
 * @param node - The node to describe.
 * @param edges - The edges to list connections from.
 * @returns The accessible description.
 */
export function nodeDescription(
  node: MapNode,
  edges: MapEdge[] = MAP_EDGES
): string {
  const links = edges
    .filter((edge) => edgeTouches(edge, node.id))
    .map((edge) => {
      const other = findNode(edge.from === node.id ? edge.to : edge.from);
      if (!other) return '';
      return edge.from === node.id
        ? `${edge.label} ${other.label}`
        : `${other.label} ${edge.label} it`;
    })
    .filter(Boolean);
  const parts = [`${node.label}, ${node.kind}`, node.facts.join(', ')];
  if (links.length) parts.push(`Connections: ${links.join('; ')}`);
  return `${parts.join('. ')}.`;
}

/**
 * The case study slug a node links to, if it links to one.
 *
 * @param node - The node.
 * @returns The slug, or undefined when the node links elsewhere or nowhere.
 */
export function nodeCaseStudySlug(node: MapNode): string | undefined {
  return node.href?.startsWith('/work/')
    ? node.href.slice('/work/'.length)
    : undefined;
}
