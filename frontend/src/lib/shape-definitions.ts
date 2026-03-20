export interface ShapeDefinition {
  type: string;
  label: string;
  category: string;
  icon: string;
}

export const shapeDefinitions: ShapeDefinition[] = [
  // Flowchart
  { type: "process", label: "Process", category: "flowchart", icon: "\u25AD" },
  { type: "decision", label: "Decision", category: "flowchart", icon: "\u25C7" },
  { type: "startend", label: "Start/End", category: "flowchart", icon: "\u2B2D" },
  { type: "io", label: "I/O", category: "flowchart", icon: "\u25B1" },
  { type: "subprocess", label: "Subprocess", category: "flowchart", icon: "\u25A3" },
  // ERD
  { type: "entity", label: "Entity", category: "erd", icon: "\u25A4" },
  { type: "relationship", label: "Relationship", category: "erd", icon: "\u25C6" },
  // UML
  { type: "class", label: "Class", category: "uml", icon: "\u25A6" },
  { type: "actor", label: "Actor", category: "uml", icon: "\uD83E\uDDD1" },
  { type: "lifeline", label: "Lifeline", category: "uml", icon: "\u23D0" },
  { type: "usecase", label: "Use Case", category: "uml", icon: "\u2B2E" },
  // Network
  { type: "server", label: "Server", category: "network", icon: "\uD83D\uDDA5" },
  { type: "database", label: "Database", category: "network", icon: "\uD83D\uDDC4" },
  { type: "cloud", label: "Cloud", category: "network", icon: "\u2601" },
  { type: "router", label: "Router", category: "network", icon: "\uD83D\uDCE1" },
  { type: "firewall", label: "Firewall", category: "network", icon: "\uD83D\uDEE1" },
  // Generic
  { type: "rectangle", label: "Rectangle", category: "generic", icon: "\u25AD" },
  { type: "circle", label: "Circle", category: "generic", icon: "\u25CB" },
  { type: "diamond", label: "Diamond", category: "generic", icon: "\u25C7" },
  { type: "text", label: "Text", category: "generic", icon: "T" },
  { type: "image", label: "Image", category: "generic", icon: "\uD83D\uDDBC" },
];

export const shapeCategories = [
  ...new Set(shapeDefinitions.map((s) => s.category)),
];
