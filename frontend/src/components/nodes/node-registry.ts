import { ProcessNode } from './flowchart/ProcessNode';
import { DecisionNode } from './flowchart/DecisionNode';
import { StartEndNode } from './flowchart/StartEndNode';
import { IONode } from './flowchart/IONode';
import { SubprocessNode } from './flowchart/SubprocessNode';
import { EntityNode } from './erd/EntityNode';
import { RelationshipNode } from './erd/RelationshipNode';
import { ClassNode } from './uml/ClassNode';
import { ActorNode } from './uml/ActorNode';
import { LifelineNode } from './uml/LifelineNode';
import { UseCaseNode } from './uml/UseCaseNode';
import { ServerNode } from './network/ServerNode';
import { DatabaseNode } from './network/DatabaseNode';
import { CloudNode } from './network/CloudNode';
import { RouterNode } from './network/RouterNode';
import { FirewallNode } from './network/FirewallNode';
import { RectangleNode } from './generic/RectangleNode';
import { CircleNode } from './generic/CircleNode';
import { DiamondNode } from './generic/DiamondNode';
import { TextNode } from './generic/TextNode';
import { ImageNode } from './generic/ImageNode';

export const nodeTypes = {
  process: ProcessNode,
  decision: DecisionNode,
  startend: StartEndNode,
  io: IONode,
  subprocess: SubprocessNode,
  entity: EntityNode,
  relationship: RelationshipNode,
  class: ClassNode,
  actor: ActorNode,
  lifeline: LifelineNode,
  usecase: UseCaseNode,
  server: ServerNode,
  database: DatabaseNode,
  cloud: CloudNode,
  router: RouterNode,
  firewall: FirewallNode,
  rectangle: RectangleNode,
  circle: CircleNode,
  diamond: DiamondNode,
  text: TextNode,
  image: ImageNode,
} as const;
