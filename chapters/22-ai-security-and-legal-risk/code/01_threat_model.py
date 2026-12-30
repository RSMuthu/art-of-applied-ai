"""What can each feature read, and what can it do? Three questions, one table."""

FEATURES = {  # the feature, and its tools: what they read, and what they can do
    "answers from the handbook": {"search_handbook": ""},
    "notes about a client": {"find_client": "private", "write_note": "changes"},
    "a summary of a mail": {"read_mail": "strangers"},
    "looks up who wrote": {"read_mail": "strangers", "find_client": "private"},
    "answers mails alone": {"read_mail": "strangers", "find_client": "private",
                            "send_mail": "sends"},
    "opens links in mails": {"read_mail": "strangers private", "open_page": "sends"}}
QUESTIONS = ("strangers", "private", "sends")


def risks(tools):
    """Which of the three does a feature have, all of its tools together?"""
    words = " ".join(tools.values()).split()
    return [q for q in QUESTIONS if q in words]


if __name__ == "__main__":
    for line in ("text from   private   a way", "strangers   data      out"):
        print(" " * 28 + line)
    for name, tools in FEATURES.items():
        found = risks(tools)
        marks = "".join(("yes" if q in found else "-").ljust(width)
                        for q, width in zip(QUESTIONS, (12, 10, 6)))
        print(f"{name:28}{marks}{'ALL THREE' if len(found) == 3 else ''}".rstrip())
