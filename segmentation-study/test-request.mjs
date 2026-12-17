import test from 'node:test';
import assert from 'node:assert/strict';
import {fetchJsonWithDeadline} from './web/request.mjs';

test('a stalled request times out instead of staying pending', async () => {
  const stalled = (_url, {signal}) => new Promise((_resolve, reject) => {
    signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), {once:true});
  });
  await assert.rejects(fetchJsonWithDeadline('/api/example', {}, 20, stalled), {name:'TimeoutError'});
});

test('a successful response cancels its deadline', async () => {
  let signal;
  const {response, data} = await fetchJsonWithDeadline('/api/example', {}, 20, async (_url, options) => {
    signal = options.signal;
    return {status:200, json:async () => ({done:true})};
  });
  assert.equal(response.status, 200);
  assert.equal(data.done, true);
  await new Promise(resolve => setTimeout(resolve, 35));
  assert.equal(signal.aborted, false);
});

test('ordinary network errors remain distinguishable from timeouts', async () => {
  const failure = new TypeError('Network unavailable');
  await assert.rejects(fetchJsonWithDeadline('/api/example', {}, 1000, async () => {throw failure;}), error => error === failure);
});

test('the deadline also covers a response body that stalls after headers', async () => {
  const stalledBody = async (_url, {signal}) => ({json:() => new Promise((_resolve, reject) => {
    signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), {once:true});
  })});
  await assert.rejects(fetchJsonWithDeadline('/api/example', {}, 20, stalledBody), {name:'TimeoutError'});
});
