import { toPng, toSvg, toJpeg } from "html-to-image";

export async function exportToPng(
  element: HTMLElement,
  filename: string = "diagram.png",
): Promise<void> {
  const dataUrl = await toPng(element, { quality: 1.0, pixelRatio: 2 });
  downloadDataUrl(dataUrl, filename);
}

export async function exportToSvg(
  element: HTMLElement,
  filename: string = "diagram.svg",
): Promise<void> {
  const dataUrl = await toSvg(element);
  downloadDataUrl(dataUrl, filename);
}

export async function exportToJpeg(
  element: HTMLElement,
  filename: string = "diagram.jpg",
): Promise<void> {
  const dataUrl = await toJpeg(element, { quality: 0.95, pixelRatio: 2 });
  downloadDataUrl(dataUrl, filename);
}

function downloadDataUrl(dataUrl: string, filename: string): void {
  const link = document.createElement("a");
  link.download = filename;
  link.href = dataUrl;
  link.click();
}
