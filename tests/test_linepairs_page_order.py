import random

from htext.linepairs import book as B


def _book(pages=12, per_page=60):
    rnd = random.Random(7)
    words = ["".join(rnd.choice("אבגדהוזחטיכלמנסעפצקרשת") for _ in range(5)) for _ in range(pages * per_page)]
    return words, {n: words[n * per_page:(n + 1) * per_page] for n in range(pages)}


def _chain(order, by_page, words):
    return len(B.anchors([w for n in order for w in by_page[n]], words))


def test_swapped_pairs_are_put_back():
    words, by_page = _book()
    stored = [0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 11]
    # page numbers 0..11 hold the text in reading order; the scan lists them with neighbours swapped
    fixed = B.order_by_own_matches(stored, by_page, words)
    assert fixed == sorted(stored)
    assert _chain(fixed, by_page, words) > 1.2 * _chain(stored, by_page, words)


def test_ordered_pages_stay_and_a_blank_page_keeps_its_place():
    words, by_page = _book()
    by_page[5] = []
    assert B.order_by_own_matches(list(range(12)), by_page, words) == list(range(12))
