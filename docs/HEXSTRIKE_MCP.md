# HexStrike AI MCP ↔ opencode

> دليل تثبيت وتشغيل خادم **HexStrike AI MCP** مع **opencode** داخل هاد الفريموورك.
> Install + run guide for the **HexStrike AI MCP server** inside opencode.
>
> Upstream: <https://github.com/0x4m4/hexstrike-ai> (MIT) — HexStrike AI MCP
> Agents v6.0، خادم MCP بالـ Python كيعرّض أدوات أمنية (150+ tool) للـ AI client.

---

## 0. ⚠️ الإذن والـ Scope — إجباري / Authorization & scope — mandatory

- HexStrike كيعطي أدوات هجومية حقيقية. **ماتستعملهاش إلا على الأهداف اللي عندك
  إذن رسمي باش تختبرها** — برنامج bug-bounty داخل الـ scope، ولا لاب ديالك.
- الأدوات اللي كتوصل عن طريق هاد الخادم كتبقى خاضعة لـ **Scope Lock** (`AGENTS.md`
  §3): بلا drift، بلا hosts قريبة، بلا توسيع الـ scope بلا إذن.
- Every tool exposed through HexStrike runs **only** against hosts and paths you
  are explicitly authorized to test. It stays bound by the Scope Lock in
  `AGENTS.md` §3. Pointing it at anything out of scope is forbidden.

---

## 1. كيفاش خدام / How it fits together

HexStrike فيه **جوج أجزاء**، خاص بجوج يخدمو:

1. **`hexstrike_server.py`** — الخادم الحقيقي اللي كيشغّل الأدوات الأمنية، كيسمع
   على `http://127.0.0.1:8888` (HTTP). كتشغّلو **بيدك** فـ terminal ويبقى خدام.
2. **`hexstrike_mcp.py`** — جسر الـ MCP (stdio). **opencode** هو اللي كيشغّلو
   أوتوماتيكياً (عن طريق المدخل فـ `opencode.json`)، وكيتكلم مع الخادم عبر
   `--server http://127.0.0.1:8888`، وكيعرض الأدوات لـ opencode.

```
opencode  ──(stdio/MCP)──>  hexstrike_mcp.py  ──(HTTP :8888)──>  hexstrike_server.py  ──>  أدوات الأمن
   (المدخل فـ opencode.json)                                      (كتشغّلو بيدك فـ terminal)
```

> مهم: إلا ماشغّلتيش `hexstrike_server.py`، opencode غادي يحاول يطلّق الجسر ولكن
> الأدوات ماغاديش تخدم. بجوج ضروريين.

---

## 2. المدخل فـ `opencode.json` / The config entry

opencode كيعرّف خوادم MCP تحت `mcp.servers` (الـ schema الحالي). هاد الريبو فيه
مدخل `hexstrike` جاهز بهاد الشكل (مثال Windows، نفس اللي خدّام دابا):

```json
"mcp": {
  "chrome-devtools": { "...": "..." },
  "servers": {
    "hexstrike": {
      "type": "local",
      "command": [
        "C:\\Users\\ronny\\hexstrike-ai\\venv\\Scripts\\python.exe",
        "C:\\Users\\ronny\\hexstrike-ai\\hexstrike_mcp.py",
        "--server",
        "http://127.0.0.1:8888"
      ],
      "cwd": "C:\\Users\\ronny\\hexstrike-ai",
      "protocol": "legacy",
      "environment": {
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```

ملاحظات على الـ schema:
- خوادم MCP كيمشيو تحت **`mcp.servers`** (ماشي مباشرة تحت `mcp`؛ ذاك الشكل
  القديم/deprecated هو اللي مستعمل فـ `chrome-devtools`).
- باش **تطفّي** الخادم: زيد `"disabled": true` داخل المدخل ديالو، ولا حيّد المدخل
  كامل. بلا `disabled` → الخادم **فعّال** (ولكن ماكيخدمش حتى يكون `hexstrike_server.py` خدام).
- الـ `environment` (`PYTHONUTF8`/`PYTHONIOENCODING`) كيحل مشاكل الترميز فـ
  Windows. `protocol: legacy` باش يتوافق مع نسخة الجسر.
- بدّل المسارات لي المسار الحقيقي ديالك إلا بدّلتي بلاصة التثبيت.

والـ default agent فـ `opencode.json` كيسمح بالأدوات عبر `"hexstrike_*": true`.

---

## 3. التثبيت / Install

### Windows (نفس المسار اللي فالكونفيگ)

```powershell
cd C:\Users\ronny
git clone https://github.com/0x4m4/hexstrike-ai.git
cd hexstrike-ai
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### WSL / Kali / Linux (بديل)

```bash
cd ~
git clone https://github.com/0x4m4/hexstrike-ai.git
cd hexstrike-ai
python3 -m venv venv
source venv/bin/activate
pip3 install -r requirements.txt
```

> فـ WSL/Linux بدّل المسارات فالكونفيگ: مثلا
> `command: ["/home/<you>/hexstrike-ai/venv/bin/python3", "/home/<you>/hexstrike-ai/hexstrike_mcp.py", "--server", "http://127.0.0.1:8888"]`
> و `cwd: "/home/<you>/hexstrike-ai"`. غالب الأدوات ديال hexstrike Linux-first،
> فـ WSL/Kali كتكون أكمل.

> مهم: استعمل **python ديال الـ venv** (`venv\Scripts\python.exe` ولا
> `venv/bin/python3`) فـ `command[0]` باش المكتبات ديال MCP يتلقاو.

---

## 4. تشغيل الخادم / Start the server

فـ terminal مستقل (خليه مفتوح طول الجلسة):

```powershell
# Windows
cd C:\Users\ronny\hexstrike-ai
venv\Scripts\activate
python hexstrike_server.py            # default: http://127.0.0.1:8888
# debug:  python hexstrike_server.py --debug
```

```bash
# WSL / Linux
cd ~/hexstrike-ai && source venv/bin/activate
python3 hexstrike_server.py
```

تحقّق بلي خدام:

```bash
curl -s http://127.0.0.1:8888/health   # خاصو يرد؛ إلا ماردّش الخادم ماشي خدام
```

إلا بدّلتي الـ port (`--port`)، بدّلو حتى فـ `--server http://127.0.0.1:<port>`
داخل `command` فالكونفيگ.

---

## 5. التحقق فـ opencode / Verify in opencode

1. تأكد `hexstrike_server.py` خدام (القسم 4) + `curl /health` كيرد.
2. حلّ opencode فجذر هاد الريبو:
   ```bash
   opencode
   ```
3. opencode غادي يطلّق `hexstrike_mcp.py` أوتوماتيكياً كـ MCP server. تحقق بلي
   الأدوات بانو — الأسماء كتبدا بـ `hexstrike_`:
   - اطلب لستة الأدوات فـ opencode، ولا كتب موضوع كيحتاج أداة ديال hexstrike
     وشوف واش كتبان `hexstrike_*`.

إلا ماظهروش: شوف **Troubleshooting** تحت.

---

## 6. التطفية / Disable again

- زيد `"disabled": true` داخل مدخل `hexstrike` فـ `mcp.servers`، ولا حيّد المدخل
  كامل.
- وسدّ الـ terminal ديال `hexstrike_server.py`.
- opencode غادي يرجع يخدم بلا الأدوات ديال hexstrike.

---

## 7. Troubleshooting / حل المشاكل

| العرض / Symptom | السبب المحتمل / Likely cause | الحل / Fix |
|---|---|---|
| ما كتبانش أدوات `hexstrike_*` | الخادم ماشي خدام | شغّل `hexstrike_server.py` و جرّب `curl /health` |
| opencode كيفشل يطلّق الجسر | المسار غالط فـ `command`/`cwd` | استعمل المسار الكامل لـ `venv` python و `hexstrike_mcp.py` |
| `ModuleNotFoundError` | python النظام ماشي ديال الـ venv | وجّه `command[0]` لـ python ديال الـ venv |
| حروف/ترميز غالط فـ Windows | ترميز الـ console | خلّي `PYTHONUTF8=1` و `PYTHONIOENCODING=utf-8` فـ `environment` |
| connection refused على :8888 | الخادم على port آخر | طابق `--server` مع port ديال الخادم |
| الأدوات بانو ولكن كتفشل | أداة أمنية ناقصة (nmap/ffuf/...) | ثبّتها حسب README ديال HexStrike (أكمل فـ Kali) |
| بدّلتي الكونفيگ ومازال والو | ماعاودتيش حليتي opencode | سدّ opencode وعاودو من جذر الريبو |

---

## 8. مراجع / References

- HexStrike AI (upstream, MIT): <https://github.com/0x4m4/hexstrike-ai>
- opencode — MCP servers: <https://opencode.ai/docs/mcp-servers>
- دكترينة الـ scope والإذن: `AGENTS.md` §3 و §9.
