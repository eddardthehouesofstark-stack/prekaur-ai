
CREATE TABLE IF NOT EXISTS profiles (id TEXT PRIMARY KEY, display_name TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS moderation_results (id TEXT PRIMARY KEY, decision TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS posts (id TEXT PRIMARY KEY, author_id TEXT NOT NULL REFERENCES profiles(id), caption TEXT NOT NULL, media_url TEXT, media_type TEXT, result_id TEXT NOT NULL REFERENCES moderation_results(id), created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS comments (id TEXT PRIMARY KEY, post_id TEXT NOT NULL REFERENCES posts(id), text TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS likes (post_id TEXT NOT NULL REFERENCES posts(id), profile_id TEXT NOT NULL REFERENCES profiles(id), PRIMARY KEY(post_id, profile_id));
CREATE TABLE IF NOT EXISTS follows (follower_id TEXT NOT NULL REFERENCES profiles(id), followed_id TEXT NOT NULL REFERENCES profiles(id), PRIMARY KEY(follower_id, followed_id));
CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, post_id TEXT NOT NULL REFERENCES posts(id), reason TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS appeals (id TEXT PRIMARY KEY, result_id TEXT NOT NULL REFERENCES moderation_results(id), reason TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notifications (id TEXT PRIMARY KEY, message TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS feed_events (id TEXT PRIMARY KEY, post_id TEXT, kind TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS feed_resets (id TEXT PRIMARY KEY, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS posts_created ON posts(created_at);
CREATE INDEX IF NOT EXISTS results_created ON moderation_results(created_at);
