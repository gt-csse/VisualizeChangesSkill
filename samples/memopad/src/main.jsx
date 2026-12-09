import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import MemoList from './pages/MemoList.jsx';
import MemoShow from './pages/MemoShow.jsx';
import MemoEdit from './pages/MemoEdit.jsx';
import MemoHistory from './pages/MemoHistory.jsx';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <h1 className="app-title">Memopad</h1>
      <Routes>
        <Route path="/" element={<MemoList />} />
        <Route path="/memos/new" element={<MemoEdit />} />
        <Route path="/memos/:id" element={<MemoShow />} />
        <Route path="/memos/:id/edit" element={<MemoEdit />} />
        <Route path="/memos/:id/history" element={<MemoHistory />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
);
