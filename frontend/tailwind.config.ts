import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-plus-jakarta)", "Plus Jakarta Sans", "Inter", "system-ui", "sans-serif"],
      },
      colors: {
        navy: {
          950: "#07101E",
          900: "#0B1628",
          800: "#0F223D",
          700: "#173054",
          600: "#24426D",
        },
        teal: {
          500: "#14B8A6",
          600: "#0D9488",
          700: "#0F766E",
        },
        electric: {
          500: "#3B82F6",
          600: "#2563EB",
          700: "#1D4ED8",
        },
        ivory: "#FAF8F5",
        surface: "#FFFFFF",
      },
      boxShadow: {
        subtle: "0 1px 2px rgba(15, 34, 61, 0.05), 0 1px 3px rgba(15, 34, 61, 0.04)",
        card: "0 4px 16px -4px rgba(15, 34, 61, 0.06), 0 1px 3px rgba(15, 34, 61, 0.04)",
        elevated: "0 16px 40px -12px rgba(11, 22, 40, 0.14)",
      },
    },
  },
  plugins: [],
};

export default config;
