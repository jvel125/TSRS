-- ALREADY RUN. Do not run again on its own: it brings back access for every signed-in account. If you do, run supabase-access.sql right after.
-- Gage tracker table for the partner portal's Gages tab. Signed-in partners only.
-- Run in Supabase: Dashboard -> SQL Editor -> New query -> paste -> Run.
-- Then open the portal, Gages tab, "Update from tracker", and pick the Gage Tracker .xlsx.
-- Dates are text on purpose: unreadable tracker dates are kept as typed so they can be flagged.

CREATE TABLE IF NOT EXISTS public.gages (
  id               text PRIMARY KEY,
  w_no             text NOT NULL DEFAULT '',
  oem_no           text NOT NULL DEFAULT '',
  serial           text NOT NULL DEFAULT '',
  description      text NOT NULL DEFAULT '',
  cal_date         text NOT NULL DEFAULT '',
  in_service_date  text NOT NULL DEFAULT '',
  due_date         text NOT NULL DEFAULT '',
  calibrated_by    text NOT NULL DEFAULT '',
  updated_at       timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.gages ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.gages FROM anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.gages TO authenticated;

DROP POLICY IF EXISTS "partners_only" ON public.gages;
CREATE POLICY "partners_only" ON public.gages
  FOR ALL TO authenticated
  USING (true) WITH CHECK (true);
