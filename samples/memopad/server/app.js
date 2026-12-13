import express from 'express';
import { fileURLToPath } from 'node:url';
import { listMemos, getMemo, createMemo, updateMemo, deleteMemo, listEditlog } from './db.js';

// The Express app, exported without listening so tests can use it directly
export const app = express();
app.use(express.json());

app.get('/api/memos', (req, res) => {
  res.json(listMemos());
});

app.get('/api/memos/:id', (req, res) => {
  const memo = getMemo(req.params.id);
  if (!memo) return res.status(404).json({ error: 'Not found' });
  res.json(memo);
});

app.get('/api/memos/:id/history', (req, res) => {
  if (!getMemo(req.params.id)) return res.status(404).json({ error: 'Not found' });
  res.json(listEditlog(req.params.id));
});

app.post('/api/memos', (req, res) => {
  res.status(201).json(createMemo(String(req.body.body ?? '')));
});

app.put('/api/memos/:id', (req, res) => {
  const memo = updateMemo(req.params.id, String(req.body.body ?? ''));
  if (!memo) return res.status(404).json({ error: 'Not found' });
  res.json(memo);
});

app.delete('/api/memos/:id', (req, res) => {
  deleteMemo(req.params.id);
  res.status(204).end();
});

// In production, serve the built React app and let it handle routing
const distDir = fileURLToPath(new URL('../dist', import.meta.url));
app.use(express.static(distDir));
app.get('/{*path}', (req, res) => res.sendFile('index.html', { root: distDir }));
