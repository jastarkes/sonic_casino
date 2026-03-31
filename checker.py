import os
import logging
import httpx

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


async def check_answer(team_answer: str, correct_answer: str) -> str:
    if not GROQ_API_KEY:
        return _simple_check(team_answer, correct_answer)

    prompt = (
        f"Правильный ответ: '{correct_answer}' (формат: исполнитель - название песни).\n"
        f"Ответ команды: '{team_answer}'.\n\n"
        "Шаг 1: совпадает ли исполнитель? (допускаются опечатки и транслитерация): ДА или НЕТ.\n"
        "Шаг 2: совпадает ли название песни? (допускаются опечатки и транслитерация): ДА или НЕТ.\n\n"
        "Если оба ДА — WIN.\n"
        "Если одно ДА и одно НЕТ — PARTIAL.\n"
        "Если оба НЕТ — LOSE.\n\n"
        "Пример: правильный ответ 'ABBA - Dancing Queen', ответ команды 'абба - виннер тэйкс ит олл'.\n"
        "Шаг 1: исполнитель ABBA = абба — ДА.\n"
        "Шаг 2: Dancing Queen = виннер тэйкс ит олл — НЕТ.\n"
        "Результат: PARTIAL.\n\n"
        "Теперь оцени исходный ответ. Напиши только итоговое слово: WIN, PARTIAL или LOSE."
    )
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                GROQ_URL,
                headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 10,
                    "temperature": 0,
                },
            )
            resp.raise_for_status()
            verdict = resp.json()["choices"][0]["message"]["content"].strip().upper()
            if "WIN" in verdict:
                return "win"
            if "PARTIAL" in verdict:
                return "partial"
            return "lose"
    except Exception as e:
        logging.warning(f"Groq недоступен ({e}), используется простая проверка")
        return _simple_check(team_answer, correct_answer)


def _simple_check(team_answer: str, correct_answer: str) -> str:
    from rapidfuzz import fuzz
    normalize = lambda s: s.lower().replace("-", " ").replace("  ", " ").strip()
    correct_norm = normalize(correct_answer)
    answer_norm = normalize(team_answer)

    if fuzz.ratio(correct_norm, answer_norm) >= 80:
        return "win"

    correct_parts = correct_norm.split(" - ", 1)
    artist = correct_parts[0] if len(correct_parts) > 0 else ""
    song = correct_parts[1] if len(correct_parts) > 1 else ""

    if (artist and fuzz.partial_ratio(artist, answer_norm) >= 80) or \
       (song and fuzz.partial_ratio(song, answer_norm) >= 80):
        return "partial"

    return "lose"
