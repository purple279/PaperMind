import re

KNOWN_HEADINGS = {
    "abstract": "Abstract",
    "introduction": "Introduction",
    "background": "Background",
    "model architecture": "Model Architecture",
    "experiments": "Experiments",
    "results": "Results",
    "conclusion": "Conclusion",
    "acknowledgements": "Acknowledgements",
    "acknowledgments": "Acknowledgements",
    "references": "References",
    "bibliography": "References",
    "attention visualizations": "Appendix",
}


def is_heading_candidate(line: str) -> bool:

    line = line.strip()

    if not line or len(line) > 80:
        return False

    # A heading must contain alphabetic characters.
    if not re.search(r"[A-Za-z]", line):
        return False

    # Reject mathematical expressions and table-like values.
    if any(symbol in line for symbol in ["√", "=", "@", "·", "https://"]):
        return False

    # Reject lines containing digits.
    if re.search(r"\d", line):
        return False

    # Reject sentence-like lines.
    if line.endswith((".", ",", ";", ":")):
        return False

    words = line.split()

    # Headings should generally be short.
    if len(words) > 10:
        return False

    # A heading should generally begin with an uppercase letter.
    if not line[0].isupper():
        return False

    return True

def detect_heading(lines: list[str], index: int):

    current = lines[index].strip()

    # Unnumbered headings
    normalized = re.sub(r"\s+", " ", current).lower()

    if normalized in KNOWN_HEADINGS:
        return KNOWN_HEADINGS[normalized], 1, None

    # Numbered headings
    match = re.fullmatch(r"(\d+(?:\.\d+)*)\.?", current)

    if match and index + 1 < len(lines):

        next_line = lines[index + 1].strip()

        normalized_next = re.sub(
            r"\s+", " ", next_line
        ).lower()

        if (
            normalized_next in KNOWN_HEADINGS
            or is_heading_candidate(next_line)
        ):
            return next_line, 2, match.group(1)

    return None, 0, None

def detect_sections(lines: list[str], hierarchy: dict):

    results = []
    index = 0

    while index < len(lines):

        heading, consumed, number = detect_heading(
            lines, index
        )

        if heading:

            if number:

                level = number.count(".") + 1

                if level == 1:
                    hierarchy["section"] = heading
                    hierarchy["subsection"] = None
                    hierarchy["sub_subsection"] = None

                elif level == 2:
                    hierarchy["subsection"] = heading
                    hierarchy["sub_subsection"] = None

                elif level == 3:
                    hierarchy["sub_subsection"] = heading

            else:
                hierarchy["section"] = heading
                hierarchy["subsection"] = None
                hierarchy["sub_subsection"] = None

            results.append({
                "line": heading,
                "heading": heading,
                "section_number": number,
                "section": hierarchy["section"],
                "subsection": hierarchy["subsection"],
                "sub_subsection": hierarchy["sub_subsection"],
                "is_heading": True
            })

            index += consumed
            continue

        results.append({
            "line": lines[index],
            "heading": None,
            "section_number": None,
            "section": hierarchy["section"],
            "subsection": hierarchy["subsection"],
            "sub_subsection": hierarchy["sub_subsection"],
            "is_heading": False
        })

        index += 1

    return results