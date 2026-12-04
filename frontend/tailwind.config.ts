import type { Config } from "tailwindcss";

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#070B14",
        daylight: "#F8FAFC",
        panel: "#0F172A",
        sapphire: "#3B82F6",
        cyanPulse: "#06B6D4",
        indigoPulse: "#6366F1",
        emeraldSafe: "#10B981",
        amberWarn: "#F59E0B",
        crimsonAlert: "#EF4444",
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "Inter", "system-ui", "sans-serif"],
        display: ['"Space Grotesk"', '"Plus Jakarta Sans"', "sans-serif"],
        mono: ['"JetBrains Mono"', "monospace"],
      },
    },
  },
  plugins: [],
} satisfies Config;
