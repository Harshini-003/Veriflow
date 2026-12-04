import React from "react";
import { motion } from "framer-motion";
import { Moon, Sun } from "lucide-react";
import { useTheme } from "../../context/ThemeContext";

interface Props {
  compact?: boolean;
}

export const ThemeToggle: React.FC<Props> = ({ compact = false }) => {
  const { isDark, toggleTheme } = useTheme();

  return (
    <motion.button
      type="button"
      whileTap={{ scale: 0.94 }}
      whileHover={{ scale: 1.02 }}
      onClick={toggleTheme}
      aria-label={isDark ? "Switch to Light Mode" : "Switch to Dark Mode"}
      title={isDark ? "Switch to Pristine Daylight (Light)" : "Switch to Obsidian Pulse (Dark)"}
      className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700/70 bg-white/80 dark:bg-slate-900/75 text-slate-700 dark:text-slate-200 hover:border-cyan-500/50 shadow-sm transition-colors text-xs font-semibold"
    >
      <motion.span
        key={isDark ? "dark" : "light"}
        initial={{ rotate: -25, opacity: 0 }}
        animate={{ rotate: 0, opacity: 1 }}
        transition={{ duration: 0.22 }}
        className={isDark ? "text-cyan-400" : "text-amber-500"}
      >
        {isDark ? <Moon className="h-3.5 w-3.5" /> : <Sun className="h-3.5 w-3.5" />}
      </motion.span>
      {!compact && <span>{isDark ? "Obsidian" : "Daylight"}</span>}
    </motion.button>
  );
};
