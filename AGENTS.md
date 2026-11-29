# Agent guidance

## Project structure

- This is a static, client-side application with no build step or server-side component.
- `index.html` contains the application markup, styles, and JavaScript. It is the only app entry point.
- `scripts/check.mjs` is the static build gate. `tests/` holds the Playwright suites. `.github/workflows/ci.yml` runs everything in CI.
- `manifest.json`, `sw.js`, and `.nojekyll` support the root-deployed GitHub Pages PWA.

## Editing rules

- Keep changes focused and follow the existing vanilla JavaScript and inline CSS patterns unless the task calls for a broader change.
- Preserve GitHub Pages compatibility: use relative paths for local assets and do not introduce a required server-side route or build pipeline.
- Treat vault imports and all persisted data as untrusted. Escape user-controlled text before inserting it into HTML, and do not interpolate imported values into inline JavaScript or event-handler attributes. Prefer delegated event listeners and validate data indexes before use.
- Keep cryptographic operations on the Web Crypto API. Do not log passphrases, derived keys, decrypted vault contents, or other sensitive data.
- Update the service worker cache version when changing app-shell assets. Keep its same-origin app-shell allowlist strict; do not add external origins or arbitrary request caching.
- Keep runtime assets local. Fonts must be bundled under `fonts/` as open-licensed (SIL OFL) files with their license text in `fonts/licenses/`, referenced with relative `url()` paths and precached in `sw.js`. Do not load fonts from a CDN or any other remote origin, and do not add network dependencies or analytics.
- Vault and snapshot values must be encrypted before IndexedDB/localStorage writes. New encryption uses Web Crypto AES-GCM; any legacy CBC support is migration-only.
- Task image attachments are part of the encrypted vault state. Validate imported attachment records and image data URLs, limit attachment counts and source sizes, and resize supported raster images before persistence to avoid oversized vault writes. Never persist object URLs or unencrypted image data outside the encrypted vault.
- Keep task-image previews local: use DOM APIs and textContent for user-controlled filenames, provide accessible preview/remove controls, and revoke any object URLs if introduced for temporary previews.
- Do not add dependencies without a clear need. If adding a remote dependency, assess its version pinning, integrity, and data-access implications.

## Mobile layout guidelines

Apply these to every screen at phone width (320–430 px). Check them before merging UI changes.

- **Touch targets:** buttons, chips, tabs, links and colour swatches are at least 44 × 44 px. Set `min-height`, not just padding.
- **Navigation:** keep it visible. Use a top bar with a chevron back control on the left, a centred title and a 44 px target, or a bottom tab bar. Do not use sidebars or hidden hamburger menus on phones.
- **Top bars:** clear the status bar with `env(safe-area-inset-top)`. Keep titles to one line with ellipsis.
- **Buttons:** one accent-filled primary action per group. Secondary actions use the panel colour with a line border. Link-styled buttons must centre their text like `<button>` (`a.btn` needs `display:inline-flex`).
- **Spacing:** 12–16 px side gutters at 390 px wide, 10–14 px between cards, and no horizontal page scroll. Wide content (tables, category strips) scrolls inside its own container.
- **Icons:** line icons in SVG with `currentColor`, in the accent colour. No emoji in UI text or greetings.
- **Text:** body text at least 15–16 px. Tables keep their columns and scroll sideways rather than wrapping one letter per line.
- **Themes:** use the app's theme tokens (`--bg`, `--panel`, `--line`, `--text`, `--muted`, `--accent`). Do not hard-code colours that only suit one theme.
- **Verify:** measure at 390 × 844 and 320 px. Confirm icon and text centres line up, nothing passes the right edge, and no target is under 44 px.

## Validation

- Check modified files for editor diagnostics and JavaScript/JSON syntax errors using available tools.
- For UI changes, verify the affected view and interactions in a browser when possible.
- When changing task attachments, verify paste, multi-image selection, preview/removal, encrypted save behavior, and mobile task-drawer layout.
- Run `npm run check` before every commit. It is the static build gate and has no dependencies.
- Browser end-to-end tests use pytest and Playwright under `tests/`. Install `requirements-dev.txt`, run `python -m playwright install chromium`, then run `npm run test`.
- Follow `.github/skills/run-playwright-tests/SKILL.md` when executing or extending the browser test suite.
- CI must pass before merging. Do not bypass the static gate or the secret scan.
- Test service-worker behavior on HTTPS or `http://localhost`; `file://` does not support service workers.
- Confirm changes preserve offline behavior and project/task actions when those areas are affected.

## Deployment

- GitHub Pages should deploy from the repository root with **Deploy from a branch**.
- Ensure **Enforce HTTPS** is enabled; Web Crypto and service workers require a secure context.
