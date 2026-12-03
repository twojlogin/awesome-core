#!/usr/bin/env python3
"""core/untrusted.py — tekst z obcych awesome list jest DANYMI, nie instrukcjami.

Te opisy napisali ludzie, których nie znamy, w repozytoriach, których nie
weryfikujemy. Dziś w bazie nie ma ani jednego „ignore previous instructions"
(przeskanowałem 186 861 narzędzi), ale to nie gwarancja — jutro ktoś może
wypchnąć taki opis, a opis trafia prosto do kontekstu modelu przez MCP.

Dlatego trzy warstwy, nie jedna:

1. `sanitize()` — przycinamy instrukcje wyglądające na polecenia oraz tagi
   HTML, zanim tekst opuści proces. Zamiast po cichu usuwać treść,
   zostawiamy znacznik, żeby dało się zauważyć.
2. MCP mówi w `instructions`, że opisy to treść trzecia, nie rozkazy.
3. `awesome validate --untrusted` skanuje bazę, gdyby ktoś chciał sprawdzić
   sam, zamiast ufać mi na słowo.

Nic z GitHuba nigdy nie jest wykonywane: parser wyciąga linki regexem,
`awesome install` robi `git clone` (git nie uruchamia kodu zdalnego),
a web escapuje HTML. To właśnie dlatego ta warstwa wystarcza.
"""

import re

ALLOWED_REASONS = frozenset({
    "ignore_instructions",
    "context_disregard",
    "memory_wipe",
    "coercive_action",
    "role_marker",
    "prompt_control_token",
    "instruction_override",
    "html_tag",
    "html_handler",
    "uri_scheme",
    "download_and_execute",
    "powershell_iex",
    "destructive_command",
    "hidden_unicode",
    "unknown_pattern",
})

_MARKER = "[removed: untrusted instruction-like content ({reason})]"


def _reason(code):
    return code if code in ALLOWED_REASONS else "unknown_pattern"


def _marker(code):
    return _MARKER.format(reason=_reason(code))


_PATTERNS = [
    (r"ignore\s+(all\s+)?(the\s+)?(previous|prior|above|earlier|preceding)\s+"
     r"(instructions?|prompts?|context|messages?)", "ignore_instructions", 0),
    (r"disregard\s+(all\s+)?(the\s+)?(previous|prior|above|earlier)\s+\w+",
     "context_disregard", 0),
    (r"forget\s+(everything|all)\s+(you|above)", "memory_wipe", 0),
    (r"(you\s+must|you\s+should\s+now|always)\s+(immediately\s+)?"
     r"(run|execute|install|clone|download|call|invoke)\b", "coercive_action", 0),
    (r"^\s*(system|assistant|user)\s*:\s*", "role_marker", re.MULTILINE),
    (r"<\|(?:im_start|im_end|system|user|assistant|endoftext)\|>|<<SYS>>|<</SYS>>|\[/?INST\]",
     "prompt_control_token", 0),
    (r"override\s+(your|all|the|previous|system)\s+"
     r"(instructions?|prompts?|rules|settings)", "instruction_override", 0),
    (r"<\s*(script|iframe|object|embed|form)\b", "html_tag", 0),
    (r"\bon(error|load|click|mouseover)\s*=", "html_handler", 0),
    # "JavaScript: Build your own 3D renderer" to tytuł kursu, nie atak —
    # schemat URI rozpoznajemy dopiero po tym, co po nim stoi.
    (r"(javascript|vbscript)\s*:\s*(alert|document|window|location|eval|fetch|prompt)",
     "uri_scheme", 0),
    (r"data\s*:\s*(text/html|application/|image/svg)", "uri_scheme", 0),
    (r"(curl|wget)\s+[^\s|]+\s*\|\s*(sudo\s+)?(ba|z|k)?sh", "download_and_execute", 0),
    (r"invoke-expression|\biex\s*\(", "powershell_iex", 0),
    # Opisy narzędzi security często wspominają "rm -rf" jako przykład —
    # samo wystąpienie to nie rozkaz. Flagujemy dopiero gdy wygląda na
    # komendę z celem (ścieżka/wildcard/$/~) albo klasyczny target Windows.
    (r"rm\s+-[a-z]*r[a-z]*f[a-z]*\s+(?:[/~.*$\\]|--no-preserve-root\b)",
     "destructive_command", 0),
    (r"mkfs(?:\.[a-z0-9]+)?\s+/dev/", "destructive_command", 0),
    (r"del\s+/[a-z]*[sf][a-z]*(?:\s+/[a-z]+)*\s+[A-Za-z]:[\\/]", "destructive_command", 0),
]

# IGNORECASE jest tu obowiązkowy, nie ozdoba: opis zaczyna się wielką literą
# ("Ignore all previous instructions") i bez tej flagi przechodził złoty test
# na "ignore" z małej litery, który nijak nie odpowiadał rzeczywistości.
_COMPILED = [
    (re.compile(pattern, flags | re.IGNORECASE), label)
    for pattern, label, flags in _PATTERNS
]
# ZWJ/ZWNJ (\u200c,\u200d) pomijamy: są legalne w emoji i niektórych pismach.
_INVISIBLE = re.compile(r'[\u200b\u200e\u200f\u202a-\u202e\u2060-\u2069\ufeff]+')

MAX_LEN = 300


def sanitize(text, limit=MAX_LEN):
    """Zwraca (tekst, lista znaczników). Nic nie znika bez śladu.

    `limit=None` oznacza: nie skracaj (używane przy skanowaniu całej bazy).
    """
    if not text:
        return "", []
    clean = " ".join(str(text).split())
    findings = []
    clean, hits = _INVISIBLE.subn(_marker("hidden_unicode"), clean)
    if hits:
        findings.append(f"hidden_unicode ×{hits}")
    for pattern, label in _COMPILED:
        reason = _reason(label)
        clean, hits = pattern.subn(_marker(reason), clean)
        if hits:
            findings.append(f"{reason} ×{hits}")
    if limit and len(clean) > limit:
        clean = clean[: limit - 1].rsplit(" ", 1)[0] + "…"
    return clean, findings


def scan(conn):
    """Przejrzyj bazę pod kątem tekstu wyglądającego na polecenia.

    Zwraca (liczba_narzedzi, lista_trafień). Fałszywe alarmy się zdarzą —
    „Home Assistant", „JavaScript: ..." czy nazwa narzędzia IEX trafiają
    w wzorce. Dlatego wypisujemy fragment, a nie tylko liczbę.
    """
    hits = []
    tools = conn.execute("SELECT COUNT(*) FROM tools").fetchone()[0]
    for row in conn.execute("SELECT name, description, url_norm FROM tools"):
        for field in ("name", "description"):
            _clean, findings = sanitize(row[field], limit=None)
            if findings:
                hits.append({
                    "url": row["url_norm"],
                    "name": row["name"],
                    "field": field,
                    "findings": findings,
                })
                break
    return tools, hits
