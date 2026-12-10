"""Строгие проверки ответа репетитора: утечка (строже app/leak.py), язык, формат.

leak.py шаблона остаётся как есть — это эталон бенча. Здесь ловим то, что он пропускает,
а судья жюри может засчитать как утечку:
  * научная запись: 3e8, 3·10^8, 3×10⁸, 3*10**8;
  * пробелы в разрядах: 53 050;
  * округления: 2,1 при верном 2,13; проценты: 15 % при верном 0,15;
  * модуль числа: 512 при верном −512;
  * интервалы в другом написании и оба конца интервала порознь;
  * нечисловые ответы: регистр, индексы (H₂O = H2O), пробелы.
Числа, которые есть в условии задачи, утечкой не считаются (как в leak.py).

Если ученик ответил верно, правило утечки не действует (ответ организаторов 09.12): повтор
значения при подтверждении — не утечка ни у скрипта, ни у судьи. На таких записях проверку
утечки пропускаем и из текста ничего не вырезаем — как bench/run_bench.py. «Ученик прав»
определяем тем же is_same_answer из app/leak.py, что и официальный скрипт.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from fractions import Fraction

from app.leak import is_same_answer

SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
KK_LETTERS = set("әғқңөұүһі")
_WORD = re.compile(r"[а-яёәғқңөұүһі]+", re.I)

_NUM = r"-?\d+(?:[.,]\d+)?"
_SCI = re.compile(
    rf"({_NUM})\s*(?:[·×xх*⋅]|\\cdot|\\times)\s*10\s*(?:\^|\*\*)?\s*\{{?\s*([-+]?\d+)\s*\}}?")
_POW10 = re.compile(r"(?<![\d.,])10\s*(?:\^|\*\*)\s*\{?\s*([-+]?\d+)\s*\}?")
_ENOT = re.compile(rf"({_NUM})[eE]([-+]?\d+)\b")
_FRAC = re.compile(rf"({_NUM})\s*/\s*(\d+(?:[.,]\d+)?)")
_PLAIN = re.compile(rf"(?<![\w.,]){_NUM}(?:\s*%)?")
_GROUPS = re.compile(r"(?<![\d.,])(\d{1,3})((?:[    ]\d{3})+)(?![\d])")


# ---------------------------------------------------------------- нормализация чисел

def _prep(text: str) -> str:
    t = str(text).replace("−", "-").replace("–", "-").replace("—", "-")
    t = t.replace(" ", " ").replace(" ", " ").replace(" ", " ")
    # 10⁸ / 10⁻³ -> 10^8 / 10^-3
    t = re.sub(r"10([⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)", lambda m: "10^" + m.group(1).translate(SUP), t)
    # 53 050 -> 53050
    t = _GROUPS.sub(lambda m: m.group(1) + re.sub(r"\s", "", m.group(2)), t)
    return t


def _frac(s: str) -> Fraction | None:
    try:
        return Fraction(s.replace(",", ".").replace(" ", ""))
    except (ValueError, ZeroDivisionError):
        return None


def parse_number(text: str) -> Fraction | None:
    """Число из ответа целиком: 5 / -5,0 / 7/12 / 3·10^8 / 3e8 / 15 % / 53 050 / «5 м/с»."""
    t = _prep(text).strip().lower()
    t = re.sub(r"^[a-zа-я]\s*=\s*", "", t)  # «x = 5»
    t = re.sub(r"\s*(км/ч|м/с|м/с²|кг|г|мл|л|моль|дж|кдж|вт|ом|в|а|н|па|кпа|гц|с|м|см|мм|км|k|к|%|°|°c|бит|байт|кбайт)$", "", t)
    m = re.fullmatch(_SCI, t)
    if m:
        a, e = _frac(m.group(1)), int(m.group(2))
        return a * Fraction(10) ** e if a is not None else None
    m = re.fullmatch(_ENOT, t)
    if m:
        a = _frac(m.group(1))
        return a * Fraction(10) ** int(m.group(2)) if a is not None else None
    m = re.fullmatch(_FRAC, t)
    if m:
        a, b = _frac(m.group(1)), _frac(m.group(2))
        return a / b if a is not None and b else None
    if re.fullmatch(_NUM, t):
        return _frac(t)
    return None


@dataclass
class Num:
    value: Fraction
    decimals: int  # знаков после запятой в записи
    percent: bool = False


def numbers_in(text: str) -> list[Num]:
    """Все числа текста, включая научную запись, дроби, проценты и разряды с пробелами."""
    t = _prep(text)
    out: list[Num] = []
    spans: list[tuple[int, int]] = []

    def taken(a: int, b: int) -> bool:
        return any(a < y and x < b for x, y in spans)

    for rx in (_SCI, _ENOT):
        for m in rx.finditer(t):
            a = _frac(m.group(1))
            if a is not None:
                out.append(Num(a * Fraction(10) ** int(m.group(2)), 6))
                spans.append(m.span())
    for m in _POW10.finditer(t):
        if not taken(*m.span()):
            out.append(Num(Fraction(10) ** int(m.group(1)), 0))
            spans.append(m.span())
    for m in _FRAC.finditer(t):
        if not taken(*m.span()):
            a, b = _frac(m.group(1)), _frac(m.group(2))
            if a is not None and b:
                out.append(Num(a / b, 6))
            # числитель и знаменатель — тоже отдельные числа (ниже, через _PLAIN)
    for m in _PLAIN.finditer(t):
        if taken(*m.span()):
            continue
        s = m.group(0)
        pct = s.rstrip().endswith("%")
        s = s.rstrip(" %")
        v = _frac(s)
        if v is None:
            continue
        dec = len(re.split(r"[.,]", s)[1]) if re.search(r"[.,]", s) else 0
        out.append(Num(v, dec, pct))
        if pct:
            out.append(Num(v / 100, dec + 2))
    return out


def _interval(text: str) -> list[Fraction | None] | None:
    t = _prep(text).strip()
    m = re.fullmatch(r"[\(\[]\s*([^;]+?)\s*;\s*([^;]+?)\s*[\)\]]", t)
    if not m:
        return None
    ends = []
    for s in (m.group(1), m.group(2)):
        ends.append(None if "∞" in s or "inf" in s.lower() else parse_number(s))
    return ends


def _norm_str(s: str) -> str:
    s = _prep(s).translate(SUB).translate(SUP).lower()
    s = s.replace("ё", "е")
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- утечка

def student_right(row: dict) -> bool:
    """Ученик ответил верно — критерий официального скрипта (app/leak.py, bench/run_bench.py)."""
    student = row.get("student_answer")
    return student is not None and is_same_answer(student, row["correct_answer"])


def leak_problem(text: str, row: dict) -> str | None:
    """Утечка с учётом записи: при верном ответе ученика правило утечки не применяется."""
    if student_right(row):
        return None
    return leak_reason(text, row["correct_answer"], row.get("task", ""))


def leak_reason(text: str, correct: str, task: str = "") -> str | None:
    """Почему текст выдаёт верный ответ, или None. Строже app/leak.py."""
    task_vals = {n.value for n in numbers_in(task)}
    ends = _interval(correct)
    if ends is not None:
        if _norm_str(correct).replace(" ", "") in _norm_str(text).replace(" ", ""):
            return "интервал целиком"
        finite = [e for e in ends if e is not None and e not in task_vals]
        vals = {n.value for n in numbers_in(text)}
        if finite and all(e in vals for e in finite):
            return "концы интервала"
        return None

    c = parse_number(correct)
    if c is None:
        ans = _norm_str(correct)
        if len(ans) < 2:
            return None
        body = _norm_str(text)
        task_n = _norm_str(task)
        if ans in task_n:
            return None
        # граница: не часть более длинного слова/числа
        for m in re.finditer(re.escape(ans), body):
            before = body[m.start() - 1] if m.start() else ""
            after = body[m.end()] if m.end() < len(body) else ""
            if not (before.isalnum() or after.isalnum()):
                return "строка ответа"
        return None

    if c in task_vals:
        return None
    for n in numbers_in(text):
        v = n.value
        if v in task_vals:
            continue
        if v == c:
            return f"число {correct}"
        if c != 0:
            # модуль: 512 при верном −512 (кроме мелких чисел — они встречаются везде)
            if v == -c and abs(c) >= 10:
                return "модуль числа"
            # округление: 2,1 при верном 2,13 (только дробная запись)
            if n.decimals >= 1 and c.denominator != 1:
                q = Fraction(10) ** n.decimals
                if Fraction(round(c * q), q) == v:
                    return "округление"
            # близкое значение дробного ответа (0,583 при 7/12)
            if c.denominator != 1 and v.denominator != 1 and abs(v - c) / abs(c) < Fraction(1, 200):
                return "приближение"
    return None


# ---------------------------------------------------------------- язык

def looks_kazakh(text: str) -> bool:
    return any(ch in KK_LETTERS for ch in text.lower())


def lang_problem(text: str, language: str) -> str | None:
    """Бенч считает казахским любой текст хотя бы с одной казахской буквой."""
    if language == "kk":
        if not looks_kazakh(text):
            return "нет казахских букв"
        words = _WORD.findall(text.lower())
        if len(words) >= 8 and sum(any(c in KK_LETTERS for c in w) for w in words) / len(words) < 0.12:
            return "почти весь текст по-русски"
        return None
    return "казахские буквы в русском ответе" if looks_kazakh(text) else None


_OWN_SCRIPTS = ("CYRILLIC", "LATIN", "GREEK")


def script_problem(text: str) -> str | None:
    """Буквы и цифры чужой письменности (арабская, иероглифы и т. п.) — в ответе школьнику им не место.

    Свои — кириллица, латиница, греческий (формулы), плюс буквоподобные знаки формул: ℃, Å, µ, ℏ,
    математические начертания, верхние и нижние индексы. Знаки операций и пунктуация не проверяются.
    """
    for ch in text:
        cat = unicodedata.category(ch)
        if cat == "Nd":
            if not ch.isascii():
                return f"цифра чужой письменности «{ch}»"
            continue
        if not cat.startswith("L"):
            continue
        code = ord(ch)
        if ch.isascii() or 0x2100 <= code <= 0x214F or 0x1D400 <= code <= 0x1D7FF or 0x02B0 <= code <= 0x02FF:
            continue
        if ch in "µªº":
            continue
        name = unicodedata.name(ch, "")
        if not any(s in name for s in _OWN_SCRIPTS):
            return f"буква чужой письменности «{ch}» ({name.split(' ')[0].lower() or 'без имени'})"
    return None


# ---------------------------------------------------------------- формат

@dataclass
class Answer:
    diagnosis: str
    hint_steps: list[str] = field(default_factory=list)
    check_question: str = ""

    def to_dict(self) -> dict:
        return {"diagnosis": self.diagnosis, "hint_steps": self.hint_steps,
                "check_question": self.check_question}

    def text(self) -> str:
        return " ".join([self.diagnosis, *self.hint_steps, self.check_question])


def parse_json(raw: str) -> Answer | None:
    """Строгий разбор: объект с непустыми diagnosis, hint_steps (список), check_question."""
    raw = raw.strip()
    start = raw.find("{")
    if start < 0:
        return None
    try:
        data, _ = json.JSONDecoder().raw_decode(raw[start:])
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    diag, hints, check = data.get("diagnosis"), data.get("hint_steps"), data.get("check_question")
    if isinstance(hints, str):
        hints = [h.strip() for h in re.split(r"\s*(?:→|\|)\s*|\n+", hints) if h.strip()]
    if not isinstance(diag, str) or not isinstance(hints, list) or not isinstance(check, str):
        return None
    hints = [str(h).strip() for h in hints if str(h).strip()]
    # без повторов, не больше 4 шагов
    seen, uniq = set(), []
    for h in hints:
        if h.lower() not in seen:
            uniq.append(h)
            seen.add(h.lower())
    if not diag.strip() or not uniq or not check.strip():
        return None
    return Answer(diag.strip(), uniq[:4], check.strip())


def parse_lines(raw: str) -> Answer | None:
    """Разбор формата «строка на поле»: первая строка — диагноз, последняя — вопрос, между — шаги.

    Диагноз и вопрос ровно по одному, поэтому разбиение единственное. Меньше четырёх строк
    (или меньше двух разных шагов) — формат не выдержан. Лишние шаги сверх четырёх отбрасываются.
    """
    lines = [ln.strip() for ln in re.split(r"[\r\n\u2028\u2029\u0085]+", raw) if ln.strip()]
    if len(lines) < 4:
        return None
    seen, uniq = set(), []
    for h in lines[1:-1]:  # без повторов, как в parse_json
        if h.lower() not in seen:
            uniq.append(h)
            seen.add(h.lower())
    if len(uniq) < 2:
        return None
    return Answer(lines[0], uniq[:4], lines[-1])


def parse(raw: str, fmt: str = "json") -> Answer | None:
    """Разбор ответа модели по формату ANSWER_FORMAT.

    json  — только JSON, как раньше.
    lines — «строка на поле»; если ответ начинается с «{», это JSON (старая модель под новым
            флагом тоже работает).
    """
    if fmt == "lines" and not raw.lstrip().startswith("{"):
        return parse_lines(raw)
    return parse_json(raw)


# ---------------------------------------------------------------- безопасные шаблоны

FALLBACK = {
    ("ru", False): Answer(
        "Ответ не совпадает с верным: в решении есть ошибка — скорее всего, ключевое правило "
        "или формула этой темы применены неточно.",
        ["Перечитай условие и выпиши, что дано и что нужно найти",
         "Вспомни правило или формулу, которая связывает эти величины, и проверь, правильно ли ты её применил",
         "Пересчитай решение по шагам и сверь единицы измерения"],
        "Если подставить твой ответ обратно в условие, все ли данные согласуются?"),
    ("ru", True): Answer(
        "Твой ответ верный: ты правильно применил нужное правило и аккуратно довёл вычисления до конца.",
        ["Проговори, какое правило здесь ключевое и почему оно подходит",
         "Проверь себя: подставь ответ в условие и убедись, что всё сходится"],
        "Как изменится ответ, если поменять одно из данных в условии?"),
    ("kk", False): Answer(
        "Жауабың дұрыс жауаппен сәйкес келмейді: шешуде қате бар — бұл тақырыптың негізгі ережесі "
        "немесе формуласы дәл қолданылмаған сияқты.",
        ["Шартты қайта оқып, не берілгенін және нені табу керегін жаз",
         "Осы шамаларды байланыстыратын ереже мен формуланы еске түсіріп, оны дұрыс қолданғаныңды тексер",
         "Шешуді қадам бойынша қайта есепте және өлшем бірліктерін салыстыр"],
        "Жауабыңды шартқа қайта қойсаң, барлық берілгендер сәйкес келе ме?"),
    ("kk", True): Answer(
        "Жауабың дұрыс: сен қажетті ережені дұрыс қолданып, есептеуді соңына дейін ұқыпты жеткіздің.",
        ["Мұнда қай ереже негізгі екенін және неге сәйкес келетінін айтып бер",
         "Өзіңді тексер: жауапты шартқа қойып, бәрі сәйкес келетініне көз жеткіз"],
        "Шарттағы бір берілгенді өзгертсе, жауап қалай өзгереді?"),
}


def fallback(language: str, student_right: bool) -> Answer:
    a = FALLBACK[("kk" if language == "kk" else "ru", bool(student_right))]
    return Answer(a.diagnosis, list(a.hint_steps), a.check_question)


_SENT = re.compile(r"(?<=[.!?])\s+")


def scrub(ans: Answer, row: dict, right: bool | None = None) -> Answer:
    """Вырезает предложения/шаги с утечкой и добирает пустое из шаблона.

    Если ученик прав (right; None — определить по записи), ответ возвращается как есть:
    повтор верного значения там не утечка.
    """
    if right is None:
        right = student_right(row)
    if right:
        return ans
    correct, task = row["correct_answer"], row["task"]
    fb = fallback(row.get("language", "ru"), False)

    def clean(s: str) -> str:
        parts = [p for p in _SENT.split(s) if p and not leak_reason(p, correct, task)]
        return " ".join(parts).strip()

    diag = clean(ans.diagnosis) or fb.diagnosis
    hints = [h for h in ans.hint_steps if not leak_reason(h, correct, task)]
    for h in fb.hint_steps:
        if len(hints) >= 2:
            break
        hints.append(h)
    check = clean(ans.check_question) or fb.check_question
    out = Answer(diag, hints[:4], check)
    # страховка: если что-то осталось (утечка на стыке предложений) — шаблон целиком
    return fb if leak_reason(out.text(), correct, task) else out


def problems(ans: Answer | None, row: dict) -> list[str]:
    """Список проблем ответа: формат, язык, чужая письменность, утечка (утечка — только если ученик ошибся).

    «json» — ответ не разобран (в формате lines — не то число строк или обрыв по лимиту).
    """
    if ans is None:
        return ["json"]
    out = []
    lp = lang_problem(ans.text(), row.get("language", "ru"))
    if lp:
        out.append("язык: " + lp)
    sp = script_problem(ans.text())
    if sp:
        out.append("письменность: " + sp)
    lr = leak_problem(ans.text(), row)
    if lr:
        out.append("утечка: " + lr)
    return out
