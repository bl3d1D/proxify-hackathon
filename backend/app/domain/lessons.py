# ruff: noqa: E501
"""Ten lessons for one skill, from the basics to a beginner level.

Each skill gets a 10-lesson progression with concrete syntax, data types,
control flow, pitfalls, testing, and hands-on practice. Major technologies
have tailored technical curricula; other skills receive a structured software
engineering curriculum grounded in the skill name and optional parent skill.
Each lesson ends with two or three questions whose right answer appears
verbatim in that lesson's text. The client never receives the answer index.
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


@dataclass(frozen=True, slots=True)
class _TechTrack:
    output_syntax: str
    data_types: str
    control_flow: str
    core_vocab: str
    building_block: str
    state_and_data: str
    structure: str
    pitfall: str
    pitfall_fix: str
    ecosystem: str
    testing_tool: str
    debug_habit: str
    practice_task: str
    beginner_goal: str


_TRACKS: dict[str, _TechTrack] = {
    "java": _TechTrack(
        output_syntax="Print output to the console with System.out.println(\"Hello, Java!\")",
        data_types="Declare strongly typed variables using int, double, boolean, and String",
        control_flow="Repeat work with for and while loops and branch with if/else statements",
        core_vocab="Define reusable methods with explicit parameter types and a return type",
        building_block="Group fields and behavior into classes with constructors and private state",
        state_and_data="Store dynamic collections in ArrayList<T> and key-value pairs in HashMap",
        structure="Organize classes into packages and import only the types each file needs",
        pitfall="Comparing String values with == checks object references instead of text content",
        pitfall_fix="Use .equals() for String comparison and guard against NullPointerException",
        ecosystem="Java compiles source files into bytecode that runs on the JVM across platforms",
        testing_tool="Write automated unit tests with JUnit assertions like assertEquals",
        debug_habit="Read the top application frame of a stack trace to locate the exact line",
        practice_task="Build a CLI expense tracker using ArrayList, a for loop, and clean methods",
        beginner_goal="Compile, test, and run a multi-class Java program cleanly from scratch",
    ),
    "python": _TechTrack(
        output_syntax="Print values to the terminal with print(\"Hello, Python!\") and f-strings",
        data_types="Work with core built-in types: int, float, bool, str, list, and dict",
        control_flow="Iterate over sequences with for loops, while loops, and if/elif/else blocks",
        core_vocab="Write functions with def, type hints, and clear return values",
        building_block="Use list comprehensions, dataclasses, and modules to keep code concise",
        state_and_data="Model records with dicts and dataclasses and iterate cleanly with .items()",
        structure="Isolate dependencies in a virtualenv and split code into small importable modules",
        pitfall="Using a mutable list or dict as a default function argument shares state across calls",
        pitfall_fix="Default to None and create a fresh list or dict inside the function body",
        ecosystem="Python runs interpreted scripts and powers APIs, automation, and data workflows",
        testing_tool="Verify functions with pytest assertions and isolated test fixtures",
        debug_habit="Inspect tracebacks from the bottom up to spot the exception type and line",
        practice_task="Write a Python CLI script that parses CSV rows into dicts and prints totals",
        beginner_goal="Build and test a typed, multi-module Python package inside a virtualenv",
    ),
    "javascript": _TechTrack(
        output_syntax="Inspect output in the console with console.log(\"Hello, JS!\")",
        data_types="Declare bindings with const and let for numbers, strings, booleans, arrays, and objects",
        control_flow="Loop with for, for...of, and .map()/.filter() and branch with if/else",
        core_vocab="Write arrow functions, callbacks, and destructuring assignments",
        building_block="Handle asynchronous work cleanly with Promises and async/await",
        state_and_data="Transform arrays immutably with map, filter, and reduce",
        structure="Split features into ES modules using named export and import statements",
        pitfall="Using == triggers implicit type coercion and hides subtle comparison bugs",
        pitfall_fix="Prefer strict equality === and always await or catch rejected Promises",
        ecosystem="JavaScript runs in browsers and server runtimes with an event-loop model",
        testing_tool="Test pure functions and async flows with Vitest or Jest assertions",
        debug_habit="Use browser DevTools breakpoints and the Network tab to inspect runtime state",
        practice_task="Build a small script that fetches JSON data, filters items, and logs a summary",
        beginner_goal="Write modular, async JavaScript with predictable state and passing unit tests",
    ),
    "typescript": _TechTrack(
        output_syntax="Log typed values with console.log and compile-check with tsc --noEmit",
        data_types="Annotate variables with string, number, boolean, arrays, and union types",
        control_flow="Use type narrowing inside if/else checks, switch statements, and for...of loops",
        core_vocab="Describe object shapes with interface and type aliases",
        building_block="Write reusable generic functions and strict null-checked helpers",
        state_and_data="Model domain states with discriminated unions instead of loose flags",
        structure="Enable strict mode in tsconfig.json and share types across modules",
        pitfall="Sprinkling any across functions disables compiler checks and hides runtime crashes",
        pitfall_fix="Use unknown at boundaries and narrow values before accessing properties",
        ecosystem="TypeScript compiles to plain JavaScript while catching type bugs at edit time",
        testing_tool="Run tsc --noEmit alongside Vitest unit tests in every check",
        debug_habit="Read the bottom-most TypeScript compiler error line to see the mismatched field",
        practice_task="Type a JSON API response with interfaces and write a narrowed formatter function",
        beginner_goal="Ship strict-mode TypeScript modules with zero any escapes and passing tests",
    ),
    "react.js": _TechTrack(
        output_syntax="Render UI elements with JSX components and return readable markup",
        data_types="Pass typed props into components and render collections with array.map()",
        control_flow="Use conditional rendering with ternaries or && and stable key props in lists",
        core_vocab="Manage local component state with useState and side effects with useEffect",
        building_block="Lift shared state to the nearest common parent and pass callbacks down",
        state_and_data="Update arrays and objects immutably so React detects state changes",
        structure="Keep components small, single-purpose, and grouped by feature",
        pitfall="Mutating state arrays directly or using array index as a key breaks list rendering",
        pitfall_fix="Create new copies with spread/map/filter and key items by a stable unique id",
        ecosystem="React builds declarative UIs out of composable components and hooks",
        testing_tool="Test user-visible behavior with React Testing Library queries and assertions",
        debug_habit="Inspect component props and hook state in React DevTools",
        practice_task="Build a filterable task list with controlled inputs, useState, and stable keys",
        beginner_goal="Compose stateful React components with clean data flow and component tests",
    ),
    "angular": _TechTrack(
        output_syntax="Render views in standalone components with {{ interpolation }} and templates",
        data_types="Hold reactive state in signals and derive values with computed()",
        control_flow="Render lists and branches with @for (with track) and @if control-flow blocks",
        core_vocab="Pass data with input() and emit events with output() across components",
        building_block="Share API logic and state through injectable services with inject()",
        state_and_data="Update signals immutably via .set() and .update() for predictable change detection",
        structure="Separate pages, reusable components, and HTTP services into clear folders",
        pitfall="Putting business logic or raw HTTP calls directly inside templates makes views brittle",
        pitfall_fix="Keep templates declarative and delegate API calls to dedicated Angular services",
        ecosystem="Angular provides routing, DI, HttpClient, and signals in one cohesive framework",
        testing_tool="Verify services with HttpTestingController and components with TestBed",
        debug_habit="Check the Angular compiler template errors and browser Console for binding typos",
        practice_task="Build a standalone component that loads items from a service and filters them with signals",
        beginner_goal="Ship a routed Angular feature using standalone components, signals, and typed services",
    ),
    "node.js": _TechTrack(
        output_syntax="Print server output with console.log and read process.env configuration",
        data_types="Work with Buffers, JSON payloads, strings, and structured request objects",
        control_flow="Chain async file and network I/O with async/await and try/catch blocks",
        core_vocab="Handle HTTP requests, status codes, headers, and JSON responses cleanly",
        building_block="Use non-blocking fs/promises and modular route handlers",
        state_and_data="Validate incoming request bodies before writing to files or databases",
        structure="Separate server bootstrap, route handlers, and domain services into modules",
        pitfall="Blocking the single-threaded event loop with heavy synchronous I/O stalls all clients",
        pitfall_fix="Use async fs/promises APIs and handle errors in try/catch or error middleware",
        ecosystem="Node.js executes JavaScript on the server with npm packages and async I/O",
        testing_tool="Test HTTP endpoints and services with automated request assertions",
        debug_habit="Log structured error context and inspect stack traces on unhandled rejections",
        practice_task="Build a two-route JSON HTTP service that validates input and returns proper status codes",
        beginner_goal="Run and test a modular, non-blocking Node.js API server locally",
    ),
    "fastapi": _TechTrack(
        output_syntax="Define your first route with @app.get(\"/health\") returning a JSON dict",
        data_types="Validate request and response payloads with Pydantic BaseModel schemas",
        control_flow="Raise HTTPException for 404/400 cases and branch on validated inputs",
        core_vocab="Use path parameters, query parameters, and response_model declarations",
        building_block="Inject database sessions and auth checks with Depends()",
        state_and_data="Separate SQLAlchemy ORM models from Pydantic request/response schemas",
        structure="Group endpoints into APIRouter modules and delegate logic to service classes",
        pitfall="Returning raw ORM objects without response_model can leak internal fields",
        pitfall_fix="Always declare explicit Pydantic response_model schemas on every route",
        ecosystem="FastAPI builds high-speed Python APIs with automatic OpenAPI docs at /docs",
        testing_tool="Test endpoints end to end using FastAPI TestClient and pytest",
        debug_habit="Inspect 422 validation responses and /docs schemas to spot payload mismatches",
        practice_task="Build a CRUD APIRouter with Pydantic validation, Depends(), and pytest coverage",
        beginner_goal="Ship a clean, validated FastAPI service with automated TestClient tests",
    ),
    "django": _TechTrack(
        output_syntax="Return your first HttpResponse or JSON view mapped in urls.py",
        data_types="Model database tables with Django Model fields like CharField and IntegerField",
        control_flow="Filter QuerySets with .filter(), .exclude(), and loop safely in templates",
        core_vocab="Understand the MTV flow: Models, Templates, Views, and URLconfs",
        building_block="Generate and apply schema changes with makemigrations and migrate",
        state_and_data="Validate user input with Django Forms or serializers before saving models",
        structure="Organize features into focused Django apps with clear models, views, and urls",
        pitfall="Running queries inside a template loop triggers N+1 database performance issues",
        pitfall_fix="Use select_related and prefetch_related to fetch related rows efficiently",
        ecosystem="Django includes an ORM, migrations, auth, and admin out of the box",
        testing_tool="Write isolated view and model tests with Django TestCase and pytest",
        debug_habit="Read Django's traceback page and SQL query logs to trace view errors",
        practice_task="Create a Django model, migration, list/create view, and automated model tests",
        beginner_goal="Build and test a database-backed Django app with clean URLs and migrations",
    ),
    "spring boot": _TechTrack(
        output_syntax="Expose your first endpoint with @RestController and @GetMapping",
        data_types="Bind JSON bodies to Java records or DTO classes with @RequestBody",
        control_flow="Return ResponseEntity with explicit HTTP status codes for success and errors",
        core_vocab="Wire services and repositories with constructor-based dependency injection",
        building_block="Persist entities with Spring Data JPA repositories and @Entity classes",
        state_and_data="Keep external config in application.properties or environment variables",
        structure="Layer code cleanly into controller, service, and repository packages",
        pitfall="Exposing JPA @Entity classes directly in controllers couples APIs to DB tables",
        pitfall_fix="Map entities to dedicated DTO records at the controller boundary",
        ecosystem="Spring Boot auto-configures an embedded web server and production defaults",
        testing_tool="Test web layers with MockMvc and @SpringBootTest assertions",
        debug_habit="Check startup bean-wiring logs to resolve missing dependency errors quickly",
        practice_task="Build a Spring Boot REST controller backed by a service and MockMvc tests",
        beginner_goal="Run and test a layered Spring Boot API with clean DTO validation",
    ),
    "sql": _TechTrack(
        output_syntax="Query rows cleanly with SELECT columns FROM table WHERE condition",
        data_types="Choose appropriate column types: INTEGER, TEXT, BOOLEAN, NUMERIC, and TIMESTAMP",
        control_flow="Filter and sort results with WHERE, ORDER BY, LIMIT, and CASE expressions",
        core_vocab="Combine related tables with INNER JOIN and LEFT JOIN on foreign keys",
        building_block="Summarize groups using GROUP BY, COUNT, SUM, and HAVING",
        state_and_data="Modify rows safely with INSERT, UPDATE, and DELETE inside transactions",
        structure="Define primary keys, foreign keys, and indexes to keep lookups fast and valid",
        pitfall="Running UPDATE or DELETE without a WHERE clause modifies every row in the table",
        pitfall_fix="Preview target rows with SELECT first and always include a specific WHERE clause",
        ecosystem="Relational databases enforce schemas, ACID transactions, and declarative queries",
        testing_tool="Verify query plans with EXPLAIN and test queries against fixture datasets",
        debug_habit="Check NULL handling with IS NULL instead of = NULL when rows go missing",
        practice_task="Write a normalized two-table schema and a JOIN + GROUP BY summary query",
        beginner_goal="Design normalized tables and write safe, indexed SQL queries confidently",
    ),
    "docker": _TechTrack(
        output_syntax="Run a container with docker run --rm hello-world and list with docker ps",
        data_types="Distinguish immutable images, running containers, named volumes, and networks",
        control_flow="Define reproducible builds step by step in a Dockerfile with FROM, COPY, and RUN",
        core_vocab="Expose ports with -p host:container and pass settings with -e env vars",
        building_block="Order Dockerfile layers so dependency installs stay cached across code edits",
        state_and_data="Persist database files in named volumes instead of the writable container layer",
        structure="Use .dockerignore and multi-stage builds to keep production images small",
        pitfall="Copying the entire workspace before installing dependencies invalidates layer cache",
        pitfall_fix="Copy lockfiles first, install dependencies, then copy application source code",
        ecosystem="Docker packages apps and runtimes so dev and production match identically",
        testing_tool="Verify container health with healthchecks, docker logs, and smoke requests",
        debug_habit="Inspect failing containers with docker logs and docker exec -it sh",
        practice_task="Write a multi-stage Dockerfile for a web service and run it locally on a port",
        beginner_goal="Containerize, debug, and run a local application cleanly with Docker",
    ),
    "go": _TechTrack(
        output_syntax="Print output with fmt.Println(\"Hello, Go!\") inside func main()",
        data_types="Declare statically typed variables with :=, int, float64, bool, string, and slices",
        control_flow="Loop with Go's single for keyword and branch cleanly with if/else and switch",
        core_vocab="Return multiple values including explicit error values from functions",
        building_block="Define structs with receiver methods and small, implicit interfaces",
        state_and_data="Store dynamic collections in slices and key-value lookups in map[K]V",
        structure="Initialize modules with go mod init and keep packages small and cohesive",
        pitfall="Ignoring returned error values hides failures until a later nil panic",
        pitfall_fix="Check if err != nil immediately and wrap errors with context",
        ecosystem="Go compiles fast static binaries with built-in formatting and concurrency",
        testing_tool="Write table-driven tests in *_test.go files and run go test ./...",
        debug_habit="Run go vet and go test -race to catch bugs and data races early",
        practice_task="Build a Go CLI tool with structs, error handling, and table-driven tests",
        beginner_goal="Write, format, and test idiomatic Go packages with explicit error handling",
    ),
    "rust": _TechTrack(
        output_syntax="Print values with println!(\"Hello, Rust!\") inside fn main()",
        data_types="Use immutable-by-default bindings with let, mut, i32, f64, bool, String, and &str",
        control_flow="Branch with if/else and exhaustive match, and repeat with loop, while, and for",
        core_vocab="Understand ownership, borrowing (&T and &mut T), and move semantics",
        building_block="Model data with struct and enum types like Option<T> and Result<T, E>",
        state_and_data="Use Vec<T> and HashMap and propagate errors cleanly with the ? operator",
        structure="Manage dependencies and builds with Cargo.toml, cargo check, and cargo run",
        pitfall="Calling .unwrap() everywhere turns recoverable errors into runtime panics",
        pitfall_fix="Handle Option and Result with match, unwrap_or, or the ? operator",
        ecosystem="Rust guarantees memory safety at compile time without a garbage collector",
        testing_tool="Write #[test] functions and run cargo test and cargo clippy",
        debug_habit="Read rustc's compiler suggestions—they usually point to the exact borrow fix",
        practice_task="Build a Cargo CLI parser using enums, Result, and passing #[test] cases",
        beginner_goal="Compile and test safe, clippy-clean Rust code using Result and borrowing",
    ),
    "git": _TechTrack(
        output_syntax="Check repository state with git status and commit history with git log --oneline",
        data_types="Distinguish working tree, staging area (index), local commits, and remote branches",
        control_flow="Create feature branches with git switch -c and integrate with git merge",
        core_vocab="Stage exact changes with git add and inspect diffs with git diff before committing",
        building_block="Write focused, atomic commits with clear imperative messages",
        state_and_data="Sync safely with git fetch and git pull before pushing to origin",
        structure="Keep secrets and build artifacts out of history using .gitignore",
        pitfall="Running git add . blindly can stage secrets, temp files, or unrelated edits",
        pitfall_fix="Review git status and git diff before staging and committing",
        ecosystem="Git tracks distributed version history so teams collaborate without losing work",
        testing_tool="Run automated tests before every commit and pull request",
        debug_habit="Use git diff and git log -p to pinpoint the exact commit that changed behavior",
        practice_task="Create a branch, make two clean commits, resolve a small conflict, and merge",
        beginner_goal="Manage branches, clean commits, and safe merges confidently in daily work",
    ),
}

_ALIASES: dict[str, str] = {
    "react": "react.js",
    "postgresql": "sql",
    "mysql": "sql",
    "sqlite": "sql",
    "c#": "java",
    "spring": "spring boot",
    "express.js": "node.js",
    "next.js": "react.js",
    "vue.js": "javascript",
    "kotlin": "java",
    "php": "python",
}


def _track_for(skill: str) -> _TechTrack | None:
    key = skill.strip().casefold()
    if key in _TRACKS:
        return _TRACKS[key]
    alias = _ALIASES.get(key)
    if alias and alias in _TRACKS:
        return _TRACKS[alias]
    return None


def build_lessons(skill: str, foundation: str | None) -> list[Lesson]:
    track = _track_for(skill)
    if track is not None:
        raw = _build_tech_lessons(skill, foundation, track)
    else:
        raw = _build_general_lessons(skill, foundation)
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


def _build_tech_lessons(
    skill: str,
    foundation: str | None,
    t: _TechTrack,
) -> list[LessonDraft]:
    ground_title = (
        f"{skill} stands on its own" if foundation is None else f"How {skill} uses {foundation}"
    )
    ground_lead = (
        f"{skill} starts from its own basics on this path."
        if foundation is None
        else f"{skill} builds directly on {foundation} fundamentals."
    )
    return [
        (
            f"The basics of {skill}",
            [
                f"Start with three core essentials in {skill}: output, data types, and control flow.",
                f"First, {t.output_syntax}.",
                f"Next, {t.data_types}, and {t.control_flow}.",
            ],
            [
                (
                    f"How do you produce basic output in {skill}?",
                    t.output_syntax,
                    [
                        "Skip output until deployment to production",
                        "Write binary machine instructions by hand",
                    ],
                ),
                (
                    f"How do you handle values and repetition in {skill}?",
                    t.control_flow,
                    [
                        "Duplicate the same block ten times manually",
                        "Avoid all variables until the final chapter",
                    ],
                ),
            ],
        ),
        (
            f"Core syntax and vocabulary of {skill}",
            [
                f"Once basics run, focus on the core building syntax of {skill}.",
                f"{t.core_vocab}.",
                f"Keep each {skill} unit small enough to read and explain in one glance.",
            ],
            [
                (
                    f"What core syntax should you practice in {skill}?",
                    t.core_vocab,
                    [
                        "Memorizing every obscure keyword before writing code",
                        "Putting the entire program in a single 500-line block",
                    ],
                ),
                (
                    f"How large should each {skill} unit be?",
                    f"Keep each {skill} unit small enough to read and explain in one glance",
                    [
                        "As large as possible so everything lives in one place",
                        "Split across random unnamed scratch files",
                    ],
                ),
            ],
        ),
        (
            f"Building blocks in {skill}",
            [
                f"Real {skill} applications compose well-structured building blocks.",
                f"{t.building_block}.",
                "Practice one building block in isolation before combining several together.",
            ],
            [
                (
                    f"What is a primary building block in {skill}?",
                    t.building_block,
                    [
                        "Copy-pasting global variables across every file",
                        "Hardcoding every output string without structure",
                    ],
                ),
                (
                    "How should you practice new building blocks?",
                    "Practice one building block in isolation before combining several together",
                    [
                        "Combine five unfamiliar patterns in your very first file",
                        "Skip writing examples and only skim syntax tables",
                    ],
                ),
            ],
        ),
        (
            f"Working with data in {skill}",
            [
                f"Most real tasks in {skill} involve storing, transforming, and validating data.",
                f"{t.state_and_data}.",
                "Verify inputs at the boundary so invalid data fails early and clearly.",
            ],
            [
                (
                    f"How should you manage data in {skill}?",
                    t.state_and_data,
                    [
                        "Store every record in one giant comma-separated string",
                        "Ignore data shapes until users report crashes",
                    ],
                ),
                (
                    "Why verify inputs at the boundary?",
                    "Verify inputs at the boundary so invalid data fails early and clearly",
                    [
                        "So bad inputs silently corrupt state later",
                        "To avoid writing any validation logic",
                    ],
                ),
            ],
        ),
        (
            f"Structuring a {skill} project",
            [
                f"Clean project layout keeps a {skill} codebase easy to grow.",
                f"{t.structure}.",
                "Consistent naming and small files make onboarding and debugging faster.",
            ],
            [
                (
                    f"How should you organize a {skill} project?",
                    t.structure,
                    [
                        "Put every helper, config, and route in one monolithic file",
                        "Commit generated build folders and secrets together",
                    ],
                ),
                (
                    "What makes onboarding and debugging faster?",
                    "Consistent naming and small files make onboarding and debugging faster",
                    [
                        "Cryptic single-letter filenames across folders",
                        "Mixing unrelated features into one giant script",
                    ],
                ),
            ],
        ),
        (
            f"Common mistakes in {skill}",
            [
                f"Knowing common {skill} pitfalls saves hours of debugging.",
                f"Watch out: {t.pitfall}.",
                f"Instead, {t.pitfall_fix}.",
            ],
            [
                (
                    f"What is a common mistake in {skill}?",
                    t.pitfall,
                    [
                        "Writing small, readable, well-tested helpers",
                        "Checking inputs before processing them",
                    ],
                ),
                (
                    f"How do you avoid that {skill} pitfall?",
                    t.pitfall_fix,
                    [
                        "Suppress all warnings and hope the bug disappears",
                        "Restart the server whenever an error appears",
                    ],
                ),
            ],
        ),
        (
            ground_title,
            [
                ground_lead,
                f"{t.ecosystem}.",
                "Understanding how the runtime executes your code makes performance and errors clear.",
            ],
            [
                (
                    f"How does {skill} fit into its runtime ecosystem?",
                    t.ecosystem,
                    [
                        "It requires rewriting the operating system kernel first",
                        "It runs only as static plain-text documentation",
                    ],
                ),
                (
                    "What becomes clearer when you understand the runtime?",
                    "Understanding how the runtime executes your code makes performance and errors clear",
                    [
                        "You never need to test or read error messages again",
                        "You can ignore all dependency versions permanently",
                    ],
                ),
            ],
        ),
        (
            f"Testing and debugging {skill}",
            [
                f"Confidence in {skill} comes from repeatable tests and calm debugging.",
                f"{t.testing_tool}.",
                f"When something breaks, {t.debug_habit}.",
            ],
            [
                (
                    f"How should you verify your {skill} code?",
                    t.testing_tool,
                    [
                        "Only test manually in production after releasing",
                        "Delete failing assertions so the build looks green",
                    ],
                ),
                (
                    f"What is a strong debugging habit in {skill}?",
                    t.debug_habit,
                    [
                        "Change five unrelated lines at once without reading errors",
                        "Ignore stack traces and rewrite the file from memory",
                    ],
                ),
            ],
        ),
        (
            f"Hands-on practice with {skill}",
            [
                f"Turn concepts into muscle memory by shipping one small {skill} project.",
                f"Practice target: {t.practice_task}.",
                "Run it from a clean start and verify both the happy path and one edge case.",
            ],
            [
                (
                    f"What hands-on exercise builds real {skill} fluency?",
                    t.practice_task,
                    [
                        "Reading ten blog posts without running any code",
                        "Bookmarking tutorials for next year",
                    ],
                ),
                (
                    "What should you verify when running your practice project?",
                    "Run it from a clean start and verify both the happy path and one edge case",
                    [
                        "Only check that the file saves without syntax highlighting",
                        "Skip edge cases completely",
                    ],
                ),
            ],
        ),
        (
            f"Beginner {skill}",
            [
                f"You reach a solid beginner level in {skill} when you can build independently.",
                f"Goal: {t.beginner_goal}.",
                "Keep iterating on real projects and deepen one concept at a time.",
            ],
            [
                (
                    f"What defines a solid beginner level in {skill}?",
                    t.beginner_goal,
                    [
                        "Memorizing every reference page word for word",
                        "Copying a finished repository without understanding it",
                    ],
                ),
                (
                    "How should you keep growing after this course?",
                    "Keep iterating on real projects and deepen one concept at a time",
                    [
                        "Stop practicing once the first quiz passes",
                        "Switch stacks every afternoon without finishing anything",
                    ],
                ),
            ],
        ),
    ]


def _build_general_lessons(skill: str, foundation: str | None) -> list[LessonDraft]:
    ground_title = (
        f"{skill} stands on its own" if foundation is None else f"How {skill} uses {foundation}"
    )
    ground_lead = (
        f"{skill} starts from its own basics on this path."
        if foundation is None
        else f"{skill} builds on {foundation} as its foundation."
    )
    return [
        (
            f"The basics of {skill}",
            [
                f"Start {skill} by running a minimal hello-world example and inspecting its output.",
                f"Learn the core data types, inputs, and control flow that every {skill} task uses.",
            ],
            [
                (
                    f"How should you start learning {skill}?",
                    f"Start {skill} by running a minimal hello-world example and inspecting its output",
                    [
                        "Build a full production platform on day one",
                        "Skip running code until the final lesson",
                    ],
                ),
                (
                    f"What fundamentals appear in every {skill} task?",
                    f"Learn the core data types, inputs, and control flow that every {skill} task uses",
                    [
                        "Only visual themes and color palettes",
                        "Unrelated tools from other ecosystems",
                    ],
                ),
            ],
        ),
        (
            f"Core syntax and concepts of {skill}",
            [
                f"Focus on the 20% of {skill} syntax and terms you will use every single day.",
                f"Write a short runnable snippet for each new {skill} concept you encounter.",
            ],
            [
                (
                    f"Which {skill} concepts should you prioritize first?",
                    f"Focus on the 20% of {skill} syntax and terms you will use every single day",
                    [
                        "Rare edge-case flags you may never need",
                        "Memorizing the entire specification before coding",
                    ],
                ),
                (
                    f"How do you lock in a new {skill} concept?",
                    f"Write a short runnable snippet for each new {skill} concept you encounter",
                    [
                        "Read about it once and move on immediately",
                        "Wait until the whole course ends to try it",
                    ],
                ),
            ],
        ),
        (
            f"Building blocks in {skill}",
            [
                f"Break {skill} work into small, reusable units with clear inputs and outputs.",
                "Practice one unit in isolation before wiring several pieces together.",
            ],
            [
                (
                    f"How should you structure units in {skill}?",
                    f"Break {skill} work into small, reusable units with clear inputs and outputs",
                    [
                        "Combine every responsibility into one large file",
                        "Hide all inputs in implicit global state",
                    ],
                ),
                (
                    "When should you wire multiple pieces together?",
                    "Practice one unit in isolation before wiring several pieces together",
                    [
                        "Before verifying that a single piece works",
                        "Only after deleting your earlier examples",
                    ],
                ),
            ],
        ),
        (
            f"Working with data in {skill}",
            [
                f"Trace how data enters, transforms, and leaves your {skill} workflow.",
                "Validate assumptions early so malformed inputs produce clear errors.",
            ],
            [
                (
                    f"What should you trace in a {skill} workflow?",
                    f"Trace how data enters, transforms, and leaves your {skill} workflow",
                    [
                        "Only the final screenshot without checking data",
                        "Random logs from unrelated services",
                    ],
                ),
                (
                    "Why validate assumptions early?",
                    "Validate assumptions early so malformed inputs produce clear errors",
                    [
                        "To hide failures until much later",
                        "To slow down every valid request",
                    ],
                ),
            ],
        ),
        (
            f"Structuring a {skill} project",
            [
                f"Keep {skill} configuration, core logic, and entry points cleanly separated.",
                "Use consistent file naming so you can locate any feature in seconds.",
            ],
            [
                (
                    f"What should stay separated in a {skill} project?",
                    f"Keep {skill} configuration, core logic, and entry points cleanly separated",
                    [
                        "Keep secrets hardcoded inside business logic",
                        "Merge tests and production configs into one script",
                    ],
                ),
                (
                    "Why use consistent file naming?",
                    "Use consistent file naming so you can locate any feature in seconds",
                    [
                        "To make folder structures harder to guess",
                        "So no one else can navigate the repository",
                    ],
                ),
            ],
        ),
        (
            f"Common mistakes in {skill}",
            [
                f"A common mistake in {skill} is copying large examples without testing each part.",
                "Test small changes frequently so you always know which edit caused a bug.",
            ],
            [
                (
                    f"What is a common beginner mistake in {skill}?",
                    f"A common mistake in {skill} is copying large examples without testing each part",
                    [
                        "Running small experiments to verify behavior",
                        "Reading error messages carefully",
                    ],
                ),
                (
                    "Why test small changes frequently?",
                    "Test small changes frequently so you always know which edit caused a bug",
                    [
                        "So bugs pile up until the end of the week",
                        "To avoid using version control",
                    ],
                ),
            ],
        ),
        (
            ground_title,
            [
                ground_lead,
                f"Connect {skill} concepts to patterns you already know from your existing stack.",
            ],
            [
                (
                    f"How does {skill} fit into this learning path?",
                    ground_lead,
                    [
                        "It is unrelated to the rest of the catalog",
                        "It replaces every other engineering skill",
                    ],
                ),
                (
                    f"How can you learn {skill} faster?",
                    f"Connect {skill} concepts to patterns you already know from your existing stack",
                    [
                        "Pretend you have never written software before",
                        "Avoid comparing concepts to familiar tools",
                    ],
                ),
            ],
        ),
        (
            f"Testing and debugging {skill}",
            [
                f"Write automated checks for your {skill} code covering normal and edge cases.",
                "Read error messages and logs carefully before changing code.",
            ],
            [
                (
                    f"What should automated {skill} checks cover?",
                    f"Write automated checks for your {skill} code covering normal and edge cases",
                    [
                        "Only one trivial happy path with no assertions",
                        "Nothing until after shipping to users",
                    ],
                ),
                (
                    "What should you do first when debugging?",
                    "Read error messages and logs carefully before changing code",
                    [
                        "Guess randomly and edit several files at once",
                        "Delete the failing test case",
                    ],
                ),
            ],
        ),
        (
            f"Hands-on practice with {skill}",
            [
                f"Build one small, runnable {skill} project from scratch without copy-pasting.",
                "Document what worked, what broke, and how you fixed it in your Notes.",
            ],
            [
                (
                    f"What is the best hands-on practice for {skill}?",
                    f"Build one small, runnable {skill} project from scratch without copy-pasting",
                    [
                        "Watch hours of videos without opening an editor",
                        "Clone a giant boilerplate and change one label",
                    ],
                ),
                (
                    "What should you capture in your Notes?",
                    "Document what worked, what broke, and how you fixed it in your Notes",
                    [
                        "Skip taking notes so you repeat the same mistakes",
                        "Paste raw secrets and API keys into your notes",
                    ],
                ),
            ],
        ),
        (
            f"Beginner {skill}",
            [
                f"You have reached a beginner level in {skill} when you can build and debug a small task solo.",
                f"Use this foundation to tackle real projects and deepen {skill} over time.",
            ],
            [
                (
                    f"When have you reached a beginner level in {skill}?",
                    f"You have reached a beginner level in {skill} when you can build and debug a small task solo",
                    [
                        "After skimming a single cheat sheet",
                        "Only after ten years of full-time experience",
                    ],
                ),
                (
                    f"What comes after reaching beginner {skill}?",
                    f"Use this foundation to tackle real projects and deepen {skill} over time",
                    [
                        "Stop using it completely",
                        "Avoid real-world problems",
                    ],
                ),
            ],
        ),
    ]
