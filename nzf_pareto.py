"""Zwei Regeln ohne Gewichte: Pareto-Filter und Schwellenregel. Bewusst klein gehalten (siehe pareto-dominanz-demo, multicriteria-demo)."""

from nzf_model import TOL


def kriterien(weg) -> tuple:
    """Alle drei Kriterien: je kleiner, desto besser."""
    return (weg.geld, weg.wach_h, weg.defizit_h)


def dominiert(a, b) -> bool:
    """a ist in keinem Kriterium schlechter als b und in mindestens einem besser."""
    ka, kb = kriterien(a), kriterien(b)
    return all(x <= y + TOL for x, y in zip(ka, kb)) and any(x < y - TOL for x, y in zip(ka, kb))


def pareto_front(wege: dict) -> tuple:
    """Schlüssel der nicht dominierten Wege (Reihenfolge wie in der Eingabe)."""
    return tuple(k for k, w in wege.items() if not any(dominiert(o, w) for o in wege.values()))


def dominatoren(wege: dict, key: str) -> tuple:
    return tuple(k for k, o in wege.items() if k != key and dominiert(o, wege[key]))


def schwellenregel(wege: dict, budget: float):
    """Von allen Wegen mit Preis plus Hotel bis zum Budget den mit den wenigsten wachen Reisestunden, bei Gleichstand den billigsten.
    Schlaf kommt in der Regel nicht vor. None, wenn kein Weg im Budget liegt."""
    im_budget = [w for w in wege.values() if w.geld <= budget + TOL]
    if not im_budget:
        return None
    return min(im_budget, key=lambda w: (w.wach_h, w.geld)).key
