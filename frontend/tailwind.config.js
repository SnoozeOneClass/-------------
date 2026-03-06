/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#eef2ff',
          100: '#e0e7ff',
          200: '#c7d2fe',
          300: '#a5b4fc',
          400: '#818cf8',
          500: '#6366f1',
          600: '#4f46e5',
          700: '#4338ca',
          800: '#3730a3',
          900: '#312e81',
        },
        user: {
          bg: '#10b981',
          gradient: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
        },
        assistant: {
          bg: '#ffffff',
          border: '#e5e7eb',
        }
      },
      boxShadow: {
        'user': '0 4px 12px rgba(16, 185, 129, 0.35)',
        'assistant': '0 2px 8px rgba(0, 0, 0, 0.06)',
      },
      borderRadius: {
        'user': '18px 18px 4px 18px',
        'assistant': '18px 18px 18px 4px',
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease',
        'typing': 'typing 1.4s infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        typing: {
          '0%, 60%, 100%': { transform: 'translateY(0)', opacity: '0.4' },
          '30%': { transform: 'translateY(-4px)', opacity: '1' },
        },
      },
    },
  },
  plugins: [
    require('@tailwindcss/typography'),
  ],
}
