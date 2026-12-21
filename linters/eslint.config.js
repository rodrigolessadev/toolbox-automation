/**
 * Configuração de regras ESLint para UI, TypeScript, React Hooks e Acessibilidade M3.
 * Cobre tanto o frontend React/TS do Toolbox quanto JS de plugins pywebview.
 */
export default [
  {
    ignores: ['**/dist/**', '**/node_modules/**', '**/vendor/**', '**/graphify-out/**']
  },
  {
    files: ['**/*.{js,jsx,ts,tsx}'],
    rules: {
      'no-eval': 'error',
      'no-implied-eval': 'error',
      'no-new-func': 'error',
      'eqeqeq': ['error', 'smart']
    }
  },
  {
    files: ['**/*.{jsx,tsx}'],
    rules: {
      // Bloqueia estilos inline com cores literais hexadecimais
      'no-restricted-syntax': [
        'error',
        {
          selector: "JSXAttribute[name.name='style'] Literal[value=/^#([0-9a-fA-F]{3,8})$/]",
          message: 'Cores hardcoded em estilos inline são proibidas. Use classes do Tailwind preset M3 ou variáveis CSS var(--md-sys-color-*).'
        }
      ],
      // Regras recomendadas quando plugins react-hooks / jsx-a11y estiverem instalados no projeto consumidor:
      // - 'react-hooks/rules-of-hooks': 'error'
      // - 'react-hooks/exhaustive-deps': 'warn'
      // - 'jsx-a11y/alt-text': 'error'
      // - 'jsx-a11y/aria-props': 'error'
      // - '@typescript-eslint/no-explicit-any': 'error'
    }
  }
];
