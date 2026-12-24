import os
import re
import json
import time
from google import genai
from google.genai import types

# Gemini API ક્લાયન્ટ સેટઅપ
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

TRACKER_FILE = "system/progress_tracker.json"

with open(TRACKER_FILE, "r", encoding="utf-8") as f:
    tracker = json.load(f)

if tracker.get("status") == "completed":
    print("🎉 ધોરણ 11 આર્ટસના તમામ વિષયોનું સંપૂર્ણ ઓટોમેશન પૂરું થઈ ગયું છે!", flush=True)
    exit(0)

# ---------------------------------------------------------
# ૧. ધોરણ 11 આર્ટસ સિલેબસ (હાલના નવા GSEB / NCERT અભ્યાસક્રમ મુજબ)
# ---------------------------------------------------------
syllabus_std11_arts = [
    # --- ભાષાના વિષયો (Languages - જેમાં વ્યાકરણ અને લેખન વિભાગ પણ આવશે) ---
    {"name": "Gujarati", "guj_name": "ગુજરાતી (પ્રથમ ભાષા)", "chapters": 24, "is_language": True, "lang_type": "gu"},
    {"name": "English", "guj_name": "અંગ્રેજી (દ્વિતીય ભાષા - SL)", "chapters": 10, "is_language": True, "lang_type": "en"},
    {"name": "Sanskrit", "guj_name": "સંસ્કૃત", "chapters": 20, "is_language": True, "lang_type": "sa"},
    {"name": "Hindi", "guj_name": "હિન્દી (દ્વિતીય ભાષા - SL)", "chapters": 20, "is_language": True, "lang_type": "hi"},

    # --- મુખ્ય આર્ટસ વિષયો (Core Arts Subjects) ---
    {"name": "Economics", "guj_name": "અર્થશાસ્ત્ર", "chapters": 11, "is_language": False, "lang_type": "gu"},
    {"name": "Psychology", "guj_name": "મનોવિજ્ઞાન", "chapters": 10, "is_language": False, "lang_type": "gu"},
    {"name": "Sociology", "guj_name": "સમાજશાસ્ત્ર", "chapters": 8, "is_language": False, "lang_type": "gu"},
    {"name": "Philosophy", "guj_name": "તત્વજ્ઞાન", "chapters": 10, "is_language": False, "lang_type": "gu"},
    {"name": "Geography", "guj_name": "ભૂગોળ", "chapters": 16, "is_language": False, "lang_type": "gu"},
    {"name": "History", "guj_name": "ઇતિહાસ", "chapters": 15, "is_language": False, "lang_type": "gu"},
    {"name": "PoliticalScience", "guj_name": "રાજ્યશાસ્ત્ર", "chapters": 10, "is_language": False, "lang_type": "gu"},
    {"name": "Computer", "guj_name": "કમ્પ્યુટર પરિચય", "chapters": 14, "is_language": False, "lang_type": "gu"}
]

# ---------------------------------------------------------
# ૨. પ્રશ્નોના પ્રકાર (મુખ્ય વિષયો vs ભાષાના વિષયો)
# ---------------------------------------------------------
core_question_types = [
    {"id": "MCQ", "name": "બહુવિકલ્પી પ્રશ્નો (MCQs)", "marks": 1, "target_count": 40, "format": "mcq_array"},
    {"id": "Jodaka", "name": "જોડકાં જોડો", "marks": 2, "target_count": 15, "format": "jodaka_array"},
    {"id": "1_Mark", "name": "એક વાક્યમાં ઉત્તર (વિભાગ B)", "marks": 1, "target_count": 30, "format": "qa_object"},
    {"id": "2_Marks", "name": "ટૂંક જવાબી પ્રશ્નો (વિભાગ C)", "marks": 2, "target_count": 12, "format": "qa_object"},
    {"id": "3_Marks", "name": "મુદ્દાસર પ્રશ્નો (વિભાગ D)", "marks": 3, "target_count": 10, "format": "qa_object"},
    {"id": "5_Marks", "name": "વિસ્તૃત / નિબંધાત્મક પ્રશ્નો (વિભાગ E)", "marks": 5, "target_count": 6, "format": "qa_object"}
]

language_question_types = [
    {"id": "MCQ", "name": "બહુવિકલ્પી પ્રશ્નો (ગદ્ય-પદ્ય અને વ્યાકરણ MCQs)", "marks": 1, "target_count": 40, "format": "mcq_array"},
    {"id": "Jodaka", "name": "જોડકાં જોડો (કૃતિ-કર્તા, સાહિત્યપ્રકાર, શબ્દાર્થ)", "marks": 2, "target_count": 15, "format": "jodaka_array"},
    {"id": "1_Mark", "name": "એક વાક્યમાં ઉત્તર", "marks": 1, "target_count": 25, "format": "qa_object"},
    {"id": "2_Marks", "name": "ટૂંક જવાબી પ્રશ્નો / સસંદર્ભ સમજૂતી / અનુવાદ", "marks": 2, "target_count": 12, "format": "qa_object"},
    {"id": "4_Marks", "name": "સવિસ્તર ઉત્તર / સમીક્ષાત્મક નોંધ", "marks": 4, "target_count": 6, "format": "qa_object"},
    {"id": "Grammar", "name": "વ્યાકરણ વિભાગ (Grammar)", "marks": 1, "target_count": 30, "format": "qa_object"},
    {"id": "Writing", "name": "લેખન વિભાગ (અર્થવિસ્તાર, અહેવાલ, પત્ર, નિબંધ, સંક્ષેપીકરણ)", "marks": 4, "target_count": 5, "format": "qa_object"}
]

# હાલનું સ્ટેટસ મેળવવું
sub_idx = tracker["current_subject_index"]
type_idx = tracker["current_type_index"]
ch_num = tracker["current_chapter"]

current_subject = syllabus_std11_arts[sub_idx]
active_q_types = language_question_types if current_subject["is_language"] else core_question_types
current_q_type = active_q_types[type_idx]
max_chapters = current_subject["chapters"]

print(f"🚀 Generating {current_q_type['id']} | Std 11 Arts | {current_subject['name']} | Chapter {ch_num}...", flush=True)

# ---------------------------------------------------------
# ૩. ભાષા અને વ્યાકરણ મુજબ ખાસ સૂચનાઓ
# ---------------------------------------------------------
def get_language_instructions(subject, q_type_id):
    lang = subject["lang_type"]
    if not subject["is_language"]:
        return "તમામ પ્રશ્નો અને જવાબો શુદ્ધ ગુજરાતી ભાષામાં અને GSEB ધોરણ 11 આર્ટસના નવા પાઠ્યપુસ્તક મુજબ હોવા જોઈએ."

    if lang == "gu":
        extra = ""
        if q_type_id == "Grammar":
            extra = "પ્રકરણ આધારિત સમાનાર્થી, વિરુદ્ધાર્થી, સાચી જોડણી, સંધિ, સમાસ, અલંકાર, છંદ, રૂઢિપ્રયોગ, કહેવત, શબ્દસમૂહ, કૃદંત અને વાક્યપ્રકારના પ્રશ્નો બનાવો."
        elif q_type_id == "Writing":
            extra = "પ્રકરણના વિષયને અનુરૂપ વિચારવિસ્તાર, પત્રલેખન, અહેવાલ, સંક્ષેપીકરણ અથવા નિબંધના નમૂનારૂપ પ્રશ્નો અને સંપૂર્ણ જવાબ આપો."
        return f"ગુજરાતી (પ્રથમ ભાષા) ના શુદ્ધ વ્યાકરણ અને સાચી જોડણી સાથે પ્રશ્નો બનાવો. {extra}"

    elif lang == "en":
        extra = ""
        if q_type_id == "Grammar":
            extra = "Include GSEB Std 11 SL Grammar: Language Functions, Tenses, Active-Passive Voice, Direct-Indirect Speech, Editing, Do as Directed, Synthesis, and Idioms/Nearest Meaning."
        elif q_type_id == "Writing":
            extra = "Include GSEB Std 11 SL Writing: Email Writing, Report Writing, Speech Writing, Essay Writing, or Information Transfer based on the Unit theme."
        return f"Questions and options MUST be in correct English (GSEB Std 11 SL Read/Unit {ch_num}). In explanations/tricks, you may add short Gujarati hints for Gujarati-medium students. {extra}"

    elif lang == "sa":
        extra = ""
        if q_type_id == "Grammar":
            extra = "સંસ્કૃત વ્યાકરણ: સંધિ વિચ્છેદ/જોડો, સમાસ, વિભક્તિ, ધાતુરૂપ (લકાર), કૃદંત, ન્યાય પરિચય, છંદ અને અલંકારના પ્રશ્નો બનાવો."
        elif q_type_id == "Writing":
            extra = "શ્લોકપૂર્તિ, ગદ્ય/પદ્ય અનુવાદ, સમીક્ષાત્મક નોંધ અને સંસ્કૃત સાહિત્યનો પરિચય આપતા પ્રશ્નો બનાવો."
        return f"સંસ્કૃત શબ્દો અને શ્લોકો શુદ્ધ દેવનાગરી લિપિમાં લખવા અને તેની સમજૂતી/અનુવાદ/સૂચનાઓ ગુજરાતીમાં લખવી. {extra}"

    elif lang == "hi":
        extra = ""
        if q_type_id == "Grammar":
            extra = "हिन्दी व्याकरण: पर्यायवाची, विलोम, मुहावरे, कहावतें, संधि, समास, उपसर्ग-प्रत्यय, वाक्य शुद्धि और शब्दसमूह के प्रश्न बनाएं।"
        elif q_type_id == "Writing":
            extra = "पत्र लेखन, निबंध, सार लेखन, कहानी लेखन या भावार्थ से संबंधित प्रश्न और पूर्ण उत्तर दें।"
        return f"सभी प्रश्न और उत्तर शुद्ध हिन्दी (देवनागरी लिपि) में GSEB कक्षा 11 (SL) के अनुसार होने चाहिए। {extra}"

    return ""

lang_rules = get_language_instructions(current_subject, current_q_type["id"])

# ---------------------------------------------------------
# ૪. ફોર્મેટ મુજબ ડાયનેમિક પ્રોમ્પ્ટ (MCQ, Jodaka, અને QA)
# ---------------------------------------------------------
if current_q_type["format"] == "mcq_array":
    prompt = f"""
તમે ગુજરાત બોર્ડ (GSEB) ધોરણ 11 આર્ટસના એક્સપર્ટ શિક્ષક છો.
વિષય: {current_subject['guj_name']} ({current_subject['name']})
પ્રકરણ/યુનિટ નંબર: {ch_num} (હાલના નવા GSEB / NCERT અભ્યાસક્રમ મુજબ)
પ્રશ્ન પ્રકાર: {current_q_type['name']}

કડક નિયમો:
1. વિષય શુદ્ધતા: 100% માત્ર '{current_subject['guj_name']}' ના પ્રકરણ {ch_num} ના જ પ્રશ્નો હોવા જોઈએ. બીજા વિષય કે પ્રકરણના પ્રશ્નો બિલકુલ ન લેવા.
2. સંખ્યા: કુલ {current_q_type['target_count']} જેટલા શ્રેષ્ઠ અને પરીક્ષાલક્ષી MCQs બનાવો (જો પ્રકરણ નાનું હોય તો ઓછામાં ઓછા 20-25 સાચા પ્રશ્નો બનાવો, પરંતુ ખોટા કે રિપીટ પ્રશ્નો ન ઉમેરો).
3. {lang_rules}
4. `options` માં ફરજિયાત બરાબર 4 વિકલ્પો હોવા જોઈએ અને `ans` માં સાચા વિકલ્પનો ઇન્ડેક્સ નંબર (0, 1, 2, અથવા 3) જ લખવો.

STRICT JSON ARRAY FORMAT (માત્ર નીચે મુજબનો શુદ્ધ JSON Array આપવો):
[
  {{
    "chapter": {ch_num},
    "q": "અહીં પ્રશ્ન લખવો?",
    "options": ["વિકલ્પ 1", "વિકલ્પ 2", "વિકલ્પ 3", "વિકલ્પ 4"],
    "ans": 0
  }}
]
"""

elif current_q_type["format"] == "jodaka_array":
    prompt = f"""
તમે ગુજરાત બોર્ડ (GSEB) ધોરણ 11 આર્ટસના એક્સપર્ટ શિક્ષક છો.
વિષય: {current_subject['guj_name']} ({current_subject['name']})
પ્રકરણ/યુનિટ નંબર: {ch_num} (હાલના નવા GSEB / NCERT અભ્યાસક્રમ મુજબ)
પ્રશ્ન પ્રકાર: {current_q_type['name']}

કડક નિયમો:
1. વિષય શુદ્ધતા: 100% માત્ર '{current_subject['guj_name']}' ના પ્રકરણ {ch_num} ના જ જોડકાં હોવા જોઈએ.
2. સંખ્યા: કુલ {current_q_type['target_count']} જેટલા અલગ-અલગ જોડકાંના સેટ બનાવો (જો પ્રકરણ નાનું હોય તો જેટલા શક્ય હોય તેટલા સાચા સેટ બનાવો).
3. {lang_rules}
4. દરેક જોડકામાં `colA` માં 2 વિગતો "(1) ...", "(2) ..." અને `colB` માં 3 વિકલ્પો "(a) ...", "(b) ...", "(c) ..." (એક વધારાનો ખોટો વિકલ્પ) આપવા.
5. `ans` માં સાચી જોડ "(1) - (b), (2) - (a)" મુજબ જ લખવી અને તે 100% સાચી હોવી જોઈએ.

STRICT JSON ARRAY FORMAT (માત્ર નીચે મુજબનો શુદ્ધ JSON Array આપવો):
[
  {{
    "chapter": {ch_num},
    "marks": 2,
    "q": "નીચેના જોડકાં યોગ્ય રીતે જોડો:",
    "colA": ["(1) વિગત 1", "(2) વિગત 2"],
    "colB": ["(a) જવાબ 1", "(b) જવાબ 2", "(c) વધારાનો વિકલ્પ"],
    "ans": "(1) - (b), (2) - (a)"
  }}
]
"""

else:
    prompt = f"""
તમે ગુજરાત બોર્ડ (GSEB) ધોરણ 11 આર્ટસના એક્સપર્ટ શિક્ષક છો.
વિષય: {current_subject['guj_name']} ({current_subject['name']})
પ્રકરણ/યુનિટ નંબર: {ch_num} (હાલના નવા GSEB / NCERT અભ્યાસક્રમ મુજબ)
પ્રશ્ન પ્રકાર: {current_q_type['name']} ({current_q_type['marks']} ગુણ)

કડક નિયમો:
1. વિષય શુદ્ધતા: 100% માત્ર '{current_subject['guj_name']}' ના પ્રકરણ {ch_num} ના જ પ્રશ્નો હોવા જોઈએ.
2. સંખ્યા: {current_q_type['target_count']} પ્રશ્નોનો લક્ષ્યાંક રાખો (પ્રકરણ નાનું હોય તો રિપીટેશન વગર મેક્સિમમ સાચા પ્રશ્નો બનાવો).
3. {lang_rules}
4. ગુણભાર: દરેક ઉત્તર {current_q_type['marks']} ગુણના બોર્ડ લેવલ મુજબ મુદ્દાસર અને સચોટ હોવો જોઈએ.
5. દરેક જવાબમાં '💡 નિતેશ સરની શોર્ટકટ ટ્રીક (NJ Classes)' ફરજિયાત ઉમેરવી.

STRICT JSON OBJECT FORMAT (માત્ર નીચે મુજબનો શુદ્ધ JSON Object આપવો):
{{
  "chapterName": "પ્રકરણ {ch_num}",
  "chapterTitle": "ધોરણ 11 {current_subject['guj_name']} પ્રકરણ {ch_num} નું સાચું નામ",
  "questionType": "{current_q_type['name']}",
  "qa_list": [
    {{
      "questionNumber": "પ્રશ્ન 1",
      "question": "અહીં પ્રશ્ન લખવો...",
      "answer": "<div style='background-color:#f0f8ff; padding:15px; border-left:5px solid #16a085; border-radius:8px;'><p><strong>ઉકેલ/જવાબ:</strong> અહીં સચોટ અને મુદ્દાસર જવાબ લખવો.</p><hr><p style='color:#d32f2f; font-weight:bold;'>💡 નિતેશ સરની શોર્ટકટ ટ્રીક: અહીં યાદ રાખવાની સરળ ટ્રીક લખવી...</p></div>"
    }}
  ]
}}
"""

# ---------------------------------------------------------
# ૫. ઓટો-મોડલ ડિસ્કવરી અને ફોલબેક (કોઈ જૂનું મોડલ બંધ થાય તો નવા પર શિફ્ટ થશે)
# ---------------------------------------------------------
def get_live_models():
    excluded = [
        "video", "audio", "tts", "vision", "image", "imagen", "veo",
        "lyria", "embedding", "aqa", "learnlm", "gemini-1.0", "gemini-1.5", "gemma"
    ]
    live_models = []
    try:
        for model in client.models.list():
            actions = getattr(model, "supported_actions", []) or []
            if "generateContent" in actions:
                m_name = model.name
                low = m_name.lower()
                if "gemini" in low and not any(w in low for w in excluded):
                    live_models.append(m_name)
    except Exception as e:
        print(f"⚠️ મોડલ લિસ્ટ લાવવામાં ભૂલ: {e}", flush=True)

    # મોડલને પ્રાથમિકતા મુજબ ગોઠવવા: નવું વર્ઝન પહેલા, Flash ને પ્રાથમિકતા, Stable ને Preview પહેલા
    def model_rank(name):
        low = name.lower()
        match = re.search(r"gemini-(\d+(?:\.\d+)?)", low)
        version = float(match.group(1)) if match else 0.0
        is_flash = 1 if "flash" in low and "lite" not in low else (0.5 if "flash-lite" in low else 0)
        is_stable = 1 if not any(x in low for x in ["exp", "preview", "experimental"]) else 0
        return (-version, -is_stable, -is_flash, low)

    live_models.sort(key=model_rank)

    # જો API લિસ્ટ ખાલી આવે તો બેકઅપ મોડલ્સ
    fallback_models = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"]
    for fb in fallback_models:
        if not any(fb in m for m in live_models):
            live_models.append(fb)

    return live_models

# ---------------------------------------------------------
# ૬. સખત JSON અને ફોર્મેટ વેરિફિકેશન (Zero Error Guarantee)
# ---------------------------------------------------------
def extract_json_text(raw_text, is_array):
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()
    start_char, end_char = ("[", "]") if is_array else ("{", "}")
    if start_char in text and end_char in text:
        text = text[text.find(start_char) : text.rfind(end_char) + 1]
    return text

def verify_and_clean_data(data, fmt, chapter_num):
    if fmt == "mcq_array":
        if not isinstance(data, list) or len(data) == 0:
            raise ValueError("MCQ ડેટા ખાલી છે અથવા Array નથી.")
        cleaned = []
        for item in data:
            if not isinstance(item, dict):
                continue
            q = str(item.get("q", "")).strip()
            options = item.get("options", [])
            ans = item.get("ans")
            if q and isinstance(options, list) and len(options) == 4 and isinstance(ans, int) and 0 <= ans <= 3:
                cleaned.append({
                    "chapter": int(chapter_num),
                    "q": q,
                    "options": [str(opt).strip() for opt in options],
                    "ans": ans
                })
        if len(cleaned) < 5:
            raise ValueError(f"પૂરતા વેલિડ MCQs મળ્યા નથી (માત્ર {len(cleaned)} મળ્યા).")
        return cleaned

    elif fmt == "jodaka_array":
        if not isinstance(data, list) or len(data) == 0:
            raise ValueError("Jodaka ડેટા ખાલી છે અથવા Array નથી.")
        cleaned = []
        for item in data:
            if not isinstance(item, dict):
                continue
            q = str(item.get("q", "નીચેના જોડકાં યોગ્ય રીતે જોડો:")).strip()
            colA = item.get("colA", [])
            colB = item.get("colB", [])
            ans = str(item.get("ans", "")).strip()
            marks = int(item.get("marks", 2))
            if isinstance(colA, list) and len(colA) >= 2 and isinstance(colB, list) and len(colB) >= 2 and ans:
                cleaned.append({
                    "chapter": int(chapter_num),
                    "marks": marks,
                    "q": q,
                    "colA": [str(x).strip() for x in colA],
                    "colB": [str(x).strip() for x in colB],
                    "ans": ans
                })
        if len(cleaned) < 2:
            raise ValueError(f"પૂરતા વેલિડ જોડકાં મળ્યા નથી (માત્ર {len(cleaned)} મળ્યા).")
        return cleaned

    else:
        if not isinstance(data, dict) or "qa_list" not in data or not isinstance(data["qa_list"], list):
            raise ValueError("QA Object ફોર્મેટ ખોટું છે.")
        valid_qa = []
        for idx, qa in enumerate(data["qa_list"], start=1):
            if isinstance(qa, dict) and str(qa.get("question", "")).strip() and str(qa.get("answer", "")).strip():
                valid_qa.append({
                    "questionNumber": str(qa.get("questionNumber", f"પ્રશ્ન {idx}")).strip(),
                    "question": str(qa["question"]).strip(),
                    "answer": str(qa["answer"]).strip()
                })
        if len(valid_qa) == 0:
            raise ValueError("qa_list ખાલી છે.")
        return {
            "chapterName": str(data.get("chapterName", f"પ્રકરણ {chapter_num}")).strip(),
            "chapterTitle": str(data.get("chapterTitle", f"પ્રકરણ {chapter_num}")).strip(),
            "questionType": str(data.get("questionType", current_q_type["name"])).strip(),
            "qa_list": valid_qa
        }

# ---------------------------------------------------------
# ૭. API કોલ અને ઓટો-શિફ્ટ લૂપ
# ---------------------------------------------------------
models_to_try = get_live_models()
print(f"🔍 ઉપલબ્ધ લાઈવ મોડલ્સ (પ્રાથમિકતા મુજબ): {models_to_try[:5]}", flush=True)

verified_data = None
is_array_fmt = current_q_type["format"] in ("mcq_array", "jodaka_array")

for m in models_to_try[:6]:
    try:
        print(f"⏳ પ્રયાસ ચાલુ છે: {m} ...", flush=True)
        response = client.models.generate_content(
            model=m,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.4
            )
        )
        raw_text = extract_json_text(response.text, is_array_fmt)
        parsed_json = json.loads(raw_text)
        verified_data = verify_and_clean_data(parsed_json, current_q_type["format"], ch_num)
        print(f"✅ સફળતા! {m} દ્વારા ડેટા બનીને 100% વેરિફાય થઈ ગયો છે.", flush=True)
        break
    except Exception as e:
        print(f"❌ {m} ફેલ થયું (આગળના મોડલ પર શિફ્ટ થઈ રહ્યું છે). કારણ: {e}", flush=True)
        time.sleep(2)

if verified_data is None:
    print("🚨 બધા જ મોડલ્સ ફેલ થયા છે. આગામી રનમાં ફરી પ્રયાસ થશે.", flush=True)
    exit(1)

# ---------------------------------------------------------
# ૮. 100% વેલિડ JavaScript (.js) ફાઈલ સેવ કરવાનું લોજીક
# ---------------------------------------------------------
folder_path = f"Std11_Arts/{current_subject['name']}"
os.makedirs(folder_path, exist_ok=True)

q_id = current_q_type["id"]
var_name = f"Std11_{current_subject['name']}_{q_id}"
file_path = f"{folder_path}/{current_subject['name']}_{q_id}.js"

if is_array_fmt:
    existing_items = []
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        if "[" in content and "]" in content:
            try:
                existing_items = json.loads(content[content.find("[") : content.rfind("]") + 1])
            except Exception:
                existing_items = []

    # જો આ જ પ્રકરણનો જૂનો ડેટા હોય તો દૂર કરી નવો ઉમેરવો (Duplicate અટકાવવા)
    existing_items = [x for x in existing_items if x.get("chapter") != ch_num]
    existing_items.extend(verified_data)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(f"var {var_name} = [\n")
        for i, item in enumerate(existing_items):
            comma = "," if i < len(existing_items) - 1 else ""
            if current_q_type["format"] == "mcq_array":
                # સ્ક્રીનશોટ 4 મુજબ સિંગલ લાઈન MCQ ફોર્મેટ
                line = json.dumps(item, ensure_ascii=False)
                f.write(f"  {line}{comma}\n")
            else:
                # સ્ક્રીનશોટ 5 મુજબ સ્વચ્છ જોડકાં ફોર્મેટ
                f.write("  {\n")
                f.write(f'    "chapter": {item["chapter"]}, "marks": {item["marks"]},\n')
                f.write(f'    "q": {json.dumps(item["q"], ensure_ascii=False)},\n')
                f.write(f'    "colA": {json.dumps(item["colA"], ensure_ascii=False)},\n')
                f.write(f'    "colB": {json.dumps(item["colB"], ensure_ascii=False)},\n')
                f.write(f'    "ans": {json.dumps(item["ans"], ensure_ascii=False)}\n')
                f.write(f"  }}{comma}\n")
        f.write("];\n")

else:
    existing_obj = {}
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        if "{" in content and "}" in content:
            try:
                existing_obj = json.loads(content[content.find("{") : content.rfind("}") + 1])
            except Exception:
                existing_obj = {}

    existing_obj[str(ch_num)] = verified_data

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(f"var {var_name} = " + json.dumps(existing_obj, ensure_ascii=False, indent=2) + ";\n")

print(f"💾 ફાઈલ સુરક્ષિત રીતે સેવ થઈ ગઈ: {file_path}", flush=True)

# ---------------------------------------------------------
# ૯. ટ્રાન્ઝિશન લોજીક (પ્રકરણ -> પ્રશ્ન પ્રકાર -> વિષય)
# ---------------------------------------------------------
tracker["current_chapter"] += 1

if tracker["current_chapter"] > max_chapters:
    tracker["current_chapter"] = 1
    tracker["current_type_index"] += 1

    if tracker["current_type_index"] >= len(active_q_types):
        tracker["current_type_index"] = 0
        tracker["current_subject_index"] += 1

        if tracker["current_subject_index"] >= len(syllabus_std11_arts):
            tracker["status"] = "completed"
            tracker["current_subject_index"] = len(syllabus_std11_arts) - 1

with open(TRACKER_FILE, "w", encoding="utf-8") as f:
    json.dump(tracker, f, indent=4)

print("🎯 Progress Tracker સફળતાપૂર્વક અપડેટ થઈ ગયું છે!", flush=True)
