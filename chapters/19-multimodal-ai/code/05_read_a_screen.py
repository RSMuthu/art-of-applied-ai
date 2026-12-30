"""A colleague sends a screenshot. What does a model on our laptop read there?"""

from pages import look, screenshot

QUESTIONS = [("What is the error code? Reply with the code only.", "E-4117"),
             ("Which printer is offline? Reply with its name only.", "PR-08"),
             ("What is the number of the order? Reply with the number only.", "20931"),
             ("Since when does the order wait? Reply with the time only.", "09:42"),
             ("What is written on the button? Reply with the word only.", "Retry"),
             ("Who is logged in? Reply with the mail address only.",
              "ines.moreau@kestrel.example"),
             ("What is the name of the warehouse? If it isn't in the picture, reply "
              "with: not in the picture.", "not in the picture")]

if __name__ == "__main__":
    picture = screenshot().image
    print(look(picture, "What went wrong here, and what can I do? Answer in two "
               "sentences."), end="\n\n")
    for question, right in QUESTIONS:
        said = look(picture, question, 30)
        ok = right.lower() in said.lower()
        print(f"{'ok   ' if ok else 'WRONG'} {question.split('?')[0]}? {said}")
