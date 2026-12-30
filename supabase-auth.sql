-- ALREADY RUN. Do not run again on its own: it brings back access for every signed-in account. If you do, run supabase-access.sql right after.
-- Lock the portal's data to signed-in partners only.
-- Run in Supabase: Dashboard -> SQL Editor -> New query -> paste -> Run.
-- Run it AFTER the sign-in version of the portal is live, or the portal will show an error until it is.

-- Remove the old "anyone with the link" rule
DROP POLICY IF EXISTS "allow_all" ON cards;

-- Only signed-in users can read or change cards
DROP POLICY IF EXISTS "partners_only" ON cards;
CREATE POLICY "partners_only" ON cards
  FOR ALL TO authenticated
  USING (true) WITH CHECK (true);
