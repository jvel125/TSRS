-- Portal users and what each one can open. Run this BEFORE supabase-shop.sql.
-- Each section (boards, shop, gages) is none, view or edit. Admins can edit everything and manage users.
-- Until now any signed-in account could read and change everything, and sign-up is open to the public.
-- Accounts that already exist become admins here. Every account made later starts with no access.
BEGIN;
CREATE TABLE IF NOT EXISTS public.portal_users (
  user_id   uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email     text NOT NULL DEFAULT '',
  name      text NOT NULL DEFAULT '',
  admin     boolean NOT NULL DEFAULT false,
  boards    text NOT NULL DEFAULT 'none' CHECK (boards IN ('none', 'view', 'edit')),
  shop      text NOT NULL DEFAULT 'none' CHECK (shop IN ('none', 'view', 'edit')),
  gages     text NOT NULL DEFAULT 'none' CHECK (gages IN ('none', 'view', 'edit')),
  added_at  timestamptz NOT NULL DEFAULT now()
);
-- A locked user is always an admin and cannot be deleted. Only SQL can lock or unlock: the portal has no permission to change it.
ALTER TABLE public.portal_users ADD COLUMN IF NOT EXISTS locked boolean NOT NULL DEFAULT false;
-- Only on the first run, so running this file again never promotes a newer account
INSERT INTO public.portal_users (user_id, email, admin, boards, shop, gages)
  SELECT id, coalesce(email, ''), true, 'edit', 'edit', 'edit' FROM auth.users WHERE NOT EXISTS (SELECT 1 FROM public.portal_users);

-- Every new account is listed on the Users tab with no access
CREATE OR REPLACE FUNCTION public.portal_user_added() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
BEGIN
  INSERT INTO public.portal_users (user_id, email) VALUES (NEW.id, coalesce(NEW.email, '')) ON CONFLICT (user_id) DO NOTHING;
  RETURN NEW;
END $$;
CREATE OR REPLACE TRIGGER portal_user_added AFTER INSERT ON auth.users FOR EACH ROW EXECUTE FUNCTION public.portal_user_added();

CREATE OR REPLACE FUNCTION public.is_admin() RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path = ''
  AS $$ SELECT EXISTS (SELECT 1 FROM public.portal_users WHERE user_id = (SELECT auth.uid()) AND admin) $$;
CREATE OR REPLACE FUNCTION public.can(section text, need text) RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path = ''
  AS $$ SELECT EXISTS (SELECT 1 FROM public.portal_users u WHERE u.user_id = (SELECT auth.uid()) AND (u.admin OR
    CASE section WHEN 'boards' THEN u.boards WHEN 'shop' THEN u.shop WHEN 'gages' THEN u.gages ELSE 'none' END
    = ANY (CASE need WHEN 'view' THEN ARRAY['view', 'edit'] ELSE ARRAY['edit'] END))) $$;

-- An admin cannot lock themselves out by mistake, and nobody can remove or demote a locked user.
-- Deleting the login itself cascades to this table, so the lock blocks that too.
CREATE OR REPLACE FUNCTION public.portal_keep_admin() RETURNS trigger LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN
    IF OLD.locked THEN RAISE EXCEPTION 'This user is locked and cannot be removed.'; END IF;
    RETURN OLD;
  END IF;
  IF NEW.locked AND NOT NEW.admin THEN RAISE EXCEPTION 'This user is locked as an admin.'; END IF;
  IF OLD.admin AND NOT NEW.admin AND OLD.user_id = auth.uid() THEN RAISE EXCEPTION 'You cannot remove your own admin access.'; END IF;
  RETURN NEW;
END $$;
CREATE OR REPLACE TRIGGER portal_keep_admin BEFORE UPDATE OR DELETE ON public.portal_users FOR EACH ROW EXECUTE FUNCTION public.portal_keep_admin();
UPDATE public.portal_users SET admin = true, locked = true WHERE lower(email) = 'sales@tsrstx.com';
REVOKE ALL ON FUNCTION public.portal_user_added(), public.portal_keep_admin(), public.is_admin(), public.can(text, text) FROM public, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.is_admin(), public.can(text, text) TO authenticated;

ALTER TABLE public.portal_users ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.portal_users FROM anon, authenticated;
GRANT SELECT ON public.portal_users TO authenticated;
GRANT UPDATE (name, admin, boards, shop, gages) ON public.portal_users TO authenticated;
GRANT SELECT ON public.portal_users TO service_role;
DROP POLICY IF EXISTS "own_or_admin" ON public.portal_users;
CREATE POLICY "own_or_admin" ON public.portal_users FOR SELECT TO authenticated USING (user_id = (SELECT auth.uid()) OR (SELECT public.is_admin()));
DROP POLICY IF EXISTS "admin_update" ON public.portal_users;
CREATE POLICY "admin_update" ON public.portal_users FOR UPDATE TO authenticated USING ((SELECT public.is_admin())) WITH CHECK ((SELECT public.is_admin()));

-- Boards and gages: view to read, edit to change
DROP POLICY IF EXISTS "partners_only" ON public.cards;
DROP POLICY IF EXISTS "view" ON public.cards;
CREATE POLICY "view" ON public.cards FOR SELECT TO authenticated USING ((SELECT public.can('boards', 'view')));
DROP POLICY IF EXISTS "edit" ON public.cards;
CREATE POLICY "edit" ON public.cards FOR ALL TO authenticated USING ((SELECT public.can('boards', 'edit'))) WITH CHECK ((SELECT public.can('boards', 'edit')));
DROP POLICY IF EXISTS "partners_only" ON public.gages;
DROP POLICY IF EXISTS "view" ON public.gages;
CREATE POLICY "view" ON public.gages FOR SELECT TO authenticated USING ((SELECT public.can('gages', 'view')));
DROP POLICY IF EXISTS "edit" ON public.gages;
CREATE POLICY "edit" ON public.gages FOR ALL TO authenticated USING ((SELECT public.can('gages', 'edit'))) WITH CHECK ((SELECT public.can('gages', 'edit')));
DROP POLICY IF EXISTS "partners_read" ON public.gage_sync;
DROP POLICY IF EXISTS "view" ON public.gage_sync;
CREATE POLICY "view" ON public.gage_sync FOR SELECT TO authenticated USING ((SELECT public.can('gages', 'view')));
COMMIT;
