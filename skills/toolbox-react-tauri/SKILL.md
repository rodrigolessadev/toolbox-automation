---
name: toolbox-react-tauri
description: Concise best practices for Toolbox desktop frontend using Vite, React 18, TypeScript, Tauri v2 IPC, accessibility, and Material Design 3 tokens.
---

# Toolbox React + Tauri Guide

Use this skill for `toolbox/src/` (Vite + React 18 + TypeScript + Tauri v2 SPA).

## 1. Async & Tauri IPC Performance
- **Avoid waterfalls:** start independent `invoke(...)` calls in parallel with `Promise.all` instead of sequential `await`.
- **Defer work:** run IPC calls only when the view/action requires data; debounce search/filter inputs.
- **Strict IPC typing:** define explicit TypeScript request/response interfaces matching Rust structs; never use `any`.
- **Handle IPC failures:** catch rejected promises and display clear user feedback without leaking secrets or stack traces.

## 2. React 18 Rendering & State
- **Derive state during render** instead of mirroring props/derived values in `useEffect` + `useState`.
- **Keep effects minimal:** clean up Tauri event listeners (`unlisten()`) and timers inside the effect cleanup function.
- **Functional state updates** (`setState(prev => ...)`) when next state depends on previous state.
- **Avoid unnecessary re-renders:** lift or localize volatile state (e.g. search query) instead of pushing it to app root; avoid inline object/array literals in hot lists.
- **Lazy-load heavy views/dialogs** when they are not needed on initial launcher paint.

## 3. Security (Tauri WebView)
- Never use `dangerouslySetInnerHTML`, `eval`, or unvalidated `innerHTML` with command/plugin/user data.
- Keep `app.security.csp` restrictive in `tauri.conf.json` and request minimal permissions in `capabilities/`.
- Validate URLs/paths before passing them to opener/dialog/backend commands.

## 4. Material Design 3 & Accessibility
- Use semantic CSS variables (`var(--md-sys-color-*)`) and Tailwind M3 preset classes; avoid hardcoded `#HEX`/`rgb()` inline styles.
- Guarantee WCAG AA contrast (`>= 4.5:1` for text) across dark and light themes.
- Ensure keyboard navigation (`Tab`, `Enter`, `Escape`, arrow keys), visible focus rings, and accessible labels (`aria-label`) on icon-only buttons.

## 5. Validation Checklist
- `npm run typecheck` (`tsc --noEmit`)
- `npm run lint` & `npm run lint:css`
- `npm test` (Vitest)
- `npm run build`
