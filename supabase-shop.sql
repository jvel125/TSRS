-- Shop floor tracking for the portal's Shop tab. Run supabase-staff.sql first.
BEGIN;
CREATE TABLE IF NOT EXISTS public.shop_items (
  id          text PRIMARY KEY,
  card_id     text REFERENCES public.cards(id) ON DELETE SET NULL,
  job         text NOT NULL,            -- job name, kept if the card is deleted
  comp        text NOT NULL CHECK (comp IN ('bolster', 'sideframe')),
  num         integer NOT NULL,         -- piece number within the job
  serial      text NOT NULL DEFAULT '',
  step        text NOT NULL DEFAULT 'received' CHECK (step IN ('received', 'inspect', 'setup', 'gage', 'restore', 'final', 'qa', 'railinc', 'signoff', 'ready', 'shipped')),
  state       text NOT NULL DEFAULT 'active' CHECK (state IN ('active', 'hold', 'scrap')),
  reason      text NOT NULL DEFAULT '',
  by_name     text NOT NULL DEFAULT '', -- picked on screen, because the shop shares a login
  created_at  timestamptz NOT NULL DEFAULT now(),
  step_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS shop_items_card ON public.shop_items (card_id);

-- One line per move. Written only by the trigger, so the app cannot edit history.
CREATE TABLE IF NOT EXISTS public.shop_events (
  id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  item_id   text NOT NULL REFERENCES public.shop_items(id) ON DELETE CASCADE,
  step      text NOT NULL,
  state     text NOT NULL,
  reason    text NOT NULL DEFAULT '',
  by_name   text NOT NULL DEFAULT '',
  by_email  text NOT NULL DEFAULT '',
  at        timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS shop_events_item ON public.shop_events (item_id, at);

CREATE OR REPLACE FUNCTION public.shop_stamp() RETURNS trigger LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
  IF TG_OP = 'INSERT' OR NEW.step IS DISTINCT FROM OLD.step THEN NEW.step_at := now(); ELSE NEW.step_at := OLD.step_at; END IF;
  RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION public.shop_log() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
BEGIN
  IF TG_OP = 'INSERT' OR (NEW.step, NEW.state) IS DISTINCT FROM (OLD.step, OLD.state) THEN
    INSERT INTO public.shop_events (item_id, step, state, reason, by_name, by_email)
    VALUES (NEW.id, NEW.step, NEW.state, NEW.reason, NEW.by_name, coalesce(auth.jwt() ->> 'email', ''));
  END IF;
  RETURN NULL;
END $$;
REVOKE ALL ON FUNCTION public.shop_stamp(), public.shop_log() FROM public, anon, authenticated;
DROP TRIGGER IF EXISTS shop_stamp ON public.shop_items;
CREATE TRIGGER shop_stamp BEFORE INSERT OR UPDATE ON public.shop_items FOR EACH ROW EXECUTE FUNCTION public.shop_stamp();
DROP TRIGGER IF EXISTS shop_log ON public.shop_items;
CREATE TRIGGER shop_log AFTER INSERT OR UPDATE ON public.shop_items FOR EACH ROW EXECUTE FUNCTION public.shop_log();

ALTER TABLE public.shop_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.shop_events ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.shop_items, public.shop_events FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON public.shop_items TO authenticated;  -- no delete: scrap a piece instead, so its history stays
GRANT SELECT ON public.shop_events TO authenticated;
DROP POLICY IF EXISTS "staff_only" ON public.shop_items;
CREATE POLICY "staff_only" ON public.shop_items FOR ALL TO authenticated USING ((SELECT public.is_staff())) WITH CHECK ((SELECT public.is_staff()));
DROP POLICY IF EXISTS "staff_read" ON public.shop_events;
CREATE POLICY "staff_read" ON public.shop_events FOR SELECT TO authenticated USING ((SELECT public.is_staff()));
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_publication_tables WHERE pubname = 'supabase_realtime' AND schemaname = 'public' AND tablename = 'shop_items')
  THEN ALTER PUBLICATION supabase_realtime ADD TABLE public.shop_items; END IF;
END $$;
COMMIT;
