from dataclasses import dataclass
from os import getenv


@dataclass(frozen=True)
class RatingConfig:
    label: str = "Демо-рейтинг"
    skill_test: int = 20
    commercial_case: int = 30
    reviewed_case: int = 10
    maximum: int = 100
    similarity_weight: float = 0.75
    experience_weight: float = 0.25


RATING = RatingConfig()


def setting(name, default=""):
    return getenv(name, default)
