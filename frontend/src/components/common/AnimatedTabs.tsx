import { motion } from "framer-motion";

export interface TabOption<T extends string> {
  id: T;
  label: string;
}

interface AnimatedTabsProps<T extends string> {
  options: TabOption<T>[];
  value: T;
  onChange: (next: T) => void;
  layoutGroupId: string;
}

export function AnimatedTabs<T extends string>({
  options,
  value,
  onChange,
  layoutGroupId,
}: AnimatedTabsProps<T>) {
  return (
    <div className="inline-flex flex-wrap items-center gap-1 p-1 rounded-xl bg-slate-100 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-700/60">
      {options.map((opt) => {
        const active = opt.id === value;
        return (
          <button
            key={opt.id}
            type="button"
            onClick={() => onChange(opt.id)}
            className={`relative px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
              active
                ? "text-white dark:text-slate-950"
                : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100"
            }`}
          >
            {active && (
              <motion.span
                layoutId={layoutGroupId}
                transition={{ type: "spring", stiffness: 380, damping: 30 }}
                className="absolute inset-0 rounded-lg bg-gradient-to-r from-cyan-600 to-indigo-600 dark:from-cyan-400 dark:to-indigo-400 shadow-sm"
              />
            )}
            <span className="relative z-10">{opt.label}</span>
          </button>
        );
      })}
    </div>
  );
}
