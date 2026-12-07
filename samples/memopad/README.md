# Memopad

A tiny markdown memo pad: React front end, Node.js (Express) back end, SQLite storage.

## Prerequisites

- Node.js 22.13 or later (uses the built-in `node:sqlite` module, so no native build step is needed)

## Setup

```sh
npm install
```

## Run in development

```sh
npm run dev
```

This starts the API server on port 3001 and the Vite dev server on port 5173
(which proxies `/api` to the API server). Open http://localhost:5173.

## Run in production mode

```sh
npm run build
npm start
```

Express serves both the built React app and the API. Open http://localhost:3001
(set `PORT` to use a different port).

## Run the tests

```sh
npm test
```

Vitest runs unit tests for the title logic (`test/title.test.js`) and API tests
with supertest (`test/api.test.js`). The tests use an in-memory database, so
your `server/memos.db` is never touched. CI runs the same command on every pull
request that changes this sample (`.github/workflows/memopad.yml` at the repo root).

## How it works

| Page | URL | What it does |
|---|---|---|
| Memo list | `/` | Lists memos (title = first heading, or first line) and a "New memo" button |
| Show memo | `/memos/:id` | Renders the markdown; Edit / Delete (with confirmation) buttons |
| Edit memo | `/memos/:id/edit`, `/memos/new` | Textarea with Commit / Cancel. Committing blank text saves nothing and returns to the list |

## Project structure

```
server/
  app.js          Express app: REST API under /api/memos, serves dist/ in production
  index.js        Starts the server
  db.js           SQLite schema and queries (MEMOPAD_DB env var overrides the file)
src/
  main.jsx        Router setup
  api.js          fetch wrappers for the REST API
  title.js        Memo title extraction and timestamp formatting
  pages/          MemoList, MemoShow, MemoEdit
test/             Vitest unit and API tests
```

Memos are stored in `server/memos.db`, which is created automatically on first run.
Delete that file to start over.
