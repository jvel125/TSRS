// Called only by the Google Apps Script in google/gage-tracker-sync.gs, which sends the sync token.
import { handle } from './sync.js';

const env = {
  url: Deno.env.get('SUPABASE_URL')!,
  key: Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!,
  tokenHash: 'af8ffd232cffa9bb85ab577e1bb77cf3f98a725fe3e69293b57a691dd7c489d6', // SHA-256 of a random 256-bit token
};
Deno.serve((req: Request) => handle(req, env));
