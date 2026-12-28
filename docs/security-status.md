# Security status (awesome-core)

Data: 2026-12-28 (lokalna sesja robocza)

## Naprawione (w kodzie, z testami)
- Path traversal nazw README: wspólny `core/readmes.py` (`safe_readme_stem`, `safe_readme_path`), podpięty w `core/fetcher.py`, `core/builder.py`, `cli/commands.py` (`cmd_fetch`), `web/app.py`.
- SSRF w walidatorze (`core/validator.py`): blokada hostów localhost/private/link-local/metadata/reserved/unspecified przed requestem; ręczne follow redirectów (max 5) z walidacją każdego `Location` (bez `curl -L`); sprawdzanie DNS (`getaddrinfo`) czy domena nie resolves do prywatnego IP; odrzucenie schematu innego niż http/https.
- Log walidatora (`data/validate_nongithub.jsonl`): redakcja query/fragment w `url` i `url_norm` (`_safe_log_url`), prosta rotacja przy >10MB.
- `core/curator.py`: odrzuca schemat inny niż http/https przy install.
- Test: `tests/smoke_test.py` naprawiony logicznie (Flask w bieżącym Pythonie albo w projekcie `.venv`), bez usuwania testu.

## Testy
- Ostatni pełny przebieg: `156 passed, 2 skipped`.

## Otwarte / pominięte na teraz (świadomie)
1. **DNS rebinding (częściowo domknięte)** — jest resolve+sprawdzenie IP po DNS; jeśli DNS lookup failuje (`OSError`), walidator nie blokuje (fail-open), żeby nie wycinać legalnych hostów przy chwilowym DNS. Pełne domknięcie wymagałoby polityki fail-closed + timeoutu.
2. **`web/app.py` `/add`** — częściowo domknięte: pobiera README bezpiecznie (`safe_readme_path`, stały host `raw.githubusercontent.com`, brak `-L` do niekontrolowanych hostów). Nadal wymaga decyzji UX (komunikaty/flow).
3. **Szerokie `except Exception`** — wiele miejsc; poprawiać punktowo, żeby nie zmienić zachowania.
4. **Walidacja hosta w innych miejscach curl** — `cmd_fetch`/inne ścieżki używają curl do stałych hostów lub po walidacji nazwy; mniejsze ryzyko niż walidator, ale warto ujednolicić.
5. **Niezatwierdzone zmiany** — w working tree jest mieszanka fixów, splitu CLI, docs i poprawek testów; wymaga decyzji co commitować.

## Zasady
- Nie usuwać testów.
- Nie wklejać sekretów/tokenów/adresów do logów/commitów/czatu; tylko maskowanie i liczby.
- Nie wysyłać zgłoszeń automatycznie.
