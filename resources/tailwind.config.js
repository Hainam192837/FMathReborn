/** @type {import('tailwindcss').Config} */
module.exports = {
  theme: {
    extend: {
      // Màu của .prose nằm ở main.css (biến --tw-prose-*), ở đây chỉ chỉnh hình dạng.
      typography: () => ({
        DEFAULT: {
          css: {
            maxWidth: '78ch',
            h1: { fontWeight: '700', fontStretch: 'var(--app-stretch, 112%)', letterSpacing: '-0.018em' },
            h2: {
              fontWeight: '700',
              fontStretch: 'var(--app-stretch, 110%)',
              fontSize: '1.3em',
              lineHeight: '1.35',
              letterSpacing: '-0.012em',
              marginTop: '1.9em',
              marginBottom: '0.55em',
            },
            h3: { fontWeight: '650', fontSize: '1.1em', marginTop: '1.5em', marginBottom: '0.4em' },
            h4: { fontWeight: '650' },
            'h2:first-child, h3:first-child, p:first-child': { marginTop: '0' },
            p: { marginTop: '0.85em', marginBottom: '0.85em' },
            a: {
              fontWeight: '600',
              textDecorationThickness: '1px',
              textUnderlineOffset: '0.2em',
            },
            pre: {
              border: '1px solid var(--app-border)',
              borderRadius: 'var(--radius-xl)',
              fontSize: '0.9em',
              lineHeight: '1.6',
            },
            code: {
              backgroundColor: 'var(--app-panel-strong)',
              borderRadius: 'var(--radius-sm)',
              padding: '0.12em 0.36em',
              fontWeight: '500',
            },
            'code::before': { content: 'none' },
            'code::after': { content: 'none' },
            'pre code': { backgroundColor: 'transparent', padding: '0' },
            blockquote: { fontStyle: 'normal', fontWeight: '400', borderLeftWidth: '3px' },
            'blockquote p:first-of-type::before': { content: 'none' },
            'blockquote p:last-of-type::after': { content: 'none' },
            table: { fontSize: '0.95em' },
            'thead th': { padding: '0.6em 0.75em', fontWeight: '650' },
            'tbody td': { padding: '0.6em 0.75em' },
            'thead th:first-child, tbody td:first-child': { paddingLeft: '0.75em' },
            'thead th:last-child, tbody td:last-child': { paddingRight: '0.75em' },
          },
        },
      }),
    },
  },
};
