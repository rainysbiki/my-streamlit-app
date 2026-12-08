import json
import time
from pydantic import BaseModel

# ==========================================
# 1. กำหนดโครงสร้างข้อมูลผลลัพธ์ (Pydantic Schema)
# ==========================================
class GrammarRuleExample(BaseModel):
    rule: str
    example: str

class SyntaxChunk(BaseModel):
    phrase: str
    syntax_role: str
    rules: list[GrammarRuleExample]

class TenseUsageItem(BaseModel):
    conjugated_verb: str
    base_form: str
    pos: str
    tense_name: str
    usage_context: str
    example: str

class VocabItem(BaseModel):
    word: str
    base_form: str
    pos: str
    meaning: str

class FullSentenceAnalysis(BaseModel):
    natural_translation: str
    syntax_chunks: list[SyntaxChunk]
    tense_usages: list[TenseUsageItem]
    vocabulary: list[VocabItem]

# ==========================================
# 2. ข้อมูลจำลองสำหรับทดสอบเมื่อยังไม่มี API Key
# ==========================================
def get_mock_analysis(sentence: str) -> dict:
    time.sleep(0.6) # จำลองเวลาประมวลผล
    return {
        "natural_translation": "Even though I would have liked to tell you earlier, I didn't have the chance.",
        "syntax_chunks": [
            {
                "phrase": "Aunque hubiera querido decírtelo antes",
                "syntax_role": "Subordinada concesiva",
                "rules": [
                    {
                        "rule": "Aunque + Indicativo = hecho real (real fact)",
                        "example": "Aunque llueve mucho, voy a salir. (Even though it is raining a lot, I am going out.)"
                    },
                    {
                        "rule": "Aunque + Subjuntivo = hipótesis / hecho no realizado",
                        "example": "Aunque hubiera querido decírtelo, no habría podido. (Even if I had wanted to tell you, I wouldn't have been able to.)"
                    },
                    {
                        "rule": "Verbo + Infinitivo + Pronombres (decírtelo = decir + te + lo)",
                        "example": "Quiero explicártelo ahora. (I want to explain it to you now.)"
                    }
                ]
            },
            {
                "phrase": "no tuve la oportunidad",
                "syntax_role": "Oración principal",
                "rules": [
                    {
                        "rule": "no + Verbo conjugado (Negation before main verb)",
                        "example": "No tengo tiempo hoy. (I don't have time today.)"
                    },
                    {
                        "rule": "tener + la oportunidad (de + V.inf)",
                        "example": "Tuve la oportunidad de viajar a España. (I had the opportunity to travel to Spain.)"
                    }
                ]
            }
        ],
        "tense_usages": [
            {
                "conjugated_verb": "hubiera querido",
                "base_form": "querer",
                "pos": "Verb (Compound)",
                "tense_name": "Pluscuamperfecto de Subjuntivo",
                "usage_context": "Expresses hypothetical wishes or actions in the past that did not actually happen.",
                "example": "Ojalá hubiera querido venir con nosotros. (I wish he/she had wanted to come with us.)"
            },
            {
                "conjugated_verb": "decírtelo",
                "base_form": "decir",
                "pos": "Verb (Infinitive + Pronouns)",
                "tense_name": "Infinitivo",
                "usage_context": "Follows 'querer' with attached indirect ('te') and direct ('lo') object pronouns.",
                "example": "Necesito decírtelo antes de que te vayas. (I need to tell you it before you leave.)"
            },
            {
                "conjugated_verb": "tuve",
                "base_form": "tener",
                "pos": "Verb",
                "tense_name": "Pretérito Indefinido (Preterite)",
                "usage_context": "States a completed action or fact in the past with a clear endpoint.",
                "example": "Ayer tuve una reunión importante. (Yesterday I had an important meeting.)"
            }
        ],
        "vocabulary": [
            {"word": "aunque", "base_form": "aunque", "pos": "Conjunction", "meaning": "although, even though"},
            {"word": "querido", "base_form": "querer", "pos": "Verb (Participle)", "meaning": "wanted, loved"},
            {"word": "decir", "base_form": "decir", "pos": "Verb (Infinitive)", "meaning": "to say, to tell"},
            {"word": "antes", "base_form": "antes", "pos": "Adverb", "meaning": "before, earlier"},
            {"word": "oportunidad", "base_form": "oportunidad", "pos": "Noun (Feminine)", "meaning": "opportunity, chance"}
        ]
    }

# ==========================================
# 3. ฟังก์ชันหลักสำหรับวิเคราะห์ประโยค (เรียกใช้จากหน้าเว็บ)
# ==========================================
def decode_spanish_sentence(sentence: str, api_key: str = "", client=None) -> dict:
    """
    วิเคราะห์ประโยคภาษาสเปน:
    - ถ้ามี api_key (หรือ client) จะเรียกใช้ Gemini API (gemini-3.5-flash-lite)
    - ถ้าไม่มี api_key จะคืนค่าข้อมูลจำลอง (Mock Data) เพื่อทดสอบระบบ
    """
    if client is None and (not api_key or api_key.strip() == ""):
        return get_mock_analysis(sentence)

    from google import genai
    from google.genai import types

    if client is None:
        client = genai.Client(api_key=api_key.strip())
    prompt = f"""
    You are an expert Spanish linguistics and grammar tutor. Analyze the following Spanish sentence in English (keeping Spanish grammar terms where helpful, e.g., Subordinada concesiva, Oración principal, Indicativo, Subjuntivo):
    Sentence: "{sentence.strip()}"

    Instructions:
    1. Provide a natural English translation.
    2. Break down the sentence into clauses/syntax chunks (`syntax_chunks`). For each chunk:
       - `phrase`: the exact Spanish clause/phrase.
       - `syntax_role`: the clause type (e.g., "Subordinada concesiva", "Oración principal", "Subordinada sustantiva").
       - `rules`: list the key grammar/syntax patterns inside that clause (e.g., "Aunque + Indicativo = hecho real", "Aunque + Subj. = hipótesis", "poder + V.inf") and include a clear Spanish `example` sentence (with English translation in parentheses) for EACH rule.
    3. For `tense_usages`, extract the verbs in the sentence with:
       - `conjugated_verb`: the verb form as it appears in the sentence
       - `base_form`: infinitive form (V.inf)
       - `pos`: Part of Speech (e.g., "Verb", "Verb (Compound)", "Verb (Infinitive)")
       - `tense_name`: exact Spanish/English tense name
       - `usage_context`: brief explanation of how it is used in context
       - `example`: a Spanish example sentence using this tense/structure (with English translation in parentheses)
    4. Extract key vocabulary words with their base form, part of speech, and English meaning.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=FullSentenceAnalysis,
            temperature=0.2,
        ),
    )
    return json.loads(response.text)
