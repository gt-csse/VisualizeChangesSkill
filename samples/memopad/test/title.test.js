import { describe, it, expect } from 'vitest';
import { memoTitle } from '../src/title.js';

describe('memoTitle', () => {
  it('uses the first heading', () => {
    expect(memoTitle('intro text\n# Hello\n## Later')).toBe('Hello');
  });

  it('accepts any heading level', () => {
    expect(memoTitle('### Deep heading')).toBe('Deep heading');
  });

  it('falls back to the first non-blank line', () => {
    expect(memoTitle('\n\n  first line  \nsecond')).toBe('first line');
  });

  it('does not treat "#" without a space as a heading', () => {
    expect(memoTitle('#tag\nplain')).toBe('#tag');
  });

  it('returns "(untitled)" for blank text', () => {
    expect(memoTitle('  \n\t\n')).toBe('(untitled)');
  });
});
