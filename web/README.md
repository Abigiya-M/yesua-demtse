# Web (survivor app + staff app)

## Folders

- `src/pages/survivor/` – Survivor screens: Start, GetHelpNow, Chat, KnowMyRights, FindShelter, LegalVolunteer, Settings, Disguise.
- `src/pages/staff/` – Staff screens (login required): Login, CaseQueue, CaseDetail, Dashboard, AuditLog, Admin.
- `src/components/` – Shared UI pieces: QuickExit, LanguageSwitch, ConsentList, ShelterCard.
- `src/api/` – `client.ts` is the only file that talks to the backend.
- `src/i18n/` – Translation files (`en.json`, `am.json`). Amharic must be reviewed by a native speaker.
- `src/App.tsx` – App entry and routes.

Sample data must never contain real survivor data. Any contact details must be marked VERIFY.
