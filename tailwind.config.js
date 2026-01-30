/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './templates/**/*.html',
    './static/**/*.js'
  ],
  darkMode: ['class', '[data-theme="dark"]'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'Arial', 'sans-serif'],
      },
      borderRadius: {
        xl: '16px',
        '2xl': '20px'
      },
      boxShadow: {
        sm: '0 1px 2px rgba(15, 23, 42, 0.08)',
        md: '0 8px 20px rgba(15, 23, 42, 0.08)',
      },
      colors: {
        border: 'rgb(226 232 240 / 0.6)',
      }
    },
  },
  plugins: [],
};
