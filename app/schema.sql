CREATE TABLE IF NOT EXISTS projects(
 id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 name text NOT NULL, brief text NOT NULL
);
CREATE TABLE IF NOT EXISTS questions(
 id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 project int NOT NULL REFERENCES projects ON DELETE CASCADE,
 title text NOT NULL, rubric text NOT NULL, cap int NOT NULL,
 draft text NOT NULL, version int NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS history(
 question int NOT NULL REFERENCES questions ON DELETE CASCADE,
 version int NOT NULL, draft text NOT NULL, saved timestamptz DEFAULT now(),
 PRIMARY KEY(question,version)
);
CREATE TABLE IF NOT EXISTS docs(
 id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 project int REFERENCES projects ON DELETE CASCADE,
 kind text CHECK(kind IN ('UK procurement','Engineering','Tender','Evidence')),
 title text NOT NULL, ref text NOT NULL, body text NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks(
 id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 doc int NOT NULL REFERENCES docs ON DELETE CASCADE, seq int NOT NULL,
 body text NOT NULL, embedding vector NOT NULL,
 words tsvector GENERATED ALWAYS AS (to_tsvector('english',body)) STORED
);
CREATE TABLE IF NOT EXISTS index_meta(key text PRIMARY KEY, val text NOT NULL);
CREATE TABLE IF NOT EXISTS reviews(
 question int PRIMARY KEY REFERENCES questions ON DELETE CASCADE,
 result jsonb NOT NULL
);
