"use client";

import { Card, CardContent } from "@/components/ui/card";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Button } from "@/components/ui/button";
import type { Diagram } from "@/types/diagram";
import Link from "next/link";

interface Props {
  readonly diagram: Diagram;
  readonly onDelete: (id: string) => void;
  readonly onDuplicate: (id: string) => void;
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  const now = new Date();
  const diffMs = now.getTime() - d.getTime();
  const diffMin = Math.floor(diffMs / 60000);
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHrs = Math.floor(diffMin / 60);
  if (diffHrs < 24) return `${diffHrs}h ago`;
  return `${Math.floor(diffHrs / 24)}d ago`;
}

export function DiagramCard({ diagram, onDelete, onDuplicate }: Props) {
  return (
    <Card className="hover:shadow-md transition-shadow">
      <Link href={`/editor/${diagram.id}`}>
        <div className="h-32 bg-muted flex items-center justify-center text-muted-foreground text-sm">
          {diagram.thumbnail_url ? (
            <img
              src={diagram.thumbnail_url}
              alt={diagram.title}
              className="w-full h-full object-cover"
            />
          ) : (
            "No preview"
          )}
        </div>
      </Link>
      <CardContent className="p-3">
        <div className="flex items-center justify-between">
          <div className="min-w-0 flex-1">
            <h3 className="font-medium text-sm truncate">{diagram.title}</h3>
            <p className="text-xs text-muted-foreground">
              {diagram.diagram_type} &middot; {formatDate(diagram.updated_at)}
            </p>
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger
              render={<Button variant="ghost" size="icon-sm" />}
            >
              &hellip;
            </DropdownMenuTrigger>
            <DropdownMenuContent>
              <DropdownMenuItem onClick={() => onDuplicate(diagram.id)}>
                Duplicate
              </DropdownMenuItem>
              <DropdownMenuItem
                onClick={() => onDelete(diagram.id)}
                className="text-destructive"
              >
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardContent>
    </Card>
  );
}
