import { DatabaseSync } from 'node:sqlite';
import { fileURLToPath } from 'node:url';

// MEMOPAD_DB overrides the database file (tests use ':memory:')
const dbPath =
  process.env.MEMOPAD_DB || fileURLToPath(new URL('./memos.db', import.meta.url));
const db = new DatabaseSync(dbPath);

db.exec(`
  CREATE TABLE IF NOT EXISTS memos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    body       TEXT NOT NULL,
    updated_at TEXT NOT NULL
  )
`);

export function listMemos() {
  return db.prepare('SELECT * FROM memos ORDER BY updated_at DESC').all();
}

export function getMemo(id) {
  return db.prepare('SELECT * FROM memos WHERE id = ?').get(id);
}

export function createMemo(body) {
  const now = new Date().toISOString();
  const { lastInsertRowid } = db
    .prepare('INSERT INTO memos (body, updated_at) VALUES (?, ?)')
    .run(body, now);
  return getMemo(lastInsertRowid);
}

export function updateMemo(id, body) {
  const now = new Date().toISOString();
  db.prepare('UPDATE memos SET body = ?, updated_at = ? WHERE id = ?').run(body, now, id);
  return getMemo(id);
}

export function deleteMemo(id) {
  db.prepare('DELETE FROM memos WHERE id = ?').run(id);
}
