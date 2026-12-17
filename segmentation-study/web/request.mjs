// Bound local requests so a stalled server never leaves the controls disabled forever.
export async function fetchJsonWithDeadline(url, options = {}, timeoutMs = 60000, fetcher = globalThis.fetch) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetcher(url, {...options, signal: controller.signal});
    const data = await response.json();
    return {response, data};
  } catch (error) {
    if (controller.signal.aborted) {
      const timeout = new Error('The local server took too long to respond. Please try again.');
      timeout.name = 'TimeoutError';
      throw timeout;
    }
    throw error;
  } finally {
    clearTimeout(timer);
  }
}
