/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        'nse-green': '#16a34a',
        'nse-red': '#dc2626',
        'nse-grey': '#6b7280',
        'nse-blue': '#2563eb',
      },
    },
  },
  plugins: [require('@tailwindcss/forms')],
};
