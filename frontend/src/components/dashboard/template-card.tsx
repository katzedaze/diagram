"use client";

import { Card, CardContent } from "@/components/ui/card";
import type { Template } from "@/lib/api/templates";

interface Props {
  readonly template: Template;
  readonly onUse: (id: string) => void;
}

export function TemplateCard({ template, onUse }: Props) {
  return (
    <Card
      className="cursor-pointer hover:shadow-md transition-shadow"
      onClick={() => onUse(template.id)}
    >
      <div className="h-24 bg-muted flex items-center justify-center text-muted-foreground text-xs">
        {template.diagram_type}
      </div>
      <CardContent className="p-3">
        <h3 className="font-medium text-sm truncate">{template.title}</h3>
        <p className="text-xs text-muted-foreground">
          {template.description || template.diagram_type}
        </p>
      </CardContent>
    </Card>
  );
}
