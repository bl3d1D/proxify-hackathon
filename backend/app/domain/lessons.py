"""Ten lessons for one skill, from the basics to a beginner level.

The text is built from the skill name and, when the catalog has one, the
parent skill. Each lesson ends with two or three questions whose right answer
is a sentence from that lesson. The client never receives the answer index.
"""

from dataclasses import dataclass

LESSON_COUNT = 10


@dataclass(frozen=True, slots=True)
class LessonQuestion:
    prompt: str
    choices: list[str]
    answer: int


QuestionDraft = tuple[str, str, list[str]]
LessonDraft = tuple[str, list[str], list[QuestionDraft]]


@dataclass(frozen=True, slots=True)
class Lesson:
    number: int
    title: str
    paragraphs: list[str]
    questions: list[LessonQuestion]


def build_lessons(skill: str, foundation: str | None) -> list[Lesson]:
    raw = [
        _basics(skill),
        _words(skill),
        _piece(skill),
        _task(skill),
        _example(skill),
        _mistakes(skill, foundation),
        _ground(skill, foundation),
        _check(skill),
        _exercise(skill),
        _beginner(skill, foundation),
    ]
    return [
        Lesson(index + 1, title, paragraphs, _questions(index + 1, questions))
        for index, (title, paragraphs, questions) in enumerate(raw)
    ]


def _questions(number: int, pairs: list[QuestionDraft]) -> list[LessonQuestion]:
    built: list[LessonQuestion] = []
    for offset, (prompt, correct, wrong) in enumerate(pairs):
        slot = (number + offset) % (len(wrong) + 1)
        choices = list(wrong)
        choices.insert(slot, correct)
        built.append(LessonQuestion(prompt, choices, slot))
    return built


def _basics(skill: str) -> LessonDraft:
    say = f"Say what {skill} is for"
    practice = f"Treat {skill} as a skill you practice on purpose"
    return (
        f"The basics of {skill}",
        [
            f"The basics of {skill} start with one job: {say}.",
            f"{practice}. You are not here to ship a finished product today.",
        ],
        [
            (f"What does this lesson ask you to do with {skill}?", say, [
                "Ship a finished product today",
                "Skip ahead to the next skill on the path",
            ]),
            (f"How should you treat {skill}?", practice, [
                "As a finished product to ship today",
                "As a skill you can skip",
            ]),
        ],
    )


def _words(skill: str) -> LessonDraft:
    few = f"Learn a few words for {skill}, not every word"
    next_word = "A word you cannot explain is the next word to learn"
    return (
        f"Words for the basics of {skill}",
        [
            f"{few}. A word names one idea, and that is enough for now.",
            f"{next_word}. Leave the rest until you meet them.",
        ],
        [
            (f"How many {skill} words does this lesson ask for?", few, [
                "Every word a reference lists",
                "No words until the last lesson",
            ]),
            ("What do you do with a word you cannot explain?", next_word, [
                "Ignore it and copy a large sample",
                "Wait until the path is finished",
            ]),
        ],
    )


def _piece(skill: str) -> LessonDraft:
    smallest = "One thing you can point at and name"
    after = "Join pieces only after you can practice one on its own"
    return (
        f"One small piece of {skill}",
        [
            f"The smallest piece of {skill} is this: {smallest}.",
            f"{after}. A heap of unnamed pieces is not progress.",
        ],
        [
            (f"What is the smallest piece of {skill}?", smallest, [
                "A pile of pieces you cannot name",
                "The whole skill in one sitting",
            ]),
            ("When do you join pieces together?", after, [
                "Before you can name a single piece",
                "Only after the goal is finished",
            ]),
        ],
    )


def _task(skill: str) -> LessonDraft:
    aim = "A task starts with a small aim written in one sentence"
    first = "Then do the first piece that serves that aim"
    not_product = "The aim is not a finished product"
    return (
        f"Starting a small {skill} task",
        [
            f"{aim}. {not_product}.",
            f"{first}. Stop when that piece is done.",
        ],
        [
            (f"How does a {skill} task start?", aim, [
                "With a finished product",
                "With every piece at once",
            ]),
            ("What do you do after the aim?", first, [
                "Collect pieces you cannot name",
                "Ship the finished product",
            ]),
            ("What is the aim not?", not_product, [
                "The aim is not a single sentence",
                "The aim is not allowed to be small",
            ]),
        ],
    )


def _example(skill: str) -> LessonDraft:
    short = "Short enough to read in one sitting"
    job = f"It shows one piece of {skill} doing one job"
    own = "Say in your own words what the example did"
    return (
        f"A first {skill} example",
        [
            f"A first example is this long: {short}. {job}.",
            f"After you read it, do this: {own}.",
        ],
        [
            ("How long is a first example?", short, [
                "Long enough to need a whole day",
                "Too large to read in one sitting",
            ]),
            (f"What does the example show about {skill}?", job, [
                "Every piece doing every job",
                "A finished product with no piece named",
            ]),
            ("What should you be able to say afterward?", own, [
                "Nothing, as long as you copied it",
                "The names of every word in the catalog",
            ]),
        ],
    )


def _mistakes(skill: str, foundation: str | None) -> LessonDraft:
    copy = "Copying a large example you cannot explain"
    explain = "Keep an example only when you can explain it"
    if foundation is None:
        third = f"Do not treat the name {skill} as the whole skill"
        third_prompt = f"What should you not treat as the whole of {skill}?"
    else:
        third = f"Do not stop at {foundation} and call it {skill}"
        third_prompt = f"What should you not do with {foundation}?"
    return (
        f"Mistakes while learning the basics of {skill}",
        [
            f"One mistake is this: {copy}.",
            f"{explain}. {third}.",
        ],
        [
            ("Which mistake does this lesson name first?", copy, [
                "Writing the aim in one sentence",
                "Naming one piece before you join them",
            ]),
            ("When may you keep an example?", explain, [
                "When it is too large to explain",
                "When you have not read it",
            ]),
            (third_prompt, third, [
                "Explain the example in your own words",
                "Practice one piece on its own",
            ]),
        ],
    )


def _ground(skill: str, foundation: str | None) -> LessonDraft:
    if foundation is None:
        own = f"{skill} starts from its own basics on this path"
        inside = f"Build the ground inside {skill}, one piece at a time"
        return (
            f"{skill} stands on its own",
            [
                f"{own}. There is no earlier skill under it here.",
                f"{inside}.",
            ],
            [
                (f"Where does {skill} start on this path?", own, [
                    "From a parent skill this path does not list",
                    "From a finished product",
                ]),
                (f"Where do you build the ground for {skill}?", inside, [
                    "In a skill this path does not include",
                    "By skipping the small pieces",
                ]),
            ],
        )
    uses = f"{skill} uses {foundation} as the ground under it"
    still = f"You still practice {skill} itself"
    return (
        f"How {skill} uses {foundation}",
        [
            f"{uses}. You reach for {foundation} when a {skill} step needs it.",
            f"{still}. Knowing {foundation} does not replace {skill}.",
        ],
        [
            (f"What does {skill} use {foundation} as?", uses, [
                f"{skill} replaces {foundation} and you can skip it",
                f"{foundation} is the finished {skill} product",
            ]),
            ("What do you still have to practice?", still, [
                f"Only {foundation}, then stop",
                "A finished product with no piece named",
            ]),
        ],
    )


def _check(skill: str) -> LessonDraft:
    working = "You can do it again without looking and say what changed"
    open_page = "Following the page while it is open means the piece is not learned yet"
    return (
        f"How you know {skill} is working",
        [
            f"A {skill} piece is working when this is true: {working}.",
            f"{open_page}.",
        ],
        [
            (f"When is a {skill} piece working?", working, [
                "When the page is open and you follow it line by line",
                "When you have copied a sample you cannot explain",
            ]),
            ("What does following the open page mean?", open_page, [
                "The piece is learned and you can move on",
                "The goal is finished",
            ]),
        ],
    )


def _exercise(skill: str) -> LessonDraft:
    parts = "One piece, one aim, and a check"
    sentence = f"The check is the sentence: I used {skill} to do that aim"
    undone = "The exercise is not done if you cannot write that sentence"
    return (
        f"A beginner {skill} exercise",
        [
            f"The exercise has these parts: {parts}.",
            f"{sentence}. {undone}.",
        ],
        [
            (f"What are the parts of a {skill} exercise?", parts, [
                "Every lesson at once",
                "A finished product and no check",
            ]),
            ("What is the check?", sentence, [
                "A copied sample you cannot explain",
                "The name of the next skill",
            ]),
            ("When is the exercise not done?", undone, [
                "When the sentence is written",
                "When one piece and one aim are named",
            ]),
        ],
    )


def _beginner(skill: str, foundation: str | None) -> LessonDraft:
    can = (
        f"A beginner in {skill} can name it, explain one piece, "
        "start from one sentence, and check the work"
    )
    not_expert = f"A beginner in {skill} is not an expert"
    ground = foundation if foundation else "the basics in this skill"
    return (
        f"Beginner {skill}",
        [
            f"{can}.",
            f"{not_expert}. Later skills build on {ground}.",
        ],
        [
            (f"What can a beginner in {skill} do?", can, [
                "Ship expert work with no check",
                "Skip the piece and the sentence",
            ]),
            (f"What is a beginner in {skill} not?", not_expert, [
                "Someone who can name the skill",
                "Someone who checks the work",
            ]),
        ],
    )
