import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatTimestamp(timestamp: string): string {
  const date = new Date(timestamp);
  return date.toLocaleTimeString("en-US", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
}
//I need an IVR for my car workshop to get feedback from user after servicing their car.
export function getAgentColor(agentName: string): string {
  const colors: Record<string, string> = {
    requirement_analyzer: "bg-blue-100 text-blue-700",
    flow_designer: "bg-purple-100 text-purple-700",
    validator: "bg-amber-100 text-amber-700",
    optimizer: "bg-pink-100 text-pink-700",
    exporter: "bg-green-100 text-green-700",
    Pipeline: "bg-gray-100 text-gray-700",
    // Keep PascalCase variants for backward compatibility
    RequirementAnalyzer: "bg-blue-100 text-blue-700",
    FlowDesigner: "bg-purple-100 text-purple-700",
    ValidationAgent: "bg-amber-100 text-amber-700",
    OptimizationAgent: "bg-pink-100 text-pink-700",
    ExporterAgent: "bg-green-100 text-green-700",
  };
  return colors[agentName] || "bg-gray-100 text-gray-700";
}

export function getNodeTypeIcon(type: string): string {
  const icons: Record<string, string> = {
    menu: "List",
    action: "Play",
    transfer: "PhoneCall",
    exit: "PhoneOff",
    retry: "RefreshCw",
    fallback: "AlertTriangle",
  };
  return icons[type] || "Circle";
}

export function truncateText(text: string, maxLength: number = 50): string {
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength - 3) + "...";
}

export function downloadJSON(data: any, filename: string) {
  const jsonStr = JSON.stringify(data, null, 2);
  const blob = new Blob([jsonStr], { type: "application/json" });
  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);

  URL.revokeObjectURL(url);
}
