import type { Handoff, SharedFields } from "@/api/client";

// Random session ID given by the backend (PDR NFR-04). Kept in memory only:
// it is never written to browser storage and is gone when the tab closes.
let sessionId: string | null = null;

export const getSessionId = () => sessionId;
export const setSessionId = (id: string) => {
  sessionId = id;
};

// Her open request to a volunteer, also memory only. It survives moving between pages
// in this tab, and is gone on reload, tab close or Quick exit.

let request: { handoff: Handoff; shared: SharedFields } | null = null;

export const getRequest = () => request;
export const setRequest = (next: { handoff: Handoff; shared: SharedFields } | null) => {
  request = next;
};

// Forget everything held in memory. Used by "Delete everything now".
export function clearMemory() {
  sessionId = null;
  request = null;
}
