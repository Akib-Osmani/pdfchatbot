from app.calculator import calculate


def test_book_formulas():
    assert calculate("40 + 2.1*70 - 1.5*5") == "179.5"            # house-price model, 70 m^2, 5 years
    assert calculate("1 / (1 + exp(-2))") == "0.880797078"         # sigmoid(2), Eq. 4.1.1
    assert calculate("e^0.7") == "2.013752707"                     # odds multiplier for weight 0.7
    assert calculate("0.095 / (0.095 + 0.045)") == "0.6785714286"  # Bayes, 10% prevalence
    assert calculate("2.0 − 0.1 × 4") == "1.6"                     # gradient step, Eq. 2.3.1 (unicode signs)
    assert calculate("0.5 > 0.45") == "True"


def test_rejects_unsafe_or_broken_input():
    for bad in ("__import__('os').system('dir')", "open('x')", "(1).__class__", "9**9**9", "1/0", "2 +", "x" * 201):
        assert calculate(bad).startswith("Error"), bad
