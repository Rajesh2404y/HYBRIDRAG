import type { Config } from "tailwindcss";

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "sans-serif"],
      },
      colors: {
        // Core surfaces
        ink:   "#09090b",
        cloud: "#fafafa",
        // Brand
        indigo: {
          DEFAULT: "#6366f1",
          50:  "#eef2ff",
          100: "#e0e7ff",
          400: "#818cf8",
          500: "#6366f1",
          600: "#4f46e5",
          700: "#4338ca",
        },
        violet: {
          DEFAULT: "#8b5cf6",
          400: "#a78bfa",
          500: "#8b5cf6",
          600: "#7c3aed",
        },
        cyan: {
          DEFAULT: "#06b6d4",
          400: "#22d3ee",
          500: "#06b6d4",
        },
        // Semantic
        accent:  "#6366f1",
        surface: "rgba(255,255,255,0.04)",
        line:    "rgba(255,255,255,0.08)",
        "line-light": "rgba(0,0,0,0.08)",
        muted:   "#71717a",
      },
      backgroundImage: {
        "gradient-brand":  "linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #06b6d4 100%)",
        "gradient-subtle": "linear-gradient(135deg, rgba(99,102,241,0.12) 0%, rgba(139,92,246,0.08) 100%)",
        "gradient-dark":   "linear-gradient(180deg, #09090b 0%, #0d0d14 100%)",
        "gradient-mesh":   "radial-gradient(ellipse 80% 50% at 50% -20%, rgba(99,102,241,0.18) 0%, transparent 60%)",
        "gradient-glow":   "radial-gradient(ellipse 60% 40% at 50% 0%, rgba(139,92,246,0.15) 0%, transparent 70%)",
      },
      boxShadow: {
        "glass":    "0 0 0 1px rgba(255,255,255,0.06), 0 8px 32px rgba(0,0,0,0.32)",
        "glass-sm": "0 0 0 1px rgba(255,255,255,0.06), 0 2px 8px rgba(0,0,0,0.24)",
        "glow":     "0 0 24px rgba(99,102,241,0.35)",
        "glow-sm":  "0 0 12px rgba(99,102,241,0.25)",
        "panel":    "0 1px 0 rgba(255,255,255,0.06) inset, 0 24px 64px rgba(0,0,0,0.4)",
        "card":     "0 1px 3px rgba(0,0,0,0.12), 0 1px 2px rgba(0,0,0,0.08)",
        "card-dark":"0 0 0 1px rgba(255,255,255,0.06), 0 4px 16px rgba(0,0,0,0.3)",
      },
      borderRadius: {
        "2xl": "1rem",
        "3xl": "1.5rem",
        "4xl": "2rem",
      },
      animation: {
        "fade-in":      "fadeIn 0.4s ease forwards",
        "slide-up":     "slideUp 0.4s cubic-bezier(0.16,1,0.3,1) forwards",
        "pulse-slow":   "pulse 3s cubic-bezier(0.4,0,0.6,1) infinite",
        "shimmer":      "shimmer 2s linear infinite",
        "glow-pulse":   "glowPulse 2s ease-in-out infinite",
        "spin-slow":    "spin 3s linear infinite",
        "bounce-dot":   "bounceDot 1.4s ease-in-out infinite",
      },
      keyframes: {
        fadeIn:    { from: { opacity: "0" }, to: { opacity: "1" } },
        slideUp:   { from: { opacity: "0", transform: "translateY(12px)" }, to: { opacity: "1", transform: "translateY(0)" } },
        shimmer:   { from: { backgroundPosition: "-200% 0" }, to: { backgroundPosition: "200% 0" } },
        glowPulse: { "0%,100%": { opacity: "0.6" }, "50%": { opacity: "1" } },
        bounceDot: {
          "0%,80%,100%": { transform: "scale(0)", opacity: "0.3" },
          "40%":          { transform: "scale(1)",   opacity: "1" },
        },
      },
      transitionTimingFunction: {
        spring: "cubic-bezier(0.16, 1, 0.3, 1)",
      },
    },
  },
  plugins: [],
} satisfies Config;
