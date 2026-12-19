# HexStrike AI MCP ↔ opencode

> دليل تثبيت وتفعيل خادم **HexStrike AI MCP** مع **opencode** داخل هاد الفريموورك.
> Install + enable guide for wiring the **HexStrike AI MCP server** into **opencode**.
>
> Upstream: <https://github.com/0x4m4/hexstrike-ai> (MIT) — HexStrike AI MCP
> Agents v6.0, خادم MCP بالـ Python كيعرّض أدوات أمنية (150+ tool) للـ AI client.

---

## 0. ⚠️ الإذن والـ Scope — إجباري / Authorization & scope — mandatory

- HexStrike كيعطي أدوات هجومية حقيقية. **ماتستعملهاش إلا على الأهداف اللي عندك
  إذن رسمي باش تختبرها** — برنامج bug-bounty داخل الـ scope، ولا لاب ديالك.
- الأدوات اللي كتوصل عن طريق هاد الخادم كتبقى خاضعة لـ **Scope Lock** (`AGENTS.md`
  §3): بلا drift، بلا hosts قريبة، بلا توسيع الـ scope بلا إذن.
- بالإنگليزية: every tool exposed through HexStrike runs **only** against hosts
  and paths you are explicitly authorized to test. It stays bound by the Scope
  Lock in `AGENTS.md` §3. Pointing it at anything out of scope is forbidden.
- الخادم **معطّل افتراضياً** فـ `opencode.json` (`"enabled": false`). خاصك
  تفعّلو بيدك باتباع هاد الدليل — ماكيتشغّلش بوحدو.

---

## 1. كيفاش خدام / How it fits together

HexStrike فيه **جوج أجزاء**، خاص بجوج يخدمو:

1. **`hexstrike_server.py`** — الخادم الحقيقي اللي كيشغّل الأدوات الأمنية، كيسمع
   على `http://127.0.0.1:8888` (HTTP). كتشغّلو **بيدك** فـ terminal ويبقى خدام.
2. **`hexstrike_mcp.py`** — جسر الـ MCP (stdio). **opencode** هو اللي كيشغّلو،
   وكيتكلم مع الخادم عبر `--server http://127.0.0.1:8888`، وكيعرض الأدوات لـ
   opencode على شكل MCP tools.

```
opencode  ──(stdio/MCP)──>  hexstrike_mcp.py  ──(HTTP :8888)──>  hexstrike_server.py  ──>  أدوات الأمن
   (أنت كتفعّلو فـ opencode.json)                                  (أنت كتشغّلو بيدك فـ terminal)
```

مهم: إلا ماشغّلتيش `hexstrike_server.py`، الجسر غادي يطلع ولكن الأدوات ماغاديش
تخدم. بجوج ضروريين.

---

## 2. المتطلبات / Prerequisites

- Python **3.8+** (الموصى: 3.11/3.12) + `pip` + `venv`.
- `git`.
- الفريموورك كيخدم تحت **Kali / WSL2** (شوف `SETUP.md`) — ثبّت HexStrike فنفس
  البيئة (WSL) حيت غالب الأدوات ديالو Linux-first. تقدر تثبّتو على Windows ولكن
  الأدوات ديال Kali ماغاديش تكون متوفرة.
- الأدوات الأمنية بحال `nmap`, `ffuf`, `nuclei`... (HexStrike كيعتمد عليهم؛ شوف
  الـ README ديالو). فـ Kali غالبيتهم مثبتين.

---

## 3. التثبيت / Install (فـ WSL/Kali)

```bash
# 1) clone فبلاصة خارج هاد الريبو (مثلا ~/tools)
cd ~
git clone https://github.com/0x4m4/hexstrike-ai.git
cd hexstrike-ai

# 2) virtualenv خاص بيه
python3 -m venv hexstrike-env
source hexstrike-env/bin/activate

# 3) المكتبات
pip3 install -r requirements.txt
```

> Windows (PowerShell) بدل الخطوة 2–3:
> ```powershell
> python -m venv hexstrike-env
> hexstrike-env\Scripts\activate
> pip install -r requirements.txt
> ```

خود المسار الكامل ديال المجلد (`pwd`) — غادي نحتاجوه فـ `opencode.json`.

---

## 4. تشغيل الخادم / Start the server

فـ terminal مستقل (خليه مفتوح طول الجلسة):

```bash
cd ~/hexstrike-ai
source hexstrike-env/bin/activate
python3 hexstrike_server.py            # default: http://127.0.0.1:8888
# debug:  python3 hexstrike_server.py --debug
# port آخر:  python3 hexstrike_server.py --port 8888
```

تحقّق بلي خدام:

```bash
curl -s http://127.0.0.1:8888/health   # خاصو يرد؛ إلا ماردّش الخادم ماشي خدام
```

إلا بدّلتي الـ port، بدّلو حتى فـ `opencode.json` (القسم الجاي).

---

## 5. توجيه opencode للخادم / Point opencode at it

فهاد الريبو عندك `opencode.json`. كاين بداخلو بلوك `hexstrike` **معطّل** بهاد
الشكل:

```json
"hexstrike": {
  "type": "local",
  "command": [
    "/ABSOLUTE/PATH/TO/hexstrike-ai/hexstrike-env/bin/python3",
    "/ABSOLUTE/PATH/TO/hexstrike-ai/hexstrike_mcp.py",
    "--server",
    "http://127.0.0.1:8888"
  ],
  "enabled": false,
  "env": {}
}
```

باش تفعّلو:

1. بدّل جوج `/ABSOLUTE/PATH/TO/hexstrike-ai` بالمسار الحقيقي ديالك (مثلا
   `/home/kali/hexstrike-ai`). استعمل **python ديال الـ venv** (`hexstrike-env/bin/python3`)
   باش المكتبات ديال MCP يتلقاو.
   - Windows: `C:\\Users\\<you>\\hexstrike-ai\\hexstrike-env\\Scripts\\python.exe`
     و `...\\hexstrike_mcp.py` (دير `\\` فـ JSON).
2. بدّل `"enabled": false` لـ `"enabled": true`.
3. إلا شغّلتي الخادم على port آخر، صحّح `--server http://127.0.0.1:<port>`.

> ملاحظة: الـ schema ديال opencode هنا كيستعمل `type` / `command` / `enabled` /
> `env` تحت المفتاح `mcp` (نفس شكل `chrome-devtools` اللي كاين). ماتبدلش الشكل.

---

## 6. التحقق / Verify the tools show up

1. تأكد `hexstrike_server.py` خدام (القسم 4) + الـ `curl /health` كيرد.
2. حلّ opencode فجذر هاد الريبو:
   ```bash
   opencode
   ```
3. opencode غادي يشغّل `hexstrike_mcp.py` أوتوماتيكياً كـ MCP server. تحقق بلي
   الأدوات بانو (الأسماء كتبدا بـ `hexstrike_`):
   - جرّب فـ opencode: اطلب لستة الأدوات، أو كتب موضوع كيحتاج أداة ديال hexstrike
     وشوف واش كتبان `hexstrike_*`.
   - الـ default agent فـ `opencode.json` خاصو يسمح بـ `hexstrike_*` (شوف القسم
     الجاي).

إلا ماظهروش: شوف **Troubleshooting** تحت.

---

## 7. السماح للـ agent باستعمال الأدوات / Allow the tools for the agent

الـ default agent فـ `opencode.json` كيحدد الأدوات المسموحة. hexstrike معطّل
افتراضياً فماشي ضروري، ولكن إلا بغيتي تفعّل الأدوات مرة وحدة، زيد هاد السطر داخل
`agent.default.tools`:

```json
"hexstrike_*": true
```

منين `"enabled": false`، حتى إلا كان هاد السطر، الأدوات ماغاديش تبان — السويتش
الأساسي هو `enabled` فبلوك الخادم.

---

## 8. Troubleshooting / حل المشاكل

| العرض / Symptom | السبب المحتمل / Likely cause | الحل / Fix |
|---|---|---|
| ما كتبانش أدوات `hexstrike_*` | الخادم ماشي خدام | شغّل `python3 hexstrike_server.py` و جرّب `curl /health` |
| opencode كيفشل يطلّق الجسر | المسار غالط فـ `command` | استعمل المسار الكامل لـ `hexstrike-env/bin/python3` و `hexstrike_mcp.py` |
| `ModuleNotFoundError` | استعملتي python النظام ماشي ديال الـ venv | وجّه `command[0]` لـ `hexstrike-env/bin/python3` |
| connection refused على :8888 | port غالط أو الخادم على port آخر | طابق `--server` مع port ديال الخادم |
| الأدوات بانو ولكن كتفشل | أداة أمنية ناقصة (nmap/ffuf/...) | ثبّتها فـ WSL/Kali حسب README ديال HexStrike |
| `"enabled": true` ومازال والو | ماعاودتيش حليتي opencode | سدّ opencode وعاودو من جذر الريبو |

---

## 9. إيقاف / Disable again

رجّع `"enabled": false` فبلوك `hexstrike` ديال `opencode.json`، وسدّ الـ terminal
ديال `hexstrike_server.py`. opencode غادي يرجع يخدم بلا الأدوات ديال hexstrike.

---

## 10. مراجع / References

- HexStrike AI (upstream, MIT): <https://github.com/0x4m4/hexstrike-ai>
- opencode — MCP servers: <https://opencode.ai/docs/mcp-servers>
- دكترينة الـ scope والإذن: `AGENTS.md` §3 و §9.
