"""What's inside a PDF? Not a table: a list of texts, each with a place on the page."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from handbook import ask  # noqa: E402

COLUMNS = [["Country", "Germany", "France", "Spain", "Norway", "Poland", "Ireland"],
           ["Breakfast", "9", "", "8", "14", "7", ""],  # not every country has one
           ["Lunch", "28", "32", "27", "48", "22", "38"],
           ["Hotel", "120", "140", "", "170", "90", "160"]]


def write_pdf(columns):
    """A real page, written column by column, as many programs do."""
    draw = "".join(f"BT /F1 12 Tf {80 + 110 * x} {700 - 24 * y} Td ({cell}) Tj ET\n"
                   for x, column in enumerate(columns) for y, cell in enumerate(column)
                   if cell)  # an empty cell leaves nothing behind
    objects = ["<< /Type /Catalog /Pages 2 0 R >>",
               "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
               "/Resources << /Font << /F1 5 0 R >> >> >>",
               f"<< /Length {len(draw)} >>\nstream\n{draw}endstream",
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    pdf, starts = "%PDF-1.4\n", []
    for n, body in enumerate(objects, 1):
        starts.append(len(pdf))
        pdf += f"{n} 0 obj\n{body}\nendobj\n"
    table = "".join(f"{s:010} 00000 n \n" for s in starts)
    return (f"{pdf}xref\n0 6\n0000000000 65535 f \n{table}trailer\n"
            f"<< /Size 6 /Root 1 0 R >>\nstartxref\n{len(pdf)}\n%%EOF\n").encode()


def pieces(pdf):
    """x, y and the text, in the order of the file."""
    found = re.findall(rb"(\d+) (\d+) Td \((.*?)\) Tj", pdf)
    return [(int(x), int(y), text.decode()) for x, y, text in found]


def rows(pdf):
    """The same pieces, put back into lines by their place on the page."""
    lines = {}
    for x, y, text in pieces(pdf):
        lines.setdefault(y, {})[x] = text
    head = sorted(lines[max(lines)])  # the first line says where the columns are
    return "\n".join("| " + " | ".join(lines[y].get(x, "-") for x in head) + " |"
                     for y in sorted(lines, reverse=True))


if __name__ == "__main__":
    pdf = write_pdf(COLUMNS)
    naive = " ".join(text for _, _, text in pieces(pdf))
    print(f"in the order of the file:\n{naive}\n\nby place on the page:\n{rows(pdf)}\n")
    for name, text in (("file order", naive), ("rows", rows(pdf))):
        good = asked = 0
        for i, country in enumerate(COLUMNS[0][1:], 1):
            for what, *cells in COLUMNS[1:]:
                if right := cells[i - 1]:
                    reply = ask(f"Travel allowances in euros\n{text}\n\n{what} in "
                                f"{country}? Reply with the number only.", words=10)
                    good, asked = good + (reply.strip(" .") == right), asked + 1
        print(f"{name:11} {good} of {asked} right")
