import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { askQuestion } from './api';
import './styles.css';

function Icon({ name, size = 20, ...props }) {
  const paths = {
    cloud: <path d="M6.5 18a4.5 4.5 0 0 1-.7-8.95 6.5 6.5 0 0 1 12.4-.55A4.75 4.75 0 0 1 18.25 18H6.5Z" />,
    plus: <path d="M12 5v14M5 12h14" />,
    arrow: <path d="M12 19V5m-6 6 6-6 6 6" />,
    book: <><path d="M12 6c-3-2-6-2-9-1v14c3-1 6-1 9 1 3-2 6-2 9-1V5c-3-1-6-1-9 1Z" /><path d="M12 6v14" /></>,
    external: <><path d="M14 3h7v7m0-7L10 14" /><path d="M10 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-5" /></>,
    chevron: <path d="m9 5 7 7-7 7" />,
    shield: <><path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z" /><path d="m8 12 3 3 5-6" /></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...props}>{paths[name]}</svg>;
}

const examples = [
  { tag: 'IAM', title: '역할과 권한부터 이해하기', question: 'IAM 역할은 무엇이고 왜 필요한가요?' },
  { tag: 'S3', title: '문서를 안전하게 보관하기', question: 'RAG 문서를 읽으려면 S3 버킷을 공개해야 하나요?' },
  { tag: 'LAMBDA', title: '서비스를 연결하는 방법', question: 'Lambda가 비공개 S3의 documents/ 문서를 읽도록 권한을 설정하는 절차를 알려 주세요.' },
];

function Answer({ message }) {
  const parts = message.answer.split(/(\[\d+\])/g);
  return <article className="answer-card">
    <div className="answer-heading"><span className="assistant-mark"><Icon name="cloud" size={17} /></span><strong>CloudMate</strong><span className="answer-label">{message.status === 'answered' ? '문서 기반 답변' : '근거 부족 안내'}</span></div>
    <div className="answer-text">{parts.map((part, index) => {
      const number = /^\[(\d+)\]$/.exec(part)?.[1];
      const source = number && message.sources.find(item => item.id === Number(number));
      return source ? <a key={index} className="citation" aria-label={`출처 ${number} 보기`} href={`#source-${message.id}-${number}`}>{number}</a> : <React.Fragment key={index}>{part}</React.Fragment>;
    })}</div>
    {message.sources.length > 0 && <section className="sources" aria-label="답변 출처">
      <div className="sources-heading"><Icon name="book" size={15} /><h3>참고한 문서</h3><span>{message.sources.length}</span></div>
      <p className="source-note">학습용 요약을 검색했습니다. 링크에서 AWS 공식 원문을 확인할 수 있습니다.</p>
      <div className="source-grid">{message.sources.map(source => <a className="source-card" id={`source-${message.id}-${source.id}`} key={source.id} href={source.url} target="_blank" rel="noopener noreferrer">
        <span className="source-number">{source.id}</span><span className="source-info"><strong>{source.title}</strong><span>docs.aws.amazon.com</span></span><Icon name="external" size={15} />
      </a>)}</div>
    </section>}
  </article>;
}

function App() {
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState(false);
  const input = useRef(null);
  const end = useRef(null);
  const pending = useRef(false);
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'auto', block: 'end' }); }, [messages, busy]);

  function chooseExample(value) { setQuestion(value); input.current?.focus(); }
  function reset() { if (pending.current) return; setMessages([]); setQuestion(''); input.current?.focus(); }
  async function submit(event) {
    event.preventDefault();
    const value = question.trim();
    if (pending.current || !value || value.length > 1000) return;
    pending.current = true;
    setBusy(true);
    const id = crypto.randomUUID();
    setMessages(previous => [...previous, { id: `${id}-question`, type: 'question', text: value }]);
    setQuestion('');
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 32000);
    try {
      const result = await askQuestion(value, controller.signal);
      setMessages(previous => [...previous, { ...result, id, type: 'answer' }]);
    } catch (error) {
      const text = error.name === 'AbortError'
        ? '답변 대기 시간이 길어졌습니다. 잠시 후 다시 시도해 주세요.'
        : error instanceof TypeError ? '서버에 연결할 수 없습니다. 네트워크 연결을 확인해 주세요.' : error.message;
      setMessages(previous => [...previous, { id, type: 'error', text, question: value }]);
    } finally {
      clearTimeout(timer);
      pending.current = false;
      setBusy(false);
      input.current?.focus();
    }
  }

  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="/" aria-label="CloudMate 처음 화면"><span className="brand-mark"><Icon name="cloud" size={25} /></span><span>CloudMate<span className="brand-caption">AWS LEARNING COMPANION</span></span></a>
      <button className="new-chat" onClick={reset} disabled={busy}><Icon name="plus" size={18} />새 질문 시작</button>
      <div className="sidebar-section"><span className="eyebrow">WORKSPACE</span><div className="nav-active"><Icon name="book" size={18} /><span>AWS 학습 도우미</span><span className="nav-dot" /></div></div>
      <div className="sidebar-note"><Icon name="shield" size={24} /><h2>이해의 시작은<br />믿을 수 있는 근거에서.</h2><p>AWS 학습 자료를 바탕으로<br />답변과 출처를 함께 확인하세요.</p><div className="topic-tags"><span>IAM</span><span>S3</span><span>Lambda</span><span>API Gateway</span></div></div>
      <a className="github-link" href="https://github.com/MikGiNwong/cloudmate-rag-chatbot" target="_blank" rel="noopener noreferrer">프로젝트 GitHub<Icon name="external" size={14} /></a>
      <div className="sidebar-footer">CloudMate · Term Project</div>
    </aside>
    <main className="main-panel">
      <header className="topbar"><div><span className="breadcrumb">학습 공간</span><Icon name="chevron" size={12} /><strong>AWS 학습 도우미</strong></div><span className="mode-pill"><span />문서 기반 답변</span></header>
      <div className={`conversation ${messages.length ? 'has-messages' : ''}`}>
        {!messages.length ? <section className="welcome" aria-labelledby="welcome-title">
          <div className="welcome-symbol"><Icon name="cloud" size={38} /><span className="symbol-spark">+</span></div>
          <span className="welcome-kicker">LEARN AWS, WITH EVIDENCE</span>
          <h1 id="welcome-title">클라우드의 궁금증,<br /><span>근거와 함께 풀어보세요.</span></h1>
          <p className="welcome-description">AWS 개념부터 실습 권한 설정까지.<br />학습 문서를 찾아 이해하기 쉬운 답변과 출처를 전해드려요.</p>
          <div className="example-heading">이런 질문으로 시작해 보세요<span>질문 예시</span></div>
          <div className="example-grid">{examples.map(example => <button className="example-card" key={example.tag} onClick={() => chooseExample(example.question)}><span className="example-tag">{example.tag}</span><strong>{example.title}</strong><span className="example-question">{example.question}</span><span className="example-arrow">↗</span></button>)}</div>
          <div className="welcome-footnote"><Icon name="book" size={15} />8개의 AWS 학습 요약 · 공식 문서 출처 제공</div>
        </section> : <section className="message-list" aria-label="질문과 답변" aria-live="polite">{messages.map(message => message.type === 'question'
          ? <div className="question-message" key={message.id}><span className="you-label">내 질문</span><p>{message.text}</p></div>
          : message.type === 'answer' ? <Answer key={message.id} message={message} />
          : <div className="error-card" role="alert" key={message.id}><strong>답변을 가져오지 못했어요</strong><p>{message.text}</p><button onClick={() => chooseExample(message.question)}>질문 다시 입력</button></div>)}</section>}
        {busy && <div className="loading-card" role="status"><span className="loading-dots"><i /><i /><i /></span>문서를 살펴보고 답변을 준비하고 있어요.</div>}
        <div ref={end} />
      </div>
      <div className="composer-area"><form className="composer" onSubmit={submit}>
        <label className="sr-only" htmlFor="question">AWS에 대해 질문하기</label>
        <textarea id="question" ref={input} rows="2" maxLength={1000} value={question} placeholder="AWS에 대해 궁금한 점을 물어보세요" onChange={event => setQuestion(event.target.value)} onKeyDown={event => { if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); submit(event); } }} />
        <div className="composer-bottom"><span>Enter로 전송 · Shift + Enter로 줄바꿈</span><div><span className="character-count">{question.length.toLocaleString()} / 1,000</span><button className="send-button" type="submit" disabled={busy || !question.trim()} aria-label="질문 보내기"><Icon name="arrow" size={19} /></button></div></div>
      </form><p className="disclaimer">AI 답변에는 오류가 있을 수 있습니다. 출처의 원문을 함께 확인해 주세요.</p></div>
    </main>
  </div>;
}

createRoot(document.getElementById('root')).render(<App />);
