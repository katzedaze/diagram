"use client";

import { useState, useEffect } from "react";
import {
  listTemplates,
  useTemplate,
  type Template,
} from "@/lib/api/templates";
import { TemplateCard } from "./template-card";
import { useRouter } from "next/navigation";

export function TemplateGallery() {
  const [templates, setTemplates] = useState<Template[]>([]);
  const router = useRouter();

  useEffect(() => {
    listTemplates()
      .then((data) => setTemplates(data.items))
      .catch(() => {});
  }, []);

  const handleUse = async (templateId: string) => {
    const template = templates.find((t) => t.id === templateId);
    if (!template) return;
    const diagram = await useTemplate(templateId, `${template.title} Copy`);
    router.push(`/editor/${diagram.id}`);
  };

  if (templates.length === 0) return null;

  return (
    <div>
      <h2 className="text-lg font-semibold mb-3">Templates</h2>
      <div className="grid grid-cols-4 gap-3">
        {templates.map((t) => (
          <TemplateCard key={t.id} template={t} onUse={handleUse} />
        ))}
      </div>
    </div>
  );
}
