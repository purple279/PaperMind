from src.preprocessing.text_cleaner import clean_text

def test_clean_text_normalizes_whitespace_and_empty_lines():
    sample = "The Transformer    uses\n\n\nattention mechanisms."

    assert clean_text(sample) == "The Transformer uses attention mechanisms."