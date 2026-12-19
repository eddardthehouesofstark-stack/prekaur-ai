'use client';
import Link from 'next/link';
import { useEffect, useRef } from 'react';
import { ArrowDown, ArrowRight, Activity, Aperture, Layers3, ScanLine, ShieldCheck, Braces, Menu } from 'lucide-react';
import { motion, useReducedMotion } from 'framer-motion';
import { Brand } from './brand';
import { Orbit } from './orbit';
import { ModerationDemo } from './moderation-demo';
import { FeedWalkthrough } from './feed-walkthrough';

export function Landing() {
  const root = useRef<HTMLDivElement>(null);
  const reduced = useReducedMotion();
  useEffect(() => {
    if (reduced || !root.current) return;
    let cleanup: (() => void) | undefined;
    let cancelled = false;
    Promise.all([import('gsap'), import('gsap/ScrollTrigger')]).then(([{ gsap }, { ScrollTrigger }]) => {
      if (cancelled || !root.current) return;
      gsap.registerPlugin(ScrollTrigger);
      const ctx = gsap.context(() => {
        gsap.to('.orbit', { y: 54, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
        gsap.utils.toArray<HTMLElement>('.story-heading').forEach(el => {
          gsap.from(el, { y: 18, opacity: .45, duration: .6, scrollTrigger: { trigger: el, start: 'top 92%' } });
        });
      }, root);
      cleanup = () => ctx.revert();
    });
    return () => { cancelled = true; cleanup?.(); };
  }, [reduced]);
  return <div ref={root} className="landing">
    <header className="site-header">
      <Brand />
      <nav className="desktop-nav" aria-label="Main navigation">
        <a href="#platform">Platform</a><a href="#how-it-works">How it works</a><a href="#safety-tools">Safety tools</a><a href="#api">API</a>
      </nav>
      <Link href="/workspace/feed" className="button button-outline header-action">Open workspace <ArrowRight size={16}/></Link>
      <details className="mobile-menu"><summary aria-label="Open navigation"><Menu size={22}/></summary><nav><a href="#platform">Platform</a><a href="#how-it-works">How it works</a><a href="#safety-tools">Safety tools</a><a href="#api">API</a><Link href="/workspace/feed">Open workspace</Link></nav></details>
    </header>
    <main>
      <section className="hero" id="platform">
        <div className="hero-copy">
          <div className="hero-kicker"><span className="pulse-dot"/> AI-powered social safety</div>
          <motion.h1 initial={reduced ? false : { opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .55 }}>A safer social<br/>space starts here<span className="period">.</span></motion.h1>
          <p className="hero-description">PreKaur AI brings intelligent content moderation and personal feed controls together for healthier digital experiences.</p>
          <div className="hero-actions"><Link className="button button-primary" href="/workspace/feed">Explore the platform <ArrowRight size={18}/></Link><a className="text-link" href="#how-it-works">See how it works <ArrowDown size={16}/></a></div>
        </div>
        <div className="hero-visual"><Orbit /></div>
        <div className="hero-foot"><a href="#how-it-works"><span className="scroll-line"/> Scroll to explore</a><span>Safety. Intelligence. Freedom.</span></div>
      </section>
      <section className="capability-strip" aria-label="Platform capabilities">
        <div><ScanLine/><span><b>Content analysis</b><small>Image and text moderation</small></span></div>
        <div><Layers3/><span><b>Feed intelligence</b><small>Personalized safety insights</small></span></div>
        <div><ShieldCheck/><span><b>Human review</b><small>Reports and appeals</small></span></div>
      </section>
      <section className="story-section" id="how-it-works">
        <div className="section-intro"><div className="section-label"><Aperture size={16}/> How it works</div><h2 className="story-heading">See content through a safety lens.</h2><p>Explore how a moderation decision is made. Results come from the connected analysis service.</p></div>
        <ModerationDemo />
      </section>
      <section className="story-section tools-section" id="safety-tools">
        <div className="section-intro"><div className="section-label"><Activity size={16}/> Safety tools</div><h2 className="story-heading">Understand your feed.</h2><p>Review stored moderation activity, see exposure trends, and reset recommendations while keeping your posts.</p></div>
        <FeedWalkthrough />
        <Link className="button button-outline" href="/workspace/safety">Open safety dashboard <ArrowRight size={17}/></Link>
      </section>
      <section className="story-section" id="api"><div className="section-intro"><div className="section-label"><Braces size={16}/> Developer API</div><h2 className="story-heading">Moderation for your application.</h2><p>Inspect the available moderation endpoints and their request formats in the API documentation.</p></div><Link className="button button-outline" href="/workspace/api">View API documentation <ArrowRight size={17}/></Link></section>
      <section className="impact-section">
        <div className="section-label"><ShieldCheck size={16}/> Social impact</div>
        <h2 className="story-heading">A more considered space to connect.</h2>
        <p>PreKaur AI explores how transparent moderation and personal feed controls can support healthier online conversations for younger communities.</p>
        <Link className="button button-primary" href="/workspace/feed">Explore the workspace <ArrowRight size={17}/></Link>
      </section>
    </main>
    <footer className="site-footer"><Brand/><span>Safety. Intelligence. Freedom.</span><a href="#platform">Back to top ↑</a></footer>
  </div>;
}