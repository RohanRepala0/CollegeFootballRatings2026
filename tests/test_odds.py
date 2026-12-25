"""De-vig methods, the moneyline-vs-own-spread guard, and the dashboard's data injection."""

import json
import re

import numpy as np
import pandas as pd
import pytest

from cfbmodel import dashboard, odds


@pytest.mark.parametrize("method", odds.METHODS)
def test_every_method_is_fair_and_symmetric(method):
    p_home = odds.devig(-200, 170, method)
    p_away = odds.devig(170, -200, method)
    assert p_home + p_away == pytest.approx(1.0, abs=1e-6)
    assert odds.devig(-110, -110, method) == pytest.approx(0.5)
    assert 0.6 < p_home < 0.7


def test_additive_equals_shin_for_two_way_and_leans_on_the_underdog():
    assert odds.devig(-900, 600, "additive") == pytest.approx(odds.devig(-900, 600, "shin"), abs=1e-6)
    assert odds.devig(-900, 600, "additive") > odds.devig(-900, 600, "multiplicative")


def test_combine_in_log_odds():
    p = pd.Series([0.2, 0.8])
    assert odds.combine(p, "logit_mean") == pytest.approx(0.5)
    assert odds.combine(pd.Series([0.9, 0.99]), "logit_mean") > odds.combine(pd.Series([0.9, 0.99]), "median") - 1e-9


def test_own_spread_gap_flags_a_stale_moneyline():
    assert abs(odds.own_spread_gap(-280, 230, -7.5)) < 1.5          # a 7.5-point favorite near -280 is consistent
    assert odds.own_spread_gap(-142, 122, 8.0) > odds.MAX_GAP          # an 8-point underdog priced as the favorite
    assert np.isnan(odds.own_spread_gap(-142, 122, None))


def test_dashboard_write_injects_escaped_json(tmp_path):
    path = dashboard.write({"title": "a </script> b", "n": 1}, tmp_path / "d.html")
    html = path.read_text()
    assert "/*__DATA__*/null" not in html and "</script> b" not in html
    blob = re.search(r"const D = (\{.*?\});\n", html, re.S).group(1)
    assert json.loads(blob.replace("<\\/", "</"))["title"] == "a </script> b"
