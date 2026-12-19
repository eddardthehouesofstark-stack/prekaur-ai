const cx = 290, cy = 270, radius = 176;
const tilt = -0.28;
function project(x: number, y: number, z: number) {
  const a = x * Math.cos(tilt) - y * Math.sin(tilt);
  const b = x * Math.sin(tilt) + y * Math.cos(tilt);
  return [cx + a, cy + b + z * 0.03];
}
function curve(points: number[][]) {
  return points.map(([x,y], i) => (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1)).join(' ');
}
const latitudes = Array.from({ length: 23 }, (_, n) => {
  const lat = (n + 1) * Math.PI / 24 - Math.PI / 2;
  return curve(Array.from({ length: 97 }, (_, i) => {
    const t = i * Math.PI * 2 / 96;
    return project(radius * Math.cos(lat) * Math.cos(t), radius * Math.sin(lat), radius * Math.cos(lat) * Math.sin(t));
  }));
});
const longitudes = Array.from({ length: 36 }, (_, n) => {
  const lon = n * Math.PI / 18;
  return curve(Array.from({ length: 65 }, (_, i) => {
    const t = i * Math.PI * 2 / 64;
    return project(radius * Math.cos(t) * Math.cos(lon), radius * Math.sin(t), radius * Math.cos(t) * Math.sin(lon));
  }));
});

export function Orbit() {
  return <div className="orbit" aria-label="Illustration of a digital globe and moderation layers" role="img">
    <svg viewBox="0 0 580 540" fill="none" aria-hidden="true">
      <defs>
        <radialGradient id="globeFill" cx="32%" cy="24%" r="79%"><stop stopColor="#1b6680" stopOpacity=".65"/><stop offset=".54" stopColor="#0b314c" stopOpacity=".75"/><stop offset="1" stopColor="#071627"/></radialGradient>
        <linearGradient id="mesh" x1="100" y1="90" x2="450" y2="440" gradientUnits="userSpaceOnUse"><stop stopColor="#77f4ff"/><stop offset=".52" stopColor="#32d6ec" stopOpacity=".8"/><stop offset="1" stopColor="#2484a5" stopOpacity=".24"/></linearGradient>
        <radialGradient id="halo"><stop offset=".48" stopColor="#1dd9ff" stopOpacity=".16"/><stop offset="1" stopColor="#1dd9ff" stopOpacity="0"/></radialGradient>
        <pattern id="dots" width="23" height="23" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#8ecce0" opacity=".23"/></pattern>
      </defs>
      <rect x="28" y="20" width="520" height="500" fill="url(#dots)" opacity=".65"/>
      <circle cx="290" cy="270" r="255" fill="url(#halo)"/>
      <g stroke="#36ddf5" opacity=".22">
        <circle cx="290" cy="270" r="203" strokeDasharray="2 7"/><circle cx="290" cy="270" r="225" strokeDasharray="1 10"/>
        <path d="M36 270h38m432 0h38M290 27v34m0 420v32"/>
      </g>
      <ellipse cx="290" cy="270" rx="248" ry="83" transform="rotate(-24 290 270)" stroke="#36ddf5" strokeOpacity=".35"/>
      <circle cx="290" cy="270" r="176" fill="url(#globeFill)" stroke="#52e6fa" strokeWidth="1.4"/>
      <g stroke="url(#mesh)" strokeWidth=".85">
        {latitudes.map((d,i)=><path key={'a'+i} d={d}/>)}
        {longitudes.map((d,i)=><path key={'b'+i} d={d}/>)}
      </g>
      <path d="M74 354c29 16 125 4 226-37 111-45 200-102 222-139" stroke="#5ae8fa" strokeWidth="1.6" strokeOpacity=".8"/>
      <g fill="#79f2ff"><circle cx="98" cy="347" r="3.5"/><circle cx="441" cy="175" r="3"/><circle cx="195" cy="121" r="2.5"/><circle cx="357" cy="402" r="2.5"/></g>
      <g stroke="#53e4f6" strokeWidth="1.6" fill="#09243a" fillOpacity=".88">
        <path d="M290 220 326 234v27c0 22-15 39-36 50-21-11-36-28-36-50v-27l36-14Z"/>
        <path d="m274 263 11 11 22-26" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" fill="none"/>
      </g>
      <g stroke="#62ddec" opacity=".65"><path d="M120 154h37l17 18"/><path d="m407 360 20 21h47"/><path d="M60 109h12m-6-6v12M502 429h12m-6-6v12"/></g>
    </svg>
    <div className="orbit-tag tag-top"><span className="tag-dot"/> Media analysis</div>
    <div className="orbit-tag tag-bottom"><span className="tag-dot"/> Feed controls</div>
  </div>;
}
