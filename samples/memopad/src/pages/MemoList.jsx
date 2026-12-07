import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { listMemos } from '../api.js';
import { memoTitle, formatTime } from '../title.js';

export default function MemoList() {
  const [memos, setMemos] = useState([]);
  const navigate = useNavigate();

  useEffect(() => {
    listMemos().then(setMemos);
  }, []);

  return (
    <div>
      <button onClick={() => navigate('/memos/new')}>New memo</button>
      {memos.length === 0 && <p className="muted">No memos yet.</p>}
      <ul className="memo-list">
        {memos.map((memo) => (
          <li key={memo.id}>
            <Link to={`/memos/${memo.id}`}>{memoTitle(memo.body)}</Link>
            <span className="muted">{formatTime(memo.updated_at)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
