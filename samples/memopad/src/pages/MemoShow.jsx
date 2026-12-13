import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import { getMemo, deleteMemo } from '../api.js';
import { formatTime } from '../title.js';

export default function MemoShow() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [memo, setMemo] = useState(null);

  useEffect(() => {
    getMemo(id).then(setMemo).catch(() => navigate('/'));
  }, [id, navigate]);

  async function handleDelete() {
    if (!window.confirm('Delete this memo?')) return;
    await deleteMemo(id);
    navigate('/');
  }

  if (!memo) return <p className="muted">Loading...</p>;

  return (
    <div>
      <div className="toolbar">
        <button onClick={() => navigate('/')}>Back</button>
        <button onClick={() => navigate(`/memos/${id}/edit`)}>Edit</button>
        <button onClick={() => navigate(`/memos/${id}/history`)}>History</button>
        <button className="danger" onClick={handleDelete}>Delete</button>
      </div>
      <p className="muted">Updated {formatTime(memo.updated_at)}</p>
      <article className="memo-body">
        <ReactMarkdown>{memo.body}</ReactMarkdown>
      </article>
    </div>
  );
}
