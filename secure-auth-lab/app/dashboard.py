"""Built-in single-page dashboard served at GET / (no build tools needed)."""

DASHBOARD_HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:,">
<title>Secure Authentication Lab</title>
<style>
:root{--bg:#0b1020;--panel:#121a30;--line:#22305a;--txt:#d7e0ff;--mut:#7f8db8;--ok:#2ecc8f;--warn:#f5b942;--bad:#ff5d6c;--acc:#5b8cff}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;color:var(--txt);font:14px/1.5 system-ui,"Segoe UI",sans-serif;background:radial-gradient(1200px 600px at 10% -10%,#17224a,var(--bg))}
.wrap{max-width:1000px;margin:0 auto;padding:24px 16px 48px}
header{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
h1{font-size:22px;margin:0}
.tag{font-size:12px;color:var(--mut);border:1px solid var(--line);padding:2px 10px;border-radius:99px}
.pills{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:18px 0}
.pill,.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.pill label{display:block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut)}
.pill b{font-size:14px}
main{display:grid;grid-template-columns:1fr 1.3fr;gap:16px;margin-bottom:16px}
@media(max-width:760px){main{grid-template-columns:1fr}}
h2{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);margin:0 0 12px}
.card label{display:block;font-size:12px;color:var(--mut);margin:10px 0 4px}
input{width:100%;padding:9px 11px;border-radius:8px;border:1px solid var(--line);background:#0c1327;color:var(--txt);font:inherit}
input:focus{outline:2px solid var(--acc);border-color:transparent}
.btns{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:14px}
button{padding:9px 12px;border:1px solid var(--line);border-radius:8px;background:#1a2547;color:var(--txt);font:inherit;cursor:pointer}
button:hover{background:#243266}
button.primary{background:var(--acc);border-color:var(--acc);color:#fff}
.hint{color:var(--mut);font-size:12px;margin:12px 0 0}
.rline{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px}
.badge{min-width:52px;text-align:center;padding:2px 10px;border-radius:6px;font-weight:700;background:#1a2547;color:var(--mut)}
.badge.ok,.ok{color:var(--ok)}.badge.warn,.warn{color:var(--warn)}.badge.bad,.bad{color:var(--bad)}.mut{color:var(--mut)}
.badge.ok{background:#11382c}.badge.warn{background:#3d3015}.badge.bad{background:#401a20}
code,pre{font-family:ui-monospace,Consolas,monospace}
pre{margin:0;padding:12px;background:#0c1327;border:1px solid var(--line);border-radius:8px;min-height:120px;max-height:260px;overflow:auto;white-space:pre-wrap;word-break:break-word}
ul{list-style:none;margin:0;padding:0;max-height:180px;overflow:auto;font-family:ui-monospace,Consolas,monospace;font-size:12px}
li{padding:3px 0;border-bottom:1px solid #1a2547}
li .t{color:var(--mut);margin-right:8px}li .s{font-weight:700;margin-right:8px}
</style></head>
<body><div class="wrap">
<header><h1>&#128274; Secure Authentication Lab</h1><span class="tag">local lab &middot; not for production</span></header>

<section class="pills">
 <div class="pill"><label>Session</label><b id="pSession" class="mut">No session</b></div>
 <div class="pill"><label>Rate limit</label><b id="pRate" class="ok">Not limited</b></div>
 <div class="pill"><label>Cookies visible to JavaScript</label><b id="pCookie">...</b></div>
</section>

<main>
 <section class="card"><h2>Credentials</h2>
  <label for="u">Username</label><input id="u" value="alice_01" autocomplete="off">
  <label for="p">Password</label><input id="p" type="password" value="CorrectHorse-9" autocomplete="off">
  <div class="btns">
   <button id="bReg">Register</button>
   <button id="bLogin" class="primary">Login</button>
   <button id="bMe">Check session (/me)</button>
   <button id="bOut">Logout</button>
  </div>
  <p class="hint">Test-only demo credentials. Try 6 wrong-password logins to trigger the 429 rate limit and watch the countdown.</p>
 </section>
 <section class="card"><h2>Response</h2>
  <div class="rline"><span id="badge" class="badge">&mdash;</span><code id="req">no request yet</code><span id="ms" class="mut"></span></div>
  <pre id="out">{}</pre>
 </section>
</main>

<section class="card"><h2>Request log</h2><ul id="log"></ul></section>
</div>
<script>
const $ = id => document.getElementById(id);
let sessionEnd = null, blockedUntil = 0;

const cls = s => (s >= 200 && s < 300) ? 'ok' : (s === 429 || s === 0 || s >= 500) ? 'bad' : 'warn';

function render(method, path, status, data, ms) {
  const b = $('badge');
  b.textContent = status || 'ERR';
  b.className = 'badge ' + cls(status);
  $('req').textContent = method + ' ' + path;
  $('ms').textContent = ms + ' ms';
  $('out').textContent = typeof data === 'string' ? data : JSON.stringify(data, null, 2);
  const li = document.createElement('li');
  const t = document.createElement('span'); t.className = 't'; t.textContent = new Date().toLocaleTimeString();
  const s = document.createElement('span'); s.className = 's ' + cls(status); s.textContent = status || 'ERR';
  li.append(t, s, document.createTextNode(method + ' ' + path));
  $('log').prepend(li);
  while ($('log').children.length > 50) $('log').lastChild.remove();
}

async function call(method, path, body) {
  const t0 = performance.now();
  let status = 0, data, headers = null;
  try {
    const r = await fetch(path, {
      method, credentials: 'same-origin',
      headers: body ? {'Content-Type': 'application/json'} : {},
      body: body ? JSON.stringify(body) : undefined
    });
    status = r.status; headers = r.headers;
    const text = await r.text();
    try { data = JSON.parse(text); } catch (e) { data = text; }
  } catch (e) { data = {error: String(e)}; }
  if (status === 429 && headers) {
    blockedUntil = Date.now() + parseInt(headers.get('Retry-After') || '0', 10) * 1000;
  }
  if (path === '/login' && status === 200 && data && data.expires_in) sessionEnd = Date.now() + data.expires_in * 1000;
  if ((path === '/me' && status === 401) || (path === '/logout' && status === 200)) sessionEnd = null;
  render(method, path, status, data, Math.round(performance.now() - t0));
  tick();
}

function tick() {
  const now = Date.now(), s = $('pSession'), r = $('pRate');
  if (sessionEnd && now < sessionEnd) {
    s.textContent = 'Active \u00b7 expires in ' + Math.ceil((sessionEnd - now) / 1000) + 's (estimate)'; s.className = 'ok';
  } else if (sessionEnd) {
    s.textContent = 'TTL reached \u00b7 press Check session'; s.className = 'warn';
  } else { s.textContent = 'No session'; s.className = 'mut'; }
  const left = Math.ceil((blockedUntil - now) / 1000);
  if (left > 0) { r.textContent = 'Blocked \u00b7 retry in ' + left + 's'; r.className = 'bad'; }
  else { r.textContent = 'Not limited'; r.className = 'ok'; }
  $('pCookie').textContent = document.cookie || 'none (HttpOnly is working)';
}

const creds = () => ({username: $('u').value, password: $('p').value});
$('bReg').addEventListener('click', () => call('POST', '/register', creds()));
$('bLogin').addEventListener('click', () => call('POST', '/login', creds()));
$('bMe').addEventListener('click', () => call('GET', '/me'));
$('bOut').addEventListener('click', () => call('POST', '/logout'));
setInterval(tick, 250); tick();
</script></body></html>
"""
