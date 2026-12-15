from outfall.gift import esc, question_gift


def test_escaping():
    assert esc("a=b {c}: #1 ~x") == "a\\=b \\{c\\}\\: \\#1 \\~x"


def test_multiple_choice_weights():
    q = {"id": "q", "type": "multiple", "prompt": "P", "choices": ["A", "B", "C", "D"], "answer": [0, 2],
         "explanation": "E", "citation": {"text": "Src"}}
    g = question_gift("m", q)
    assert g.count("~%50%") == 2 and g.count("~%-50%") == 2


def test_true_false():
    q = {"id": "q", "type": "true_false", "prompt": "P", "choices": ["True", "False"], "answer": [1],
         "explanation": "E", "citation": {"text": "Src"}}
    assert "{F#" in question_gift("m", q)
