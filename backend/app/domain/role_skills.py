"""Derive target catalog skills from role/goal titles and compute profile radar strength.

All catalog skill IDs are resolved dynamically from ``SkillCatalog`` (loaded from
the unchanged ``skills.json``) so no invalid skill IDs are ever produced.
"""

from dataclasses import dataclass

from app.domain.skill_graph import SkillCatalog

_ROLE_RECIPES: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (
        ("devops", "sre", "site reliability", "platform engineer", "infrastructure"),
        ("Docker", "Kubernetes", "GitHub Actions", "Terraform", "Linux", "AWS"),
    ),
    (
        ("ai engineer", "llm", "generative ai", "genai", "machine learning", "ml engineer"),
        ("Python", "AI Engineering", "Machine Learning", "OpenAI API", "RAG", "LangChain"),
    ),
    (
        ("data engineer", "data pipeline", "etl"),
        ("Python", "SQL", "PostgreSQL", "Data Engineering", "Pandas", "Docker"),
    ),
    (
        ("data analyst", "data analytics", "business intelligence", "bi "),
        ("SQL", "Data Analytics", "Python", "Pandas", "Tableau"),
    ),
    (
        ("frontend", "front-end", "front end", "ui engineer"),
        ("HTML", "CSS", "JavaScript", "TypeScript", "React.js", "Tailwind"),
    ),
    (
        ("backend", "back-end", "back end", "api engineer"),
        ("Python", "FastAPI", "SQL", "PostgreSQL", "REST API", "Docker"),
    ),
    (
        ("fullstack", "full-stack", "full stack"),
        ("TypeScript", "React.js", "Node.js", "PostgreSQL", "REST API", "Docker"),
    ),
    (
        ("mobile", "android", "ios", "app developer"),
        ("Mobile", "React Native", "TypeScript", "REST API"),
    ),
    (
        ("qa", "quality assurance", "test engineer", "sdet", "automation test"),
        ("QA", "Automation Testing", "Playwright", "Jest", "Postman"),
    ),
    (
        ("cloud", "aws", "azure", "gcp"),
        ("AWS", "Docker", "Kubernetes", "Terraform", "Linux"),
    ),
)

_RADAR_DOMAINS: tuple[tuple[str, frozenset[str]], ...] = (
    (
        "Frontend",
        frozenset(
            {
                "html",
                "css",
                "javascript",
                "typescript",
                "react.js",
                "angular",
                "vue.js",
                "next.js",
                "tailwind",
                "bootstrap",
                "vite",
                "jquery",
                "design",
                "figma",
                "wordpress",
            }
        ),
    ),
    (
        "Backend",
        frozenset(
            {
                "python",
                "node.js",
                "java",
                "c#",
                ".net",
                ".net core",
                "php",
                "golang",
                "c++",
                "fastapi",
                "django",
                "flask",
                "spring boot",
                "express.js",
                "nest.js",
                "laravel",
                "graphql",
                "rest api",
                "api",
                "microservices",
                "jwt",
                "rabbitmq",
                "sql",
                "postgresql",
                "mysql",
                "mongodb",
                "redis",
                "sqlite",
                "oracle",
                "mssql",
                "nosql",
                "firebase",
                "json",
            }
        ),
    ),
    (
        "DevOps",
        frozenset(
            {
                "devops",
                "docker",
                "kubernetes",
                "github actions",
                "terraform",
                "linux",
                "aws",
                "aws s3",
                "aws lambda",
                "azure",
                "azure devops",
                "google cloud",
                "jenkins",
                "grafana",
                "bash",
                "git",
                "gitlab",
            }
        ),
    ),
    (
        "Data & AI",
        frozenset(
            {
                "ai",
                "ai engineering",
                "machine learning",
                "data analytics",
                "data engineering",
                "pandas",
                "numpy",
                "langchain",
                "rag",
                "openai api",
                "prompt engineering",
                "microsoft power bi",
                "tableau",
                "claude code",
                "github copilot",
            }
        ),
    ),
    (
        "Mobile",
        frozenset(
            {
                "mobile",
                "react native",
                "flutter",
                "dart",
                "android",
                "ios",
                "kotlin",
            }
        ),
    ),
    (
        "QA & Testing",
        frozenset(
            {
                "qa",
                "automation testing",
                "playwright",
                "jest",
                "selenium",
                "cypress",
                "postman",
            }
        ),
    ),
)

_PROFICIENCY_POINTS: dict[str, int] = {
    "beginner": 25,
    "intermediate": 50,
    "advanced": 75,
    "expert": 100,
}


@dataclass(frozen=True, slots=True)
class RadarAxis:
    domain: str
    score: int
    matched_skills: list[str]


def derive_skills_from_title(title: str, catalog: SkillCatalog) -> list[int]:
    """Return catalog skill IDs derived from a role or goal title."""
    lowered = f" {title.strip().casefold()} "
    if not lowered.strip():
        return []

    by_name = {skill.name.casefold(): skill.id for skill in catalog.skills}
    chosen: list[int] = []
    seen: set[int] = set()

    for keywords, skill_names in _ROLE_RECIPES:
        if any(keyword in lowered for keyword in keywords):
            for name in skill_names:
                skill_id = by_name.get(name.casefold())
                if skill_id is not None and skill_id not in seen:
                    seen.add(skill_id)
                    chosen.append(skill_id)

    for skill in catalog.skills:
        token = skill.name.casefold()
        if len(token) >= 3 and token in lowered and skill.id not in seen:
            seen.add(skill.id)
            chosen.append(skill.id)

    return chosen


def compute_profile_strength(skills: list[tuple[str, str]]) -> list[RadarAxis]:
    """Compute 0-100 profile strength across core engineering domains."""
    axes: list[RadarAxis] = []
    for domain, members in _RADAR_DOMAINS:
        points = 0
        matched: list[str] = []
        for name, proficiency in skills:
            if name.strip().casefold() in members:
                points += _PROFICIENCY_POINTS.get(proficiency.casefold(), 25)
                matched.append(name)
        score = min(100, round(points / 2)) if points > 0 else 0
        axes.append(RadarAxis(domain=domain, score=score, matched_skills=matched))
    return axes
