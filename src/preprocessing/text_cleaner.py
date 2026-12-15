import re

def clean_line(line: str) -> str:

    # Normalize whitespace within a line.
    line = re.sub(r"[ \t]+", " ", line).strip()

    return line


def clean_lines(lines: list[str]) -> list[str]:

    cleaned_lines = []

    for line in lines:

        line = clean_line(line)

        if line:
            cleaned_lines.append(line)

    # Repair words split by PDF line wrapping.
    repaired_lines = []

    for line in cleaned_lines:

        if repaired_lines and repaired_lines[-1].endswith("-"):

            previous = repaired_lines[-1]

            if previous[-2:-1].isalnum() and line[0].isalnum():
                repaired_lines[-1] = previous[:-1] + line
                continue

        repaired_lines.append(line)

    return repaired_lines


def clean_text(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    return " ".join(clean_lines(text.splitlines()))
