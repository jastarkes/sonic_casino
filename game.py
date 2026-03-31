import json, os

STATE_FILE = "game_state.json"


def _load():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"round": 1, "answers": {}}


def _save(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)


def get_current_round():
    return _load()["round"]


def set_current_round(n):
    s = _load(); s["round"] = n; _save(s)


def get_round_answer(round_num):
    return _load()["answers"].get(str(round_num))


def set_round_answer(round_num, answer):
    s = _load(); s["answers"][str(round_num)] = answer; _save(s)
