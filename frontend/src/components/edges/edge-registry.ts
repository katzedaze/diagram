import { StraightEdge } from "./StraightEdge";
import { BezierEdge } from "./BezierEdge";
import { StepEdge } from "./StepEdge";
import { ERRelationEdge } from "./ERRelationEdge";
import { UMLAssociationEdge } from "./UMLAssociationEdge";
import { AnimatedEdge } from "./AnimatedEdge";

export const edgeTypes = {
  straight: StraightEdge,
  bezier: BezierEdge,
  step: StepEdge,
  erRelation: ERRelationEdge,
  umlAssociation: UMLAssociationEdge,
  animated: AnimatedEdge,
} as const;
