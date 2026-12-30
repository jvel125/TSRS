-- Lock the portal's data to TSRS staff. Run this BEFORE supabase-shop.sql.
-- Until now any signed-in account could read and change everything, and sign-up is open to the public.
-- Everyone who already has an account becomes staff here. Accounts made later see nothing until added:
--   INSERT INTO public.staff (user_id) SELECT id FROM auth.users WHERE email = 'name@example.com';
BEGIN;
CREATE TABLE IF NOT EXISTS public.staff (
  user_id   uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  added_at  timestamptz NOT NULL DEFAULT now()
);
-- Only on the first run, so running this file again never lets a newer account in
INSERT INTO public.staff (user_id) SELECT id FROM auth.users WHERE NOT EXISTS (SELECT 1 FROM public.staff);
ALTER TABLE public.staff ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.staff FROM anon, authenticated;

CREATE OR REPLACE FUNCTION public.is_staff() RETURNS boolean
  LANGUAGE sql STABLE SECURITY DEFINER SET search_path = ''
  AS $$ SELECT EXISTS (SELECT 1 FROM public.staff WHERE user_id = (SELECT auth.uid())) $$;
REVOKE ALL ON FUNCTION public.is_staff() FROM public, anon;
GRANT EXECUTE ON FUNCTION public.is_staff() TO authenticated;

DROP POLICY IF EXISTS "partners_only" ON public.cards;
DROP POLICY IF EXISTS "staff_only" ON public.cards;
CREATE POLICY "staff_only" ON public.cards FOR ALL TO authenticated USING ((SELECT public.is_staff())) WITH CHECK ((SELECT public.is_staff()));
DROP POLICY IF EXISTS "partners_only" ON public.gages;
DROP POLICY IF EXISTS "staff_only" ON public.gages;
CREATE POLICY "staff_only" ON public.gages FOR ALL TO authenticated USING ((SELECT public.is_staff())) WITH CHECK ((SELECT public.is_staff()));
DROP POLICY IF EXISTS "partners_read" ON public.gage_sync;
DROP POLICY IF EXISTS "staff_read" ON public.gage_sync;
CREATE POLICY "staff_read" ON public.gage_sync FOR SELECT TO authenticated USING ((SELECT public.is_staff()));
COMMIT;
