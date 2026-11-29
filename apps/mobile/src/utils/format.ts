export const formatDate = (date: string | Date, format: "short" | "long" | "relative" = "short"): string => {
  const d = new Date(date);
  const now = new Date();

  switch (format) {
    case "short":
      return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
    case "long":
      return d.toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric" });
    case "relative":
      const diffMs = d.getTime() - now.getTime();
      const diffDays = Math.round(diffMs / (1000 * 60 * 60 * 24));
      if (diffDays === 0) return "Today";
      if (diffDays === 1) return "Tomorrow";
      if (diffDays === -1) return "Yesterday";
      if (diffDays > 0 && diffDays < 7) return `In ${diffDays} days`;
      if (diffDays < 0 && diffDays > -7) return `${Math.abs(diffDays)} days ago`;
      return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
  }
};

export const formatTime = (seconds: number): string => {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
};

export const formatPhone = (phone: string): string => {
  const cleaned = phone.replace(/\D/g, "");
  if (cleaned.startsWith("91") && cleaned.length === 12) {
    return `+91 ${cleaned.slice(2, 7)} ${cleaned.slice(7)}`;
  }
  return phone;
};

export const getInitials = (name: string): string => {
  return name
    .split(" ")
    .map((n) => n[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);
};