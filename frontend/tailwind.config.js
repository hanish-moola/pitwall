/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // F1 themed colors
        'f1-red': '#E10600',
        'f1-black': '#15151E',
        'f1-gray': '#38383F',
        'f1-white': '#FFFFFF',
        // Tyre colors
        'tyre-soft': '#FF0000',
        'tyre-medium': '#FFF200',
        'tyre-hard': '#FFFFFF',
        'tyre-inter': '#39B54A',
        'tyre-wet': '#0072BC',
      },
      fontFamily: {
        'f1': ['Formula1', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
