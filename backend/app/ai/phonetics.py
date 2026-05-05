"""Text → Yandex TTS uchun fonetik normalizatsiya.

Gemini odatda raqamlarni son-belgisida ("100000") va English terminlarni asl
shaklda ("IELTS") chiqaradi. Yandex SpeechKit ularni xato o'qiydi. Biz jumlalarni
Yandex'ga yuborishdan oldin → lotin O'zbekchasiga aylantiramiz:

  "100 000 so'm"      → "yuz ming so'm"
  "IELTS kursga"      → "aylts kursga"
  "Inter Nation"      → "inter neyshin"
  "Pre-Intermediate"  → "pri-intermediyt"
"""
import re

# ─── English → O'zbek fonetik ─────────────────────────────────
# Case-sensitive. Uzunlashgan so'zlarni birinchi qo'yamiz (IELTS dan oldin TOEFL gina emas)
_EN_UZ_WORD: list[tuple[str, str]] = [
    # Brand/nom
    ('Inter Nation',   'inter neyshin'),
    ('inter nation',   'inter neyshin'),
    ('Inter-Nation',   'inter neyshin'),

    # Imtihonlar / sertifikatlar
    ('IELTS',          'aylts'),
    ('ielts',          'aylts'),
    ('TOEFL',          'toufl'),
    ('toefl',          'toufl'),
    ('CEFR',           'si i ef ar'),
    ('cefr',           'si i ef ar'),
    ('SAT',            'sat'),
    ('GRE',            'ji ar i'),

    # Darajalar (CEFR) — lotin harfli
    ('A1',             'ey vun'),
    ('A2',             'ey tu'),
    ('B1',             'bi vun'),
    ('B2',             'bi tu'),
    ('C1',             'si vun'),
    ('C2',             'si tu'),

    # Level nomlari
    ('Pre-Intermediate', 'pri-intermediyt'),
    ('pre-intermediate', 'pri-intermediyt'),
    ('Upper-Intermediate', 'apper-intermediyt'),
    ('upper-intermediate', 'apper-intermediyt'),
    ('Intermediate',   'intermediyt'),
    ('intermediate',   'intermediyt'),
    ('Elementary',     'elementri'),
    ('elementary',     'elementri'),
    ('Beginner',       'biginner'),
    ('beginner',       'biginner'),
    ('Advanced',       'advansd'),
    ('advanced',       'advansd'),
    ('Starter',        'starter'),

    # Dars turlari
    ('Speaking',       'spiking'),
    ('speaking',       'spiking'),
    ('Listening',      'lisning'),
    ('listening',      'lisning'),
    ('Writing',        'rayting'),
    ('writing',        'rayting'),
    ('Reading',        'riding'),
    ('reading',        'riding'),
    ('Grammar',        'grammer'),
    ('grammar',        'grammer'),
    ('Vocabulary',     'vokebyuleri'),
    ('vocabulary',     'vokebyuleri'),

    # Umumiy
    ('OK',             'okey'),
    ('ok',             'okey'),
    ('IND',            'individual'),

    # Darslar / ta'lim
    ('Level',          'levl'),
    ('level',          'levl'),
    ('School',         'skul'),
    ('school',         'skul'),
    ('Class',          'klass'),
    ('class',          'klass'),
    ('Teacher',        'tiycher'),
    ('teacher',        'tiycher'),
    ('Homework',       'homvork'),
    ('homework',       'homvork'),
    ('online',         'onlayn'),
    ('Online',         'onlayn'),
    ('offline',        'oflayn'),
    ('Offline',        'oflayn'),
    ('test',           'test'),
    ('Test',           'test'),
    ('center',         'sentr'),
    ('Center',         'sentr'),
]


# ─── Raqamlar → so'z ──────────────────────────────────────────
_DIGIT_UZ = {
    0: 'nol',  1: 'bir',  2: 'ikki',  3: 'uch',  4: "to'rt",
    5: 'besh', 6: 'olti', 7: 'yetti', 8: 'sakkiz', 9: "to'qqiz",
}
_TENS_UZ = {
    10: "o'n", 20: 'yigirma', 30: "o'ttiz", 40: 'qirq',
    50: 'ellik', 60: 'oltmish', 70: 'yetmish', 80: 'sakson', 90: "to'qson",
}


def _n_under_100(n: int) -> str:
    if n == 0:
        return ''
    if n < 10:
        return _DIGIT_UZ[n]
    if n in _TENS_UZ:
        return _TENS_UZ[n]
    tens = (n // 10) * 10
    ones = n % 10
    return f'{_TENS_UZ[tens]} {_DIGIT_UZ[ones]}'


def _n_under_1000(n: int) -> str:
    if n == 0:
        return ''
    if n < 100:
        return _n_under_100(n)
    hundreds = n // 100
    rest = n % 100
    head = 'yuz' if hundreds == 1 else f'{_DIGIT_UZ[hundreds]} yuz'
    if rest == 0:
        return head
    return f'{head} {_n_under_100(rest)}'


def number_to_uzbek(n: int) -> str:
    if n == 0:
        return 'nol'
    if n < 0:
        return f'minus {number_to_uzbek(-n)}'
    parts: list[str] = []
    # Milliardlar
    if n >= 1_000_000_000:
        b = n // 1_000_000_000
        parts.append(f'{_n_under_1000(b)} milliard' if b != 1 else 'bir milliard')
        n %= 1_000_000_000
    # Millionlar
    if n >= 1_000_000:
        m = n // 1_000_000
        parts.append(f'{_n_under_1000(m)} million' if m != 1 else 'bir million')
        n %= 1_000_000
    # Minglar
    if n >= 1_000:
        t = n // 1_000
        parts.append(f'{_n_under_1000(t)} ming' if t != 1 else 'ming')
        n %= 1_000
    # Yuz va ostidagilar
    if n > 0:
        parts.append(_n_under_1000(n))
    return ' '.join(p for p in parts if p).strip()


# Raqam naqshlari (bo'shliq/ no-break space bilan guruhlangan raqam ham)
# "1 650 000" → 1650000 → "bir million olti yuz ellik ming"
_NUM_GROUPED = re.compile(r'(?<!\d)(\d{1,3}(?:[  ]\d{3})+)(?!\d)')
_NUM_PLAIN   = re.compile(r'(?<!\d)(\d+)(?!\d)')


def _replace_num(match: re.Match) -> str:
    s = match.group(1).replace(' ', '').replace(' ', '')
    try:
        return number_to_uzbek(int(s))
    except (ValueError, KeyError):
        return match.group(0)


def normalize_for_tts(text: str) -> str:
    """Text'ni Yandex SpeechKit yaxshi o'qishi uchun O'zbek fonetikasiga moslash."""
    if not text:
        return text
    # 1) English atamalar (birinchi — ichiga raqam o'tish mumkin: 'B1')
    for en, uz in _EN_UZ_WORD:
        text = text.replace(en, uz)
    # 2) Guruhlangan raqamlar (100 000)
    text = _NUM_GROUPED.sub(_replace_num, text)
    # 3) Oddiy raqamlar (12, 2026)
    text = _NUM_PLAIN.sub(_replace_num, text)
    return text


if __name__ == '__main__':
    # Tezkor self-test
    examples = [
        "To'lov 1 650 000 so'm.",
        "IELTS kursga 12 kun kelmadi.",
        "Pre-Intermediate level, 15 ta dars qoldi.",
        "Inter Nation'da B2 imtihoni bor.",
        "2026-yil 12-oyining 3-sanasida keldi.",
    ]
    for e in examples:
        print(f'{e!r} → {normalize_for_tts(e)!r}')
