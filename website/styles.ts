/** The whole look: light blue glass. */
const CUP = ["..#..#....", "...#..#...", "..#..#....", "..........",
  "########..", "########.#", "########.#", "########..", ".######...", "##########"];

function pixelCup(): string {
  const squares = CUP.flatMap((row, y) => [...row].map((c, x) =>
    c === "#" ? `<rect x='${x * 6 + 30}' y='${y * 6 + 30}' width='5' height='5' rx='1'/>` : "")).join("");
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><g fill='#1e78c8' fill-opacity='.09'>${squares}</g></svg>`;
  return `url("data:image/svg+xml,${encodeURIComponent(svg).replace(/'/g, "%27")}")`;
}

export const css: string = `
*{box-sizing:border-box;margin:0;padding:0}
:root{--ink:#10294a;--soft:#4d6a8e;--blue:#1565b8;--sky:#38a8f0;--glass:rgba(255,255,255,.55);--edge:rgba(255,255,255,.85);--shadow:0 12px 40px rgba(31,100,170,.14)}
html{scroll-behavior:smooth;scroll-padding-top:90px}
body{font:16px/1.65 "Plus Jakarta Sans",system-ui,"Segoe UI",sans-serif;color:var(--ink);background:#e8f4ff;min-height:100vh;overflow-x:hidden}
body::before{content:"";position:fixed;inset:0;z-index:-2;background:
  radial-gradient(40rem 40rem at 8% 10%,#9ed3ff 0,transparent 60%),
  radial-gradient(36rem 36rem at 95% 25%,#b9c8ff 0,transparent 60%),
  radial-gradient(42rem 42rem at 30% 95%,#a8ecf5 0,transparent 60%),#eaf5ff}
body::after{content:"";position:fixed;inset:0;z-index:-1;background:${pixelCup()}}
.wrap{max-width:1040px;margin:0 auto;padding:0 18px}
.glass{background:var(--glass);border:1px solid var(--edge);border-radius:24px;box-shadow:var(--shadow);-webkit-backdrop-filter:blur(18px) saturate(160%);backdrop-filter:blur(18px) saturate(160%)}
.bar{position:sticky;top:12px;z-index:5;display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between;align-items:center;margin-top:12px;margin-bottom:22px;padding:12px 22px;border-radius:99px}
a{color:var(--blue)}
.brand{font:800 22px/1 "Outfit","Plus Jakarta Sans",system-ui,sans-serif;text-decoration:none}
.bar nav a{text-decoration:none;font-weight:600;color:var(--ink);margin-left:18px}
.bar nav a:hover{color:var(--blue)}
h1,h2{font-family:"Outfit","Plus Jakarta Sans",system-ui,sans-serif;line-height:1.15;letter-spacing:-.01em}
.grad,h2{background:linear-gradient(95deg,#0d4a8f,#1c82d8 55%,#38a8f0);-webkit-background-clip:text;background-clip:text;color:transparent}
h1{font-size:clamp(34px,6.4vw,62px);font-weight:800;margin-bottom:16px}
h2{font-size:clamp(25px,3.5vw,34px);width:fit-content;max-width:100%;margin-bottom:8px}
h3{font-size:17px}
section{margin-bottom:22px;padding:30px clamp(18px,4vw,40px)}
.hero{text-align:center;padding-top:56px;padding-bottom:48px}
.hero p{max-width:640px;margin:0 auto;font-size:18px;color:var(--soft)}
mark{background:linear-gradient(transparent 58%,#bfe2ff 58%);color:var(--ink);font-weight:700}
.chips{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin-top:22px}
.chips span{padding:7px 16px;border-radius:99px;background:rgba(255,255,255,.65);border:1px solid var(--edge);font-weight:600;font-size:14px}
.btn{display:inline-block;margin-top:24px;padding:13px 28px;border-radius:99px;font-weight:700;text-decoration:none;color:#fff;background:linear-gradient(100deg,#1262b5,#2a93e0);box-shadow:0 10px 24px rgba(21,101,184,.35);transition:transform .2s,box-shadow .2s}
.btn:hover{transform:translateY(-2px);box-shadow:0 14px 30px rgba(21,101,184,.45)}
.film h2{margin-bottom:16px}
video{display:block;width:100%;height:auto;aspect-ratio:16/9;border-radius:16px;background:#dbeeff}
.lead{color:var(--soft);margin-bottom:20px}
.sheets{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:18px}
.sheet{padding:20px;border-radius:20px;background:rgba(255,255,255,.68);border:1px solid var(--edge);box-shadow:0 6px 22px rgba(31,100,170,.1);min-width:0;transition:transform .25s,box-shadow .25s}
.sheet:hover{transform:translateY(-4px);box-shadow:0 16px 34px rgba(31,100,170,.2)}
figcaption{font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--blue)}
.sheet h3{margin-top:8px}
.meta{font-size:12.5px;color:var(--soft);margin-bottom:10px}
table{width:100%;border-collapse:collapse;font-size:12.5px;line-height:1.45}
th,td{text-align:left;vertical-align:top;padding:7px 6px;border-bottom:1px solid rgba(21,101,184,.14);overflow-wrap:anywhere}
th{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--soft)}
.sheet:not(.schools) td:last-child,.schools td:nth-child(2){white-space:nowrap}
.hide i{display:block;height:9px;margin:4px 0;border-radius:6px;background:#a9cdef;filter:blur(2.5px)}
.more{font-size:12px;color:var(--soft);text-align:center;margin-top:10px}
.quote{text-align:center;font:700 clamp(21px,3.4vw,30px)/1.3 "Outfit",system-ui,sans-serif;color:#0d4a8f}
.quote small{display:block;margin-top:8px;font:500 15px "Plus Jakarta Sans",system-ui,sans-serif;color:var(--soft)}
.steps{list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin-top:14px;counter-reset:s}
.steps li{counter-increment:s;padding:20px;border-radius:18px;background:rgba(255,255,255,.66);border:1px solid var(--edge)}
.steps li::before{content:counter(s);display:grid;place-items:center;width:36px;height:36px;margin-bottom:10px;border-radius:50%;color:#fff;font-weight:800;background:linear-gradient(135deg,#1262b5,#38a8f0)}
.contact{text-align:center}
.contact h2{margin-left:auto;margin-right:auto}
.contact p{overflow-wrap:anywhere}
.legal h3{margin:20px 0 6px}
.legal ul{padding-left:20px}
footer{text-align:center;color:var(--soft);font-size:14px;padding:6px 0 30px}
footer a{margin:0 8px}
.js .reveal{opacity:0;transform:translateY(22px);transition:opacity .6s ease,transform .6s ease}
.js .reveal.seen{opacity:1;transform:none}
@media (max-width:520px){.bar{border-radius:22px}.bar nav a{margin:0 14px 0 0}.hero{padding-top:34px;padding-bottom:34px}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}.js .reveal{opacity:1;transform:none;transition:none}.sheet,.btn{transition:none}}
`;
