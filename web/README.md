# Web (survivor app + staff app)

Next.js (App Router) + TypeScript + Tailwind CSS.

## Run

```
cd web
npm install
npm run dev
```

Open http://localhost:3000

## Folders

- `src/app/(survivor)/` – Survivor pages (public, no login): start page, `help`, `chat`, `rights`, `shelter`, `volunteer`, `settings`. They share a layout with the safety bar (emergency numbers + Quick exit).
- `src/app/staff/` – Staff pages (login required): `login`, `cases`, `cases/[id]`, `dashboard`, `audit`, `admin`.
- `src/components/` – Shared UI: QuickExit, SafetyBar, LanguageSwitch, ConsentList, ShelterCard, Disguise.
- `src/components/landing/` – Sections of the start page.
- `src/i18n/` – All UI text (`en.json`, `am.json`) and the language provider. No hard-coded text in components.
- `src/content/` – Fixed content such as emergency numbers.
- `src/api/` – `client.ts` is the only file that talks to the backend.
- `public/images/` – Compressed illustrations.

## Rules

- Quick exit must be visible on every survivor page.
- The browser tab title stays neutral ("Daily notes"). No analytics, no trackers, no third-party scripts or fonts.
- Store only language and settings in the browser. Never names, phone numbers or message text.
- Every law or service shown needs a source and a date. Every information reply says "This is information, not legal advice".
- Amharic text is a draft until a native speaker has reviewed it.
- Emergency numbers and service details must be confirmed before the demo (marked VERIFY in code).
- No real survivor data anywhere.
