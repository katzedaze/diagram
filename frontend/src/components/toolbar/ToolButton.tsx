"use client";

import { cn } from "@/lib/utils";

interface Props {
  icon: string;
  label: string;
  active: boolean;
  onClick: () => void;
}

export function ToolButton({ icon, label, active, onClick }: Props) {
  return (
    <button
      onClick={onClick}
      title={label}
      className={cn(
        "px-2 py-1 rounded text-sm border",
        active
          ? "bg-primary text-primary-foreground"
          : "bg-background hover:bg-accent",
      )}
    >
      {icon}
    </button>
  );
}
