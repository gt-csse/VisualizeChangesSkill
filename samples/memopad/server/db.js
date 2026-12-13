import { DatabaseSync } from 'node:sqlite';
import { fileURLToPath } from 'node:url';
import { createPatch } from 'diff';

// MEMOPAD_DB overrides the database file (tests use ':memory:')
const dbPath =
  process.env.MEMOPAD_DB || fileURLToPath(new URL('./memos.db', import.meta.url));
const db = new DatabaseSync(dbPath);

db.exec(`
  CREATE TABLE IF NOT EXISTS memos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    body       TEXT NOT NULL,
    updated_at TEXT NOT NULL
  );
  CREATE TABLE IF NOT EXISTS editlog (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    memo_id    INTEGER NOT NULL,
    diff       TEXT NOT NULL,
    created_at TEXT NOT NULL
  );
  CREATE INDEX IF NOT EXISTS editlog_memo_id ON editlog (memo_id);
`);

// Runs fn inside a transaction, rolling back if it throws
function transaction(fn) {
  db.exec('BEGIN');
  try {
    const result = fn();
    db.exec('COMMIT');
    return result;
  } catch (err) {
    db.exec('ROLLBACK');
    throw err;
  }
}

// Records a unified diff from oldBody to newBody, without the "Index:" / "===" header
function logEdit(memoId, oldBody, newBody, now) {
  const diff = createPatch('memo', oldBody, newBody).split('\n').slice(2).join('\n');
  db.prepare('INSERT INTO editlog (memo_id, diff, created_at) VALUES (?, ?, ?)').run(
    memoId,
    diff,
    now
  );
}

export function listMemos() {
  return db.prepare('SELECT * FROM memos ORDER BY updated_at DESC').all();
}

export function getMemo(id) {
  return db.prepare('SELECT * FROM memos WHERE id = ?').get(id);
}

export function createMemo(body) {
  const now = new Date().toISOString();
  const id = transaction(() => {
    const { lastInsertRowid } = db
      .prepare('INSERT INTO memos (body, updated_at) VALUES (?, ?)')
      .run(body, now);
    logEdit(lastInsertRowid, '', body, now);
    return lastInsertRowid;
  });
  return getMemo(id);
}

export function updateMemo(id, body) {
  const old = getMemo(id);
  if (!old) return undefined;
  if (old.body === body) return old; // nothing changed, nothing to log
  const now = new Date().toISOString();
  transaction(() => {
    db.prepare('UPDATE memos SET body = ?, updated_at = ? WHERE id = ?').run(body, now, id);
    logEdit(old.id, old.body, body, now);
  });
  return getMemo(id);
}

export function deleteMemo(id) {
  transaction(() => {
    db.prepare('DELETE FROM editlog WHERE memo_id = ?').run(id);
    db.prepare('DELETE FROM memos WHERE id = ?').run(id);
  });
}

// A memo's edits, newest first
export function listEditlog(memoId) {
  return db
    .prepare('SELECT id, diff, created_at FROM editlog WHERE memo_id = ? ORDER BY id DESC')
    .all(memoId);
}
