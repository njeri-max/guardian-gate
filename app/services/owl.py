"""Owl reads a parent's sentence and prepares a permission form. It can do nothing else.

This is practice mode: plain rules, not artificial intelligence. Nothing typed here is saved or
sent anywhere. Owl only looks and suggests; the parent presses Allow, which uses the same
endpoint and the same checks as the ordinary form. When unsure, it asks instead of guessing.
"""

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from app.services.pickups import plain

Say = Literal[
    "draft",
    "which_child",
    "which_adult",
    "which_day",
    "past_day",
    "cannot",
    "yourself",
]


@dataclass(frozen=True)
class Adult:
    id: int
    name: str
    relationship: str


@dataclass(frozen=True)
class Kid:
    id: int
    name: str
    adults: tuple[Adult, ...]


@dataclass
class Answer:
    say: Say
    child: Kid | None = None
    adult: Adult | None = None
    day: date | None = None
    children: tuple[Kid, ...] = ()
    adults: tuple[Adult, ...] = ()
    days: tuple[date, ...] = ()


FAMILY = [
    {"grandmother", "grandma", "granny", "gran", "nana", "bibi", "nyanya", "shosho", "cucu"},
    {"grandfather", "grandpa", "grandad", "granddad", "babu", "guka"},
    {"aunt", "auntie", "aunty", "shangazi"},
    {"uncle", "mjomba"},
    {"mother", "mum", "mom", "mama"},
    {"father", "dad", "daddy", "baba"},
    {"sister", "dada"},
    {"brother", "kaka"},
    {"cousin", "binamu"},
    {"nanny", "babysitter", "childminder", "yaya"},
    {"driver", "dereva"},
    {"neighbour", "neighbor", "jirani"},
    {"friend", "rafiki"},
]
WEEKDAYS = {
    word: number
    for number, words in enumerate(
        [
            "monday jumatatu",
            "tuesday jumanne",
            "wednesday jumatano",
            "thursday alhamisi",
            "friday ijumaa",
            "saturday jumamosi",
            "sunday jumapili",
        ]
    )
    for word in words.split()
}
MONTHS = {
    word: number
    for number, words in enumerate(
        [
            "january januari jan",
            "february februari feb",
            "march machi mar",
            "april aprili apr",
            "may mei",
            "june juni jun",
            "july julai jul",
            "august agosti aug",
            "september septemba sep sept",
            "october oktoba oct",
            "november novemba nov",
            "december desemba dec",
        ],
        start=1,
    )
    for word in words.split()
}
# "Grandma is NOT collecting Amina" must never become a permission.
NO = set(
    "not no never nobody dont cant cannot wont isnt arent shouldnt mustnt doesnt didnt without "
    "stop cancel block remove refuse forbid ban court except unless instead "
    "hapana si sio siyo zuia futa kataza kamwe".split()
)
# Kiswahili says "not" inside the word: hatamchukua, asimchukue, usimruhusu.
NO_INSIDE = re.compile(r"^(hata|hawata|asi|usi|wasi|msi|sita)\w{3,}$")
# Things only a person at the school may do.
ONLY_STAFF = set("release approve confirm handover override mwachilie idhinisha".split())
MYSELF = set("i ill im me myself mimi mwenyewe nitamchukua ninamchukua nitakuja".split())
KISWAHILI = re.compile(r"chuk|^(na|ya|wa|kwa|leo|kesho|tafadhali|ruhusu|naomba|ata\w+|nita\w+)$")
# Ordinary words that may follow a first name. Anything else could be a surname Owl does not know.
AFTER_A_NAME = set(
    "is will can may to and or should would could has comes collects picks collecting coming "
    "picking fetching fetches for from on at please today tomorrow tonight this next the who "
    "with in ni na au kwa leo kesho tafadhali aje".split()
)


def tokens(text: str) -> list[str]:
    text = re.sub(r"[’'`]s\b", "", plain(text))  # Amina's aunt
    return re.findall(r"[^\W_]+", re.sub(r"[’'`]", "", text))


def group(word: str) -> int | None:
    return next((index for index, words in enumerate(FAMILY) if word in words), None)


def find_children(words: list[str], kids: tuple[Kid, ...], message: str) -> tuple[Kid, ...]:
    found = [kid for kid in kids if set(tokens(kid.name)) & set(words)]
    # "Leo" is a name, and also "today" in Kiswahili.
    leos = [kid for kid in found if set(tokens(kid.name)) & set(words) == {"leo"}]
    if leos and words.count("leo") == 1 and any(KISWAHILI.search(w) for w in words if w != "leo"):
        written_as_a_name = re.search(r"\S\s+Leo\b", message)
        if len(found) > len(leos) or not written_as_a_name:
            found = [kid for kid in found if kid not in leos]
    return tuple(found)


def find_adults(words: list[str], kid: Kid) -> tuple[Adult, ...]:
    """Everyone who fits. A relationship and a name must both fit if both were given."""
    child_words = set(tokens(kid.name))
    said = [word for word in words if word not in child_words]
    groups = {group(word) for word in said} - {None}
    names = {adult: set(tokens(adult.name)) & set(said) for adult in kid.adults}
    someone_named = any(names.values())
    if not groups and not someone_named:
        return ()

    def fits(adult: Adult) -> bool:
        related = {group(word) for word in tokens(adult.relationship)}
        return groups <= related and (bool(names[adult]) or not someone_named)

    fitting = [adult for adult in kid.adults if fits(adult)]
    # "Mary Otieno" fits Mary Otieno better than it fits Mary Wanjiku.
    best = max((len(names[adult]) for adult in fitting), default=0)
    return tuple(adult for adult in fitting if len(names[adult]) == best)


def names_a_stranger(words: list[str], message: str, kid: Kid, adult: Adult) -> bool:
    """True if the parent may mean someone else, such as Mary Wanjiku and not Mary Otieno."""
    known = set(tokens(f"{kid.name} {adult.name} {adult.relationship}"))
    known |= set(WEEKDAYS) | set(MONTHS) | {"i", "ill", "im", "owl", "leo", "kesho", "today"}
    known |= {"tomorrow", "please"} | set().union(*FAMILY)
    for sentence in re.split(r"[.!?\n]+", message):
        for written in re.findall(r"[^\W\d_]+", sentence)[1:]:
            if written[0].isupper() and not written.isupper() and not set(tokens(written)) <= known:
                return True
    first_names = set(tokens(adult.name))
    for word, following in zip(words, words[1:], strict=False):
        if word in first_names and not (
            following in known | AFTER_A_NAME or following.isdigit() or KISWAHILI.search(following)
        ):
            return True
    return False


def find_days(words: list[str], message: str, today: date, leo_is_a_child: bool) -> list[date]:
    days: list[date] = []
    text = " ".join(words)
    after = "day after tomorrow" in text or "kesho kutwa" in text
    if after:
        days.append(today + timedelta(days=2))
    elif {"tomorrow", "kesho"} & set(words):
        days.append(today + timedelta(days=1))
    leos = words.count("leo") - (1 if leo_is_a_child else 0)
    if {"today", "tonight"} & set(words) or leos > 0:
        days.append(today)
    if {"yesterday", "jana"} & set(words):
        days.append(today - timedelta(days=1))
    for word in words:
        if word in WEEKDAYS:
            ahead = (WEEKDAYS[word] - today.weekday()) % 7
            days.append(today + timedelta(days=ahead))
            # Said on a Thursday, "Thursday" could be today or next week. So could "next Thursday".
            if ahead == 0 or {"next", "ijayo"} & set(words):
                days.append(today + timedelta(days=ahead + 7))
    for year, month, day in re.findall(r"\b(\d{4})-(\d\d?)-(\d\d?)\b", message):
        days += real_date(int(year), int(month), int(day))
    for index, word in enumerate(words):
        if word not in MONTHS or (word in {"may", "mar"} and not beside_a_number(words, index)):
            continue
        for near in (words[index - 1] if index else "", *words[index + 1 : index + 2]):
            if number := re.fullmatch(r"(\d\d?)(st|nd|rd|th)?", near):
                days += spoken_date(words, today, MONTHS[word], int(number[1]))
                break
    return sorted(set(days))


def beside_a_number(words: list[str], index: int) -> bool:
    return any(word[:1].isdigit() for word in words[max(0, index - 1) : index + 2])


def spoken_date(words: list[str], today: date, month: int, day: int) -> list[date]:
    """In December, "5 January" means next year. A date just gone stays in the past, so Owl asks."""
    if years := {int(word) for word in words if re.fullmatch(r"20\d\d", word)}:
        return [found for year in years for found in real_date(year, month, day)]
    this_year = real_date(today.year, month, day)
    if this_year and today - this_year[0] > timedelta(days=180):
        return real_date(today.year + 1, month, day)
    return this_year


def real_date(year: int, month: int, day: int) -> list[date]:
    try:
        return [date(year, month, day)]
    except ValueError:
        return []


def understand(
    message: str,
    kids: tuple[Kid, ...],
    today: date,
    child_id: int | None = None,
    adult_id: int | None = None,
    day: date | None = None,
) -> Answer:
    """Choices the parent has already tapped come as ids, and count only if they are on the list."""
    words = tokens(message)
    if set(words) & NO or any(NO_INSIDE.match(word) for word in words):
        return Answer("cannot")
    if set(words) & ONLY_STAFF:
        return Answer("cannot")

    named = find_children(words, kids, message)
    chosen = tuple(kid for kid in kids if kid.id == child_id) or named
    if len(chosen) != 1:
        return Answer("which_child", children=chosen or kids)
    [kid] = chosen

    adults = tuple(adult for adult in kid.adults if adult.id == adult_id)
    if not adults:
        adults = find_adults(words, kid)
        nobody_else = not any(group(word) is not None for word in words)
        if not adults and nobody_else and set(words) & MYSELF:
            return Answer("yourself", child=kid)
        if len(adults) != 1 or names_a_stranger(words, message, kid, adults[0]):
            return Answer("which_adult", child=kid, adults=kid.adults)
    [adult] = adults

    leo_is_a_child = any("leo" in tokens(each.name) for each in named)
    days = [day] if day else find_days(words, message, today, leo_is_a_child)
    if len(days) == 1 and days[0] >= today:
        return Answer("draft", child=kid, adult=adult, day=days[0])
    coming = tuple(each for each in days if each >= today)
    return Answer(
        "past_day" if days and not coming else "which_day",
        child=kid,
        adult=adult,
        days=coming or (today, today + timedelta(days=1)),
    )
