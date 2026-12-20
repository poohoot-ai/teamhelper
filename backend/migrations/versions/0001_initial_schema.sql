-- Crumbie schema, generated from DB design v1.4 (draft, plan v3.0.6). PostgreSQL 16 + pgvector.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE SCHEMA IF NOT EXISTS knowledge;

CREATE FUNCTION set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN NEW.updated_at = clock_timestamp(); RETURN NEW; END $$;

CREATE TABLE users (
  id uuid NOT NULL,
  status varchar(20) DEFAULT 'active' NOT NULL,
  pet_registered_at timestamptz,
  last_seen_at timestamptz,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_users PRIMARY KEY (id),
  CONSTRAINT ck_users_status CHECK (status IN ('active', 'deleting'))
);

CREATE TABLE auth_identities (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  provider varchar(20) NOT NULL,
  provider_user_id varchar(255) NOT NULL,
  email varchar(254),
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_auth_identities PRIMARY KEY (id),
  CONSTRAINT uq_auth_identities_provider_user UNIQUE (provider, provider_user_id),
  CONSTRAINT uq_auth_identities_user_id UNIQUE (user_id),
  CONSTRAINT ck_auth_identities_provider CHECK (provider IN ('kakao', 'google'))
);

CREATE TABLE auth_sessions (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  refresh_token_hash varchar(64) NOT NULL,
  previous_token_hash varchar(64),
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_auth_sessions PRIMARY KEY (id),
  CONSTRAINT uq_auth_sessions_refresh_token_hash UNIQUE (refresh_token_hash)
);

CREATE TABLE notification_settings (
  user_id uuid NOT NULL,
  email varchar(254),
  email_verified_at timestamptz,
  email_enabled boolean DEFAULT false NOT NULL,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_notification_settings PRIMARY KEY (user_id),
  CONSTRAINT ck_notification_settings_verified CHECK (NOT email_enabled OR (email IS NOT NULL AND email_verified_at IS NOT NULL))
);

CREATE TABLE email_verifications (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  email varchar(254) NOT NULL,
  token_hash varchar(64) NOT NULL,
  expires_at timestamptz NOT NULL,
  used_at timestamptz,
  created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_email_verifications PRIMARY KEY (id),
  CONSTRAINT uq_email_verifications_token_hash UNIQUE (token_hash)
);

CREATE TABLE pets (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  name varchar(20) NOT NULL,
  species varchar(10) NOT NULL,
  age_value integer NOT NULL,
  age_unit varchar(10) NOT NULL,
  age_reference_date date NOT NULL,
  birth_date date,
  adopted_on date,
  status varchar(15) DEFAULT 'living' NOT NULL,
  status_changed_on date,
  profile_photo_key varchar(255),
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_pets PRIMARY KEY (id),
  CONSTRAINT uq_pets_user_id UNIQUE (user_id),
  CONSTRAINT uq_pets_id_user_id UNIQUE (id, user_id),
  CONSTRAINT ck_pets_name CHECK (char_length(btrim(name)) >= 1),
  CONSTRAINT ck_pets_species CHECK (species IN ('dog', 'cat')),
  CONSTRAINT ck_pets_age_unit CHECK (age_unit IN ('year', 'month')),
  CONSTRAINT ck_pets_age_value CHECK (age_value BETWEEN 0 AND 480),
  CONSTRAINT ck_pets_status CHECK (status IN ('living', 'transferred', 'adopted_out', 'deceased')),
  CONSTRAINT ck_pets_status_changed CHECK ((status = 'living') OR (status_changed_on IS NOT NULL))
);

CREATE TABLE pet_members (
  pet_id uuid NOT NULL,
  user_id uuid NOT NULL,
  joined_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_pet_members PRIMARY KEY (pet_id, user_id),
  CONSTRAINT uq_pet_members_pet_id UNIQUE (pet_id)
);

CREATE TABLE pet_invitations (
  id uuid NOT NULL,
  pet_id uuid NOT NULL,
  token_hash varchar(64) NOT NULL,
  expires_at timestamptz NOT NULL,
  accepted_at timestamptz,
  revoked_at timestamptz,
  created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_pet_invitations PRIMARY KEY (id),
  CONSTRAINT uq_pet_invitations_token_hash UNIQUE (token_hash)
);

CREATE TABLE idempotency_keys (
  user_id uuid NOT NULL,
  idempotency_key varchar(100) NOT NULL,
  request_hash varchar(64) NOT NULL,
  status_code integer,
  response_body jsonb,
  expires_at timestamptz NOT NULL,
  created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_idempotency_keys PRIMARY KEY (user_id, idempotency_key)
);

CREATE TABLE conversations (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  created_by uuid,
  title varchar(60) DEFAULT '새 대화' NOT NULL,
  state varchar(30) DEFAULT 'idle' NOT NULL,
  pending_payload jsonb,
  follow_up jsonb,
  last_message_at timestamptz,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_conversations PRIMARY KEY (id),
  CONSTRAINT ck_conversations_state CHECK (state IN ('idle', 'awaiting_clarification')),
  CONSTRAINT ck_conversations_pending CHECK ((state = 'awaiting_clarification') = (pending_payload IS NOT NULL))
);

CREATE TABLE messages (
  id uuid NOT NULL,
  conversation_id uuid NOT NULL,
  role varchar(10) NOT NULL,
  content text NOT NULL,
  input_source varchar(10),
  intents text[],
  result jsonb,
  created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_messages PRIMARY KEY (id),
  CONSTRAINT ck_messages_role CHECK (role IN ('user', 'assistant')),
  CONSTRAINT ck_messages_input_source CHECK ((role = 'user') = (input_source IS NOT NULL) AND input_source IN ('text', 'voice'))
);

CREATE TABLE message_attachments (
  id uuid NOT NULL,
  message_id uuid NOT NULL,
  kind varchar(10) NOT NULL,
  photo_id uuid,
  temp_document_id uuid,
  created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_message_attachments PRIMARY KEY (id),
  CONSTRAINT ck_message_attachments_kind CHECK (kind IN ('photo', 'document', 'audio')),
  CONSTRAINT ck_message_attachments_target CHECK (CASE WHEN kind = 'photo' THEN temp_document_id IS NULL ELSE photo_id IS NULL END)
);

CREATE TABLE photo_search_states (
  conversation_id uuid NOT NULL,
  conditions jsonb NOT NULL,
  result_post_ids uuid[] DEFAULT '{}' NOT NULL,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_photo_search_states PRIMARY KEY (conversation_id)
);

CREATE TABLE activities (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  created_by uuid,
  activity_type varchar(20) NOT NULL,
  title varchar(60) NOT NULL,
  description text,
  raw_text text,
  occurred_on date NOT NULL,
  date_source varchar(20) NOT NULL,
  time_of_day varchar(10),
  occurred_time time,
  posted_at timestamptz NOT NULL,
  input_source varchar(10) NOT NULL,
  source_message_id uuid,
  item_index smallint DEFAULT 0 NOT NULL,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_activities PRIMARY KEY (id),
  CONSTRAINT uq_activities_source_item UNIQUE (source_message_id, item_index),
  CONSTRAINT ck_activities_type CHECK (activity_type IN ('walk', 'vet', 'grooming', 'other')),
  CONSTRAINT ck_activities_time_of_day CHECK (time_of_day IN ('morning', 'afternoon', 'evening')),
  CONSTRAINT ck_activities_date_source CHECK (date_source IN ('user', 'posting_default', 'document')),
  CONSTRAINT ck_activities_input_source CHECK (input_source IN ('text', 'voice', 'document')),
  CONSTRAINT ck_activities_raw_text CHECK ((input_source = 'document') = (raw_text IS NULL))
);

CREATE TABLE feed_posts (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  activity_id uuid,
  content text,
  activity_date date NOT NULL,
  activity_date_source varchar(20) NOT NULL,
  created_by uuid,
  posted_at timestamptz NOT NULL,
  source_message_id uuid,
  item_index smallint DEFAULT 0 NOT NULL,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_feed_posts PRIMARY KEY (id),
  CONSTRAINT uq_feed_posts_id_pet_id UNIQUE (id, pet_id),
  CONSTRAINT uq_feed_posts_source_item UNIQUE (source_message_id, item_index),
  CONSTRAINT ck_feed_posts_date_source CHECK (activity_date_source IN ('user', 'posting_default'))
);

CREATE TABLE upload_batches (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  message_id uuid,
  status varchar(25) DEFAULT 'reviewing' NOT NULL,
  proposal jsonb,
  proposed_group_count smallint,
  was_corrected boolean,
  expires_at timestamptz NOT NULL,
  completed_at timestamptz,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_upload_batches PRIMARY KEY (id),
  CONSTRAINT uq_upload_batches_message_id UNIQUE (message_id),
  CONSTRAINT ck_upload_batches_status CHECK (status IN ('reviewing', 'awaiting_confirmation', 'completed', 'cancelled')),
  CONSTRAINT ck_upload_batches_completed CHECK ((status = 'completed') = (completed_at IS NOT NULL)),
  CONSTRAINT ck_upload_batches_proposal CHECK (status NOT IN ('completed', 'cancelled') OR proposal IS NULL)
);

CREATE TABLE photos (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  batch_id uuid,
  batch_position smallint NOT NULL,
  post_id uuid,
  position smallint,
  storage_key varchar(255) NOT NULL,
  thumbnail_key varchar(255) NOT NULL,
  mime_type varchar(50) NOT NULL,
  width integer NOT NULL,
  height integer NOT NULL,
  size_bytes integer NOT NULL,
  review_status varchar(15) DEFAULT 'pending' NOT NULL,
  review_reason varchar(50),
  analysis jsonb,
  reviewed_at timestamptz,
  comment varchar(200),
  taken_on date,
  taken_source varchar(10),
  posted_at timestamptz NOT NULL,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_photos PRIMARY KEY (id),
  CONSTRAINT uq_photos_post_position UNIQUE (post_id, position),
  CONSTRAINT uq_photos_batch_position UNIQUE (batch_id, batch_position),
  CONSTRAINT ck_photos_taken CHECK ((taken_on IS NULL) = (taken_source IS NULL)),
  CONSTRAINT ck_photos_taken_source CHECK (taken_source IN ('user', 'exif')),
  CONSTRAINT ck_photos_size CHECK (width > 0 AND height > 0 AND size_bytes > 0),
  CONSTRAINT ck_photos_position CHECK (position BETWEEN 1 AND 10),
  CONSTRAINT ck_photos_review_status CHECK (review_status IN ('pending', 'passed', 'needs_check', 'failed')),
  CONSTRAINT ck_photos_reviewed CHECK ((review_status = 'pending') = (reviewed_at IS NULL)),
  CONSTRAINT ck_photos_review_reason CHECK ((review_status IN ('needs_check', 'failed')) = (review_reason IS NOT NULL)),
  CONSTRAINT ck_photos_batch_position CHECK (batch_position BETWEEN 1 AND 10),
  CONSTRAINT ck_photos_post_position CHECK ((post_id IS NULL) = (position IS NULL)),
  CONSTRAINT ck_photos_analysis CHECK (post_id IS NULL OR analysis IS NULL)
);

CREATE TABLE feed_post_tags (
  post_id uuid NOT NULL,
  tag varchar(20) NOT NULL,
  origin varchar(10) NOT NULL,
  created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_feed_post_tags PRIMARY KEY (post_id, tag),
  CONSTRAINT ck_feed_post_tags_origin CHECK (origin IN ('auto', 'ai', 'manual'))
);

CREATE TABLE health_profiles (
  pet_id uuid NOT NULL,
  user_id uuid NOT NULL,
  is_neutered boolean,
  allergy_status varchar(10),
  allergy_note varchar(200),
  condition_status varchar(10),
  condition_note varchar(200),
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_health_profiles PRIMARY KEY (pet_id),
  CONSTRAINT ck_health_profiles_allergy CHECK (allergy_status IN ('none', 'exists') AND (allergy_status IS NOT DISTINCT FROM 'exists') = (allergy_note IS NOT NULL)),
  CONSTRAINT ck_health_profiles_condition CHECK (condition_status IN ('none', 'exists') AND (condition_status IS NOT DISTINCT FROM 'exists') = (condition_note IS NOT NULL))
);

CREATE TABLE weight_measurements (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  created_by uuid,
  measured_on date NOT NULL,
  weight_kg numeric(5,2) NOT NULL,
  source varchar(10) NOT NULL,
  raw_text varchar(200),
  medical_visit_id uuid,
  source_message_id uuid,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_weight_measurements PRIMARY KEY (id),
  CONSTRAINT uq_weight_measurements_pet_day UNIQUE (pet_id, measured_on),
  CONSTRAINT ck_weight_measurements_weight CHECK (weight_kg > 0 AND weight_kg <= 150),
  CONSTRAINT ck_weight_measurements_source CHECK (source IN ('chat', 'document'))
);

CREATE TABLE health_notes (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  created_by uuid,
  noted_on date NOT NULL,
  note_type varchar(15) NOT NULL,
  content text NOT NULL,
  medical_visit_id uuid,
  source_message_id uuid,
  item_index smallint DEFAULT 0 NOT NULL,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_health_notes PRIMARY KEY (id),
  CONSTRAINT uq_health_notes_source_item UNIQUE (source_message_id, item_index),
  CONSTRAINT ck_health_notes_type CHECK (note_type IN ('symptom', 'medication', 'other'))
);

CREATE TABLE medical_visits (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  created_by uuid,
  activity_id uuid,
  visited_on date NOT NULL,
  hospital_name varchar(100),
  visit_type varchar(20) NOT NULL,
  summary varchar(500) NOT NULL,
  items jsonb DEFAULT '[]' NOT NULL,
  document_type varchar(20) NOT NULL,
  entry_method varchar(10) DEFAULT 'extracted' NOT NULL,
  approved_at timestamptz NOT NULL,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_medical_visits PRIMARY KEY (id),
  CONSTRAINT ck_medical_visits_type CHECK (visit_type IN ('consultation', 'test', 'prescription', 'vaccination')),
  CONSTRAINT ck_medical_visits_document_type CHECK (document_type IN ('diagnosis', 'test_result', 'prescription', 'other')),
  CONSTRAINT ck_medical_visits_items CHECK (jsonb_typeof(items) = 'array'),
  CONSTRAINT ck_medical_visits_entry_method CHECK (entry_method IN ('extracted', 'manual'))
);

CREATE TABLE temp_documents (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  kind varchar(20) NOT NULL,
  status varchar(20) DEFAULT 'uploaded' NOT NULL,
  storage_key varchar(255),
  masked_storage_key varchar(255),
  mime_type varchar(50) NOT NULL,
  draft jsonb,
  masked_count integer DEFAULT 0 NOT NULL,
  consented_at timestamptz,
  error_code varchar(50),
  medical_visit_id uuid,
  expires_at timestamptz NOT NULL,
  disposed_at timestamptz,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_temp_documents PRIMARY KEY (id),
  CONSTRAINT ck_temp_documents_kind CHECK (kind IN ('medical_document', 'audio')),
  CONSTRAINT ck_temp_documents_status CHECK (status IN ('uploaded', 'processing', 'needs_confirmation', 'review', 'completed', 'cancelled', 'failed', 'expired')),
  CONSTRAINT ck_temp_documents_disposed CHECK (status NOT IN ('completed', 'cancelled', 'failed', 'expired') OR (storage_key IS NULL AND masked_storage_key IS NULL AND draft IS NULL AND disposed_at IS NOT NULL))
);

CREATE TABLE albums (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  status varchar(15) DEFAULT 'preparing' NOT NULL,
  title varchar(50) NOT NULL,
  topic varchar(50),
  period_start date NOT NULL,
  period_end date NOT NULL,
  pages jsonb DEFAULT '[]' NOT NULL,
  storage_key varchar(255),
  completed_at timestamptz,
  expires_at timestamptz NOT NULL,
  error_code varchar(50),
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_albums PRIMARY KEY (id),
  CONSTRAINT ck_albums_status CHECK (status IN ('preparing', 'review', 'rendering', 'completed', 'failed', 'expired')),
  CONSTRAINT ck_albums_completed CHECK ((status = 'completed') = (storage_key IS NOT NULL) AND (status <> 'completed' OR completed_at IS NOT NULL)),
  CONSTRAINT ck_albums_period CHECK (period_start <= period_end),
  CONSTRAINT ck_albums_pages CHECK (jsonb_typeof(pages) = 'array')
);

CREATE TABLE schedules (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  created_by uuid,
  title varchar(60) NOT NULL,
  schedule_type varchar(15) NOT NULL,
  starts_on date NOT NULL,
  start_time time,
  rrule varchar(200),
  ends_on date,
  generated_until date NOT NULL,
  source_message_id uuid,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_schedules PRIMARY KEY (id),
  CONSTRAINT ck_schedules_generated CHECK (generated_until >= starts_on),
  CONSTRAINT ck_schedules_type CHECK (schedule_type IN ('vet', 'medication', 'vaccination', 'grooming', 'hygiene', 'walk', 'exercise', 'care', 'training', 'outing', 'other')),
  CONSTRAINT ck_schedules_ends_on CHECK (ends_on IS NULL OR (rrule IS NOT NULL AND ends_on >= starts_on))
);

CREATE TABLE schedule_occurrences (
  id uuid NOT NULL,
  schedule_id uuid NOT NULL,
  original_date date NOT NULL,
  occurs_on date NOT NULL,
  start_time time,
  title_override varchar(60),
  status varchar(10) DEFAULT 'planned' NOT NULL,
  activity_id uuid,
  remind_at timestamptz,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_schedule_occurrences PRIMARY KEY (id),
  CONSTRAINT uq_schedule_occurrences_original UNIQUE (schedule_id, original_date),
  CONSTRAINT ck_schedule_occurrences_status CHECK (status IN ('planned', 'done', 'skipped')),
  CONSTRAINT ck_schedule_occurrences_activity CHECK (activity_id IS NULL OR status = 'done')
);

CREATE TABLE notifications (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid,
  notification_type varchar(20) NOT NULL,
  occurrence_id uuid,
  album_id uuid,
  email_id uuid,
  dedupe_key varchar(100) NOT NULL,
  remind_at timestamptz NOT NULL,
  title varchar(160) NOT NULL,
  body varchar(500) NOT NULL,
  target_date date,
  read_at timestamptz,
  created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_notifications PRIMARY KEY (id),
  CONSTRAINT uq_notifications_dedupe UNIQUE (user_id, dedupe_key),
  CONSTRAINT ck_notifications_schedule CHECK (notification_type <> 'schedule' OR target_date IS NOT NULL),
  CONSTRAINT ck_notifications_type CHECK (notification_type IN ('schedule', 'anniversary', 'album_ready', 'inactive', 'memory_recall', 'stats_report'))
);

CREATE TABLE outbound_emails (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  bundle_key varchar(100) NOT NULL,
  status varchar(10) DEFAULT 'pending' NOT NULL,
  attempts smallint DEFAULT 0 NOT NULL,
  next_attempt_at timestamptz DEFAULT now() NOT NULL,
  sent_at timestamptz,
  operator_notified_at timestamptz,
  error_code varchar(50),
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_outbound_emails PRIMARY KEY (id),
  CONSTRAINT uq_outbound_emails_bundle UNIQUE (user_id, bundle_key),
  CONSTRAINT ck_outbound_emails_status CHECK (status IN ('pending', 'sent', 'failed', 'cancelled')),
  CONSTRAINT ck_outbound_emails_sent CHECK ((status = 'sent') = (sent_at IS NOT NULL)),
  CONSTRAINT ck_outbound_emails_attempts CHECK (attempts BETWEEN 0 AND 2),
  CONSTRAINT ck_outbound_emails_operator CHECK (operator_notified_at IS NULL OR status = 'failed')
);

CREATE TABLE knowledge.knowledge_documents (
  id uuid NOT NULL,
  doc_key varchar(200) NOT NULL,
  category varchar(10) NOT NULL,
  species varchar(5) NOT NULL,
  subject varchar(100) NOT NULL,
  aliases text[] DEFAULT '{}' NOT NULL,
  life_stages text[],
  title varchar(200) NOT NULL,
  source_org varchar(200) NOT NULL,
  source_url varchar(500) NOT NULL,
  license_note varchar(300) NOT NULL,
  source_updated_on date NOT NULL,
  review_status varchar(10) DEFAULT 'pending' NOT NULL,
  reviewed_by varchar(100),
  reviewed_on date,
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_knowledge_documents PRIMARY KEY (id),
  CONSTRAINT uq_knowledge_documents_doc_key UNIQUE (doc_key),
  CONSTRAINT ck_knowledge_documents_category CHECK (category IN ('food', 'disease')),
  CONSTRAINT ck_knowledge_documents_species CHECK (species IN ('dog', 'cat', 'both')),
  CONSTRAINT ck_knowledge_documents_review CHECK (review_status = 'pending' OR (review_status = 'reviewed' AND reviewed_by IS NOT NULL AND reviewed_on IS NOT NULL))
);

CREATE TABLE knowledge.knowledge_chunks (
  id uuid NOT NULL,
  document_id uuid NOT NULL,
  chunk_index integer NOT NULL,
  content text NOT NULL,
  embedding vector(1536) NOT NULL,
  embedding_model varchar(100) NOT NULL,
  created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_knowledge_chunks PRIMARY KEY (id),
  CONSTRAINT uq_knowledge_chunks_document_index UNIQUE (document_id, chunk_index)
);

CREATE TABLE guidance_events (
  id uuid NOT NULL,
  user_id uuid NOT NULL,
  pet_id uuid NOT NULL,
  event_type varchar(20) NOT NULL,
  evidence_status varchar(10) NOT NULL,
  message_id uuid,
  knowledge_document_id uuid,
  dedupe_key varchar(200),
  created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_guidance_events PRIMARY KEY (id),
  CONSTRAINT uq_guidance_events_dedupe UNIQUE (pet_id, dedupe_key),
  CONSTRAINT ck_guidance_events_evidence CHECK (evidence_status IN ('found', 'not_found', 'error')),
  CONSTRAINT ck_guidance_events_type CHECK (event_type IN ('food_warning', 'food_answer', 'disease_answer', 'life_stage_card')),
  CONSTRAINT ck_guidance_events_dedupe CHECK (event_type NOT IN ('food_warning', 'life_stage_card') OR dedupe_key IS NOT NULL)
);

CREATE TABLE jobs (
  id uuid NOT NULL,
  job_type varchar(50) NOT NULL,
  payload jsonb DEFAULT '{}' NOT NULL,
  subject_user_id uuid,
  status varchar(10) DEFAULT 'queued' NOT NULL,
  attempts smallint DEFAULT 0 NOT NULL,
  max_attempts smallint DEFAULT 3 NOT NULL,
  run_after timestamptz DEFAULT now() NOT NULL,
  locked_until timestamptz,
  error_code varchar(50),
  created_at timestamptz DEFAULT now() NOT NULL,
  updated_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_jobs PRIMARY KEY (id),
  CONSTRAINT ck_jobs_status CHECK (status IN ('queued', 'running', 'succeeded', 'failed')),
  CONSTRAINT ck_jobs_attempts CHECK (attempts BETWEEN 0 AND max_attempts)
);

CREATE TABLE ai_usage_logs (
  id uuid NOT NULL,
  purpose varchar(50) NOT NULL,
  provider varchar(30) NOT NULL,
  model varchar(100) NOT NULL,
  status varchar(10) NOT NULL,
  input_tokens integer DEFAULT 0 NOT NULL,
  output_tokens integer DEFAULT 0 NOT NULL,
  latency_ms integer NOT NULL,
  estimated_cost_usd numeric(12,6),
  request_id varchar(100),
  created_at timestamptz DEFAULT now() NOT NULL,
  CONSTRAINT pk_ai_usage_logs PRIMARY KEY (id),
  CONSTRAINT ck_ai_usage_logs_status CHECK (status IN ('success', 'failed', 'timeout'))
);

CREATE TRIGGER trg_users_updated_at BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE auth_identities ADD CONSTRAINT fk_auth_identities_user_id FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE;

CREATE TRIGGER trg_auth_identities_updated_at BEFORE UPDATE ON auth_identities FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE auth_sessions ADD CONSTRAINT fk_auth_sessions_user_id FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE;

CREATE INDEX ix_auth_sessions_user_id ON auth_sessions (user_id);

CREATE INDEX ix_auth_sessions_previous_token_hash ON auth_sessions (previous_token_hash);

CREATE TRIGGER trg_auth_sessions_updated_at BEFORE UPDATE ON auth_sessions FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE notification_settings ADD CONSTRAINT fk_notification_settings_user_id FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE;

CREATE TRIGGER trg_notification_settings_updated_at BEFORE UPDATE ON notification_settings FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE email_verifications ADD CONSTRAINT fk_email_verifications_user_id FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE;

CREATE INDEX ix_email_verifications_user_id ON email_verifications (user_id, created_at DESC);

ALTER TABLE pets ADD CONSTRAINT fk_pets_user_id FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE;

CREATE TRIGGER trg_pets_updated_at BEFORE UPDATE ON pets FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE pet_members ADD CONSTRAINT fk_pet_members_pet_id FOREIGN KEY (pet_id) REFERENCES pets (id) ON DELETE CASCADE;

ALTER TABLE pet_members ADD CONSTRAINT fk_pet_members_user_id FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE;

CREATE INDEX ix_pet_members_user_id ON pet_members (user_id);

ALTER TABLE pet_invitations ADD CONSTRAINT fk_pet_invitations_pet_id FOREIGN KEY (pet_id) REFERENCES pets (id) ON DELETE CASCADE;

CREATE INDEX ix_pet_invitations_pet_id ON pet_invitations (pet_id, created_at DESC);

ALTER TABLE idempotency_keys ADD CONSTRAINT fk_idempotency_keys_user_id FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE;

CREATE INDEX ix_idempotency_keys_expires_at ON idempotency_keys (expires_at);

ALTER TABLE conversations ADD CONSTRAINT fk_conversations_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE conversations ADD CONSTRAINT fk_conversations_created_by FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE SET NULL;

CREATE INDEX ix_conversations_pet_last ON conversations (pet_id, last_message_at DESC);

CREATE TRIGGER trg_conversations_updated_at BEFORE UPDATE ON conversations FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE messages ADD CONSTRAINT fk_messages_conversation_id FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE;

CREATE INDEX ix_messages_conversation_created ON messages (conversation_id, created_at, id);

ALTER TABLE message_attachments ADD CONSTRAINT fk_message_attachments_message_id FOREIGN KEY (message_id) REFERENCES messages (id) ON DELETE CASCADE;

ALTER TABLE message_attachments ADD CONSTRAINT fk_message_attachments_photo_id FOREIGN KEY (photo_id) REFERENCES photos (id) ON DELETE SET NULL;

ALTER TABLE message_attachments ADD CONSTRAINT fk_message_attachments_temp_document_id FOREIGN KEY (temp_document_id) REFERENCES temp_documents (id) ON DELETE SET NULL;

CREATE INDEX ix_message_attachments_message_id ON message_attachments (message_id);

CREATE INDEX ix_message_attachments_photo_id ON message_attachments (photo_id);

CREATE INDEX ix_message_attachments_temp_document_id ON message_attachments (temp_document_id);

ALTER TABLE photo_search_states ADD CONSTRAINT fk_photo_search_states_conversation_id FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE;

CREATE TRIGGER trg_photo_search_states_updated_at BEFORE UPDATE ON photo_search_states FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE activities ADD CONSTRAINT fk_activities_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE activities ADD CONSTRAINT fk_activities_source_message_id FOREIGN KEY (source_message_id) REFERENCES messages (id) ON DELETE SET NULL;

ALTER TABLE activities ADD CONSTRAINT fk_activities_created_by FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE SET NULL;

CREATE INDEX ix_activities_pet_occurred ON activities (pet_id, occurred_on DESC);

CREATE TRIGGER trg_activities_updated_at BEFORE UPDATE ON activities FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE feed_posts ADD CONSTRAINT fk_feed_posts_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE feed_posts ADD CONSTRAINT fk_feed_posts_created_by FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE SET NULL;

ALTER TABLE feed_posts ADD CONSTRAINT fk_feed_posts_activity_id FOREIGN KEY (activity_id) REFERENCES activities (id) ON DELETE SET NULL;

ALTER TABLE feed_posts ADD CONSTRAINT fk_feed_posts_source_message_id FOREIGN KEY (source_message_id) REFERENCES messages (id) ON DELETE SET NULL;

CREATE INDEX ix_feed_posts_pet_date ON feed_posts (pet_id, activity_date DESC, id DESC);

CREATE INDEX ix_feed_posts_activity_id ON feed_posts (activity_id);

CREATE TRIGGER trg_feed_posts_updated_at BEFORE UPDATE ON feed_posts FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE upload_batches ADD CONSTRAINT fk_upload_batches_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE upload_batches ADD CONSTRAINT fk_upload_batches_message_id FOREIGN KEY (message_id) REFERENCES messages (id) ON DELETE SET NULL;

CREATE INDEX ix_upload_batches_pet_created ON upload_batches (pet_id, created_at DESC);

CREATE INDEX ix_upload_batches_expires_at ON upload_batches (expires_at) WHERE status IN ('reviewing', 'awaiting_confirmation');

CREATE TRIGGER trg_upload_batches_updated_at BEFORE UPDATE ON upload_batches FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE photos ADD CONSTRAINT fk_photos_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE photos ADD CONSTRAINT fk_photos_post_id FOREIGN KEY (post_id, pet_id) REFERENCES feed_posts (id, pet_id) ON DELETE CASCADE;

ALTER TABLE photos ADD CONSTRAINT fk_photos_batch_id FOREIGN KEY (batch_id) REFERENCES upload_batches (id) ON DELETE SET NULL;

CREATE INDEX ix_photos_pet_posted ON photos (pet_id, posted_at DESC, id DESC);

CREATE TRIGGER trg_photos_updated_at BEFORE UPDATE ON photos FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE feed_post_tags ADD CONSTRAINT fk_feed_post_tags_post_id FOREIGN KEY (post_id) REFERENCES feed_posts (id) ON DELETE CASCADE;

ALTER TABLE health_profiles ADD CONSTRAINT fk_health_profiles_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

CREATE TRIGGER trg_health_profiles_updated_at BEFORE UPDATE ON health_profiles FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE weight_measurements ADD CONSTRAINT fk_weight_measurements_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE weight_measurements ADD CONSTRAINT fk_weight_measurements_medical_visit_id FOREIGN KEY (medical_visit_id) REFERENCES medical_visits (id) ON DELETE SET NULL;

ALTER TABLE weight_measurements ADD CONSTRAINT fk_weight_measurements_source_message_id FOREIGN KEY (source_message_id) REFERENCES messages (id) ON DELETE SET NULL;

ALTER TABLE weight_measurements ADD CONSTRAINT fk_weight_measurements_created_by FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE SET NULL;

CREATE INDEX ix_weight_measurements_medical_visit_id ON weight_measurements (medical_visit_id);

CREATE INDEX ix_weight_measurements_source_message_id ON weight_measurements (source_message_id);

CREATE TRIGGER trg_weight_measurements_updated_at BEFORE UPDATE ON weight_measurements FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE health_notes ADD CONSTRAINT fk_health_notes_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE health_notes ADD CONSTRAINT fk_health_notes_medical_visit_id FOREIGN KEY (medical_visit_id) REFERENCES medical_visits (id) ON DELETE SET NULL;

ALTER TABLE health_notes ADD CONSTRAINT fk_health_notes_source_message_id FOREIGN KEY (source_message_id) REFERENCES messages (id) ON DELETE SET NULL;

ALTER TABLE health_notes ADD CONSTRAINT fk_health_notes_created_by FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE SET NULL;

CREATE INDEX ix_health_notes_pet_noted ON health_notes (pet_id, noted_on DESC);

CREATE INDEX ix_health_notes_medical_visit_id ON health_notes (medical_visit_id);

CREATE TRIGGER trg_health_notes_updated_at BEFORE UPDATE ON health_notes FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE medical_visits ADD CONSTRAINT fk_medical_visits_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE medical_visits ADD CONSTRAINT fk_medical_visits_activity_id FOREIGN KEY (activity_id) REFERENCES activities (id) ON DELETE SET NULL;

ALTER TABLE medical_visits ADD CONSTRAINT fk_medical_visits_created_by FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE SET NULL;

CREATE INDEX ix_medical_visits_pet_visited ON medical_visits (pet_id, visited_on DESC, hospital_name);

CREATE INDEX ix_medical_visits_activity_id ON medical_visits (activity_id);

CREATE TRIGGER trg_medical_visits_updated_at BEFORE UPDATE ON medical_visits FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE temp_documents ADD CONSTRAINT fk_temp_documents_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE temp_documents ADD CONSTRAINT fk_temp_documents_medical_visit_id FOREIGN KEY (medical_visit_id) REFERENCES medical_visits (id) ON DELETE SET NULL;

CREATE INDEX ix_temp_documents_expires_at ON temp_documents (expires_at) WHERE disposed_at IS NULL;

CREATE INDEX ix_temp_documents_pet_id ON temp_documents (pet_id);

CREATE TRIGGER trg_temp_documents_updated_at BEFORE UPDATE ON temp_documents FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE albums ADD CONSTRAINT fk_albums_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

CREATE INDEX ix_albums_pet_id ON albums (pet_id, created_at DESC);

CREATE INDEX ix_albums_expires_at ON albums (expires_at) WHERE status <> 'expired';

CREATE TRIGGER trg_albums_updated_at BEFORE UPDATE ON albums FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE schedules ADD CONSTRAINT fk_schedules_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE schedules ADD CONSTRAINT fk_schedules_source_message_id FOREIGN KEY (source_message_id) REFERENCES messages (id) ON DELETE SET NULL;

ALTER TABLE schedules ADD CONSTRAINT fk_schedules_created_by FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE SET NULL;

CREATE INDEX ix_schedules_pet_id ON schedules (pet_id);

CREATE INDEX ix_schedules_generated_until ON schedules (generated_until) WHERE rrule IS NOT NULL;

CREATE INDEX ix_schedules_source_message_id ON schedules (source_message_id);

CREATE TRIGGER trg_schedules_updated_at BEFORE UPDATE ON schedules FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE schedule_occurrences ADD CONSTRAINT fk_schedule_occurrences_schedule_id FOREIGN KEY (schedule_id) REFERENCES schedules (id) ON DELETE CASCADE;

ALTER TABLE schedule_occurrences ADD CONSTRAINT fk_schedule_occurrences_activity_id FOREIGN KEY (activity_id) REFERENCES activities (id) ON DELETE SET NULL;

CREATE INDEX ix_schedule_occurrences_schedule_occurs ON schedule_occurrences (schedule_id, occurs_on);

CREATE INDEX ix_schedule_occurrences_remind_at ON schedule_occurrences (remind_at) WHERE status = 'planned';

CREATE INDEX ix_schedule_occurrences_activity_id ON schedule_occurrences (activity_id);

CREATE TRIGGER trg_schedule_occurrences_updated_at BEFORE UPDATE ON schedule_occurrences FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE notifications ADD CONSTRAINT fk_notifications_user_id FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE;

ALTER TABLE notifications ADD CONSTRAINT fk_notifications_occurrence_id FOREIGN KEY (occurrence_id) REFERENCES schedule_occurrences (id) ON DELETE SET NULL;

ALTER TABLE notifications ADD CONSTRAINT fk_notifications_pet_id FOREIGN KEY (pet_id) REFERENCES pets (id) ON DELETE CASCADE;

ALTER TABLE notifications ADD CONSTRAINT fk_notifications_email_id FOREIGN KEY (email_id) REFERENCES outbound_emails (id) ON DELETE SET NULL;

ALTER TABLE notifications ADD CONSTRAINT fk_notifications_album_id FOREIGN KEY (album_id) REFERENCES albums (id) ON DELETE SET NULL;

CREATE INDEX ix_notifications_user_created ON notifications (user_id, created_at DESC);

CREATE INDEX ix_notifications_user_unread ON notifications (user_id) WHERE read_at IS NULL;

CREATE INDEX ix_notifications_occurrence_id ON notifications (occurrence_id);

CREATE INDEX ix_notifications_pet_id ON notifications (pet_id);

CREATE INDEX ix_notifications_email_id ON notifications (email_id);

CREATE INDEX ix_notifications_created_at ON notifications (created_at);

CREATE INDEX ix_notifications_album_id ON notifications (album_id);

ALTER TABLE outbound_emails ADD CONSTRAINT fk_outbound_emails_user_id FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE;

CREATE INDEX ix_outbound_emails_next_attempt ON outbound_emails (next_attempt_at) WHERE status = 'pending';

CREATE TRIGGER trg_outbound_emails_updated_at BEFORE UPDATE ON outbound_emails FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX ix_knowledge_documents_lookup ON knowledge.knowledge_documents (category, subject) WHERE review_status = 'reviewed';

CREATE TRIGGER trg_knowledge_documents_updated_at BEFORE UPDATE ON knowledge.knowledge_documents FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE knowledge.knowledge_chunks ADD CONSTRAINT fk_knowledge_chunks_document_id FOREIGN KEY (document_id) REFERENCES knowledge.knowledge_documents (id) ON DELETE CASCADE;

ALTER TABLE guidance_events ADD CONSTRAINT fk_guidance_events_pet_id FOREIGN KEY (pet_id, user_id) REFERENCES pets (id, user_id) ON DELETE CASCADE;

ALTER TABLE guidance_events ADD CONSTRAINT fk_guidance_events_message_id FOREIGN KEY (message_id) REFERENCES messages (id) ON DELETE SET NULL;

ALTER TABLE guidance_events ADD CONSTRAINT fk_guidance_events_knowledge_document_id FOREIGN KEY (knowledge_document_id) REFERENCES knowledge.knowledge_documents (id) ON DELETE SET NULL;

CREATE INDEX ix_guidance_events_message_id ON guidance_events (message_id);

CREATE INDEX ix_guidance_events_knowledge_document_id ON guidance_events (knowledge_document_id);

CREATE INDEX ix_jobs_run_after ON jobs (run_after) WHERE status IN ('queued', 'running');

CREATE TRIGGER trg_jobs_updated_at BEFORE UPDATE ON jobs FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX ix_ai_usage_logs_created_at ON ai_usage_logs (created_at);

CREATE INDEX ix_ai_usage_logs_request_id ON ai_usage_logs (request_id);
