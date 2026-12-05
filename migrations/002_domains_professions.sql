-- Grid for the whole care team in psychiatry. Applied before the first baseline.

-- Domains
ALTER TYPE domain ADD VALUE IF NOT EXISTS 'mental_state' AFTER 'behaviour';
ALTER TYPE domain ADD VALUE IF NOT EXISTS 'communication' AFTER 'sociability';
ALTER TYPE domain ADD VALUE IF NOT EXISTS 'family_social' AFTER 'communication';
ALTER TYPE domain ADD VALUE IF NOT EXISTS 'sleep' BEFORE 'physical_health';
ALTER TYPE domain ADD VALUE IF NOT EXISTS 'mobility' BEFORE 'physical_health';

-- Professions that write in the care record
ALTER TYPE profession ADD VALUE IF NOT EXISTS 'care_assistant' AFTER 'nurse';
ALTER TYPE profession ADD VALUE IF NOT EXISTS 'psychologist' AFTER 'doctor';
ALTER TYPE profession ADD VALUE IF NOT EXISTS 'speech_therapist' AFTER 'physiotherapist';
ALTER TYPE profession ADD VALUE IF NOT EXISTS 'psychomotor_therapist' AFTER 'speech_therapist';
ALTER TYPE profession ADD VALUE IF NOT EXISTS 'educator' AFTER 'psychomotor_therapist';

-- Entry type: unexpected events that cause or risk harm
ALTER TYPE entry_type ADD VALUE IF NOT EXISTS 'incident' AFTER 'refusal';

-- Status: a care act that was not done, for a reason other than a refusal
ALTER TABLE entries DROP CONSTRAINT entries_status_check;
ALTER TABLE entries ADD CONSTRAINT entries_status_check
    CHECK (status IN ('done', 'planned', 'not_done'));