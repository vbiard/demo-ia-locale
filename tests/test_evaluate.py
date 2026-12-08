"""Reading the expected values in the answers of the agent."""

from demo_ia_locale.evaluate import ITEMS_FR, MONTHS_FR, expected_found, numbers_in


def test_numbers_in_french_and_english_formats():
    assert numbers_in("80 041,50 €, soit 9 064 ventes en 2023") == [80041.5, 9064, 2023]
    assert numbers_in("8.83 on average") == [8.83]


def test_numbers_match_to_the_cent():
    assert expected_found("Le panier moyen est de 8,83.", 8.83, {})
    assert not expected_found("Le panier moyen est de 8,85.", 8.83, {})


def test_text_values_accept_french_names():
    assert expected_found("La salade rapporte le plus.", "Salad", ITEMS_FR)
    assert not expected_found("Le café rapporte le plus.", "Salad", ITEMS_FR)


def test_month_numbers_match_french_month_names():
    months = {str(i + 1): [m] for i, m in enumerate(MONTHS_FR)}
    assert expected_found("C'est en juin.", 6, months)
