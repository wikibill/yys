/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#0f172a",
        muted: "#64748b",
        paper: "#f8fbff",
        porcelain: "#ffffff",
        cinnabar: "#2563eb",
        amberglow: "#38bdf8",
        line: "#dbeafe",
        price: "#1d4ed8",
        speed: "#0284c7",
        pve: "#2563eb",
        risk: "#dc2626",
        success: "#047857",
      },
      boxShadow: {
        soft: "0 20px 60px rgba(37, 99, 235, 0.10)",
        card: "0 12px 34px rgba(37, 99, 235, 0.08)",
      },
      backgroundImage: {
        "page-aura":
          "radial-gradient(circle at 18% 8%, rgba(56,189,248,.22), transparent 28%), radial-gradient(circle at 82% 0%, rgba(37,99,235,.14), transparent 28%), linear-gradient(180deg, #eff6ff 0%, #f8fbff 48%, #ffffff 100%)",
        "card-glow":
          "linear-gradient(135deg, rgba(255,255,255,.96), rgba(239,246,255,.86))",
      },
    },
  },
  plugins: [],
};
