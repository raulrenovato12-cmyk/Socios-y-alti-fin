ALTER TABLE public.team_member_invites
  ADD COLUMN IF NOT EXISTS attempt_count integer NOT NULL DEFAULT 0;
ALTER TABLE public.team_member_invites
  ADD COLUMN IF NOT EXISTS locked_at timestamptz;
ALTER TABLE public.team_member_invites
  ADD CONSTRAINT team_member_invites_attempt_count_nonnegative
  CHECK (attempt_count >= 0);
