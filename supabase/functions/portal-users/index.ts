// Called by the portal's Users tab. Makes logins and sets passwords, for portal admins only.
// Deploy with JWT verification off: users.js checks the caller's sign-in and admin access itself.
import { handle } from './users.js';

const env = { url: Deno.env.get('SUPABASE_URL')!, key: Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')! };
Deno.serve((req: Request) => handle(req, env));
