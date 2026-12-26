"""
Search for contests by what people remember of them: a province, a grade, a year, a word of the topic. The contest list
and FMath Code both use it.

Neither accents nor spaces matter: "Quảng Nam", "quang nam" and "quangnam" find the same contests.
"""

import re
from functools import lru_cache
from itertools import accumulate

from django.utils import timezone
from unidecode import unidecode

# Said of every exam, so these words are left out of the contests and of the search. "nam" (năm) and "tinh" (tỉnh) stay
# where they are part of a name: Quảng Nam, Hà Nam, Nam Định, Hà Tĩnh.
NOISE = re.compile(
    r"\b(?:de|ky|ki|cuoc|contest|chon|mon|thi(?! thu\b)|tin(?! hoc tre)(?: hoc)?|cap(?! \d)|tp|thanh pho|(?<!ha )tinh"
    r"|(?<!quang )(?<!ha )nam(?: hoc(?! sinh)|(?= \d)))\b"
)
# The "hai" in "ngày thứ hai" is not Hải Phòng
ORDINAL = re.compile(r"\bthu (?=(?:nhat|hai|ba)\b)")
# "lớp 9" is one word, or the 9 could come from anywhere
COUNTED = re.compile(r"\b(lop|khoi|cap|vong|dot|bang) (\d+|[a-d])\b")
PARTS = re.compile(r"[a-z]+|\d+")
GRADES = re.compile(r"\b(?:hsg|lop) ?(\d+(?: (?:va )?\d+)*)")
SCHOOLS = {str(grade): ("thcs", "cap2") if grade < 10 else ("thpt", "cap3") for grade in range(6, 13)}
# 23 is short for 2023, but 12 is the grade and not 2012
YEAR = re.compile(r"20(?!1[0-2])\d\d")
# "2022-2023" is one word, whether it comes as 2022-23 or as 22-23
SCHOOL_YEAR = re.compile(r"\b(?:20(\d\d) (?:20)?(\d\d)|((?!1[0-2])\d\d) (\d\d))\b")
OTHER_NAMES = {
    "hcm": "tphcm ho chi minh sai gon",
    "hue": "thua thien hue",
    "daklak": "dac lac",
    "daknong": "dac nong",
    "doituyen": "tst",
}
LONGEST_SEARCH = 100


def join_school_year(match):
    first, second = filter(None, match.groups())
    return f"20{first}20{second}" if int(second) == int(first) + 1 else match[0]


def clean(text):
    text = re.sub(r"[^a-z0-9]+", " ", unidecode(text).lower())
    text = " ".join(NOISE.sub(" ", ORDINAL.sub("thu", text)).split())
    return SCHOOL_YEAR.sub(join_school_year, text)


def phrases(text):
    """The parts of a text, also written together: "ha noi" gives ha, noi and hanoi."""
    parts = PARTS.findall(text)
    return {"".join(parts[i : i + size]) for size in range(1, 5) for i in range(len(parts) + 1 - size)}


@lru_cache(maxsize=2048)
def contest_terms(key, name, topic, year):
    """The words that find this contest, and the two years of its school year."""
    name, topic = clean(name), clean(topic)
    terms = {str(year), *accumulate(PARTS.findall(key)), *phrases(name), *phrases(topic)}
    for numbers in GRADES.findall(f"{key} {name} {topic}"):
        for grade in SCHOOLS.keys() & set(numbers.split()):
            terms.update((grade, f"lop{grade}", f"khoi{grade}", *SCHOOLS[grade]))
            if "hsg" in terms:
                terms.add(f"hsg{grade}")
    for known, others in OTHER_NAMES.items():
        if known in terms:
            terms |= phrases(others)
    school_years = {year for term in terms if re.fullmatch(r"20\d\d20\d\d", term) for year in (term[:4], term[4:])}
    # "HSG12 Bình Phước 21" is of 2021
    terms |= school_years & {f"20{word}" for word in name.split()}
    for years in (terms, school_years):
        years.update([term[2:] for term in years if YEAR.fullmatch(term)])
    return frozenset(terms), frozenset(terms | school_years)


def search_words(text):
    """What to look for: "Đề thi HSG lớp 9 Quảng Nam năm 2023" is hsg, lop9, quang, nam and 2023."""
    return COUNTED.sub(r"\1\2", clean(text[:LONGEST_SEARCH])).split()


def search_contests(queryset, text):
    """
    The contests that have every word of the search. Only whole words count, so that "hà" is not Hải Phòng, and 2023 is
    the year of the exam. If there are none, 2023 may be half of a school year, and at last the last word may be
    unfinished: "quảng nga".
    """
    words = search_words(text)
    if not words:
        return queryset
    contests = {}
    for row in queryset.values(
        "id", "key", "name", "topic", "start_time", "is_public_contest", "is_private", "is_organization_private"
    ):
        # Everyone sees such a contest, but its topic is only for those who may join
        closed = row["is_public_contest"] and (row["is_private"] or row["is_organization_private"])
        year = timezone.localtime(row["start_time"]).year
        contests[row["id"]] = contest_terms(row["key"], row["name"], "" if closed else row["topic"], year)
    *whole, last = words
    for matches in (
        lambda terms, more: terms.issuperset(words),
        lambda terms, more: more.issuperset(words),
        lambda terms, more: more.issuperset(whole) and any(term.startswith(last) for term in more),
    ):
        found = [pk for pk, terms in contests.items() if matches(*terms)]
        if found:
            break
    return queryset.filter(id__in=found)
