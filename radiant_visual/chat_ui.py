"""The chat window: one HTML page, no external files. __CSS__ and __CONFIG__ are filled in by chat_server."""

UI = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RADIANT-Visual</title>__ICON__<script>try{document.documentElement.dataset.theme=JSON.parse(localStorage.getItem('rv:theme'))==='light'?'light':'dark'}catch(e){}</script><style>__CSS__

/* The sheets (.panel) keep the light page colours above. Everything around them is the pool. */
:root{--deep:#0f172a;--pool:#1e293b;--soft:#1a2436;--edge:#334155;--line:#475569;--field:#0b1220;--hover:#2b3a4f;--glow:#60a5fa;--foam:#e2e8f0;--strong:#f8fafc;--mist:#a8b5c7;--warn:#fbbf24;--btn:#500000;--btnline:#7f1d1d;--btnhover:#701010;--sheet:0 1px 2px rgba(0,0,0,.3);--disp:ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif}
/* RADIANT-LLM's own two themes: slate or light grey, with its maroon for actions. */
:root[data-theme=light]{--deep:#f3f4f6;--pool:#ffffff;--soft:#ffffff;--edge:#d1d5db;--line:#9ca3af;--field:#ffffff;--hover:#e5e7eb;--glow:#1d4ed8;--foam:#1f2937;--strong:#111827;--mist:#4b5563;--warn:#b45309;--btnline:#500000}
html{background:var(--deep);color-scheme:dark}html[data-theme=light]{color-scheme:light}
body{margin:0;background:var(--deep);color:var(--foam);font-family:var(--disp)}button,input,select{font:inherit}
.app{display:grid;grid-template-columns:310px minmax(0,1fr);min-height:100vh}
aside{background:var(--pool);border-right:1px solid var(--edge);padding:20px 14px;position:sticky;top:0;height:100vh;overflow-y:auto;z-index:4}
.brand{display:flex;align-items:center;gap:10px;margin:0 6px 20px;font-size:17px;font-weight:650;color:var(--strong);background:none;border:0;padding:0;font-family:inherit;text-align:left;cursor:pointer;border-radius:8px}.brand:hover{color:var(--glow)}.brand:focus-visible{outline:2px solid var(--glow);outline-offset:4px}.brand svg{width:28px;height:28px;flex:none}
aside h2{font-size:13px;font-weight:600;color:var(--mist);margin:24px 8px 8px}
.new,.more{width:100%;padding:10px;border:1px solid var(--edge);border-radius:10px;background:transparent;color:var(--foam);cursor:pointer}
.new:hover{border-color:var(--glow)}.more{display:none}
.h{display:block;width:100%;text-align:left;border:0;background:transparent;color:var(--foam);padding:8px;border-radius:8px;font-size:13.5px;line-height:1.4}
.tabs{display:flex;gap:4px;margin:18px 0 12px;border-bottom:1px solid var(--edge)}
.tabs button{border:0;background:transparent;color:var(--mist);padding:8px 10px;cursor:pointer;font-size:14px;border-bottom:2px solid transparent;margin-bottom:-1px}
.tabs button[aria-selected=true]{color:var(--strong);border-color:var(--glow);font-weight:600}
aside [hidden]{display:none!important}
aside input[type=text],aside input[type=search]{width:100%;box-sizing:border-box;background:var(--field);border:1px solid transparent;border-radius:8px;color:var(--foam);padding:8px 10px;font-size:13px}
aside input::placeholder{color:var(--mist)}aside input:focus{border-color:var(--glow)}
.db{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px;margin-bottom:6px}.db label{grid-column:1/-1;font-size:13px;color:var(--mist)}
.db button,.pick button{border:1px solid var(--edge);background:transparent;color:var(--foam);border-radius:8px;padding:5px 11px;font-size:13px;cursor:pointer}.db button:hover,.pick button:hover{border-color:var(--glow)}
#dbmsg{font-size:12.5px;color:var(--mist);margin:0 0 14px;overflow-wrap:anywhere}#dbmsg.bad{color:#ffb8ab}
.pick{display:flex;gap:6px;align-items:center;margin:8px 0;font-size:13px;color:var(--mist)}.pick span{margin-right:auto}
.p{padding:8px 4px;border-top:1px solid var(--edge)}.p label{display:grid;grid-template-columns:16px minmax(0,1fr);gap:9px;cursor:pointer;font-size:13.5px;line-height:1.35;color:var(--foam)}
.p input{accent-color:var(--glow);margin:2px 0 0;width:15px;height:15px}.p small{display:block;color:var(--mist);font-size:12px;overflow-wrap:anywhere}
.fb{margin-left:25px;border:0;background:transparent;color:var(--glow);font-size:12.5px;padding:3px 0;cursor:pointer}.fb:hover{text-decoration:underline}
.figs{margin:4px 0 2px 25px;max-height:300px;overflow-y:auto}.figs button{display:block;width:100%;text-align:left;border:0;background:var(--soft);color:var(--foam);border-radius:7px;padding:7px 9px;margin-bottom:4px;font-size:12.5px;line-height:1.35;cursor:pointer}.figs button:hover{background:var(--hover);color:var(--strong)}
.mode{display:inline-flex;gap:2px;background:var(--field);border-radius:10px;padding:3px;margin:0 0 4px;max-width:100%}
.mode button{border:0;background:transparent;color:var(--mist);border-radius:8px;padding:6px 13px;font-size:13.5px;cursor:pointer}.mode button[aria-pressed=true]{background:var(--btn);color:#fff;font-weight:600}
.set label[hidden]{display:none}
.lookbtn{display:inline-flex;align-items:center;gap:8px;border:1px solid var(--line);background:var(--field);color:var(--foam);border-radius:9px;padding:3px 11px 3px 4px;font-size:13px;cursor:pointer}.lookbtn:hover{border-color:var(--glow)}.lookbtn svg{width:36px;height:26px;border-radius:5px}
.home .lookbtn{display:none}
#looks{display:none;padding:6px 6px 8px}.home #looks,#looks.open{display:block}
#looks h3{font-size:13px;font-weight:600;color:var(--mist);margin:8px 2px 6px}
.lk{display:grid;grid-template-columns:repeat(auto-fill,minmax(104px,1fr));gap:7px}
.lk button{display:flex;flex-direction:column;gap:5px;text-align:left;padding:5px 5px 7px;border:1px solid transparent;border-radius:10px;background:var(--field);color:var(--foam);font-size:12.5px;line-height:1.25;cursor:pointer}
.lk svg{width:100%;height:auto;aspect-ratio:72/46;border-radius:6px;display:block}.lk span{padding:0 3px}
.lk button:hover{border-color:var(--glow)}.lk button[aria-pressed=true]{border-color:var(--glow);background:var(--btn);color:#fff;font-weight:600;box-shadow:0 0 0 1px var(--glow)}
#lhint{font-size:13px;color:var(--mist);margin:8px 2px 0;min-height:1.4em}
.bar select{padding:6px 8px;border:1px solid #cbd5e1;border-radius:8px;font-size:13px;background:#fff;color:var(--ink)}
.pending>.vis,.pending>.steps,.pending>table,.pending>.scene,.pending>.made,.pending>.parts{display:none}
.pending>.draw{justify-content:center;height:min(44vh,400px);background:#e9f3f9;border-radius:10px;flex-direction:column;font-size:15px}.pending>.draw svg{width:64px;height:64px}
button.h{cursor:pointer}button.h:hover{background:var(--hover);color:var(--strong)}
main{position:relative;display:flex;flex-direction:column;min-width:0;min-height:100vh}
#core{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;display:none}
.home #core{display:block}
#intro,#ex{display:none;position:relative;width:100%;max-width:900px;box-sizing:border-box;padding:0 40px}
.home #intro{display:block;margin-top:auto}.home #ex{display:grid;margin-bottom:auto;grid-template-columns:repeat(auto-fit,minmax(235px,1fr));gap:10px;padding-top:22px;padding-bottom:40px}
.home #msgs{display:none}
#intro h1{font-size:clamp(32px,4.6vw,58px);line-height:1.04;letter-spacing:-.025em;font-weight:650;margin:40px 0 14px;max-width:14em;text-wrap:balance;color:var(--strong)}
#intro p{font-size:16.5px;color:var(--mist);max-width:52ch;margin:0 0 24px}
.info{border-left:3px solid var(--glow);background:var(--soft);padding:10px 14px;font-size:14px;color:var(--foam);margin:0 0 14px;max-width:70ch;border-radius:0 8px 8px 0}
.info.off{border-color:var(--warn)}
.ex{display:flex;gap:13px;align-items:center;text-align:left;padding:13px 15px;border:1px solid var(--edge);border-radius:12px;background:var(--pool);color:var(--foam);cursor:pointer;font-size:14px;line-height:1.35;transition:border-color .15s,transform .15s}
.ex:hover{border-color:var(--glow);transform:translateY(-2px)}.ex svg{width:36px;height:30px;flex:none}
#msgs{flex:1;width:100%;max-width:1140px;margin:0 auto;padding:28px 40px 40px;box-sizing:border-box}
.u{margin:26px 0 16px;font-size:clamp(23px,2.7vw,33px);line-height:1.18;letter-spacing:-.015em;font-weight:650;color:var(--strong);max-width:26em;text-wrap:balance;overflow-wrap:anywhere}
.a{margin:0 0 56px;animation:rise .45s ease-out}@keyframes rise{from{opacity:0;transform:translateY(14px)}}
.a h3{margin:0 0 4px;font-size:16px;color:var(--glow);font-weight:600}.a>.t{margin:0 0 14px;color:var(--foam);font-size:16.5px;max-width:68ch}
.a>.ground{display:flex;align-items:center;gap:12px;flex-wrap:wrap;color:var(--mist);font-size:13.5px;margin:0}.a>.ground a{color:var(--glow)}
.cells{display:flex;gap:3px;flex-wrap:wrap}.cells i{width:9px;height:16px;border-radius:2px;background:var(--warn)}.cells i.ok{background:var(--glow);box-shadow:0 0 7px color-mix(in srgb,var(--glow) 55%,transparent)}
#msgs .chips{margin-top:18px}
#msgs .chip{background:transparent;color:var(--foam);border:1px solid var(--edge);padding:8px 15px;font-size:14px;cursor:pointer}#msgs .chip:hover{border-color:var(--glow);color:var(--strong)}
.err{color:#fecaca;background:#3a1f1f;border:1px solid #7f1d1d;border-radius:10px;padding:10px 14px;margin:10px 0;font-size:14px}
.panel .err{color:#9f1f16;background:#fef2f2;border-color:#fecaca}
.ask{background:var(--soft);border:1px solid var(--line);border-radius:16px;padding:20px 22px;margin:0 0 40px;max-width:820px;animation:rise .35s ease-out}
.ask .re{margin:0 0 6px;font-size:16.5px;color:var(--foam);max-width:62ch}.ask .sub{margin:0 0 18px;font-size:13.5px;color:var(--mist);max-width:62ch}
.ask fieldset{border:0;margin:0 0 18px;padding:0;min-width:0}.ask legend{padding:0;margin:0 0 8px;font-size:15px;font-weight:600;color:var(--strong)}
.opts{display:flex;flex-wrap:wrap;gap:7px}.opts button{border:1px solid var(--line);background:var(--field);color:var(--foam);border-radius:9px;padding:7px 13px;font-size:14px;line-height:1.3;text-align:left;cursor:pointer}
.opts button:hover{border-color:var(--glow)}.opts button[aria-pressed=true]{background:var(--btn);border-color:var(--btnline);color:#fff;font-weight:600}
.opts input{flex:1 1 170px;min-width:0;max-width:300px;box-sizing:border-box;border:1px solid var(--line);background:transparent;color:var(--foam);border-radius:9px;padding:7px 12px;font-size:14px}.opts input::placeholder{color:var(--mist)}.opts input.on{border-color:var(--glow);box-shadow:0 0 0 1px var(--glow)}
.ask select{background:var(--field);color:var(--foam);border:1px solid var(--line);border-radius:9px;padding:7px 10px;font-size:14px;max-width:100%}
.ask .two{display:flex;flex-wrap:wrap;gap:0 34px;border-top:1px solid var(--edge);padding-top:18px}
.ask .end{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:center}.ask .end button{border-radius:10px;padding:10px 20px;cursor:pointer;border:1px solid var(--line);background:transparent;color:var(--foam);font-size:14.5px}
.ask .end .yes{border:0;background:var(--btn);border-color:var(--btnline);color:#fff;font-weight:650}.ask .end .yes:disabled{opacity:.4;cursor:default}.ask .end span{font-size:13.5px;color:var(--mist)}
.det{margin:-8px 0 16px;font-size:14.5px;color:var(--mist);max-width:68ch}
.cad{border-radius:12px;background:#ecf1f4;border:1px solid #cbd8e0;overflow:hidden}.cad canvas{display:block;width:100%;height:min(62vh,560px);cursor:grab;touch-action:none}.cad canvas:active{cursor:grabbing}.cad .cap{padding:14px 16px;margin:0}
.v3,.v3p{display:flex;flex-wrap:wrap;gap:7px 14px;align-items:center;padding:9px 12px;font-size:13px;background:#fff;color:#22384a}.v3{border-bottom:1px solid #d6e1e8}.v3p{border-top:1px solid #d6e1e8;gap:4px 16px}
.v3 button{border:1px solid #cbd5e1;background:#fff;border-radius:8px;padding:5px 11px;font-size:13px;cursor:pointer;color:var(--ink)}.v3 button:hover{border-color:#0b79ad}.v3 label,.v3p label{display:flex;align-items:center;gap:7px;cursor:pointer}.v3 input{width:110px;accent-color:#0b79ad}.v3p input{accent-color:#0b79ad;margin:0}.v3p .sw{margin:0}
.found{margin:26px 0 0}.found h4{margin:0 0 10px;font-size:15px;font-weight:600;color:var(--glow)}.fl{display:grid;grid-template-columns:repeat(auto-fill,minmax(205px,1fr));gap:10px}
.fc{display:flex;flex-direction:column;gap:7px;border:1px solid var(--edge);border-radius:12px;padding:11px;background:var(--soft);font-size:13.5px;line-height:1.35;color:var(--foam)}.fc img{width:100%;height:150px;object-fit:cover;object-position:top;border-radius:7px;background:#fff;cursor:zoom-in}.fc small{color:var(--mist);font-size:12px;overflow-wrap:anywhere}
.fc div{margin-top:auto;display:flex;gap:12px}.fc button{border:0;background:transparent;color:var(--glow);padding:0;font-size:13px;cursor:pointer}.fc button:hover{text-decoration:underline}
.load{display:flex;align-items:center;gap:14px;color:var(--mist);padding:12px 0;font-size:15px}.load svg{width:46px;height:46px}
.load path{fill:var(--glow);animation:cell 1.4s ease-in-out infinite}@keyframes cell{0%,100%{opacity:.15}40%{opacity:1}}
.panel{color:var(--ink);color-scheme:light;border:0;border-radius:14px;padding:24px 26px 18px;min-width:0;box-shadow:0 0 0 1px var(--edge),0 12px 34px -14px rgba(0,0,0,.45)}
.panel h2{font-size:20px;letter-spacing:-.01em}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:14px 0 0}
.bar button,.view button{border:1px solid #cbd5e1;background:#fff;color:var(--ink);border-radius:8px;padding:6px 12px;font-size:13px;cursor:pointer}
.bar button:hover{background:#eef6fb;border-color:#0b79ad}.bar button:disabled{opacity:.5;cursor:default}
.bar input{flex:1 1 200px;max-width:380px;min-width:0;padding:7px 10px;border:1px solid #cbd5e1;border-radius:8px;font-size:13px;background:#fff;color:var(--ink)}.bar .s{font-size:12.5px;color:var(--mut)}
.view{display:inline-flex;background:#e8eff4;border-radius:10px;padding:3px;margin:0 0 14px;max-width:100%}
.view button{border:0;background:transparent;color:#41586a}.view button[aria-pressed=true]{background:#fff;color:#075985;font-weight:600;box-shadow:0 1px 3px rgba(15,23,42,.2)}
.pair{display:grid;gap:20px;align-items:start}.pair>*{min-width:0}.pair .exact{margin:0;overflow-x:auto}.pair .exact>summary{display:none}
.pair[data-v=flux] .exact,.pair[data-v=exact] .ill{display:none}.pair[data-v=both]{grid-template-columns:1fr 1fr}.pair[data-v=both] .vis svg{max-width:100%;height:auto}
#msgs .ill img{cursor:zoom-in;display:block}
.draw{display:flex;align-items:center;gap:10px;color:#075985;font-size:14px;margin:0 0 12px}.draw svg{width:26px;height:26px}.draw path{fill:#0284c7;animation:cell 1.4s ease-in-out infinite}
.busy{position:relative}.busy::after{content:"";position:absolute;inset:0;pointer-events:none;border-radius:14px;background:linear-gradient(100deg,transparent 38%,color-mix(in srgb,var(--glow) 26%,transparent) 50%,transparent 62%) 0 0/260% 100%;animation:sweep 2.2s linear infinite}
@keyframes sweep{from{background-position:130% 0}to{background-position:-30% 0}}
dialog{border:0;padding:0;background:transparent;max-width:96vw;max-height:96vh}dialog::backdrop{background:rgba(2,10,17,.9)}
dialog img{max-width:96vw;max-height:94vh;display:block;border-radius:8px;cursor:zoom-out}
.dock{position:sticky;bottom:0;z-index:3;width:100%;max-width:1140px;margin:0 auto;box-sizing:border-box;padding:12px 40px 18px;background:linear-gradient(transparent,var(--deep) 22%)}
.home .dock{position:relative;max-width:900px;margin:0;background:none;padding-top:0;padding-bottom:0}
.box{background:var(--soft);border:1px solid var(--line);border-radius:16px;padding:8px;box-shadow:0 8px 28px rgba(0,0,0,.18)}
.box:focus-within{border-color:var(--glow);box-shadow:0 0 0 3px color-mix(in srgb,var(--glow) 18%,transparent),0 8px 28px rgba(0,0,0,.18)}
#f{display:flex;gap:8px}#q{flex:1;min-width:0;padding:12px 14px;font-size:16.5px;border:0;background:transparent;color:var(--strong);outline:0}#q::placeholder{color:var(--mist)}
#go{padding:0 24px;border:0;border-radius:10px;background:var(--btn);border-color:var(--btnline);color:#fff;font-weight:650;cursor:pointer}#go:hover{background:var(--btnhover)}#go:disabled{opacity:.45;cursor:default}
.set{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;padding:8px 8px 3px;font-size:13px;color:var(--mist)}
.set label{display:flex;align-items:center;gap:6px;min-width:0}
.set select,.set input[type=text]{background:var(--field);color:var(--foam);border:1px solid transparent;border-radius:7px;padding:4px 7px;font-size:13px;max-width:145px;min-width:0}.set input[type=text]{width:76px}
.set select:hover,.set input[type=text]:hover{border-color:var(--line)}.set :disabled{opacity:.5}.set input[type=checkbox]{accent-color:var(--glow);width:15px;height:15px;margin:0}
#spent{margin-left:auto}
:focus-visible{outline:2px solid var(--glow);outline-offset:2px}.panel :focus-visible{outline-color:#0369a1}
@media (max-width:820px){.app{grid-template-columns:minmax(0,1fr);grid-template-rows:auto 1fr}
aside{position:static;height:auto;padding:12px 16px;border-right:0;border-bottom:1px solid var(--edge);display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.brand{margin:0 auto 0 0}.new,.more{width:auto;padding:7px 12px;font-size:13.5px;display:block}.tabs,#sources,#history{display:none}aside.open .tabs{display:flex;width:100%;margin:6px 0 0}aside.open #sources,aside.open #history{display:block;width:100%;max-height:60vh;overflow-y:auto}
main{min-height:0}#msgs,#intro,#ex{padding-left:16px;padding-right:16px}.dock{padding:10px 10px 12px}.home .dock{padding:0 16px}.home #intro{margin-top:0}#intro h1{margin-top:110px}
.panel{padding:18px 16px 14px}.lk{display:flex;overflow-x:auto;padding:2px}.lk button{flex:0 0 100px}.pair[data-v=both]{grid-template-columns:minmax(0,1fr)}body:not(.home) .set label:not(.tick){display:none}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}.load path,.draw path{opacity:.8}}
body.build #looks,body.build .lookbtn,body.build .set .tick,body.build .set .tick~*{display:none!important}
/* Opening animation. Everything runs on one clock, so a skip just moves the clock; without the script it still ends by itself. */
#intro0{position:fixed;inset:0;z-index:100;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:26px;cursor:pointer;animation:i-end .01s 3.2s forwards}
#intro0::before{content:"";position:absolute;inset:0;background:var(--deep) linear-gradient(color-mix(in srgb,var(--glow) 5.5%,transparent) 1px,transparent 1px) center/32px 32px;background-image:linear-gradient(color-mix(in srgb,var(--glow) 5.5%,transparent) 1px,transparent 1px),linear-gradient(90deg,color-mix(in srgb,var(--glow) 5.5%,transparent) 1px,transparent 1px);animation:i-out .6s 2s ease-in-out both}
#intro0 .stage{position:relative;width:min(46vw,250px);aspect-ratio:1}#intro0 svg{position:absolute;overflow:visible}
#intro0 .lines{inset:0;fill:none;stroke:var(--glow);stroke-width:.6;opacity:.5;animation:i-out50 .35s 1.6s both}#intro0 .lines>*{stroke-dasharray:1;animation:i-draw .8s cubic-bezier(.6,0,.2,1) both}#intro0 .lines>:nth-child(3){animation-delay:.12s}#intro0 .lines>:nth-child(4){animation-delay:.3s}
#intro0 .mark{inset:25%;width:50%;height:50%;stroke:var(--glow);stroke-width:.55;stroke-linejoin:round;transform-origin:0 0}
#intro0 .mark path{fill:var(--glow);stroke-dasharray:1;animation:i-draw .55s calc(.3s + var(--i)*.07s) cubic-bezier(.6,0,.2,1) both,i-fill .4s calc(1.05s + var(--i)*.05s) ease-out both}#intro0 .mark path:first-child{animation-name:i-draw,i-core}
#intro0 .word{position:relative;font-size:clamp(26px,4vw,40px);font-weight:650;letter-spacing:-.01em;color:var(--strong);animation:i-word .5s 1.15s cubic-bezier(.2,.7,.2,1) both,i-out .3s 1.95s forwards}
@keyframes i-draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}@keyframes i-fill{from{fill-opacity:0}35%{fill-opacity:.95}to{fill-opacity:.4}}@keyframes i-core{from{fill-opacity:0}to{fill-opacity:1}}
@keyframes i-word{from{clip-path:inset(-10% 100% -10% 0)}to{clip-path:inset(-10% -2% -10% 0)}}@keyframes i-out{to{opacity:0}}@keyframes i-out50{from{opacity:.5}to{opacity:0}}@keyframes i-end{to{visibility:hidden}}
@media(prefers-reduced-motion:reduce){#intro0{display:none}}
:root[data-theme=light] #msgs>.err,:root[data-theme=light] .a>.err{color:#991b1b;background:#fef2f2;border-color:#fecaca}:root[data-theme=light] #dbmsg.bad{color:#b91c1c}
.brand span{display:block;font-size:12px;font-weight:400;color:var(--mist);margin-top:1px}.brand:hover span{color:var(--mist)}.brand svg{fill:var(--glow)}
.top{display:flex;gap:8px;margin-bottom:4px}.top .new{flex:1}.theme{border:1px solid var(--edge);border-radius:10px;background:transparent;color:var(--foam);width:42px;cursor:pointer;display:grid;place-items:center}.theme:hover{border-color:var(--glow)}
.sec{font-size:13px;font-weight:600;color:var(--strong);margin:4px 0 8px}.sk{display:grid;grid-template-columns:16px minmax(0,1fr);gap:9px;font-size:13.5px;line-height:1.35;padding:5px 2px;cursor:pointer;color:var(--foam)}.sk input{accent-color:var(--glow);width:15px;height:15px;margin:2px 0 0}
.presets{display:flex;gap:6px;margin:8px 0 6px}.presets button{border:1px solid var(--edge);border-radius:8px;background:transparent;color:var(--foam);padding:5px 11px;font-size:12.5px;cursor:pointer}.presets button[aria-pressed=true]{background:#15803d;border-color:#15803d;color:#fff}
.small{font-size:12.5px;color:var(--mist);margin:0 0 16px;line-height:1.45}.small a,.foot a{color:var(--glow)}.h small{display:block;color:var(--mist);font-size:12px;margin-top:2px}
.from{border-left:3px solid var(--btnline);padding:2px 0 2px 12px;margin:-6px 0 16px;font-size:14px;color:var(--mist);max-width:68ch}
:root[data-theme=light] :is(aside input[type=text],aside input[type=search],.set select,.lk button){border-color:var(--edge)}:root[data-theme=light] .lk button[aria-pressed=true]{border-color:var(--btn);box-shadow:none}
.foot{font-size:12.5px;color:var(--mist);text-align:center;margin:0;padding:10px 20px 12px}.foot b{font-weight:500;color:var(--warn)}
body:not(.home) .foot{padding-top:0}.home .foot{margin-top:auto}
@media(max-width:820px){.top{margin:0;order:2}.brand span{display:none}#radiant{display:none}aside.open #radiant{display:block;width:100%;max-height:60vh;overflow-y:auto}}
</style></head><body class="home"><div class="app">
<div id="intro0" aria-hidden="true"><div class="stage"><svg class="lines" viewBox="0 0 200 200"><path pathLength="1" d="M0 100H200M100 0V200"/><circle pathLength="1" cx="100" cy="100" r="66"/><circle pathLength="1" cx="100" cy="100" r="88"/><path pathLength="1" d="M34 178H166M34 172v12M166 172v12"/></svg><svg class="mark" viewBox="0 0 48 48"><path pathLength="1" style="--i:0" d="M24 15l8 4.5v9L24 33l-8-4.5v-9z"/><path pathLength="1" style="--i:1" d="M24 0l6 3.5v7L24 14l-6-3.5v-7z"/><path pathLength="1" style="--i:2" d="M41 9l6 3.5v7L41 23l-6-3.5v-7z"/><path pathLength="1" style="--i:3" d="M41 25l6 3.5v7L41 39l-6-3.5v-7z"/><path pathLength="1" style="--i:4" d="M24 34l6 3.5v7L24 48l-6-3.5v-7z"/><path pathLength="1" style="--i:5" d="M7 25l6 3.5v7L7 39l-6-3.5v-7z"/><path pathLength="1" style="--i:6" d="M7 9l6 3.5v7L7 23l-6-3.5v-7z"/></svg></div><div class="word">RADIANT-Visual</div></div>
<aside id="side"><button type="button" class="brand" id="brand" aria-label="RADIANT-Visual, go to the home screen"><svg viewBox="0 0 48 48" aria-hidden="true"><path d="M24 15l8 4.5v9L24 33l-8-4.500v-9z"/><g opacity=".4"><path d="M24 0l6 3.500v7L24 14l-6-3.500v-7zM24 34l6 3.500v7L24 48l-6-3.500v-7zM7 9l6 3.500v7L7 23l-6-3.500v-7zM41 9l6 3.500v7L41 23l-6-3.500v-7zM7 25l6 3.500v7L7 39l-6-3.500v-7zM41 25l6 3.500v7L41 39l-6-3.500v-7z"/></g></svg><div>RADIANT-Visual<span>The visual companion to RADIANT-LLM</span></div></button>
<div class="top"><button class="new" id="new" type="button">Start over</button><button class="theme" id="theme" type="button" aria-label="Switch between light and dark" title="Switch between light and dark"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg></button></div><button class="more" id="more" type="button" aria-expanded="false">Menu</button>
<div class="tabs" role="tablist"><button type="button" role="tab" id="t1" aria-controls="sources" aria-selected="true">Sources</button><button type="button" role="tab" id="t3" aria-controls="radiant" aria-selected="false">RADIANT-LLM</button><button type="button" role="tab" id="t2" aria-controls="history" aria-selected="false">History</button></div>
<div id="sources" role="tabpanel" aria-labelledby="t1"><form class="db" id="dbf"><label for="db">Paper database (folder)</label><input type="text" id="db" list="dbs" placeholder="/path/to/visual-parser/output" autocomplete="off" spellcheck="false"><button>Load</button><datalist id="dbs"></datalist></form>
<div id="dbmsg" role="status"></div><form class="db" id="pdff"><label for="pdfd">Original PDFs, optional (folder)</label><input type="text" id="pdfd" placeholder="Shows the printed page of a figure" autocomplete="off" spellcheck="false"><button>Set</button></form><input type="search" id="pf" placeholder="Filter papers" aria-label="Filter papers">
<div class="pick"><span id="count"></span><button type="button" id="all">All</button><button type="button" id="none">None</button></div><div id="plist"></div></div>
<div id="radiant" role="tabpanel" aria-labelledby="t3" hidden><p class="small" id="rmsg"></p><div id="rbody" hidden><h2 class="sec">Domain skills</h2><div id="sks"></div>
<div class="presets"><button type="button" id="full">Full context</button><button type="button" id="bare">Chat only</button></div><p class="small">RADIANT-LLM's own guidance. The ones that fit your request are used, and never as a source.</p>
<h2 class="sec">Turn an answer into a visual</h2><div id="rchats"></div></div></div>
<div id="history" role="tabpanel" aria-labelledby="t2" hidden><div id="hist"></div></div></aside>
<main><canvas id="core" aria-hidden="true"></canvas>
<div id="intro"><h1 id="hello">Hello, how can I help you today?</h1><p>Ask about your papers, design a concept, or build it in 3D.</p><div id="notes"></div></div>
<div id="msgs"></div>
<div class="dock"><div class="box"><div class="mode" role="group" aria-label="What to make"><button type="button" id="m1">Explain the research</button><button type="button" id="m2">Design a concept</button><button type="button" id="m3">Build in 3D</button></div><form id="f"><input id="q" aria-label="Your question" placeholder="Name the system and what you want to see about it" autocomplete="off"><button id="go">Ask</button></form>
<div id="looks" role="group" aria-label="How the picture should look"></div>
<div class="set"><button type="button" class="lookbtn" id="lookbtn" aria-expanded="false" aria-controls="looks"></button><label>Language model <select id="prov"><option value="demo">None</option><option value="openai">OpenAI</option><option value="gemini">Gemini</option><option value="ollama">Ollama (local)</option><option value="vllm">vLLM (local)</option></select></label>
<label id="modell">Version <select id="model"></select></label>
<label id="engl" hidden>Search <select id="eng"><option value="langchain">LangChain</option><option value="builtin">Built-in</option></select></label>
<label class="tick"><input type="checkbox" id="flux"> Draw with FLUX</label>
<label><select id="fm" aria-label="FLUX model"></select></label><span id="spent"></span></div></div></div>
<div id="ex"></div><p class="foot"><b>RADIANT-Visual can make mistakes. Check visuals against the papers before you use them.</b></p></main></div>
<dialog id="zoom"><img alt=""></dialog>
<script>
const CFG=__CONFIG__;
const EX=[["What must an SNM doorway monitor detect?","table"],["Show the Figure 4 design workflow","flow"],["How do safety, security and safeguards overlap?","venn"],["How do Figure 2 and Figure 3 differ?","table"],["What false alarm rates are allowed?","bars"]];
const G='<svg viewBox="0 0 36 30" fill="none" style="stroke:var(--glow)" stroke-width="1.6" aria-hidden="true">',GLYPH={
table:G+'<rect x="2" y="3" width="32" height="24" rx="2"/><path d="M2 11h32M2 19h32M14 3v24"/></svg>',
flow:G+'<rect x="12" y="1" width="12" height="7" rx="1.500"/><rect x="1" y="21" width="12" height="7" rx="1.500"/><rect x="23" y="21" width="12" height="7" rx="1.500"/><path d="M18 8v6M7 21v-7h22v7"/></svg>',
venn:G+'<circle cx="18" cy="10.500" r="8.500"/><circle cx="12.500" cy="19.500" r="8.500"/><circle cx="23.500" cy="19.500" r="8.500"/></svg>',
idea:G+'<path d="M18 2l12 7v13l-12 7-12-7V9z"/><circle cx="18" cy="15.500" r="4"/><path d="M18 2v9M6 22l8.500-4.500M30 22l-8.500-4.500"/></svg>',
bars:G+'<path d="M3 1v28"/><path d="M3 6h29M3 15h19M3 24h9" stroke-width="5"/></svg>'};
const HEX='<svg viewBox="0 0 48 48" aria-hidden="true">'+[[24,24],[24,7],[39,15.5],[39,32.5],[24,41],[9,32.5],[9,15.5]].map(([x,y],i)=>'<path style="animation-delay:'+i*.13+'s" d="M'+x+' '+(y-7)+'l6 3.500v7l-6 3.500-6-3.500v-7z"/>').join('')+'</svg>';
const store={get(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const $=id=>document.getElementById(id),msgs=$('msgs'),q=$('q');let hist=[],spent=0,unknown=0,chat=0;
function el(tag,cls,txt){const e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e}
function toQuestion(u){window.scrollTo(0,u.getBoundingClientRect().top+scrollY-20)}
function btn(t,fn,cls){const b=el('button',cls||'',t);b.type='button';b.onclick=fn;return b}
async function api(url,body){
  const r=await fetch(url,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:undefined);
  const d=await r.json();if(d.error)throw new Error(d.error);return d}
CFG.models.forEach(m=>$('fm').appendChild(new Option(m,m)));$('fm').value=CFG.model;
$('prov').value=CFG.provider;$('flux').checked=CFG.flux;$('flux').disabled=$('fm').disabled=!CFG.flux;
const notes=$('notes');
if(!CFG.flux)notes.appendChild(el('div','info off','FLUX is off because BFL_API_KEY is not set. Add it to the .env file and reload this page. Until then questions show the exact drawings, and ideas show only the brief FLUX would get.'));
const note=el('div','info');notes.appendChild(note);
/* The same storage cask in every style, so the previews can be compared. */
const TH=(()=>{const w=(bg,b)=>'<svg viewBox="0 0 72 46" aria-hidden="true"><rect width="72" height="46" fill="'+bg+'"/>'+b+'</svg>';
const cyl=(x,y,r,h,body,top,st)=>'<path d="M'+(x-r)+' '+y+'v'+h+'a'+r+' '+r*.32+' 0 0 0 '+2*r+' 0v-'+h+'" fill="'+body+'" '+st+'/><ellipse cx="'+x+'" cy="'+y+'" rx="'+r+'" ry="'+r*.32+'" fill="'+top+'" '+st+'/>';
const s=(c,n)=>'stroke="'+c+'" stroke-width="'+(n||1)+'" stroke-linejoin="round" stroke-linecap="round"';
return{
general:w('#eaf4fa','<circle cx="36" cy="23" r="19" fill="#cfe7f5"/>'+cyl(36,14,11,20,'#3b8fc4','#8cc8ea','')+'<rect x="25" y="22" width="22" height="4" fill="#ffb454"/>'),
diagram:w('#fff','<g fill="#dcecf7" '+s('#2b6f9e')+'><rect x="4" y="17" width="17" height="12" rx="2"/><rect x="28" y="17" width="17" height="12" rx="2" fill="#ffe3b8"/><rect x="52" y="5" width="16" height="12" rx="2"/><rect x="52" y="29" width="16" height="12" rx="2"/></g><path d="M21 23h6M45 23h3.500V11H51M48.500 23v12H51" fill="none" '+s('#2b6f9e',1.3)+'/>'),
sketch:w('#f7f1e3','<g fill="none" '+s('#3a3a3a')+'><path d="M25 14.500c-.6 7 .5 13-.2 19.500 5 4.300 17 4.500 22-.2-.4-7 .4-13-.1-19.600"/><path d="M25 14c3-4.500 19-4.700 22 .3-2 4.600-19 4.800-22-.3zM24.300 13.500c4-4 20-3.600 23.300.9"/><path d="M41 21l5-3M40 25l6.500-4M40 29l6.500-4M41 32.500l5.500-3.500" stroke-width=".7"/><path d="M12 38c14 1.500 34-1 49 .5" stroke-width=".8"/></g>'),
infographic:w('#ff8a3d','<path d="M0 0h36v46H0z" fill="#12395a"/>'+cyl(18,14,9,19,'#4cc9ff','#c9f0ff','')+'<g fill="#fff"><rect x="42" y="26" width="6" height="12"/><rect x="51" y="18" width="6" height="20"/><rect x="60" y="9" width="6" height="29"/></g>'),
photo:'<svg viewBox="0 0 72 46" aria-hidden="true"><defs><linearGradient id="g1" x2="0" y2="1"><stop stop-color="#8fb7d6"/><stop offset=".65" stop-color="#e9d9bf"/></linearGradient><linearGradient id="g2"><stop stop-color="#6e6d68"/><stop offset=".35" stop-color="#e6e3da"/><stop offset="1" stop-color="#6a6862"/></linearGradient></defs><rect width="72" height="46" fill="url(#g1)"/><path d="M0 31h72v15H0z" fill="#8a7f6c"/><ellipse cx="44" cy="37" rx="18" ry="3.500" fill="#3c372e" opacity=".5"/>'+cyl(36,13,11,21,'url(#g2)','#d9d5ca','')+'</svg>',
cad:w('#dfe4e8',cyl(36,33,17,3,'#7d8b97','#a4b1bb',s('#26333d',.8))+cyl(36,14,11,18,'#4b93bf','#4b93bf',s('#26333d',.8))+cyl(36,11,13,3,'#e39a3b','#f2b765',s('#26333d',.8))+'<g fill="#26333d"><circle cx="28" cy="11" r="1"/><circle cx="36" cy="8.500" r="1"/><circle cx="44" cy="11" r="1"/><circle cx="36" cy="13.500" r="1"/></g>'),
exploded:w('#dfe4e8','<path d="M36 2v42" stroke-dasharray="2 2" '+s('#5b6a76',.8)+'/>'+cyl(36,38,14,2.5,'#7d8b97','#a4b1bb',s('#26333d',.8))+cyl(36,20,9,11,'#4b93bf','#86bfe0',s('#26333d',.8))+cyl(36,12.500,10,1.500,'#c45b4a','#dd8576',s('#26333d',.8))+cyl(36,5,11,2.5,'#e39a3b','#f2b765',s('#26333d',.8))),
cutaway:w('#dfe4e8',cyl(36,12,15,23,'#8b9aa6','#b4c0c9',s('#26333d',.8))+'<path d="M36 12h15v23q-6 4.500-15 4.800z" fill="#f4efe6" '+s('#26333d',.8)+'/><path d="M46 12h5v23l-5 2.500z" fill="#e39a3b"/><path d="M46 17l5-4M46 22l5-4M46 27l5-4M46 32l5-4M46 37l5-4" '+s('#26333d',.6)+'/><path d="M36 15h7v22l-7 1.500z" fill="#4b93bf" '+s('#26333d',.7)+'/>'),
drawing:w('#fff','<rect x="2" y="2" width="68" height="42" fill="none" '+s('#222',.6)+'/><g fill="none" '+s('#222',.9)+'><rect x="9" y="8" width="18" height="17"/><rect x="7" y="6" width="22" height="3"/><rect x="42" y="8" width="18" height="17"/><rect x="40" y="6" width="22" height="3"/><circle cx="18" cy="35" r="6.500"/><circle cx="18" cy="35" r="4.500"/></g><path d="M18 3v41M8 35h20M51 3v25" stroke-dasharray="4 1.500 1 1.500" '+s('#222',.5)+'/><path d="M40 29h22M40 27.500v3M62 27.500v3M46 38h20M46 41h20" '+s('#222',.5)+'/>'),
blueprint:w('#12479a','<path d="M0 9h72M0 18h72M0 27h72M0 36h72M12 0v46M24 0v46M36 0v46M48 0v46M60 0v46" stroke="#fff" stroke-width=".4" opacity=".3"/><g fill="none" '+s('#fff')+'><path d="M25 14v20a11 3.500 0 0 0 22 0V14"/><ellipse cx="36" cy="14" rx="11" ry="3.500"/><path d="M25 26a11 3.500 0 0 0 22 0" stroke-dasharray="2 1.500" stroke-width=".7"/><path d="M53 14v20M51.500 14h3M51.500 34h3" stroke-width=".7"/></g>'),
schematic:w('#fff','<g fill="none" '+s('#12405f',1.2)+'><rect x="6" y="9" width="13" height="27" rx="6"/><path d="M19 15h33v5M19 30h10M41 30h11v-3"/><circle cx="52" cy="23.500" r="4.500" fill="#dcecf7"/><path d="M49.500 26l2.500-5 2.500 5"/><path d="M29 26l12 8v-8l-12 8z" fill="#ffe3b8"/><path d="M57 23.500h11M65 21l3 2.500-3 2.500M33 12.500l4 2.500-4 2.500"/></g>'),
wireframe:'<svg viewBox="0 0 72 46" aria-hidden="true"><defs><linearGradient id="g3" x2="0" y2="1"><stop stop-color="#2b5fd9"/><stop offset=".4" stop-color="#35c48b"/><stop offset=".7" stop-color="#f5d33b"/><stop offset="1" stop-color="#e2452f"/></linearGradient></defs><rect width="72" height="46" fill="#dfe4e8"/>'+cyl(36,12,14,23,'url(#g3)','#2b5fd9',s('#1c2a35',.7))+'<g fill="none" '+s('#1c2a35',.45)+'><path d="M22 18a14 4.500 0 0 0 28 0M22 23.500a14 4.500 0 0 0 28 0M22 29a14 4.500 0 0 0 28 0M26 15v23M31 16v23M36 16.500v23M41 16v23M46 15v23M22 12h28M36 7.500v9M27 9l18 6.500M45 9l-18 6.500"/></g></svg>'}})();
const lookOf=k=>CFG.looks.find(l=>l[0]===k);let look=lookOf(store.get('rv:look'))?store.get('rv:look'):CFG.looks[0][0];
[...new Set(CFG.looks.map(l=>l[2]))].forEach(g=>{$('looks').appendChild(el('h3','',g));const row=el('div','lk');
  CFG.looks.filter(l=>l[2]===g).forEach(l=>{const b=btn('',()=>pickLook(l[0],true));b.dataset.k=l[0];b.innerHTML=TH[l[0]]||'';b.appendChild(el('span','',l[1]));b.title=l[3];
    b.onmouseenter=b.onfocus=()=>{$('lhint').textContent=l[1]+': '+l[3]};b.onmouseleave=b.onblur=()=>pickLook(look);row.appendChild(b)});$('looks').appendChild(row)});
const lh=el('div');lh.id='lhint';$('looks').appendChild(lh);
function openLooks(on){$('looks').classList.toggle('open',on);$('lookbtn').setAttribute('aria-expanded',on)}
function pickLook(k,done){look=k;store.set('rv:look',k);const l=lookOf(k);document.querySelectorAll('.lk button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.k===k));
  lh.textContent=l[1]+': '+l[3];$('lookbtn').innerHTML=TH[k]||'';$('lookbtn').appendChild(el('span','','Style: '+l[1]));if(done)openLooks(false)}
$('lookbtn').onclick=()=>openLooks(!$('looks').classList.contains('open'));pickLook(look);
const BUILDS=["Dry storage cask for used nuclear fuel: canister, concrete overpack, lid and bolts","Fuel assembly slice of a pressurized water reactor, 17 by 17 rods with guide tubes","Molten salt reactor drain tank with cooling thimbles","TRIGA core slice with fuel elements and control rods","Transportable microreactor core block with heat pipe holes"];
const IDEAS=["Dry storage cask for used nuclear fuel, with canister, shielding and lid bolts","Freeze valve and drain tank for a molten salt reactor","Transportable microreactor on a skid with heat pipes and shielding","Intermediate heat exchanger for a sodium fast reactor","Entry portal with radiation and metal detectors"];
let mode='explain';
function setMode(m){mode=m;const im=m==='imagine';$('m1').setAttribute('aria-pressed',m==='explain');$('m2').setAttribute('aria-pressed',im);$('m3').setAttribute('aria-pressed',m==='build');
  q.placeholder=m==='build'?'Name the component or core, and the size or paper it is based on':im?'Name the machine, the part and what to show':'Name the system and what you want to see about it';hint();
  const box=$('ex');box.textContent='';(m==='build'?BUILDS.map(t=>[t,'idea']):im?IDEAS.map(t=>[t,'idea']):EX).forEach(([t,g])=>{const b=btn('',()=>send(t),'ex');b.innerHTML=GLYPH[g];b.appendChild(el('span','',t));box.appendChild(b)})}
function hint(){const no=$('prov').value==='demo',b=mode==='build';document.body.classList.toggle('build',b);note.hidden=!no&&!(b&&!CFG.cad);note.textContent=b?(no?'Building a model needs a language model. Choose one below.':'3D parts need CadQuery, which is not installed. Reactor lattices still work.'):mode==='imagine'?'With no language model, your idea and the closest passages go straight to FLUX. Choose a language model to get an engineered design with a parts list.':'With no language model, only the prepared questions below work, all about paper 1167010. Choose a language model to ask your own.'}
$('prov').onchange=()=>{hint();versions()};$('model').onchange=()=>{version[$('prov').value]=$('model').value};
const version={};
async function versions(){const p=$('prov').value,m=$('model'),set=(list,off)=>{m.textContent='';list.forEach(x=>m.appendChild(new Option(x.id+(x.note?' ('+x.note+')':''),off?'':x.id)));m.disabled=!!off};
  $('modell').hidden=p==='demo';if(p==='demo'){set([],true);return}set([{id:'Loading...'}],true);
  try{const l=await api('/api/models?provider='+p);if($('prov').value!==p)return;if(!l.length)throw new Error('No models found.');set(l);if(l.some(x=>x.id===version[p]))m.value=version[p];m.title=''}
  catch(e){if($('prov').value!==p)return;if((p==='openai'||p==='gemini')&&/^Could not list/.test(e.message)){set([{id:'Default'}],true);m.title='The list did not load. Choose the language model again to retry.';return}set([{id:/is not set|No key/.test(e.message)?'Not set up':'Not available'}],true);m.title=e.message;note.hidden=false;note.textContent=e.message+(/is not set|No key/.test(e.message)?' Add it to the .env file, then choose this again.':'')}}
versions();$('m1').onclick=()=>setMode('explain');$('m2').onclick=()=>setMode('imagine');$('m3').onclick=()=>setMode('build');
function home(on){document.body.classList.toggle('home',on);if(on)core.start()}

let papers=[],picked=new Set(),dbkey='';
function count(){$('count').textContent=picked.size===papers.length?'All '+papers.length+' papers':picked.size+' of '+papers.length+' papers';
  store.set('rv:'+dbkey,picked.size===papers.length?null:[...picked])}
function shown(){const w=$('pf').value.toLowerCase().split(/\s+/).filter(Boolean);return papers.filter(p=>w.every(x=>(p.title+' '+p.source).toLowerCase().includes(x)))}
function listPapers(){const box=$('plist');box.textContent='';const list=shown();
  if(!list.length)box.appendChild(el('div','h',papers.length?'No paper matches that filter.':'No papers loaded yet.'));
  list.forEach(p=>{const row=el('div','p'),l=el('label'),c=el('input'),t=el('span','',p.title);c.type='checkbox';c.checked=picked.has(p.source);
    c.onchange=()=>{c.checked?picked.add(p.source):picked.delete(p.source);count()};
    if(p.title!==p.source)t.appendChild(el('small','',p.source));l.append(c,t);row.appendChild(l);
    if(p.figures){const b=btn(p.figures+(p.figures===1?' figure':' figures')+' to redraw',()=>figs(p,row,b),'fb');b.setAttribute('aria-expanded',false);row.appendChild(b)}
    box.appendChild(row)});count()}
async function figs(p,row,b){const old=row.querySelector('.figs');if(old){old.remove();b.setAttribute('aria-expanded',false);return}
  const box=el('div','figs');row.appendChild(box);b.setAttribute('aria-expanded',true);
  try{(await api('/api/figures?source='+encodeURIComponent(p.source))).forEach(f=>box.appendChild(btn('p.'+f.page+'  '+f.title,()=>open_('Redraw: '+f.title,{restate:'FLUX will redraw this figure from its description on page '+f.page+'.',questions:[],output:'flux',only:true},'/api/figure',{source:p.source,index:f.index}))))}
  catch(e){box.textContent=e.message}}
function useSources(d){papers=d.papers;dbkey=d.path;$('db').value=$('db').title=d.path;dbmsg(d.papers.length?'Using '+d.path.split('/').pop()+'. '+(d.hybrid?'LangChain search by meaning and keywords.':d.note):'');$('engl').hidden=!d.langchain;$('pdfd').value=d.pdfs||'';$('dbs').textContent='';d.databases.forEach(x=>{const o=el('option');o.value=x;$('dbs').appendChild(o)});
  const known=new Set(papers.map(p=>p.source)),saved=(store.get('rv:'+dbkey)||[]).filter(s=>known.has(s));picked=new Set(saved.length?saved:known);$('pf').value='';listPapers()}
function dbmsg(t,bad){$('dbmsg').textContent=t;$('dbmsg').className=bad?'bad':''}
api('/api/sources').then(d=>{useSources(d);if(!d.papers.length)dbmsg('Enter the folder that holds your parsed papers, then choose Load.')}).catch(e=>dbmsg(e.message,true));
$('pdff').onsubmit=async e=>{e.preventDefault();const b=$('pdff').querySelector('button');b.disabled=true;try{const d=await api('/api/sources',{pdfs:$('pdfd').value});$('pdfd').value=d.pdfs;dbmsg(d.pdf_count+' of '+d.papers.length+' papers have their PDF here.')}catch(x){dbmsg(x.message,true)}b.disabled=false};
$('dbf').onsubmit=async e=>{e.preventDefault();const b=$('dbf').querySelector('button');b.disabled=true;dbmsg('Loading. A few hundred papers can take up to a minute.');
  try{useSources(await api('/api/sources',{path:$('db').value}));tab(0)}catch(x){dbmsg(x.message,true)}b.disabled=false};
$('pf').oninput=listPapers;$('all').onclick=()=>{shown().forEach(p=>picked.add(p.source));listPapers()};$('none').onclick=()=>{shown().forEach(p=>picked.delete(p.source));listPapers()};
function tab(n){[['t1','sources'],['t3','radiant'],['t2','history']].forEach(([t,p],i)=>{$(t).setAttribute('aria-selected',i===n);$(p).hidden=i!==n});if(n===1)linkup()}
$('t1').onclick=()=>tab(0);$('t3').onclick=()=>tab(1);$('t2').onclick=()=>tab(2);
/* RADIANT-LLM: its skills guide the language model, and its answers can be continued here. */
let skillsOn=store.get('rv:skills');
function skillBoxes(list){const box=$('sks');box.textContent='';const on=()=>[...box.querySelectorAll('input:checked')].map(c=>c.value),n=list.filter(s=>s.ready).length;
  const sync=()=>{const v=on();skillsOn=v.length===n?null:v;store.set('rv:skills',skillsOn);$('full').setAttribute('aria-pressed',v.length===n);$('bare').setAttribute('aria-pressed',!v.length)};
  list.forEach(s=>{const l=el('label','sk'),c=el('input');c.type='checkbox';c.value=s.id;c.disabled=!s.ready;c.checked=s.ready&&(!skillsOn||skillsOn.includes(s.id));c.onchange=sync;l.append(c,el('span','',s.name+(s.ready?'':' (not found or changed)')));box.appendChild(l)});
  $('full').onclick=()=>{box.querySelectorAll('input:enabled').forEach(c=>c.checked=true);sync()};$('bare').onclick=()=>{box.querySelectorAll('input').forEach(c=>c.checked=false);sync()};sync()}
async function linkup(){try{const d=await api('/api/companion'),m=$('rmsg');m.textContent='';$('rbody').hidden=!d.found;
  if(!d.found){m.textContent='RADIANT-LLM was not found on this computer. Set RADIANT_LLM_DIR in the .env file to its folder.';return}
  m.append('Connected to your RADIANT-LLM folder, read only. ');if(d.url){const a=el('a','','Open RADIANT-LLM');a.href=d.url;a.target='_blank';a.rel='noopener';m.append(a)}
  skillBoxes(d.skills);const box=$('rchats');box.textContent='';if(!d.chats.length)box.appendChild(el('div','small','RADIANT-LLM answers that cite papers will be listed here.'));
  d.chats.forEach(c=>{const b=btn(c.q,()=>send(c.q,{chat:c.chat,turn:c.turn}),'h');b.appendChild(el('small','',c.papers+(c.papers===1?' paper cited':' papers cited')+(c.ts?', '+new Date(c.ts).toLocaleDateString():'')));box.appendChild(b)})}
  catch(e){$('rmsg').textContent=e.message}}
function theme(t){document.documentElement.dataset.theme=t;store.set('rv:theme',t)}
$('theme').onclick=()=>theme(document.documentElement.dataset.theme==='light'?'dark':'light');
// A different greeting on each visit, never the same one twice in a row.
const HELLOS=["Hello, how can I help you today?","Hello, what are we building today?","Hello, what's on the drawing board today?","Hello, what can I draft for you today?","Hello, which system are we taking apart today?",
"Hello, what problem are we engineering today?","Hello, what should we take to critical today?","Hello, ready to put your idea to scale?","Hello, what needs a blueprint today?","Hello, what are we designing within tolerance today?"];
function greet(){const last=store.get('hello'),i=[...HELLOS.keys()].filter(x=>x!==last);const n=i[Math.floor(Math.random()*i.length)];store.set('hello',n);$('hello').textContent=HELLOS[n]}
greet();
function welcome(){greet();chat++;msgs.textContent='';hist=[];home(true);window.scrollTo(0,0);q.focus({preventScroll:true})}
async function loadHist(){try{const h=await api('/api/history'),box=$('hist');box.textContent='';
  if(!h.length)box.appendChild(el('div','h','Your answers will be listed here.'));
  h.forEach(x=>box.appendChild(btn(x.question,()=>reopen(x.id),'h')))}catch(e){}}
async function reopen(id){try{const d=await api('/api/answer/'+id);chat++;msgs.textContent='';home(false);$('side').classList.remove('open');$('more').setAttribute('aria-expanded',false);msgs.appendChild(el('div','u',d.question));chosen(d.details);show(d,false);hist=[{q:d.question,a:d.answer}];window.scrollTo(0,0)}catch(e){home(false);msgs.appendChild(el('div','err',e.message))}}
function cost(c){if(c==null)unknown++;else spent+=c;$('spent').textContent='Spent: '+(+spent.toFixed(2))+' credits'+(unknown?', plus '+unknown+(unknown===1?' picture':' pictures')+' with no price given':'')}
function compare(sec){
  const ill=sec.querySelector('.ill'),ex=sec.querySelector('details.exact');if(!ill||!ex)return;
  const pair=el('div','pair'),view=el('div','view');view.setAttribute('role','group');view.setAttribute('aria-label','Version shown');
  const set=v=>{pair.dataset.v=v;[...view.children].forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===v))};
  [['flux','FLUX picture'],['exact','Exact version'],['both','Side by side']].forEach(([v,t])=>{const b=btn(t,()=>set(v));b.dataset.v=v;view.appendChild(b)});
  sec.insertBefore(view,ill);sec.insertBefore(pair,ill);
  const isTable=!!ex.querySelector('table');ex.open=true;pair.append(ill,ex);
  const c=ill.querySelector('figcaption');c.textContent=c.textContent.replace('from the exact version below','from the exact version');
  set(isTable?'both':'flux')}
function tools(d,i,sec,drawn,status){
  compare(sec);
  if(!d.drawable||!CFG.flux)return;
  const bar=el('div','bar'),note=el('input');note.placeholder='Change the look, e.g. view from below, thicker lines';note.maxLength=300;note.setAttribute('aria-label','Change the look of this picture');
  const now=lookOf(d.looks[i])?d.looks[i]:CFG.looks[0][0],as=el('select');as.setAttribute('aria-label','Style of this picture');
  [...new Set(CFG.looks.map(l=>l[2]))].forEach(g=>{const o=el('optgroup');o.label=g;CFG.looks.filter(l=>l[2]===g).forEach(l=>o.appendChild(new Option(l[1],l[0])));as.appendChild(o)});as.value=now;
  const label=()=>(as.value===now?(drawn?'Redraw':'Draw with FLUX'):'Draw as '+lookOf(as.value)[1])+price(', ');as.onchange=()=>{main.textContent=label()};
  const go=()=>draw(d,i,sec,note.value.trim(),drawn&&as.value===now,as.value),main=btn(label(),go);
  note.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();go()}};
  bar.append(as,main,note);
  const img=sec.querySelector('.ill img');
  if(img)bar.appendChild(btn('Save picture',async()=>{const a=el('a'),bal=sec.querySelector('.bal');a.href=img.src;
    if(bal&&!sec.classList.contains('nobal')){const k=el('canvas'),o=new Image(),x=k.getContext('2d');k.width=img.naturalWidth;k.height=img.naturalHeight;const s=bal.cloneNode(true);s.setAttribute('width',k.width);s.setAttribute('height',k.height);
      await new Promise(r=>{o.onload=o.onerror=r;o.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(s))});x.drawImage(img,0,0);x.drawImage(o,0,0,k.width,k.height);a.href=k.toDataURL('image/png')}
    a.download='radiant-'+d.id+'-'+(i+1)+(img.src.startsWith('data:image/jpeg')?'.jpg':'.png');a.click()}));
  const pt=sec.querySelector('.parts table');
  if(pt)bar.appendChild(btn('Save parts list',()=>{const csv=[...pt.rows].map(r=>[...r.cells].map(c=>'"'+c.textContent.replace(/"/g,'""').replace(/^[=+@]/,"'$&")+'"').join(',')).join('\r\n');
    const a=el('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv'}));a.download='radiant-'+d.id+'-parts.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}));
  const rev=sec.querySelector('.rev[data-fix]');if(drawn&&rev&&!sec.querySelector('.cad'))bar.insertBefore(btn('Fix these faults'+price(', '),()=>draw(d,i,sec,'',true,now,true)),main);
  if(sec.querySelector('.bal')){const b=btn('Hide part numbers',()=>{b.textContent=sec.classList.toggle('nobal')?'Show part numbers':'Hide part numbers'});bar.appendChild(b)}
  if(status)bar.appendChild(el('span','s',status));
  sec.insertBefore(bar,sec.querySelector('.src'))}
async function draw(d,i,sec,note,fresh,as,fix){
  sec.querySelectorAll('.bar button,.bar input,.bar select').forEach(b=>b.disabled=true);
  const old=sec.querySelector('.err');if(old)old.remove();
  const w=el('div','draw',sec.querySelector('.ill')?'FLUX is redrawing this picture...':'FLUX is drawing this');
  w.insertAdjacentHTML('afterbegin',HEX);w.setAttribute('role','status');sec.classList.add('busy');if(!sec.querySelector('.ill'))sec.classList.add('pending');sec.insertBefore(w,[...sec.children].find(x=>x.matches('.view,.ill,.vis,.steps,table,.parts,.made,.scene')));
  try{
    const r=await api('/api/draw',{id:d.id,panel:i,model:$('fm').value,note,fresh:!!fresh,fix:!!fix,look:as||d.looks[i]});if(as)d.looks[i]=as;
    const t=el('div');t.innerHTML=r.html;const n=t.firstElementChild;sec.replaceWith(n);
    if(!r.cached)cost(r.cost);
    const st=r.cached?'Reused a saved picture, no charge':r.cost!=null?r.cost+' credits':'';tools(d,i,n,true,st);check(d,i,n,st);
  }catch(e){w.remove();sec.classList.remove('busy','pending');sec.querySelectorAll('.bar').forEach(b=>b.remove());
    sec.insertBefore(el('div','err','FLUX could not draw this: '+e.message),sec.querySelector('.src'));tools(d,i,sec,!!sec.querySelector('.ill'))}}
/* Read the finished picture back and list what is wrong with it. */
async function check(d,i,sec,st){
  if($('prov').value==='demo')return;const s=sec.querySelector('.bar .s')||sec.querySelector('.bar').appendChild(el('span','s'));s.textContent=(st?st+'. ':'')+'Checking the picture...';
  try{const r=await api('/api/review',{id:d.id,panel:i,provider:$('prov').value,model:$('model').value});if(!sec.isConnected)return;
    const t=el('div');t.innerHTML=r.html;const n=t.firstElementChild;sec.replaceWith(n);tools(d,i,n,true,st+(r.kept_old?(st?'. ':'')+'The new picture scored lower, so the earlier one is back. Both are in out/pictures.':''))}
  catch(e){s.textContent=(st?st+'. ':'')+e.message}}
/* Figures in the papers on the same subject. No credits and no language model. */
async function figures(d,body){
  try{const words=[body.question,...(body.details||[]).map(x=>x.a)].join(' '),list=await api('/api/findfigures',{question:words,sources:body.sources,engine:body.engine}),a=msgs.querySelector('[data-id="'+d.id+'"]');
    if(!a||!list.length)return;const f=el('div','found'),g=el('div','fl');f.append(el('h4','','Figures in your papers on this'),g);
    list.forEach(x=>{const c=el('div','fc'),src='/page?source='+encodeURIComponent(x.source)+'&page='+x.page;
      if(x.seen){const i=el('img');i.loading='lazy';i.alt='Page '+x.page+' of '+x.source;i.src=src+'&small=1';i.dataset.full=src;i.onerror=()=>i.remove();c.appendChild(i)}
      c.append(el('span','',x.title),el('small','',x.paper+', page '+x.page));const b=el('div');if(x.seen)b.appendChild(btn('See the page',()=>zoomTo(src,x.title)));
      if(CFG.flux)b.appendChild(btn('Redraw',()=>open_('Redraw: '+x.title,{restate:'FLUX will redraw this figure from its description on page '+x.page+'.',questions:[],output:'flux',only:true},'/api/figure',{source:x.source,index:x.index})));c.appendChild(b);g.appendChild(c)});
    a.appendChild(f)}catch(e){}}
function zoomTo(src,alt){const z=$('zoom').firstElementChild;z.src=src;z.alt=alt||'';$('zoom').showModal()}
function show(d,auto){
  const a=el('div','a');a.dataset.id=d.id;a.append(el('h3','',d.title),el('p','t',d.answer));
  if(d.grounding){const u=d.grounding.unsupported_numbers.length,g=el('div','ground'),cells=el('span','cells');
    if(d.grounding.total<=40)for(let k=0;k<d.grounding.total;k++)cells.appendChild(el('i',k<d.grounding.matched?'ok':''));
    g.append(cells,el('span','',d.grounding.matched+' of '+d.grounding.total+' source excerpts found in the papers'+(u?'; '+u+' number(s) not in their excerpts':'')));
    const l=el('a','','Open as a page');l.href=d.page_url;l.target='_blank';g.appendChild(l);if(d.engine==='langchain')g.appendChild(el('span','','Found with LangChain'));if(d.skills.length)g.appendChild(el('span','','RADIANT-LLM skills: '+d.skills.join('; ')));a.appendChild(g)}
  if(d.radiant)a.insertBefore(el('p','from','Continues a RADIANT-LLM answer'+(d.radiant.cited.length?' and starts from the papers it cited: '+d.radiant.cited.join(', '):'')),a.firstChild);
  const grid=el('div','grid');grid.innerHTML=d.panels_html.join('');a.appendChild(grid);
  [...grid.children].forEach((sec,i)=>{tools(d,i,sec,d.drawn[i]);const m3=sec.querySelector('.cad');if(m3)mount3d(m3);
    if(auto&&d.drawable){if(d.dense[i]){const w=el('div','err','Not sent to FLUX, so no credits were used: '+d.dense[i]+', which image models garble. The exact version is below. You can still draw it with the button.');sec.insertBefore(w,sec.querySelector('.bar')||sec.querySelector('.src'))}else draw(d,i,sec,'',false)}});
  if(d.followups&&d.followups.length){const c=el('div','chips');d.followups.forEach(f=>c.appendChild(btn(f,()=>send(f),'chip')));a.appendChild(c)}
  msgs.appendChild(a);return a}
function send(text,radiant){
  text=text.trim();if(!text)return;q.value='';
  if(papers.length&&!picked.size){home(false);msgs.appendChild(el('div','err','Tick at least one paper under Sources.'));return}
  return ask(text,{question:text,mode,engine:$('eng').value,look,provider:$('prov').value,model:$('model').value,skills:skillsOn,radiant,sources:picked.size===papers.length?null:[...picked],history:hist.slice(-3)})}
/* Before anything is drawn: settle what the picture shows, its style and its price. Nothing is spent until the button is pressed. */
function price(pre){const p=CFG.price[$('fm').value];return p?(pre||'')+'about '+p+' credits':''}
function chosen(list){if(list&&list.length)msgs.appendChild(el('p','det',list.map(x=>x.a).join(' · ')))}
function clearAsk(){msgs.querySelectorAll('.ask').forEach(c=>{if(c.previousElementSibling&&c.previousElementSibling.matches('.u'))c.previousElementSibling.remove();c.remove()})}
function begin(text){clearAsk();openLooks(false);home(false);$('side').classList.remove('open');$('more').setAttribute('aria-expanded',false);const u=el('div','u',text);msgs.appendChild(u);toQuestion(u);return u}
async function ask(text,body){
  if($('go').disabled)return;$('go').disabled=true;const mine=chat,u=begin(text),ld=el('div','load','Reading the papers to see what to ask you...');ld.insertAdjacentHTML('afterbegin',HEX);ld.setAttribute('role','status');msgs.appendChild(ld);
  try{const p=await api('/api/plan',body);ld.remove();$('go').disabled=false;if(mine===chat)card(u,text,p,'/api/ask',body)}
  catch(e){ld.remove();$('go').disabled=false;if(mine===chat)msgs.appendChild(el('div','err',e.message))}}
function open_(text,p,url,body){if($('go').disabled)return;card(begin(text),text,p,url,body)}
function card(u,text,p,url,body){
  const f=el('form','ask'),got=p.questions.map(()=>null);f.setAttribute('aria-label','Details of the picture');
  if(p.restate)f.appendChild(el('p','re',p.restate));if(p.note)f.appendChild(el('p','sub',p.note));
  f.appendChild(el('p','sub',p.questions.length?'Answer these so the one picture is right the first time. No FLUX credits are used until you press the button.':'This is specific enough to draw. No FLUX credits are used until you press the button.'));
  const set=(name,opts,cur,pick)=>{const fs=el('fieldset'),row=el('div','opts');fs.append(el('legend','',name),row);
    opts.forEach(([v,t])=>{const b=btn(t,()=>{[...row.querySelectorAll('button')].forEach(x=>x.setAttribute('aria-pressed',x===b));const i=row.querySelector('input');if(i){i.value='';i.className=''}pick(v)});b.setAttribute('aria-pressed',v===cur);row.appendChild(b)});return[fs,row]};
  p.questions.forEach((x,k)=>{const[fs,row]=set(x.ask,[...x.options.map(o=>[o,o]),['','You decide']],null,v=>{got[k]=v;sync()}),i=el('input');
    i.placeholder='Or type your own';i.maxLength=200;i.setAttribute('aria-label','Your own answer: '+x.ask);
    i.oninput=()=>{const v=i.value.trim();i.className=v?'on':'';row.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',false));got[k]=v||null;sync()};
    row.appendChild(i);f.appendChild(fs)});
  const im=body.mode==='imagine',bd=body.mode==='build',two=el('div','two');let out=!CFG.flux||bd||(!$('flux').checked&&!p.only)?'exact':p.output;
  if(CFG.flux&&!p.only&&!bd)two.appendChild(set('Output',[['flux','FLUX picture'+price(', ')],['exact',im?'Written design only, no credits':'Exact diagram or chart, no credits']],out,v=>{out=v;sync()})[0]);
  const sf=el('fieldset'),sel=el('select');sel.setAttribute('aria-label','Style');sf.append(el('legend','','Style'),sel);
  [...new Set(CFG.looks.map(l=>l[2]))].forEach(g=>{const o=el('optgroup');o.label=g;CFG.looks.filter(l=>l[2]===g).forEach(l=>o.appendChild(new Option(l[1]+': '+l[3],l[0])));sel.appendChild(o)});
  sel.value=lookOf(p.look)?p.look:look;sel.onchange=()=>pickLook(sel.value);two.appendChild(sf);if(CFG.flux&&!bd)f.appendChild(two);
  const end=el('div','end'),yes=el('button','yes'),left=el('span');left.setAttribute('role','status');yes.type='submit';
  end.append(yes,btn('Change my request',()=>{clearAsk();if(!msgs.children.length)home(true);if(url==='/api/ask')q.value=text;q.focus()}),left);f.appendChild(end);
  function sync(){const n=got.filter(x=>x===null).length;yes.disabled=n>0;yes.textContent=out==='flux'?'Draw it'+price(', '):bd?'Build it, no credits':im?'Write the design, no credits':'Show it, no credits';sf.hidden=out!=='flux';left.textContent=n?n+(n===1?' question':' questions')+' left':''}
  f.onsubmit=e=>{e.preventDefault();if(yes.disabled||$('go').disabled)return;const details=p.questions.map((x,k)=>({q:x.ask,a:got[k]})).filter(x=>x.a);f.remove();
    run(u,text,url,{...body,look:sel.value,details},out==='flux')};
  sync();u.after(f);toQuestion(u);const first=f.querySelector('.opts button')||yes;first.focus({preventScroll:true})}
async function run(u,text,url,body,flux){
  $('go').disabled=true;const mine=chat,ld=el('div','load',body.mode==='build'?'Building and measuring the model. This can take a minute or two...':'Searching the papers...');ld.insertAdjacentHTML('afterbegin',HEX);ld.setAttribute('role','status');chosen(body.details);msgs.appendChild(ld);toQuestion(u);
  try{const d=await api(url,body);
    if(mine===chat){ld.remove();show(d,CFG.flux&&flux);if(url==='/api/ask')figures(d,body);hist.push({q:text,a:d.answer});toQuestion(u)}loadHist();
  }catch(e){ld.remove();if(mine===chat)msgs.appendChild(el('div','err',e.message))}
  $('go').disabled=false}
msgs.addEventListener('click',e=>{if(e.target.matches('.ill img,.fc img'))zoomTo(e.target.dataset.full||e.target.src,e.target.alt)});
$('zoom').onclick=()=>$('zoom').close();$('new').onclick=welcome;$('brand').onclick=()=>{$('side').classList.remove('open');$('more').setAttribute('aria-expanded',false);welcome()};
$('more').onclick=()=>$('more').setAttribute('aria-expanded',$('side').classList.toggle('open'));
$('f').onsubmit=e=>{e.preventDefault();send(q.value)};
__VIEWER__
/* Start screen: a reactor core seen from above, lit in Cherenkov blue. Runs only while the start screen shows. */
const core=(()=>{
  const c=$('core'),x=c.getContext('2d'),still=matchMedia('(prefers-reduced-motion:reduce)').matches;let on=false,last=0,mx=-1e4,my=-1e4;
  addEventListener('pointermove',e=>{const b=c.getBoundingClientRect();mx=e.clientX-b.left;my=e.clientY-b.top});
  function paint(t){
    const w=c.clientWidth,h=c.clientHeight,k=Math.min(devicePixelRatio||1,2);if(!w)return;
    if(c.width!==Math.round(w*k)||c.height!==Math.round(h*k)){c.width=Math.round(w*k);c.height=Math.round(h*k)}
    x.setTransform(k,0,0,k,0,0);x.clearRect(0,0,w,h);
    const small=w<700,R=small?165:Math.min(w*.4,innerHeight*.56),cx=small?w*.82:w*.86,cy=small?50:Math.min(h,innerHeight)*.42,s=R/12.5,dx=s*Math.sqrt(3);
    const g=x.createRadialGradient(cx,cy,0,cx,cy,R*1.7);g.addColorStop(0,'rgba(30,150,235,.42)');g.addColorStop(.5,'rgba(14,90,160,.17)');g.addColorStop(1,'rgba(4,17,28,0)');x.fillStyle=g;x.fillRect(0,0,w,h);
    for(let r=-9;r<=9;r++)for(let q0=-10;q0<=10;q0++){
      const px=cx+(q0+(r&1)/2)*dx,py=cy+r*s*1.5,d=Math.hypot(px-cx,py-cy)/R;if(d>1||(small&&py>128))continue;
      const rod=(r%4===0)&&((q0+(r&4?2:0))%4===0),near=Math.max(0,1-Math.hypot(px-mx,py-my)/150);
      let a=(1-d*.72)*(.5+.26*Math.sin(t/900-d*7)+.16*Math.sin(t/1300+q0*1.7+r*2.3));a=Math.min(1,Math.max(.06,a*.8+near*.6));
      x.beginPath();for(let i=0;i<6;i++){const v=Math.PI/3*i+Math.PI/6;x.lineTo(px+Math.cos(v)*s*.87,py+Math.sin(v)*s*.87)}x.closePath();
      if(rod){x.fillStyle='#500000';x.fill();x.strokeStyle='rgba(190,60,60,'+(.45+near*.5)+')';x.stroke()}
      else{x.fillStyle='rgba('+Math.round(40+150*a*a)+','+Math.round(150+80*a)+',255,'+a*.82+')';x.fill()}}}
  function tick(t){if(!document.body.classList.contains('home')){on=false;return}if(t-last>32){last=t;paint(t)}requestAnimationFrame(tick)}
  addEventListener('resize',()=>{if(document.body.classList.contains('home'))paint(last)});
  return{start(){if(still){paint(0);return}if(!on){on=true;requestAnimationFrame(tick)}}}})();
setMode('explain');welcome();loadHist();
(()=>{const o=$('intro0');if(!o.offsetWidth){o.remove();return}
  const m=o.querySelector('.mark'),t=$('brand').querySelector('svg'),a=m.getBoundingClientRect(),b=t.getBoundingClientRect();
  t.style.visibility='hidden';
  const fly=m.animate([{transform:'none'},{transform:`translate(${b.left-a.left}px,${b.top-a.top}px) scale(${b.width/a.width})`}],{delay:1950,duration:650,easing:'cubic-bezier(.6,0,.2,1)',fill:'both'});
  const skip=()=>o.getAnimations({subtree:true}).forEach(x=>{if(x.currentTime<1950)x.currentTime=1950});
  const end=()=>{t.style.visibility='';o.remove();removeEventListener('keydown',skip)};
  o.onclick=skip;addEventListener('keydown',skip);fly.onfinish=end;setTimeout(end,4000)})();

</script></body></html>"""
