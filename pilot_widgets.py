import re
from pathlib import Path
from urllib.parse import urlsplit

import streamlit as st

from pilot_config import RATING
from pilot_domain import PilotError, verified, verify
from pilot_esia import OUTCOME_LABELS, ORGANIZATION_FORMATS, VERIFICATION_LABELS
from pilot_matching import EXPERIENCE_TYPES, evidence_category, experience_breakdown
from pilot_storage import StaleWorkspace


ROLE_NAMES = {"customer": "Заказчик", "contractor": "Подрядчик", "mentor": "Наставник"}
MAX_LINE = 160
MAX_TEXT = 2500
INTERFACE_DIST = Path(__file__).parent / "ui" / "dist"

render_interface = st.components.v2.component(
    "micropilot_interface",
    html='<div class="pilot-root"></div>',
    css=(INTERFACE_DIST / "landing.css").read_text(encoding="utf-8"),
    js=(INTERFACE_DIST / "landing.js").read_text(encoding="utf-8"),
    isolate_styles=False,
)


class WorkspaceView:
    def __init__(self, store, code, snapshot):
        self.store = store
        self.code = code
        self.version, self.data = snapshot

    def change(self, action, description=None):
        try:
            action(self.data)
            self.store.save(self.code, self.version, self.data)
        except PilotError as error:
            st.error(str(error))
            return
        except StaleWorkspace:
            st.session_state["notice"] = (
                "warning", "Данные изменились в другом окне. Проверьте обновлённое состояние и повторите действие."
            )
        else:
            if description:
                st.session_state["notice"] = ("success", description)
        st.rerun()


def cabinet_page_key(view, role):
    return f"cabinet-page-{view.code}-{role}"


def cabinet_navigation(view, role, links, default, *, extra=()):
    state_key = cabinet_page_key(view, role)
    pages = {key for key, _ in (*links, *extra)}
    current = st.session_state.get(state_key)
    if current not in pages:
        current = default
    with st.container(key="cabinet-navigation"):
        result = render_interface(
            key=f"cabinet-menu-{view.code}-{role}",
            data={"cabinet": {"role": role, "links": links, "current": current}},
            on_navigation_change=lambda: None,
        )
        target = result.get("navigation")
        if isinstance(target, str) and target in dict(links) and target != current:
            st.session_state[state_key] = target
            st.rerun()
    return current, st.container()


def cabinet_link(view, role, page, label, *, primary=False):
    st.button(label, key=f"cabinet-link-{role}-{page}-{label}",
              type="primary" if primary else "secondary",
              on_click=st.session_state.__setitem__, args=(cabinet_page_key(view, role), page))


def show_notice():
    if notice := st.session_state.pop("notice", None):
        kind, message = notice
        getattr(st, kind)(message)


def valid_url(value, *, github=False):
    try:
        url = urlsplit(value)
        if url.scheme != "https" or not url.hostname or url.username or url.password or re.search(r"\s", value):
            return False
    except ValueError:
        return False
    if not github:
        return True
    return url.netloc.lower() in {"github.com", "www.github.com"} and bool(
        re.fullmatch(r"/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/?", url.path)
    ) and all(part not in {".", ".."} for part in url.path.strip("/").split("/"))


def field(label, value="", *, key=None, multiline=False, placeholder=None, height=100):
    if multiline:
        return st.text_area(label, value=value, key=key, height=height, max_chars=MAX_TEXT, placeholder=placeholder).strip()
    return st.text_input(label, value=value, key=key, max_chars=MAX_LINE, placeholder=placeholder).strip()


def value(label, content):
    st.markdown(f"**{label}**")
    st.text(content)


def evidence_list(evidence):
    for item in evidence:
        with st.container(border=True):
            st.text(item["title"])
            st.caption(item["source"] + (" · Подтверждено в демо" if item["verified"] else " · Ожидает проверки"))
            if item.get("detail"):
                st.text(item["detail"])
            if item.get("url"):
                st.link_button("Открыть источник", item["url"])


EXPERIENCE_STYLE = """
<style>
.experience-rating {
    --test: #1d4ed8;
    --case: #0f766e;
    --pilot: #9f1239;
    --track: color-mix(in srgb, currentColor 12%, transparent);
    border: 1px solid var(--track);
    border-radius: 12px;
    padding: clamp(14px, 3vw, 22px);
}
.experience-rating .rating-top { display: flex; align-items: baseline; justify-content: space-between;
    flex-wrap: wrap; column-gap: 12px; }
.experience-rating .rating-top h4 { padding: 0; margin: 0; font-size: 1rem; }
.experience-rating .rating-total { font-variant-numeric: tabular-nums; white-space: nowrap; }
.experience-rating .rating-total strong { font-size: 1.65rem; }
.experience-rating .rating-track { display: flex; height: 12px; margin: 12px 0 16px;
    border-radius: 6px; overflow: hidden; background: var(--track); }
.experience-rating .rating-track span { background: var(--category); }
.experience-rating .rating-legend { display: grid; grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
    gap: 12px 16px; }
.experience-rating .rating-item { border-block-start: 2px solid var(--category); padding-block-start: 7px; }
.experience-rating .rating-item.is-current { background: color-mix(in srgb, var(--category) 8%, transparent);
    box-shadow: inset 0 0 0 1px var(--track); padding-inline: 8px; }
.experience-rating .rating-label { display: block; font-size: .875rem; }
.experience-rating .rating-count { display: block; font-size: 1.15rem; font-variant-numeric: tabular-nums; }
.experience-rating .rating-formula { display: block; font-size: .82rem; }
.experience-rating .rating-limit { margin: 12px 0 0; font-size: .875rem; }
</style>
"""


def experience_rating(evidence, *, selected=None):
    breakdown = experience_breakdown(evidence)
    total = sum(count * points for _, _, count, points in breakdown)
    score = min(total, RATING.maximum)
    scale = max(total, RATING.maximum)
    segments = "".join(
        f'<span style="--category:var(--{kind});width:{100 * count * points / scale:.2f}%"></span>'
        for kind, _, count, points in breakdown if count
    )
    legend = "".join(
        f'<div class="rating-item{" is-current" if kind == selected else ""}" style="--category:var(--{kind})">'
        f'<span class="rating-label">{label}</span>'
        f'<strong class="rating-count">{count}</strong>'
        f'<span class="rating-formula">{count} × {points} = {count * points} баллов</span></div>'
        for kind, label, count, points in breakdown
    )
    limit = f'<p class="rating-limit">Начислено {total} баллов, показан максимум рейтинга.</p>' if total > score else ""
    st.html(
        f'{EXPERIENCE_STYLE}<section class="experience-rating" aria-label="Рейтинг подтверждённого опыта">'
        f'<div class="rating-top"><h4>Подтверждённый опыт</h4>'
        f'<span class="rating-total"><strong>{score}</strong> из {RATING.maximum} баллов</span></div>'
        f'<div class="rating-track" aria-hidden="true">{segments}</div>'
        f'<div class="rating-legend">{legend}</div>{limit}</section>'
    )


def candidate_portfolio(profile, projects, *, key):
    evidence = profile["evidence"]
    rating = st.container()
    work = evidence + [
        {"title": project["title"], "detail": project.get("description", ""),
         "url": project.get("url", ""), "source": "Добавлено исполнителем", "verified": False}
        for project in projects
    ]
    st.markdown("#### Портфолио")
    if not work:
        with rating:
            experience_rating(evidence)
        st.caption("Исполнитель пока не добавил работы.")
        return
    by_type = {kind: [] for kind in (*EXPERIENCE_TYPES, "pending")}
    for item in work:
        by_type[evidence_category(item)].append(item)
    labels = {"all": "Все", "test": "Проверки", "case": "Кейсы", "pilot": "Пилоты", "pending": "На проверке"}
    counts = {"all": len(work), **{kind: len(items) for kind, items in by_type.items()}}
    selected = st.segmented_control(
        "Фильтр портфолио", [kind for kind in labels if counts[kind]], default="all",
        format_func=lambda kind: f"{labels[kind]} · {counts[kind]}", key=key,
    )
    with rating:
        experience_rating(evidence, selected=selected)
    evidence_list(by_type.get(selected, work))


def verification_panel(view, role):
    st.subheader("Подтверждения")
    document = view.data
    verification = document["verification"].get(role, {})
    profile = document["profiles"][role]
    for key, label in VERIFICATION_LABELS.items():
        item = verification.get(key, {})
        organization_field = key in {"organization", "authority"}
        if verified(document, role, key):
            status = f"{'Подтверждён в демо' if key == 'experience' else 'Демо-верификация'} · {item['source']}"
        elif organization_field and role != "customer" and profile.get("format") not in ORGANIZATION_FORMATS:
            status = "Не требуется для этого профиля"
        else:
            status = "Ожидает подтверждения"
        st.text(f"{label} · {status}")
    if verification.get("attempt") in {"cancelled", "unavailable"}:
        st.warning(OUTCOME_LABELS[verification["attempt"]])
    with st.expander("Подтвердить через Госуслуги", expanded=False):
        st.caption("Демо Госуслуг с вымышленными данными. Выберите результат, который хотите проверить.")
        with st.form(f"esia-{role}"):
            outcome = st.radio("Ответ сервиса", list(OUTCOME_LABELS), format_func=OUTCOME_LABELS.__getitem__)
            if st.form_submit_button("Применить деморезультат", type="primary"):
                view.change(lambda data: verify(data, role, outcome), OUTCOME_LABELS[outcome])


def edit_profile(view, role, profile):
    view.change(lambda data: data["profiles"].update({role: profile}), "Профиль сохранён.")


def add_evidence(view, role, options, skills):
    st.subheader("Добавить источник опыта")
    with st.form(f"evidence-{role}", clear_on_submit=True):
        source = st.selectbox("Вид подтверждения", options)
        title = field("Название")
        detail = field("Личный вклад и результат", multiline=True)
        url = field("Публичная ссылка на источник", placeholder="https://")
        if st.form_submit_button("Сохранить источник"):
            if not title or not detail or (url and not valid_url(url)):
                st.error("Укажите название и результат. Для ссылки используйте HTTPS.")
            elif not url and source in {"Внешний рейтинг", "Публичный кейс", "Внешний профиль"}:
                st.error("Для этого источника укажите публичную ссылку.")
            else:
                item = {"source": source, "title": title, "detail": detail, "url": url,
                        "skills": skills, "verified": False}
                view.change(lambda data: data["evidence"].setdefault(role, []).append(item), "Источник добавлен.")
