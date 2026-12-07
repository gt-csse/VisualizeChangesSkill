import { describe, it, expect } from 'vitest';
import request from 'supertest';
import { app } from '../server/app.js';

// MEMOPAD_DB is ':memory:' (see vite.config.js), so this starts with an empty database

describe('memo API', () => {
  it('starts with no memos', async () => {
    const res = await request(app).get('/api/memos');
    expect(res.status).toBe(200);
    expect(res.body).toEqual([]);
  });

  it('creates, reads, updates and deletes a memo', async () => {
    const created = await request(app).post('/api/memos').send({ body: '# First' });
    expect(created.status).toBe(201);
    expect(created.body).toMatchObject({ body: '# First' });
    expect(created.body.updated_at).toBeTruthy();
    const id = created.body.id;

    const fetched = await request(app).get(`/api/memos/${id}`);
    expect(fetched.status).toBe(200);
    expect(fetched.body.body).toBe('# First');

    const updated = await request(app).put(`/api/memos/${id}`).send({ body: '# Changed' });
    expect(updated.status).toBe(200);
    expect(updated.body.body).toBe('# Changed');
    expect(updated.body.updated_at >= created.body.updated_at).toBe(true);

    const deleted = await request(app).delete(`/api/memos/${id}`);
    expect(deleted.status).toBe(204);

    const missing = await request(app).get(`/api/memos/${id}`);
    expect(missing.status).toBe(404);
  });

  it('lists memos newest first', async () => {
    const a = await request(app).post('/api/memos').send({ body: 'older' });
    await new Promise((resolve) => setTimeout(resolve, 5)); // ensure distinct timestamps
    const b = await request(app).post('/api/memos').send({ body: 'newer' });

    const res = await request(app).get('/api/memos');
    expect(res.body.map((m) => m.id)).toEqual([b.body.id, a.body.id]);
  });

  it('returns 404 when updating a missing memo', async () => {
    const res = await request(app).put('/api/memos/9999').send({ body: 'x' });
    expect(res.status).toBe(404);
  });
});
