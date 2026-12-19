'use client';
import { useState } from 'react';
import { Layers3, SlidersHorizontal, ShieldCheck, ArrowLeft, ArrowRight } from 'lucide-react';
const steps = [
  { title:'Review stored decisions', text:'Published posts retain their moderation results. The feed uses those decisions to exclude content awaiting review or blocked by the model.', Icon:Layers3 },
  { title:'Clear recommendation signals', text:'Confirming a reset clears feed interaction signals. Your profile, posts and moderation history remain intact.', Icon:SlidersHorizontal },
  { title:'Rebuild the feed', text:'The feed is rebuilt from eligible safe posts. Reported posts remain hidden and a notification records the reset.', Icon:ShieldCheck },
];
export function FeedWalkthrough() {
  const [step,setStep] = useState(0);
  const {Icon,title,text}=steps[step];
  return <div className="walkthrough panel"><div className="walk-icon"><Icon size={30}/></div>
    <div className="walk-progress">{steps.map((s,i)=><button key={s.title} aria-label={'Step '+(i+1)+': '+s.title} aria-current={i===step?'step':undefined} className={i===step?'selected':''} onClick={()=>setStep(i)}/>)}</div>
    <small className="muted">Reset walkthrough · {step+1} of {steps.length}</small>
    <h3>{title}</h3><p>{text}</p>
    <div className="inline-actions"><button className="small-button" disabled={step===0} onClick={()=>setStep(step-1)}><ArrowLeft size={15}/> Previous</button>
    <button className="small-button" disabled={step===steps.length-1} onClick={()=>setStep(step+1)}>Next <ArrowRight size={15}/></button></div>
  </div>;
}