// Design tokens — single source of truth for visual identity.
// Tailwind extends from here (web) and the same object can be imported
// in React Native StyleSheet / Taro styles for cross-platform parity.
export const tokens = {
  colors: {
    bg: "#0B0D10",
    surface: "#14171C",
    surfaceAlt: "#1B1F26",
    border: "#262B33",
    text: "#E7ECF3",
    textMuted: "#8A93A2",
    accent: "#FFB347", // narrative orange
    success: "#3DDC97",
    warn: "#FFD166",
    danger: "#FF6B6B",
    stage: {
      emerging: "#7AA3FF",
      accelerating: "#3DDC97",
      consensus: "#FFD166",
      crowded: "#FF8A65",
      fading: "#8A93A2",
    },
  },
  fonts: {
    sans: ["ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "Roboto"],
    mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
  },
  radius: {
    sm: "6px",
    md: "10px",
    lg: "16px",
    xl: "22px",
  },
  spacing: {
    "0.5": "2px",
    "13": "52px",
    "18": "72px",
  },
} as const;

export type StageColors = typeof tokens.colors.stage;
