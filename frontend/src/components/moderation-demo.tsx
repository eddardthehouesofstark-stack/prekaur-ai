'use client';
import { useState } from 'react';
import { ScanLine, Type, Image as ImageIcon, Film, LoaderCircle } from 'lucide-react';
import { request, json, type Result } from '@/lib/api';

export function ResultView({ result }: { result: Result }) {
  return <div className="result-view" aria-live="polite">
    <div className={'decision '+result.decision}>{result.decision}</div>
    <p>{result.explanation}</p>
    {result.categories.length > 0 && <ul className="category-list">{result.categories.map(c=><li key={c.name}><span>{c.name.replaceAll('_',' ')}</span><b>{c.confidence === null ? 'Unscored' : c.confidence.toFixed(3)}</b></li>)}</ul>}
    <small>{result.model_version} · {result.processing_time_ms} ms</small><small className="result-id">Result ID {result.id}</small>
  </div>;
}
export function ModerationDemo() {
  const [mode, setMode] = useState<'text'|'image'|'video'>('text');
  const [value, setValue] = useState('');
  const [file, setFile] = useState<File|null>(null);
  const [result, setResult] = useState<Result|null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  async function analyze(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError(''); setResult(null);
    try {
      let data: Result;
      if (mode === 'text') data = await request<Result>('/api/v1/moderate/text', json({ text: value }));
      else {
        if (!file) throw new Error('Choose a file first.');
        const body = new FormData(); body.append('file', file);
        data = await request<Result>('/api/v1/moderate/'+mode, { method:'POST', body });
      }
      setResult(data);
      while (data.status === 'queued' || data.status === 'processing') {
        await new Promise(resolve => setTimeout(resolve, 1500));
        data = await request<Result>('/api/v1/moderation/result/'+data.id);
        setResult(data);
      }
    } catch (err) { setError(err instanceof Error ? err.message : 'Analysis failed.'); }
    finally { setBusy(false); }
  }
  return <div className="demo-panel">
    <div className="demo-header"><span><ScanLine size={20}/> Moderation lab</span><small>Live analysis</small></div>
    <div className="mode-tabs">{([['text',Type],['image',ImageIcon],['video',Film]] as const).map(([key,Icon])=><button key={key} type="button" className={mode===key?'selected':''} onClick={()=>{setMode(key);setFile(null);setResult(null);setError('');}}><Icon size={16}/>{key}</button>)}</div>
    <form onSubmit={analyze}>
      {mode==='text' ? <label>Text to analyze<textarea value={value} onChange={e=>setValue(e.target.value)} placeholder="Enter a caption or message" required maxLength={5000}/></label> : <label>Choose {mode}<input key={mode} type="file" accept={mode+'/*'} required onChange={e=>setFile(e.target.files?.[0] || null)}/></label>}
      <button className="button button-primary" disabled={busy}>{busy?<LoaderCircle className="spin" size={17}/>:<ScanLine size={17}/>} {busy?'Analyzing…':'Analyze content'}</button>
    </form>
    {error && <p className="error" role="alert">{error}</p>}
    {result && <ResultView result={result}/>}
  </div>;
}
