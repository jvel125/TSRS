-- Run this in your Supabase project's SQL Editor
-- Dashboard → SQL Editor → New query → paste → Run

CREATE TABLE IF NOT EXISTS cards (
  id          text PRIMARY KEY,
  board       text NOT NULL DEFAULT 'sales',
  stage       text NOT NULL,
  company     text NOT NULL DEFAULT '',
  contact     text DEFAULT '',
  value       numeric DEFAULT 0,
  assignee    text DEFAULT 'JV',
  tags        jsonb DEFAULT '[]',
  notes       text DEFAULT '',
  created     date DEFAULT CURRENT_DATE,
  actions     jsonb DEFAULT '[]',
  updated_at  timestamptz DEFAULT now()
);

-- Enable Row Level Security
ALTER TABLE cards ENABLE ROW LEVEL SECURITY;

-- Allow all operations (partners access via shared URL — no auth required)
CREATE POLICY "allow_all" ON cards
  FOR ALL USING (true) WITH CHECK (true);

-- Enable realtime
ALTER PUBLICATION supabase_realtime ADD TABLE cards;
