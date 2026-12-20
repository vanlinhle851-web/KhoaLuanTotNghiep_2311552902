/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    screens: { xs: "420px", sm: "640px", md: "768px", lg: "1024px", xl: "1280px", "2xl": "1536px" },
    extend: {
      fontFamily: {
        sans: ['"Be Vietnam Pro"', "system-ui", "-apple-system", '"Segoe UI"', "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "Consolas", "monospace"],
      },
      colors: {
        // Mặt đường nhựa: thanh điều hướng
        asphalt: { 950: "#0D1014", 900: "#14181E", 800: "#1D232B", 700: "#29313B", 600: "#3A4450", 500: "#55606E", 400: "#8A94A1", 300: "#B4BCC6" },
        // Nền bê tông sáng + mực
        paper: { DEFAULT: "#F3F2EE", deep: "#EAE8E1", line: "#DEDBD2", soft: "#F8F7F4" },
        ink: { DEFAULT: "#15181C", 2: "#454B54", 3: "#676D77", 4: "#9399A2" },
        // Hệ màu biển báo (khớp GROUP_COLORS của backend)
        sign: {
          red: "#D92D20", "red-deep": "#B42318", "red-soft": "#FEF3F2",
          amber: "#F79009", "amber-deep": "#B54708", "amber-soft": "#FFFAEB",
          blue: "#1570EF", "blue-deep": "#175CD3", "blue-soft": "#EFF8FF",
          green: "#079455", "green-deep": "#067647", "green-soft": "#ECFDF3",
          gray: "#667085", violet: "#7A5AF8",
        },
        lane: "#FDB022",
      },
      boxShadow: {
        plate: "0 1px 0 rgba(21,24,28,0.04), 0 1px 2px rgba(21,24,28,0.06)",
        lift: "0 8px 24px -8px rgba(21,24,28,0.18), 0 2px 6px rgba(21,24,28,0.06)",
        modal: "0 24px 64px -16px rgba(13,16,20,0.45)",
      },
      borderRadius: { plate: "10px" },
      keyframes: {
        "fade-up": { from: { opacity: "0", transform: "translateY(6px)" }, to: { opacity: "1", transform: "translateY(0)" } },
        "fade-in": { from: { opacity: "0" }, to: { opacity: "1" } },
        "scan": { "0%": { transform: "translateY(-100%)" }, "100%": { transform: "translateY(100%)" } },
        "lane-move": { from: { backgroundPositionY: "0" }, to: { backgroundPositionY: "36px" } },
      },
      animation: {
        "fade-up": "fade-up 0.32s cubic-bezier(0.2, 0.7, 0.2, 1) both",
        "fade-in": "fade-in 0.2s ease-out both",
        "scan": "scan 1.6s linear infinite",
        "lane-move": "lane-move 0.9s linear infinite",
      },
    },
  },
  plugins: [],
};
