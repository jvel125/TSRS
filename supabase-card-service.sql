-- Service and quantity on cards. Adds two columns; existing cards are not changed.
ALTER TABLE public.cards
  ADD COLUMN IF NOT EXISTS service text NOT NULL DEFAULT '' CHECK (service IN ('', 'parts', 'reconditioning', 'icl')),
  ADD COLUMN IF NOT EXISTS qty     integer CHECK (qty >= 0);
