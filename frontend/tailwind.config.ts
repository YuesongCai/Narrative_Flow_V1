import type { Config } from "tailwindcss";
import { tokens } from "./src/lib/core/design-tokens";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: tokens.colors,
      fontFamily: {
        sans: tokens.fonts.sans,
        mono: tokens.fonts.mono,
      },
      borderRadius: tokens.radius,
      spacing: tokens.spacing,
    },
  },
  plugins: [],
};
export default config;
