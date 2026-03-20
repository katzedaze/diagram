export function getDiffNodeStyle(
  changeType: "added" | "removed" | "changed",
): Record<string, string | number> {
  switch (changeType) {
    case "added":
      return {
        border: "3px solid #22c55e",
        boxShadow: "0 0 10px rgba(34,197,94,0.3)",
      };
    case "removed":
      return {
        border: "3px solid #ef4444",
        boxShadow: "0 0 10px rgba(239,68,68,0.3)",
        opacity: 0.5,
      };
    case "changed":
      return {
        border: "3px solid #eab308",
        boxShadow: "0 0 10px rgba(234,179,8,0.3)",
      };
  }
}
