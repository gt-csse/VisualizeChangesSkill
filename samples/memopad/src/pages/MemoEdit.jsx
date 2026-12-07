import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getMemo, createMemo, updateMemo } from '../api.js';

// Used for both "/memos/new" (no id) and "/memos/:id/edit"
export default function MemoEdit() {
  const { id } = useParams();
  const isNew = id === undefined;
  const navigate = useNavigate();
  const [text, setText] = useState('');

  useEffect(() => {
    if (!isNew) getMemo(id).then((memo) => setText(memo.body));
  }, [id, isNew]);

  async function handleCommit() {
    if (text.trim() === '') {
      // Never save an empty memo
      navigate('/');
    } else if (isNew) {
      const memo = await createMemo(text);
      navigate(`/memos/${memo.id}`);
    } else {
      await updateMemo(id, text);
      navigate(`/memos/${id}`);
    }
  }

  function handleCancel() {
    navigate(isNew ? '/' : `/memos/${id}`);
  }

  return (
    <div>
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Write your memo in Markdown..."
        autoFocus
      />
      <div className="toolbar">
        <button onClick={handleCommit}>Commit</button>
        <button onClick={handleCancel}>Cancel</button>
      </div>
    </div>
  );
}
