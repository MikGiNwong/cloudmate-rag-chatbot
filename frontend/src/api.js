export async function askQuestion(question, signal) {
  const base = (import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? '/api' : '')).replace(/\/$/, '');
  if (!base) throw new Error('서비스 연결 설정이 준비되지 않았습니다. 관리자에게 문의해 주세요.');
  const response = await fetch(`${base}/chat`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }), signal,
  });
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('서버 응답을 확인할 수 없습니다. 잠시 후 다시 시도해 주세요.');
  }
  const data = await response.json();
  if (!response.ok) {
    const messages = {
      400: '질문을 1~1,000자로 입력해 주세요.',
      429: '요청이 많습니다. 잠시 후 다시 시도해 주세요.',
      502: '답변의 근거를 확인하지 못했습니다. 질문을 구체적으로 바꿔 주세요.',
      503: '문서 검색·답변 서비스를 사용할 수 없습니다. 잠시 후 다시 시도해 주세요.',
      504: '답변 준비가 지연되고 있습니다. 잠시 후 다시 시도해 주세요.',
    };
    throw new Error(messages[response.status] || '요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.');
  }
  if (!['answered', 'insufficient_evidence'].includes(data.status) || typeof data.answer !== 'string'
      || !data.answer.trim() || !Array.isArray(data.sources)) throw new Error('답변 형식을 확인할 수 없습니다.');
  if (data.status === 'answered' && !data.sources.length) throw new Error('답변의 출처를 확인할 수 없습니다.');
  if (data.status === 'insufficient_evidence' && data.sources.length) throw new Error('답변 형식을 확인할 수 없습니다.');
  for (const source of data.sources) {
    let url;
    try { url = new URL(source.url); } catch { throw new Error('출처 주소를 확인할 수 없습니다.'); }
    if (url.protocol !== 'https:' || url.hostname !== 'docs.aws.amazon.com' || !Number.isInteger(source.id)
        || typeof source.title !== 'string' || !source.title.trim()) throw new Error('출처 형식을 확인할 수 없습니다.');
  }
  return data;
}
