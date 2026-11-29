import test from 'node:test';
import assert from 'node:assert/strict';
import { decide, fixtures, createMockProvider } from '../src/provider.js';
test('authority determines mandatory holds and blocks',()=>{
  assert.equal(decide('DENIED',10000,0),'BLOCK');
  assert.equal(decide('UNAVAILABLE',10000,0),'HOLD');
});
test('fixtures replay consistently and missing history uses base',()=>{
  const rows=fixtures();
  assert.deepEqual(rows,fixtures());
  assert.equal(new Set(rows.map(t=>t.id)).size,rows.length);
  for(const t of rows.filter(t=>!t.available))assert.equal(t.base,t.history);
});
test('provider reports distinct empty, unavailable and error states',async()=>{
  const provider=createMockProvider();
  assert.deepEqual((await provider.load('empty')).transactions,[]);
  assert.equal((await provider.load('unavailable')).status,'unavailable');
  await assert.rejects(provider.load('error'));
});
