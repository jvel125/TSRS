-- ALREADY RUN. Do not run again on its own: it brings back access for every signed-in account. If you do, run supabase-access.sql right after.
-- Status of the Google Drive -> portal gage sync. One row, written only by the gage-sync function.
CREATE TABLE IF NOT EXISTS public.gage_sync (
  id          int PRIMARY KEY DEFAULT 1 CHECK (id = 1),
  checked_at  timestamptz,
  synced_at   timestamptz,
  error       text NOT NULL DEFAULT ''
);
ALTER TABLE public.gage_sync ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.gage_sync FROM anon, authenticated;
GRANT SELECT ON public.gage_sync TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.gage_sync TO service_role;
DROP POLICY IF EXISTS "partners_read" ON public.gage_sync;
CREATE POLICY "partners_read" ON public.gage_sync FOR SELECT TO authenticated USING (true);
