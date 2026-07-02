# ⛓️‍💥 NotebookLM בקטנה — Source Collection Agent

חיקוי לשלב **איסוף המידע** של [NotebookLM](https://notebooklm.google.com/): המשתמש
נותן נושא, ו‑Agent (הבנוי ב‑LangChain) מריץ חיפושים באינטרנט דרך **Tavily**, מקבץ
מקורות, **עוצר ומבקש מהמשתמש לאשר אילו מקורות לשמור** (Human‑in‑the‑Loop), ולסיום
כותב סיכום ראשוני המבוסס רק על המקורות שאושרו.

## 🎯 מה הפרויקט ממחיש

- בניית Agent עם `create_agent` של **LangChain**
- חיבור מנוע החיפוש **Tavily** ככלי (`TavilySearch`)
- **Human‑in‑the‑Loop** עם `HumanInTheLoopMiddleware`
- ניהול זיכרון / המשך אחרי עצירה עם **Checkpointer** (`InMemorySaver`)
- **UI** ב‑Streamlit לבחירת המקורות

## 🧩 שלבי הזרימה

```
נושא מהמשתמש
   │
   ▼
🔎 tavily_search  ← ה‑Agent מריץ כמה שאילתות חיפוש
   │
   ▼
🧑‍⚖️ submit_sources  ← עצירת HITL: המשתמש בוחר אילו מקורות לשמור
   │  (approve / edit / reject)
   ▼
📝 סיכום ראשוני מבוסס על המקורות שאושרו
```

ה‑Agent עוצר על הכלי `submit_sources` בלבד. חיפושי Tavily רצים אוטומטית; רק רשימת
המקורות הסופית מגיעה לאישור המשתמש.

## 🛠️ התקנה

דרוש **Python 3.10+**. תמיד דרוש `TAVILY_API_KEY` (חיפוש — [app.tavily.com](https://app.tavily.com/),
יש תוכנית חינם). עבור ה‑LLM יש שלוש אפשרויות: **Gemini** (חינם, מומלץ), **מודל
מקומי** דרך Ollama (חינם), או **Claude** (בתשלום). ראו למטה.

```bash
# 1. סביבה וירטואלית
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 2. התקנת תלויות
pip install -r requirements.txt

# 3. מפתחות / הגדרות
cp .env.example .env      # ואז ערכו את .env
```

### 💸 הרצה חינמית (מומלץ: Google Gemini)

הדרך הכי טובה שהיא **גם חינם וגם איכותית בעברית** — מפתח Gemini מהתוכנית החינמית
(בלי כרטיס אשראי). דרוש גם `TAVILY_API_KEY` (חינם). נבדק ורץ מקצה‑לקצה:

```bash
# 1. מפתח חינם ב- https://aistudio.google.com/apikey  ->  Create API key
# 2. ב-.env:
#      TAVILY_API_KEY=...
#      GOOGLE_API_KEY=...
#      MODEL=google_genai:gemini-2.5-flash
```

### 🖥️ הרצה חינמית חלופית (מודל מקומי, בלי שום מפתח LLM)

מריצים את ה‑LLM מקומית עם [Ollama](https://ollama.com/) — בלי ענן. דרוש רק
`TAVILY_API_KEY`:

```bash
# Windows: winget install Ollama.Ollama
ollama pull qwen2.5:14b
pip install langchain-ollama
# ב-.env:  MODEL=ollama:qwen2.5:14b
```

> הערה: מודלים מקומיים קטנים (7B–8B) מקשקשים בעברית ולא תמיד מבצעים אמין את רצף \
> הכלים. מומלץ `qwen2.5:14b` ומעלה — או פשוט Gemini החינמי לאיכות טובה יותר.

## ▶️ הרצה

**ממשק גרפי (Streamlit):**

```bash
streamlit run app.py
```

הזינו נושא בתיבת הצ'אט → ה‑Agent יחפש → תוצג רשימת מקורות עם תיבות סימון →
בחרו אילו לשמור ולחצו **"אשר מקורות נבחרים"** → יתקבל סיכום ראשוני.

**טרמינל (ללא UI):**

```bash
python cli.py
```

## 💡 דוגמאות לשאלות / נושאים

- `בינה מלאכותית יוצרת (Generative AI) בחינוך`
- `The James Webb Space Telescope latest discoveries`
- `יתרונות וחסרונות של אנרגיה סולארית`
- `LangChain agents vs. LangGraph`
- `היסטוריה של שפת התכנות Python`

## 📁 מבנה הפרויקט

| קובץ | תיאור |
|------|--------|
| `agent.py` | לב הפרויקט — בניית ה‑Agent, כלי `submit_sources`, HITL, Checkpointer, ופונקציות עזר |
| `app.py` | ממשק Streamlit (שלב ג') |
| `cli.py` | הרצה מהטרמינל |
| `requirements.txt` | תלויות |
| `.env.example` | תבנית למפתחות API |

## ⚙️ הגדרות (אופציונלי)

ניתן להגדיר ב‑`.env`:

- `MODEL` — בוחר את המודל. ברירת המחדל בקוד היא `anthropic:claude-sonnet-4-6`,
  אך מומלץ להגדיר במפורש אחת מהאפשרויות:
  - `google_genai:gemini-2.5-flash` — חינם, איכות טובה בעברית (מומלץ)
  - `ollama:qwen2.5:14b` — חינם, מקומי, בלי מפתח LLM
  - `anthropic:claude-opus-4-8` / `anthropic:claude-sonnet-4-6` — בתשלום, איכות מרבית
- `TAVILY_MAX_RESULTS` — מספר תוצאות לכל חיפוש (ברירת מחדל `5`).

## 🔧 איך ה‑HITL עובד (טכנית)

`HumanInTheLoopMiddleware` מוגדר עם `interrupt_on={"submit_sources": ...}`. כשה‑Agent
קורא ל‑`submit_sources`, ה‑graph נעצר (`interrupt`) ומחזיר את רשימת המקורות
תחת `result["__interrupt__"]`. ה‑UI מציג אותם, והבחירה מתורגמת ל‑decision:

- **הכל נבחר** → `approve`
- **חלק נבחר** → `edit` (הכלי מקבל רק את המקורות שנבחרו)
- **דחייה** → `reject`

ההמשך נעשה עם `Command(resume={"decisions": [...]})`, וה‑`InMemorySaver` שומר את
מצב השיחה כדי לאפשר את ההמשכה.
