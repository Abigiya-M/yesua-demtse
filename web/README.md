# HER VOICE: web app

The web part of HER VOICE (Yesua Demtse): a site where a woman facing violence can find emergency numbers, learn her rights, find a shelter and ask for a legal volunteer, plus a separate area for staff who answer those requests.

Built with Next.js 15 (App Router), React 19, TypeScript and Tailwind CSS 4.

## Run it

You need Node.js 18.18 or newer (20 is a safe choice).

cd web
npm install
npm run dev

Open http://localhost:3000

Other commands:

| Command | What it does |
|---|---|
| npm run build | Production build. Run it before you push; it also catches type errors. |
| npm run start | Serves the production build. |
| npx tsc --noEmit | Type check only. |

## Backend or mock data

The app works without a backend. When no backend address is set, every call returns built-in mock replies from src/api/mock.ts. All cases and numbers there are invented for the demo.

By default the app calls the hosted API: `https://her-voice-i3zg.onrender.com`
(see `.env.production` and the fallback in `src/api/client.ts`).

To use a local backend instead, create `web/.env.local`:

```
NEXT_PUBLIC_API_BASE=http://localhost:8000
```

To force mocks: `NEXT_PUBLIC_API_BASE=` (empty). Restart `npm run dev` after changing it.

src/api/client.ts is the only file that talks to the backend. The request and reply shapes in it are agreed with the backend team, so change both sides together. Endpoints it calls:

- Survivor: POST /message, GET /rights, GET /shelters, POST /referral-failure, GET /handoff/{id}/status, POST /consent/{id}/revoke, POST /session/delete
- Staff: POST /auth/login, GET /cases, GET /cases/{id}, GET /insights, GET /audit-log

## Pages

Survivor pages (public, no login):

| Address | Page |
|---|---|
| / | Start page: hero, "You are not alone", the five help actions, safety promises |
| /help | Get help now: emergency numbers and a short safety check |
| /rights | Know my rights |
| /shelter | Find shelter and services |
| /volunteer | Talk to a legal volunteer (consent, then status of the request) |
| /chat | Ask a question |
| /settings | Language, disguise mode, delete my data |

Staff pages (sign-in required):

| Address | Page |
|---|---|
| /staff/login | Sign in. In mock mode any email and password work. |
| /staff/cases and /staff/cases/[id] | Requests shared by survivors |
| /staff/dashboard | Summary numbers |
| /staff/audit | Log of staff actions |
| /staff/admin | Edit laws and services |

## Folders

- src/app/(survivor)/: survivor pages. They share a layout with the safety bar (emergency numbers and Quick exit).
- src/app/staff/: staff pages.
- src/components/: shared pieces such as QuickExit, SafetyBar, LanguageSwitch, ConsentList, ShelterCard, Disguise.
- src/components/landing/: sections of the start page (Hero, Purpose, HelpList, SafetyCards, FinalCta, header and footer).
- src/components/chat/ and src/components/staff/: pieces used only by those areas.
- src/i18n/: all text shown to users (en.json, am.json) and the language provider.
- src/content/: fixed content such as emergency numbers.
- src/api/: client.ts (backend calls) and mock.ts (demo replies).
- src/lib/: small helpers for settings, the session and staff sign-in.
- src/app/globals.css: colours, fonts and shared styles.
- public/images/: compressed illustrations.

## Languages

English and Amharic. No text is written inside components: add a key to both en.json and am.json, then use it with t("key"). The two files must always have the same keys.

Amharic text is a draft until a native speaker has reviewed it.

## Design

- Colours come from the tokens at the top of globals.css: terracotta (primary), warm ivory (surface), espresso brown (ink) and antique gold (gold). Use the tokens, not new colours.
- Headings use Cormorant Garamond, body text uses Inter, Amharic uses Noto Sans Ethiopic.
- Motion is slow and calm. Anything that moves by itself must stop for people who ask their device for less motion (prefers-reduced-motion).

## Safety rules

These protect the women who use the site. Do not break them.
- Quick exit is visible on every survivor page.
- The browser tab title stays neutral. No analytics, no trackers, no third-party scripts or fonts.
- The browser stores only the language and settings. Never names, phone numbers or message text.
- Pages are not cached and send no referrer (see next.config.ts).
- Every law or service shown needs a source and a date. Every information reply says it is information, not legal advice.
- Never promise perfect anonymity.
- No real survivor data anywhere, including tests and screenshots.

## Before the demo

Items marked VERIFY in the code are not confirmed yet:

- src/content/emergency.ts: every emergency number must be confirmed by phone. Do not add a number that is not in the PDR.
- src/components/SafetyCheck.tsx: the questions and rules must be reviewed by a GBV expert.
- Service and shelter details, and the Amharic text.

Search for them with grep -rn VERIFY src.

## Working in this repo

- The web team works only inside web/.
- docs/PDR.md is the source of truth for laws, phone numbers and addresses. Do not invent any.
- Small commits, one logical change each, with files staged by name.
- Commit message: type(area): what changed, for example feat(survivor): add quick exit button. Types: feat, fix, style, refactor, docs, chore, test. Areas: survivor, staff, web.
- Never commit .env files, node_modules/ or build output.