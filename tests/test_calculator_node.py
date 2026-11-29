"""The Calculator: a and b with an operation chosen from a list, for whoever does not want to write a formula. It
works on lists as a Formula does, since it is one inside."""
import numpy as np
import pytest

from tensela.graph import Graph
from tensela.nodes import CALCULATIONS, CATALOG


@pytest.mark.parametrize("operation, expected", [
    ("add", 9.0), ("subtract", 5.0), ("multiply", 14.0), ("divide", 3.5), ("power", 49.0), ("minimum", 2.0),
    ("maximum", 7.0), ("average", 4.5), ("round to a multiple", 8.0), ("remainder", 1.0)])
def test_each_operation(operation, expected):
    g = Graph()
    g.node("Calculator", "c", a=7.0, operation=operation, b=2.0)
    assert float(g.value("c").values) == pytest.approx(expected)


def test_it_works_on_a_list_and_keeps_its_level(monkeypatch):
    from tensela import language
    monkeypatch.setattr(language, "LANGUAGE", "en")
    g = Graph()
    g.node("Series", "s", count=4.0, start=1.0, step=1.3, level="floor")
    g.node("Calculator", "c", a=g.nodes["s"], operation="round to a multiple", b=0.6)
    value = g.value("c")
    assert np.allclose(value.values, [1.2, 2.4, 3.6, 4.8]) and value.shape == "floor 4"


def test_its_list_offers_every_operation():
    assert CATALOG["Calculator"].input_("operation").options == tuple(CALCULATIONS)
