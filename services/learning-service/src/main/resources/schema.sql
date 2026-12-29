create table if not exists users(id bigserial primary key, name text unique not null, hash text not null);
create table if not exists courses(id bigserial primary key, title text not null, owner bigint references users, code text unique not null, kb text);
alter table courses add column if not exists deleted_at timestamptz;
create table if not exists members(course bigint references courses, student bigint references users, primary key(course,student));
create index if not exists member_courses on members(student,course desc);
create table if not exists notes(
 id bigserial primary key, course bigint references courses, author bigint references users, title text not null,
 content bytea not null, state text not null default 'QUEUED', remote_id text, body text,
 attempts int default 0, due timestamptz default now(), created timestamptz default now(), unique(course,title));
create index if not exists note_course on notes(course,id desc);
create table if not exists reactions(note bigint references notes on delete cascade, student bigint references users, kind text, primary key(note,student,kind));

-- Existing live uploads get a deadline on their next status check.
alter table notes add column if not exists parse_deadline timestamptz;
