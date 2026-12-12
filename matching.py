from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from functools import lru_cache
from math import hypot, isfinite
from collections import Counter
import json
import logging
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


SKILLS = {
    "analytics": ("Веб-аналитика", r"аналитик\w*|метрик\w*|воронк\w*|конверси\w*|событи\w*"),
    "testing": ("Тестирование", r"тест\w*|qa|pytest|ошибк\w*|переход\w*"),
    "python": ("Python", r"python|питон\w*"),
    "sql": ("SQL", r"sql|postgresql|postgres|sqlite"),
    "integration": ("Интеграции и API", r"интеграц\w*|api|crm|1с|webhook\w*"),
    "automation": ("Автоматизация", r"автоматиз\w*|вручную|отч[её]т\w*|рутин\w*"),
    "nlp": ("Обработка текста", r"nlp|текст\w*|обращени\w*|отзыв\w*|классификац\w*|чат[ -]?бот\w*"),
    "documents": ("Обработка документов", r"ocr|документ\w*|накладн\w*|распознава\w*|сч[её]т\w*"),
}

ENDPOINT = "https://ai.api.cloud.yandex.net/foundationModels/v1/textEmbedding"
MATCH_THRESHOLD = 0.42
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Case:
    title: str
    description: str
    kind: str = "case"
    url: str = ""


@dataclass(frozen=True)
class Reputation:
    completed: int = 0
    accepted: int = 0
    reached: int = 0


@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    kind: str
    description: str
    skills: tuple[str, ...]
    cases: tuple[Case, ...] = ()
    reputation: Reputation = Reputation()
    demo: bool = False
    passed_testing_demo: bool = False


@dataclass(frozen=True)
class Match:
    profile: Profile
    score: float
    skills: tuple[str, ...]
    case: Case | None


class EmbeddingError(Exception):
    pass


@dataclass(frozen=True)
class YandexEmbeddings:
    folder_id: str
    api_key: str = field(repr=False)

    def embed(self, text, kind):
        model = f"emb://{self.folder_id}/text-search-{kind}/latest"
        request = Request(
            ENDPOINT,
            data=json.dumps({"modelUri": model, "text": " ".join(text.split())[:1600]}).encode(),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "x-folder-id": self.folder_id,
            },
        )
        try:
            with urlopen(request, timeout=3) as response:
                payload = json.load(response)
            raw_vector = payload["embedding"]
            if not isinstance(raw_vector, list):
                raise ValueError("embedding is not an array")
            vector = tuple(float(value) for value in raw_vector)
            if len(vector) != 256 or not all(isfinite(value) for value in vector):
                raise ValueError("invalid embedding")
            return normalize(vector)
        except HTTPError as error:
            error.close()
            raise EmbeddingError(f"Yandex returned HTTP {error.code}") from None
        except (URLError, OSError, ValueError, KeyError, TypeError, OverflowError) as error:
            raise EmbeddingError(f"Invalid or unavailable embedding ({type(error).__name__})") from None

    @lru_cache(maxsize=512)
    def document(self, text):
        return self.embed(text, "doc")


def normalize(vector):
    length = hypot(*vector)
    if not length or not isfinite(length):
        raise EmbeddingError("Invalid embedding norm")
    return tuple(value / length for value in vector)


def cosine(query, document):
    if len(query) != len(document):
        raise EmbeddingError("Embedding dimensions differ")
    return min(1.0, max(0.0, sum(a * b for a, b in zip(query, document))))


def infer_skills(text):
    return tuple(skill for skill, (_, pattern) in SKILLS.items() if re.search(rf"\b(?:{pattern})\b", text, re.I))


def skill_labels(skills):
    return tuple(SKILLS[skill][0] for skill in skills if skill in SKILLS)


def words(text):
    return Counter(re.findall(r"\w{4,}", text.casefold().replace("ё", "е")))


def closest_by_words(query_words, cases):
    case = max(cases, key=lambda item: sum((query_words & words(item.description)).values()), default=None)
    if case and query_words & words(case.description):
        return case
    return None


def rank_profiles(text, required, preferred, profiles, embeddings=None):
    required, preferred = set(required), set(preferred) - set(required)
    eligible = [profile for profile in profiles if required.issubset(profile.skills)]
    if not eligible:
        return [], "no_eligible"

    semantics = {}
    mode = "skills_unavailable" if embeddings else "skills"
    if embeddings:
        try:
            query = embeddings.embed(text, "query")
            options = {
                profile.id: (
                    f"{profile.description}. Навыки: {', '.join(skill_labels(profile.skills))}.",
                    *(f"{case.title}. {case.description}" for case in profile.cases),
                ) for profile in eligible
            }
            source_texts = list(dict.fromkeys(source for sources in options.values() for source in sources))
            workers = ThreadPoolExecutor(max_workers=8)
            try:
                vectors = dict(zip(source_texts, workers.map(embeddings.document, source_texts, timeout=9)))
            finally:
                workers.shutdown(wait=False, cancel_futures=True)
            semantics = {
                identity: tuple(cosine(query, vectors[source]) for source in sources)
                for identity, sources in options.items()
            }
            mode = "semantic"
        except (EmbeddingError, TimeoutError) as error:
            logger.warning("Semantic matching unavailable: %s", error)

    results = []
    query_words = words(text)
    for profile in eligible:
        matched = tuple(skill for skill in profile.skills if skill in required or skill in preferred)
        coverage = len(preferred.intersection(profile.skills)) / len(preferred) if preferred else 0
        if mode == "semantic":
            scores = semantics[profile.id]
            best_case = max(range(len(profile.cases)), key=lambda index: scores[index + 1], default=None)
            similarity = max(scores)
            score = 0.7 * similarity + 0.3 * coverage if preferred else similarity
            if score < MATCH_THRESHOLD:
                continue
            case = profile.cases[best_case] if best_case is not None and scores[best_case + 1] >= MATCH_THRESHOLD else None
        else:
            if not matched:
                continue
            score = coverage if preferred else 1
            case = closest_by_words(query_words, profile.cases)
        results.append(Match(profile, score, matched, case))

    results.sort(key=lambda match: (-match.score, match.profile.id))
    return results[:3], mode
