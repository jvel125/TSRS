-- Flowcharts for the Shop tab's Reference Center. Run supabase-access.sql first.
-- The charts themselves are loaded straight into the database, because this repository is public.
-- Read only in the portal: anyone who can open Shop can see them, and nobody can change them from there.
BEGIN;
CREATE TABLE IF NOT EXISTS public.shop_reference (
  id          text PRIMARY KEY,
  label       text NOT NULL,            -- short name on the button
  sort        integer NOT NULL DEFAULT 0,
  body        jsonb NOT NULL,           -- title, sub, phases, off, before, open, refs (see portal/reference.js)
  updated_at  timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.shop_reference ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.shop_reference FROM anon, authenticated;
GRANT SELECT ON public.shop_reference TO authenticated;
DROP POLICY IF EXISTS "view" ON public.shop_reference;
CREATE POLICY "view" ON public.shop_reference FOR SELECT TO authenticated USING ((SELECT public.can('shop', 'view')));
COMMIT;
