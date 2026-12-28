"""The 3D view of a built model: plain WebGL2, no external files. Drag to turn, sliders to pull apart and to cut open."""

VIEWER = r"""
const V3VS='#version 300 es\nin vec3 p;uniform mat3 R;uniform vec3 C,O;uniform vec4 S;uniform float Z;out vec3 v,w;void main(){w=p;v=R*(p+O-C);gl_Position=vec4((v.x+S.z)*S.x,(v.y+S.w)*S.y,-v.z*Z,1.);}';
const V3FS='#version 300 es\nprecision highp float;in vec3 v,w;uniform vec3 K;uniform float cut,line,hot;out vec4 o;void main(){if(w.y<cut)discard;if(line>.5){o=vec4(.06,.1,.14,1.);return;}vec3 n=normalize(cross(dFdx(v),dFdy(v)));if(n.z<0.)n=-n;float d=.42+.5*max(0.,dot(n,normalize(vec3(-.35,.55,.75))))+.14*max(0.,dot(n,normalize(vec3(.8,-.1,.4))));vec3 c=K*d;if(!gl_FrontFacing){c=mix(K,vec3(1.),.32);if(mod(gl_FragCoord.x+gl_FragCoord.y,11.)<2.)c=K*.62;}o=vec4(mix(c,vec3(1.,.95,.55),hot*.45),1.);}';
async function mount3d(box){
  if(box.dataset.on)return;box.dataset.on=1;let M;
  const c=el('canvas'),g=c.getContext('webgl2',{antialias:true,preserveDrawingBuffer:true});
  if(!g){box.appendChild(el('p','cap','This browser cannot show the 3D view. The drawing sheet below shows the same model.'));return}
  try{const r=await fetch(box.dataset.model);if(!r.ok)throw 0;M=await r.json()}catch(e){box.appendChild(el('p','cap','The 3D files of this model are no longer saved. Build it again to turn it.'));return}
  const sh=(t,s)=>{const x=g.createShader(t);g.shaderSource(x,s);g.compileShader(x);if(!g.getShaderParameter(x,g.COMPILE_STATUS))throw new Error(g.getShaderInfoLog(x));return x};
  const P=g.createProgram();g.attachShader(P,sh(g.VERTEX_SHADER,V3VS));g.attachShader(P,sh(g.FRAGMENT_SHADER,V3FS));g.bindAttribLocation(P,0,'p');g.linkProgram(P);g.useProgram(P);
  const U=n=>g.getUniformLocation(P,n),u={R:U('R'),C:U('C'),O:U('O'),S:U('S'),Z:U('Z'),K:U('K'),cut:U('cut'),line:U('line'),hot:U('hot')};
  const buf=(d,t)=>{const b=g.createBuffer();g.bindBuffer(t,b);g.bufferData(t,d,g.STATIC_DRAW);return b};
  const L=M.size,parts=M.parts.map((p,i)=>{let lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];for(let k=0;k<p.v.length;k++){lo[k%3]=Math.min(lo[k%3],p.v[k]);hi[k%3]=Math.max(hi[k%3],p.v[k])}
    const col=[1,3,5].map(k=>parseInt(p.color.slice(k,k+2),16)/255),va=(d,ix)=>{const a=g.createVertexArray();g.bindVertexArray(a);buf(new Float32Array(d),g.ARRAY_BUFFER);g.enableVertexAttribArray(0);g.vertexAttribPointer(0,3,g.FLOAT,false,0,0);if(ix)buf(new Uint32Array(ix),g.ELEMENT_ARRAY_BUFFER);g.bindVertexArray(null);return a};
    return{name:p.name,col,css:p.color,n:p.t.length,ne:p.e.length/3,tri:va(p.v,p.t),ln:va(p.e),mid:lo.map((x,k)=>(x+hi[k])/2),h:hi[2]-lo[2],on:true,hot:0,i}});
  /* Pulled apart along the vertical axis in stacking order; parts beside the axis also move outwards. */
  const order=[...parts].sort((a,b)=>a.mid[2]-b.mid[2]||a.h-b.h),gap=.9*L/Math.max(1,parts.length-1);
  order.forEach((p,k)=>{const dx=p.mid[0]-M.center[0],dy=p.mid[1]-M.center[1],far=Math.hypot(dx,dy)>.12*L;p.go=far?[dx*1.1,dy*1.1,0]:[0,0,(k-(order.length-1)/2)*gap]});
  let ymin=1e9,ymax=-1e9;M.parts.forEach(p=>{for(let k=1;k<p.v.length;k+=3){ymin=Math.min(ymin,p.v[k]);ymax=Math.max(ymax,p.v[k])}});
  let yaw=-.6,pitch=.42,zoom=1,px=0,py=0,ex=0,cut=0;
  function draw(){
    const w=c.clientWidth,h=c.clientHeight,k=Math.min(devicePixelRatio||1,2);if(!w)return;if(c.width!==Math.round(w*k)||c.height!==Math.round(h*k)){c.width=Math.round(w*k);c.height=Math.round(h*k)}
    const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
    const X=[cy,sy,0],D=[sy*cp,-cy*cp,sp],Y=[-sy*sp,cy*sp,cp];
    g.viewport(0,0,c.width,c.height);g.clearColor(.925,.945,.957,1);g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);g.enable(g.DEPTH_TEST);
    const s=zoom*1.45/(L*(1+.75*ex)),a=w/h;g.uniformMatrix3fv(u.R,false,[X[0],Y[0],D[0],X[1],Y[1],D[1],X[2],Y[2],D[2]]);g.uniform3fv(u.C,M.center);
    g.uniform4f(u.S,a>1?s/a:s,a>1?s:s*a,px,py);g.uniform1f(u.Z,.2/L);g.uniform1f(u.cut,cut?ymin+cut*(ymax-ymin):-1e9);
    parts.forEach(p=>{if(!p.on)return;g.uniform3f(u.O,...p.go.map(x=>x*ex));g.uniform3fv(u.K,p.col);g.uniform1f(u.hot,p.hot);
      g.enable(g.POLYGON_OFFSET_FILL);g.polygonOffset(1.5,2);g.uniform1f(u.line,0);g.bindVertexArray(p.tri);g.drawElements(g.TRIANGLES,p.n,g.UNSIGNED_INT,0);g.disable(g.POLYGON_OFFSET_FILL);
      g.uniform1f(u.line,1);g.bindVertexArray(p.ln);g.drawArrays(g.LINES,0,p.ne)})}
  let q=0;const ask=()=>{if(!q)q=requestAnimationFrame(()=>{q=0;draw()})};
  c.tabIndex=0;c.setAttribute('role','img');c.setAttribute('aria-label','3D model. Drag to turn, arrow keys also turn it, plus and minus zoom.');
  let last=null;c.onpointerdown=e=>{last=[e.clientX,e.clientY];c.setPointerCapture(e.pointerId)};c.onpointerup=c.onpointercancel=()=>{last=null};
  c.onpointermove=e=>{if(!last)return;const dx=e.clientX-last[0],dy=e.clientY-last[1];last=[e.clientX,e.clientY];
    if(e.shiftKey||e.buttons===2){const f=2*L/(1.45*zoom*Math.min(c.clientWidth,c.clientHeight));px+=dx*f;py-=dy*f}else{yaw-=dx*.008;pitch=Math.max(-1.57,Math.min(1.57,pitch+dy*.008))}ask()};
  c.oncontextmenu=e=>e.preventDefault();c.addEventListener('wheel',e=>{if(document.activeElement!==c&&!e.ctrlKey)return;e.preventDefault();zoom=Math.max(.4,Math.min(12,zoom*Math.exp(-e.deltaY*.0015)));ask()},{passive:false});
  c.onkeydown=e=>{const k={ArrowLeft:()=>yaw+=.1,ArrowRight:()=>yaw-=.1,ArrowUp:()=>pitch=Math.min(1.57,pitch+.1),ArrowDown:()=>pitch=Math.max(-1.57,pitch-.1),'+':()=>zoom*=1.15,'=':()=>zoom*=1.15,'-':()=>zoom/=1.15}[e.key];if(k){e.preventDefault();k();ask()}};
  const ui=el('div','v3'),slide=(t,fn)=>{const l=el('label','',t),i=el('input');i.type='range';i.min=0;i.max=100;i.value=0;i.oninput=()=>{fn(i.value/100);ask()};l.appendChild(i);ui.appendChild(l);return i};
  const view=(t,y,p)=>ui.appendChild(btn(t,()=>{yaw=y;pitch=p;px=py=0;zoom=1;ask()}));
  view('3D',-.6,.42);view('Front',0,0);view('Top',0,1.57);const e1=slide('Pull apart',x=>{ex=x}),e2=slide('Cut open',x=>{cut=x});
  ui.append(btn('+',()=>{zoom=Math.min(12,zoom*1.25);ask()}),btn('\u2212',()=>{zoom=Math.max(.4,zoom/1.25);ask()}),btn('Save view',()=>{draw();const a=el('a');a.href=c.toDataURL('image/png');a.download='radiant-model.png';a.click()}));
  const list=el('div','v3p');parts.forEach(p=>{const l=el('label'),i=el('input'),sw=el('i','sw');i.type='checkbox';i.checked=true;sw.style.background=p.css;i.onchange=()=>{p.on=i.checked;ask()};l.onmouseenter=()=>{p.hot=1;ask()};l.onmouseleave=()=>{p.hot=0;ask()};l.append(i,sw,document.createTextNode((p.i+1)+' '+p.name));list.appendChild(l)});
  box.append(ui,c,list);box.view=(e,k)=>{e1.value=e*100;e2.value=k*100;ex=e;cut=k;draw()};new ResizeObserver(ask).observe(c);draw()}
"""
