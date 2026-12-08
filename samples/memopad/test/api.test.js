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

  it('records a diff for each change, newest first', async () => {
    const { body: memo } = await request(app).post('/api/memos').send({ body: 'one\ntwo\n' });
    await request(app).put(`/api/memos/${memo.id}`).send({ body: 'one\nTWO\n' });
    await request(app).put(`/api/memos/${memo.id}`).send({ body: 'one\nTWO\nthree\n' });

    const res = await request(app).get(`/api/memos/${memo.id}/history`);
    expect(res.status).toBe(200);
    expect(res.body).toHaveLength(3);
    const [latest, middle, first] = res.body;
    expect(latest.id > middle.id && middle.id > first.id).toBe(true);
    expect(latest.created_at).toBeTruthy();
    expect(latest.diff).toContain('+three');
    expect(middle.diff).toContain('-two');
    expect(middle.diff).toContain('+TWO');
    expect(first.diff).toContain('+one');
    expect(first.diff).not.toContain('Index:');
  });

  it('does not record a change when the body is unchanged', async () => {
    const { body: memo } = await request(app).post('/api/memos').send({ body: 'same' });
    await request(app).put(`/api/memos/${memo.id}`).send({ body: 'same' });
    const res = await request(app).get(`/api/memos/${memo.id}/history`);
    expect(res.body).toHaveLength(1);
  });

  it('returns 404 for the history of a missing or deleted memo', async () => {
    expect((await request(app).get('/api/memos/9999/history')).status).toBe(404);
    const { body: memo } = await request(app).post('/api/memos').send({ body: 'bye' });
    await request(app).delete(`/api/memos/${memo.id}`);
    expect((await request(app).get(`/api/memos/${memo.id}/history`)).status).toBe(404);
  });
});
