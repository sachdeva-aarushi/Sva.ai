import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export type UrgencyLevel = "routine" | "same-day" | "immediate" | "emergency";

export function getUrgencyBadgeClasses(urgency: UrgencyLevel): string {
  switch (urgency) {
    case "routine":
      return "border border-neutral-300 bg-white text-neutral-800 font-medium";
    case "same-day":
      return "border border-neutral-300 bg-neutral-200 text-neutral-900 font-medium";
    case "immediate":
      return "border border-neutral-900 bg-neutral-900 text-white font-medium";
    case "emergency":
      // Clinical safety exception: Solid red
      return "border border-red-600 bg-red-600 text-white font-semibold";
    default:
      return "border border-neutral-300 bg-neutral-100 text-neutral-700";
  }
}

export function formatINR(amount: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

export function formatIndianPhone(phone: string): string {
  const cleaned = phone.replace(/\D/g, "");
  if (cleaned.length === 10) {
    return `+91 ${cleaned.slice(0, 5)} ${cleaned.slice(5)}`;
  }
  if (cleaned.length === 12 && cleaned.startsWith("91")) {
    return `+91 ${cleaned.slice(2, 7)} ${cleaned.slice(7)}`;
  }
  return phone;
}

export function formatTimeAgo(timestamp: string | number | Date): string {
  const date = new Date(timestamp);
  const now = new Date();
  const diffInSeconds = Math.floor((now.getTime() - date.getTime()) / 1000);

  if (diffInSeconds < 60) return `${diffInSeconds}s ago`;
  const diffInMinutes = Math.floor(diffInSeconds / 60);
  if (diffInMinutes < 60) return `${diffInMinutes}m ago`;
  const diffInHours = Math.floor(diffInMinutes / 60);
  if (diffInHours < 24) return `${diffInHours}h ago`;
  return `${Math.floor(diffInHours / 24)}d ago`;
}
