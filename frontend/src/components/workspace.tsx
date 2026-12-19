'use client';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import { Activity, Bell, BookOpen, Check, Compass, FileClock, Flag, Home, ImagePlus, MessageCircle, RotateCcw, Settings, ShieldCheck, UserRound, Heart, Send, Search, LoaderCircle } from 'lucide-react';
import { Brand } from './brand';
import { ModerationDemo, ResultView } from './moderation-demo';
import { API, request, json, type Post, type Result } from '@/lib/api';

const links = [
  ['feed','Home feed',Home],['explore','Explore',Compass],['create','Create post',ImagePlus],
  ['profile','Profile',UserRound],['notifications','Notifications',Bell],['safety','Safety dashboard',ShieldCheck],
  ['history','Moderation history',FileClock],['reports','Reports & appeals',Flag],['settings','Settings',Settings],['api','API docs',BookOpen],
] as const;
const mobileLinks = links.filter(([id])=>['feed','explore','create','safety','profile'].includes(id));
function errorText(e: unknown) { return e instanceof Error ? e.message : 'Something went wrong.'; }

export function Workspace({ section }: { section: string }) {
  const current = links.find(([id])=>id===section);
  return <div className="workspace">
    <aside className="sidebar"><Brand/><nav className="side-nav" aria-label="Workspace navigation">{links.map(([id,label,Icon])=>
      <Link key={id} href={'/workspace/'+id} className={section===id?'active':''} title={label} aria-label={label} aria-current={section===id?'page':undefined}><Icon size={19}/><span>{label}</span></Link>)}</nav>
      <div className="sidebar-footer">PreKaur AI workspace<br/><Link href="/">Visit landing page</Link></div>
    </aside>
    <main className="workspace-main">
      <div className="workspace-top"><span>Workspace / {current?.[1] || 'Unknown page'}</span><Link href="/">Back to site</Link></div>
      {['feed','explore','profile'].includes(section) ? <Feed section={section}/> :
       section==='create' ? <CreatePost/> :
       section==='safety' ? <Safety/> :
       section==='history' ? <History/> :
       section==='notifications' ? <Notifications/> :
       section==='reports' ? <Reports/> :
       section==='settings' ? <Preferences/> :
       section==='api' ? <ApiDocs/> : <p>Page not found. <Link href="/workspace/feed">Return to feed</Link></p>}
    </main>
    <nav className="bottom-nav" aria-label="Mobile navigation">{mobileLinks.map(([id,label,Icon])=><Link key={id} href={'/workspace/'+id} className={section===id?'active':''}><Icon size={20}/><span>{label.split(' ')[0]}</span></Link>)}</nav>
  </div>;
}

function Feed({section}:{section:string}) {
  const [posts,setPosts] = useState<Post[]>([]);
  const [error,setError] = useState('');
  const [loading,setLoading] = useState(true);
  const [search,setSearch] = useState('');
  const [reload,setReload] = useState(0);
  useEffect(()=>{ let live=true; setLoading(true);setError('');
    request<Post[]>('/api/v1/posts?view='+section+'&q='+encodeURIComponent(search)).then(p=>{if(live)setPosts(p);}).catch(e=>{if(live)setError(errorText(e));}).finally(()=>{if(live)setLoading(false);});
    return ()=>{live=false;};
  },[section,search,reload]);
  async function action(id:string, kind:string, value?:string) {
    try { await request('/api/v1/posts/'+id+'/'+kind,json({ text:value || '' }));setReload(n=>n+1); }
    catch(e){setError(errorText(e));}
  }
  return <>
    <h1>{section==='feed'?'Home feed':section==='explore'?'Explore':'Your profile'}</h1>
    <p className="intro">{section==='profile'?'Your posts in this local workspace.':'Published posts are shown after their moderation decision.'}</p>
    <div className="feed-layout"><div className="feed-list">
      {section==='explore' && <label><Search size={16}/> Search posts<input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search captions"/></label>}
      {loading && <p className="muted">Loading posts…</p>}
      {error && <p className="error" role="alert">{error}</p>}
      {!loading && !error && posts.length===0 && <div className="empty">No posts to show yet. <Link className="text-link" href="/workspace/create">Create a post</Link></div>}
      {posts.map(p=><PostCard key={p.id} post={p} onAction={action}/>)}
    </div><aside className="panel"><h2>Feed controls</h2><p className="muted">Review your feed’s moderation activity and recommendation settings.</p><Link className="button button-outline" href="/workspace/safety">Open dashboard</Link></aside></div>
  </>;
}
function PostCard({post:p,onAction}:{post:Post;onAction:(id:string,kind:string,value?:string)=>Promise<void>}) {
  const [comment,setComment] = useState('');
  const [show,setShow] = useState(false);
  const [comments,setComments] = useState<string[]>([]);
  async function showComments() {
    if (!show) { try { const rows=await request<{text:string}[]>('/api/v1/posts/'+p.id+'/comments');setComments(rows.map(r=>r.text)); } catch { setComments([]); } }
    setShow(!show);
  }
  return <article className="panel">
    <div className="demo-header"><span><UserRound size={18}/> Local member</span><small>{new Date(p.created_at).toLocaleDateString()}</small></div>
    <p>{p.caption}</p>
    {p.media_url && (p.media_type==='video'?<video className="post-media" controls src={API+p.media_url}/>:<img className="post-media" src={API+p.media_url} alt="Post attachment"/>)}
    <div className="post-actions">
      <button className="small-button" onClick={()=>onAction(p.id,'like')}><Heart size={15} fill={p.liked?'currentColor':'none'}/> {p.likes} likes</button>
      <button className="small-button" onClick={showComments}><MessageCircle size={15}/> {p.comments} comments</button>
      <button className="small-button" onClick={()=>onAction(p.id,'report','Requested review')}><Flag size={15}/> Report & hide</button>
    </div>
    {show && <div>{comments.map((c,i)=><p key={i}>{c}</p>)}<form onSubmit={async e=>{e.preventDefault();await onAction(p.id,'comment',comment);setComment('');setShow(false);}}><label>Comment<input value={comment} onChange={e=>setComment(e.target.value)} required maxLength={1000}/></label><button className="small-button"><Send size={15}/> Post comment</button></form></div>}
  </article>;
}
function CreatePost() {
  const [caption,setCaption] = useState('');
  const [file,setFile] = useState<File|null>(null);
  const [result,setResult] = useState<Result|null>(null);
  const [message,setMessage] = useState('');
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  async function submit(e:React.FormEvent) {
    e.preventDefault();setBusy(true);setError('');setMessage('');setResult(null);
    try { const data=new FormData();data.append('caption',caption);if(file)data.append('file',file);
      const r=await request<{result:Result;published:boolean}>('/api/v1/posts',{method:'POST',body:data});
      setResult(r.result);setMessage(r.published?'Post published to your feed.':'Post held or blocked by moderation.');
      let current = r.result;
      while (current.status === 'queued' || current.status === 'processing') {
        setMessage('Video analysis is running in the background.');
        await new Promise(resolve=>setTimeout(resolve,1500));
        current = await request<Result>('/api/v1/moderation/result/'+current.id);
        setResult(current);
      }
      setMessage(current.decision==='safe'?'Post published to your feed.':'Post held or blocked by moderation.'); }
    catch(e){setError(errorText(e));}finally{setBusy(false);}
  }
  return <><h1>Create post</h1><p className="intro">Your caption and attachment are analyzed before a post is published.</p>
    <form className="panel" onSubmit={submit}><label>Caption<textarea value={caption} onChange={e=>setCaption(e.target.value)} required maxLength={5000}/></label>
    <label>Image or video, optional<input type="file" accept="image/*,video/*" onChange={e=>setFile(e.target.files?.[0] || null)}/></label>
    <button className="button button-primary" disabled={busy}>{busy?<LoaderCircle className="spin" size={17}/>:<Check size={17}/>} {busy?'Analyzing…':'Analyze and publish'}</button>
    {error && <p className="error" role="alert">{error}</p>}{message && <p role="status">{message}</p>}{result && <ResultView result={result}/>}</form></>;
}
function Safety() {
  const [data,setData] = useState<{score:number|null;total:number;safe:number;review:number;unsafe:number;categories:Record<string,number>;trend:{date:string;safe:number;held:number}[]}|null>(null);
  const [error,setError] = useState('');
  const [confirm,setConfirm] = useState(false);
  const [notice,setNotice] = useState('');
  function refresh(){request<typeof data>('/api/v1/feed/analyzer').then(setData).catch(e=>setError(errorText(e)));}
  useEffect(()=>{refresh();},[]);
  async function reset(){try{await request('/api/v1/feed/reset',json({}));setConfirm(false);setNotice('Recommendations reset. Your posts were preserved.');refresh();}catch(e){setError(errorText(e));setConfirm(false);}}
  return <><h1>Safety dashboard</h1><p className="intro">Submission-level insights from stored moderation decisions. The score does not measure actual viewing exposure.</p>
    {error && <p className="error">{error}</p>}
    {data && <><div className="metric-row"><div className="panel"><span className="muted">Safety score</span><div className="metric">{data.score ?? '—'}</div><small className="muted">{data.score===null?'No evaluated content':'Based on stored decisions'}</small></div>
      <div className="panel"><span className="muted">Evaluated</span><div className="metric">{data.total}</div></div></div>
      <div className="panel"><h2>Moderation activity</h2><p>Safe {data.safe} · Review {data.review} · Blocked {data.unsafe}</p>
      {Object.entries(data.categories).map(([k,v])=><p key={k}>{k.replaceAll('_',' ')} · {v}</p>)}
      <h2 style={{marginTop:20}}>Seven-day activity</h2>
      <div className="trend-chart" aria-label="Daily safe and held submissions">{data.trend.map(d=>{
        const max = Math.max(1,...data.trend.map(x=>x.safe+x.held));
        return <div className="trend-day" key={d.date} title={d.date+': '+d.safe+' safe, '+d.held+' held or blocked'}>
          <div className="trend-track"><span style={{height:(d.safe/max*100)+'%'}}/><i style={{height:(d.held/max*100)+'%'}}/></div>
          <small>{d.date.slice(5)}</small><span className="sr-only">{d.safe} safe, {d.held} held or blocked</span>
        </div>;
      })}</div><small className="muted">Cyan · safe &nbsp; Amber · held or blocked</small></div></>}
    <div className="panel" style={{marginTop:18}}><h2>Reset my feed</h2><p className="muted">Clear recommendation signals and rebuild from published content. Your posts remain intact.</p><button className="button button-outline" onClick={()=>setConfirm(true)}><RotateCcw size={17}/> Reset my feed</button>{notice && <p role="status">{notice}</p>}</div>
    {confirm && <div className="panel" role="alertdialog" aria-label="Confirm feed reset"><h2>Reset recommendations?</h2><p>Your account and posts will be preserved.</p><div className="inline-actions"><button className="button button-primary" onClick={reset}>Confirm reset</button><button className="small-button" onClick={()=>setConfirm(false)}>Cancel</button></div></div>}
  </>;
}
function History() {
  const [rows,setRows]=useState<Result[]>([]);const [error,setError]=useState('');
  useEffect(()=>{request<Result[]>('/api/v1/moderation/history').then(setRows).catch(e=>setError(errorText(e)));},[]);
  return <><h1>Moderation history</h1><p className="intro">Stored analysis results from this workspace.</p>{error && <p className="error">{error}</p>}{!error && !rows.length && <p className="empty">No moderation results yet.</p>}
    {rows.map(r=><div className="panel" key={r.id}><ResultView result={r}/></div>)}</>;
}
function Notifications() {
  const [rows,setRows]=useState<{id:string;message:string}[]>([]);const [error,setError]=useState('');
  useEffect(()=>{request<typeof rows>('/api/v1/notifications').then(setRows).catch(e=>setError(errorText(e)));},[]);
  return <><h1>Notifications</h1><p className="intro">Updates from your workspace.</p>{error && <p className="error">{error}</p>}{rows.length===0 && !error && <p className="empty">No notifications yet.</p>}{rows.map(r=><p className="panel" key={r.id}>{r.message}</p>)}</>;
}
function Reports() {
  const [id,setId]=useState('');const [reason,setReason]=useState('');const [message,setMessage]=useState('');
  async function submit(e:React.FormEvent){e.preventDefault();try{await request('/api/v1/appeals',json({result_id:id,reason}));setMessage('Appeal recorded for review.');}catch(e){setMessage(errorText(e));}}
  return <><h1>Reports & appeals</h1><p className="intro">Report a post from its feed card. Submit an appeal using a moderation result ID.</p>
    <form className="panel" onSubmit={submit}><label>Moderation result ID<input value={id} onChange={e=>setId(e.target.value)} required/></label><label>Reason<textarea value={reason} onChange={e=>setReason(e.target.value)} required maxLength={1000}/></label><button className="button button-primary">Submit appeal</button>{message && <p role="status">{message}</p>}</form></>;
}
function Preferences() {
  return <><h1>Settings</h1><p className="intro">Published feed content requires a safe moderation decision. Content awaiting review stays out of the feed.</p><div className="panel"><h2>Strict safety mode</h2><p className="muted">Always enabled for this MVP.</p><Link className="button button-outline" href="/workspace/safety"><Activity size={17}/> Feed settings</Link></div></>;
}
function ApiDocs() {
  return <><h1>Moderation API</h1><p className="intro">Explore the service contract and run a live analysis.</p><div className="panel"><a className="button button-outline" href={API+'/docs'} target="_blank" rel="noreferrer">Open interactive API docs</a><p className="muted">POST /api/v1/moderate/text · image · video</p></div><div style={{marginTop:20}}><ModerationDemo/></div></>;
}