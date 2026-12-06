"""Local web app: paste site / channel URLs, set your interests, see matching jobs.
   python app.py   ->  http://localhost:8000
"""
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

import engine

PAGE = """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>JobWatch</title>
<style>
body{font:16px/1.7 "Segoe UI",Tahoma,sans-serif;background:#f2f5f7;color:#16252f;margin:0}
main{max-width:900px;margin:0 auto;padding:20px 16px 40px}
section{background:#fff;border:1px solid #d5dee4;border-radius:10px;padding:16px;margin-bottom:14px}
label{display:block;font-weight:600;margin:10px 0 4px}small{font-weight:400;color:#5d6e7a}
textarea,input{width:100%;font:inherit;padding:8px;border:1px solid #d5dee4;border-radius:6px;box-sizing:border-box}
button{font:inherit;font-weight:600;padding:8px 18px;border-radius:6px;border:1px solid #0b7a68;background:#0b7a68;color:#fff;cursor:pointer;margin-inline-end:8px}
button.s{background:#fff;color:#0b7a68}
.job{border-inline-start:5px solid #0b7a68;background:#fff;border-radius:8px;padding:10px 12px;margin:8px 0;border:1px solid #d5dee4;border-inline-start-width:5px}
.job a{font-weight:600;color:#0b5c4e;direction:auto}.m{color:#5d6e7a;font-size:.88rem}.err{color:#9a3412}
</style></head><body><main>
<h1>JobWatch</h1>
<section>
<label>روابط المواقع أو قنوات تلغرام <small>(رابط في كل سطر: موقع وظائف، صفحة RSS، t.me/اسم_القناة)</small></label>
<textarea id="urls" rows="5" placeholder="https://example.org/careers&#10;https://t.me/channel_name"></textarea>
<label>الكلمات المفتاحية <small>(فاصلة بينها)</small></label><textarea id="kw" rows="2"></textarea>
<label>المواقع <small>(اتركها فارغة لعدم التصفية)</small></label><input id="loc">
<label>كلمات مستبعدة</label><input id="ex">
<label>الحد الأدنى للتطابق (0.1 - 1)</label><input id="ms" value="0.34">
<label>معرّف محادثة تلغرام <small>(اختياري، للتنبيهات المستمرة)</small></label><input id="chat">
<p><button id="go">ابحث الآن</button><button class="s" id="save">احفظ للمراقبة المستمرة</button></p>
</section><div id="status" class="m"></div><div id="out"></div></main>
<script>
const $=i=>document.getElementById(i), L=s=>s.split(/[,،\\n]/).map(x=>x.trim()).filter(Boolean);
function body(){return {urls:L($("urls").value),profile:{user_id:"me",telegram_chat_id:$("chat").value.trim(),
 keywords:L($("kw").value),locations:L($("loc").value),exclude_keywords:L($("ex").value),
 organizations_include:[],organizations_exclude:[],sources_enabled:null,min_score:+$("ms").value||0.34}}}
async function post(p){const r=await fetch(p,{method:"POST",body:JSON.stringify(body())});return r.json()}
$("go").onclick=async()=>{$("status").textContent="جارٍ الجلب...";$("out").textContent="";
 const d=await post("/run");$("status").textContent=d.sources.map(s=>s.error?("تعذّر: "+s.url+" ("+s.error+")"):
  (s.url+" ["+s.kind+"]: "+s.fetched+" منشور، "+s.matched+" مطابق")).join(" | ");
 d.jobs.forEach(j=>{const div=document.createElement("div");div.className="job";
  const a=document.createElement("a");a.href=j.url;a.target="_blank";a.rel="noopener";a.textContent=j.title;
  const m=document.createElement("div");m.className="m";m.textContent=Math.round(j.score*100)+"% - "+j.reasons.join(" | ")+" - "+j.source;
  div.append(a,m);$("out").append(div)});
 if(!d.jobs.length)$("out").textContent="لا توجد فرص مطابقة. جرّب كلمات أوسع أو خفّض الحد الأدنى."};
$("save").onclick=async()=>{const d=await post("/save");$("status").textContent=d.message};
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def _send(self, code, ctype, data):
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(data if isinstance(data, bytes) else data.encode("utf-8"))

    def do_GET(self):
        self._send(200, "text/html", PAGE)

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path == "/run":
            out = engine.search(req["urls"], req["profile"])
        elif self.path == "/save":
            with open("sources.json", "w", encoding="utf-8") as f:
                json.dump(req["urls"], f, ensure_ascii=False, indent=2)
            with open("profiles/me.json", "w", encoding="utf-8") as f:
                json.dump(req["profile"], f, ensure_ascii=False, indent=2)
            out = {"message": "تم الحفظ. شغّل: python run.py --seed ثم python run.py --loop 30"}
        else:
            return self._send(404, "text/plain", "not found")
        self._send(200, "application/json", json.dumps(out, ensure_ascii=False))

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    srv = HTTPServer(("127.0.0.1", 8000), H)
    print("http://localhost:8000  (Ctrl+C to stop)")
    threading.Timer(0.8, lambda: webbrowser.open("http://localhost:8000")).start()
    srv.serve_forever()
