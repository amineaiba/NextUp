# NextUp web app

One app, made for phones first. It talks only to the API, through `/api`.

```bash
npm ci
npm run dev      # API_URL=http://localhost:8000 by default
npm run check    # types
npm test
npm run build
```

To open it on a real phone in the same network: `npm run dev -- --host`.

## Where things go

- `src/api/`: every request, one file per concern. `client.ts` throws `ApiError` (the server said no) or `ConnectionError` (no usable answer). The screen turns them into words.
- `src/api/usePolling.ts`: asks every 10 seconds, stops while the tab is hidden, and keeps the last data when a try fails. Pass `isFinal` when nothing can change any more.
- `src/api/savedEntry.ts`: the entry this phone made at a business. Forget it when the entry is over.
- `src/api/session.ts`: who is logged in. A staff screen calls `useAccount()`. Any 401 ends the session and goes to log in, so a screen does not handle it.
- `src/ui/`: shared parts. Look here first.
- `src/features/<name>/`: screens, their hooks, and `words.ts` for text that depends on data.
- `src/app/routes.tsx`: add a screen here, with `lazy`, so clients do not download staff code. Screens for a logged in person go in `staffRoutes.tsx`.

## Patterns

- Start a screen with `Page`. Its `action` is the main button, at the bottom of a phone. `tone="signal"` turns the whole screen yellow, also behind the status bar. Only for "called now". Add `rises` when the call comes while the page is open.
- A question or a set of actions over the page is a `Sheet`. Keep it mounted and change `open`, so the focus goes back to the button. `onClose` only asks: the parent decides.
- A staff screen lives in `StaffShell`, which has the header, the `main` and the page sides. It does not use `Page`. Its column fills the height, so a main button can stick to the bottom.
- A list the person also changes: call `edit` of `usePolling` after the server said yes, and the change shows at once. `change` must be safe on data that already has it.
- The poster (`features/setup/Poster.tsx`) is sized in parts of its own width, so the screen shows what the printer makes.
- An invite link is `/invite#<token>`.
- A screen that says one thing is a `MessagePage`. `LoadingPage` and `LoadProblemPage` cover the first load.
- `wide:` is for two columns: wide and high enough, so not a phone on its side.
- The line screen (`features/line/`) sends what the person saw, and `useTapGuard` drops the second tap of a double tap. Any new button there goes through it.
- The TV display (`features/display/`) does not use `Page`. Its layout is in `display.css`: sizes come from the screen, so four services fit without a scroll.
- Colors, sizes and corners are tokens in `src/styles/index.css`. The Tailwind defaults for colors, text sizes, weights, corners and shadows are off, so an unknown class does nothing.
- Use `ms-`, `me-`, `ps-`, `pe-`, `text-start` and `text-end`, never left and right.
- Tests fake only the network, with `fakeServer` in `src/test/server.ts`.

The font is Atkinson Hyperlegible Next, cut to Latin and Latin Extended. Its license is next to it in `src/styles/fonts/OFL.txt`.
