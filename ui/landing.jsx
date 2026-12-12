import React, { useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import markup from "./reference.html";
const actions = { c: "diagnostic", p: "contractor", m: "mentor" };
const referenceMarkup = { __html: markup };
function initialize(root, send, initialData) {
  const data = initialData;
  const $ = (s) => root.querySelector(s), $$ = (s) => [...root.querySelectorAll(s)];
  const RM = matchMedia("(prefers-reduced-motion:reduce)").matches, fmt = (n) => Math.round(n).toLocaleString("ru-RU") + " ₽";
  const N = { c: "Заказчик", p: "Подрядчик", m: "Наставник" }, GC = { c: "#0A84FF", p: "#BF5AF2", m: "#30C8BE" };
  const R = {
    c: { t: "Опишите боль, получите задачу", d: "Диагност уточнит метрику и данные, соберёт ТЗ и предложит до трёх исполнителей.", r: [["Метрика сейчас", "42% вручную"], ["Цель", "до 20%"], ["Кандидатов", "3, один джун"], ["Резерв", "120 000 ₽"]], p: ["Деньги списываются после приёмки", "Пилот на части задачи: риск меньше"], a: "Собрать задачу", to: "#diag" },
    p: { t: "Докажите навык на реальной задаче", d: "Принимайте приглашения, сдавайте результат и получайте подтверждённый кейс.", r: [["Приглашение", "Автоответы"], ["Срок", "3 недели"], ["Сумма", "54 000 ₽"], ["Кейс", "после приёмки"]], p: ["Конкуренция идёт за результат, не за цену", "Джуну нужна подзадача от наставника"], a: "Посмотреть сделку", to: "#deal" },
    m: { t: "Ведите джунов к первому кейсу", d: "Подтверждайте условия, назначайте подзадачи и проверяйте сдачу по чек-листу.", r: [["Команда", "2 джуна"], ["Подзадача", "разметка 500"], ["На проверке", "1 сдача"], ["Доля", "15% резерва"]], p: ["Заказчик видит ваше заключение", "Доля фиксируется в условиях"], a: "Посмотреть сделку", to: "#deal" }
  };
  let role = "c";
  function setRole(r, fc) {
    role = r;
    root.dataset.role = r;
    const o = ["c", "p", "m"];
    $("#tabs").style.setProperty("--i", o.indexOf(r));
    $$("#tabs button").forEach((b) => {
      const on = b.dataset.r === r;
      b.setAttribute("aria-selected", on);
      b.tabIndex = on ? 0 : -1;
      if (on && fc) b.focus();
    });
    const x = R[r];
    $("#glow").style.setProperty("--g", GC[r]);
    $("#win").innerHTML = `<div class="sw2"><div><h2>${x.t}</h2><p>${x.d}</p><button class="pill" id="cta">${x.a}</button></div><div><ul class="lst">${x.r.map((i2) => `<li>${i2[0]}<b>${i2[1]}</b></li>`).join("")}</ul><ul class="pk">${x.p.map((i2) => `<li>${i2}</li>`).join("")}</ul></div></div>`;
    $("#cta").onclick = () => {
      send("registration", actions[r]);
    };
    rd();
  }
  $("#tabs").onclick = (e) => {
    const b = e.target.closest("button");
    if (b) setRole(b.dataset.r);
  };
  $("#tabs").onkeydown = (e) => {
    const o = ["c", "p", "m"], i2 = o.indexOf(role);
    const next = { ArrowRight: o[(i2 + 1) % 3], ArrowLeft: o[(i2 + 2) % 3], Home: o[0], End: o[2] }[e.key];
    if (next) {
      e.preventDefault();
      setRole(next, 1);
    }
  };
  const S = [
    { t: "Согласование условий", s: "Условия", a: { c: "Сохраните условия и дождитесь согласия двоих", p: "Подтвердите условия", m: "Подтвердите условия" }, n: "Изменение условий сбрасывает согласия исполнителя и наставника." },
    { t: "Оплата зарезервирована", s: "Резерв", a: { c: "Можно вернуть резерв с причиной", p: "Сдайте работу", m: "Назначьте подзадачу" }, n: "Сумма лежит у площадки, исполнитель её пока не получил." },
    { t: "Результат на проверке", s: "Проверка", a: { c: "Ждите заключения наставника", p: "Ждите проверки", m: "Проверьте по чек-листу" }, n: "Наставник заполняет чек-лист и пишет заключение." },
    { t: "Наставник проверил", s: "Заключение", a: { c: "Примите работу или верните на доработку", p: "Ждите решения заказчика", m: "Результат передан" }, n: "Заказчик видит заключение и версию сдачи." },
    { t: "Работа принята", s: "Приёмка", a: { c: "Распределите выплату", p: "Кейс появился в вашем портфолио", m: "Ждите распределения" }, n: "В портфолио исполнителя один подтверждённый кейс." },
    { t: "Выплата распределена", s: "Выплата", a: { c: "История и расчёт остаются доступны", p: "Кейс остаётся в портфолио", m: "Доля получена" }, n: "Финальный статус сделки." }
  ];
  let stage = 0;
  $("#sns").innerHTML = S.map((step, index) =>
    '<button type="button" class="sn" data-k="' + index + '"><i></i><span>' + step.s + '</span></button>'
  ).join("");
  $("#acts").innerHTML = '<button type="button" class="pill" id="open-pilot">Открыть пилот</button>' +
    '<button type="button" class="pill g" id="reset-preview">К началу примера</button>';
  const pilotActions = { c: "customer-pilot", p: "contractor-pilot", m: "mentor-pilot" };
  $("#open-pilot").onclick = () => send("registration", pilotActions[role]);
  $("#reset-preview").onclick = () => { stage = 0; rd(); };

  function allocation() {
    const budget = Number($("#bud").value);
    const mentorShare = Number($("#ms").value) / 100;
    return [
      Math.round(budget * (1 - mentorShare)),
      Math.round(budget * mentorShare),
      Math.round(budget * data.feePercent / 100),
    ];
  }

  function rd() {
    const step = S[stage];
    $$(".sn").forEach((button, index) => {
      button.classList.toggle("dn", index < stage);
      button.classList.toggle("cu", index === stage);
      if (index === stage) button.setAttribute("aria-current", "step");
      else button.removeAttribute("aria-current");
    });
    $("#trf").style.width = (stage / (S.length - 1) * 100) + "%";
    $("#stt").textContent = step.t;
    $("#stn").textContent = step.a[role] + ". " + step.n;
    $("#sws").innerHTML = stage === 0 ? ["c", "p", "m"].map((key) =>
      '<div class="swr"><span>' + N[key] + ' подтверждает условия</span>' +
      '<span class="tg" aria-hidden="true"></span></div>'
    ).join("") : "";
    const total = allocation().reduce((sum, amount) => sum + amount, 0);
    $("#amt").textContent = fmt(stage === 0 ? 0 : total);
    $("#amtl").textContent = "Пример сделки";
  }

  $("#sns").onclick = (event) => {
    const button = event.target.closest(".sn");
    if (button) {
      stage = Number(button.dataset.k);
      rd();
    }
  };

  const CK = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10.5l4 4 8-9" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const Q = [["Что отнимает больше всего времени?", ["Ответы клиентам вручную", "Ошибки в прайс-листах", "Сборка отчётов"]], ["Есть замер сейчас?", ["Да, есть цифры", "Замера нет"]], ["Какие данные доступны?", ["Выгрузка CSV", "Данных пока нет"]]];
  const PN = [["Автоответы на типовые обращения", "доля обращений, обработанных вручную", "снизить с 42% до 20%"], ["Проверка прайс-листов перед публикацией", "доля позиций с ошибками", "снизить с 8% до 2%"], ["Автосборка еженедельного отчёта", "часы на подготовку отчёта", "сократить с 6 до 1 часа"]];
  const CD = [["Дарья Н., middle", "90 000 ₽, 3 недели", "Правила и шаблоны ответов", 0], ["Команда \xABБриз\xBB", "120 000 ₽, 4 недели", "Обучение классификатора", 0], ["Артём К., junior", "54 000 ₽, 3 недели", "Подзадача: разметка 500 обращений. Навык подтверждён", 1]];
  let sel = [0, 0, 0], pv = [];
  $("#qs").innerHTML = Q.map((q, g) => `<div class="q"><h3>${q[0]}</h3><ul class="lst sel">${q[1].map((t, k) => `<li style="padding:0"><button data-g="${g}" data-k="${k}" aria-pressed="${k === 0}">${t}${CK}</button></li>`).join("")}</ul></div>`).join("");
  $("#qs").onclick = (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    const g = +b.dataset.g;
    sel[g] = +b.dataset.k;
    $$(`#qs [data-g="${g}"]`).forEach((x) => x.setAttribute("aria-pressed", x === b));
    bf();
  };
  function bf() {
    const p = PN[sel[0]], v = [p[0] + ": пилот на части потока", sel[1] ? "Нужен замер: шаг \xABпосчитать показатель за две недели\xBB добавлен в план" : p[1], p[2], sel[2] ? "Собрать выгрузку: 200 обезличенных примеров" : "Выгрузка CSV, 500 строк", "Метрика достигнута на тестовой выборке, шаги проверки воспроизводятся", "Разметка 500 обращений по теме"], T = ["Объём работ", "Исходная метрика", "Цель", "Данные", "Критерии приёмки", "Подзадача для джуна"];
    $("#brief").innerHTML = `<h3>Пример черновика задачи</h3><dl>${T.map((t, k) => `<dt>${t}</dt><dd class="${pv[k] !== void 0 && pv[k] !== v[k] ? "fl" : ""}">${v[k]}</dd>`).join("")}</dl><ul class="cand">${CD.map((c) => `<li><span><b>${c[0]}</b>${c[3] ? '<span class="tag">джун</span>' : ""}</span><button type="button" class="pill" aria-label="К подбору исполнителей">К подбору</button><small>${c[1]}. ${c[2]}</small></li>`).join("")}</ul>`;
    pv = v;
    $$(".cand button").forEach((button) => {
      button.onclick = () => send("registration", "matching");
    });
  }
  function pay() {
    const budget = Number($("#bud").value);
    const mentorPercent = Number($("#ms").value);
    const circumference = 2 * Math.PI * 76;
    const shares = allocation();
    const total = shares.reduce((sum, amount) => sum + amount, 0);
    let c = 0;
    [1, 2, 3].forEach((n, k) => {
      const l = circumference * shares[k] / total, e = $("#s" + n);
      e.style.strokeDasharray = `${Math.max(0, l - 3)} ${circumference}`;
      e.style.strokeDashoffset = -c;
      c += l;
    });
    $("#tot").textContent = fmt(total);
    $("#budV").textContent = fmt(budget);
    $("#msV").textContent = mentorPercent + "%";
    $("#leg").innerHTML = [["Подрядчик", "#BF5AF2"], ["Наставник", "#30C8BE"], ["Комиссия площадки", "#8E8E93"]].map((l, k) => `<li style="--k:${l[1]}"><span>${l[0]}</span><b>${fmt(shares[k])}</b></li>`).join("");
  }
  $("#bud").oninput = () => {
    pay();
    rd();
  };
  $("#ms").oninput = pay;
  $("#copy").onclick = async () => {
    const message = $("#msg");
    if (!data.code) {
      send("registration", "issue-code");
      return;
    }
    try {
      await navigator.clipboard.writeText(data.code);
      message.textContent = "Код скопирован";
    } catch {
      message.textContent = "Не удалось скопировать. Выделите код вручную";
    }
  };
  const open = () => {
    const code = $("#inp").value.trim();
    if (code) {
      send("resume_code", code);
    } else {
      $("#msg").textContent = "Введите код заявки.";
    }
  };
  $("#open").onclick = open;
  $("#inp").onkeydown = (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      open();
    }
  };
  const rv = $("#rv");
  rv.innerHTML = rv.textContent.split(" ").map((w) => `<span class="wd${RM ? " on" : ""}">${w}</span>`).join(" ");
  const wds = $$(".wd"), dev = $("#dev");
  let tk = 0;
  const scroller = root.getRootNode().host?.closest('[data-testid="stMain"]') || window;
  $$('a[href^="#"]').forEach((link) => {
    link.onclick = (event) => {
      const target = $(link.getAttribute("href"));
      if (target) {
        event.preventDefault();
        target.scrollIntoView();
      }
    };
  });
  $("#start-diagnostic").onclick = (event) => {
    event.preventDefault();
    send("registration", "diagnostic");
  };
  function sc() {
    tk = 0;
    $("#nav").classList.toggle("sc", (scroller.scrollTop || window.scrollY) > 8);
    if (RM) return;
    const r = rv.getBoundingClientRect(), p = Math.min(1, Math.max(0, (innerHeight * 0.85 - r.top) / (r.height + innerHeight * 0.3)));
    wds.forEach((w, k2) => w.classList.toggle("on", k2 / wds.length < p * 1.05));
    const d = dev.getBoundingClientRect(), k = Math.min(1, Math.max(0, 1 - (d.top - innerHeight * 0.3) / (innerHeight * 0.5)));
    dev.style.transform = `scale(${0.94 + 0.06 * k})`;
  }
  const scroll = () => {
    if (!tk) tk = requestAnimationFrame(sc);
  };
  scroller.addEventListener("scroll", scroll, { passive: true });
  $("#fee").textContent = data.feePercent + "%";
  $("#ms").value = data.defaultMentorShare;
  bf();
  pay();
  setRole(Object.keys(actions).find((key) => actions[key] === data.lastRole) || "c");
  sc();
  return () => {
    scroller.removeEventListener("scroll", scroll);
    cancelAnimationFrame(tk);
  };
}
function ReferenceLanding({ data, send }) {
  const panel = useRef(null);
  const latest = useRef({ data, send });
  latest.current = { data, send };
  useEffect(() => {
    const current = latest.current;
    return initialize(panel.current, (key, value) => latest.current.send(key, value), {
      get code() {
        return latest.current.data.code;
      },
      feePercent: current.data.feePercent,
      defaultMentorShare: current.data.defaultMentorShare,
      lastRole: current.data.lastRole === "customer" ? "diagnostic" : current.data.lastRole
    });
  }, []);
  useEffect(() => {
    const code = panel.current.querySelector("#code");
    const status = panel.current.querySelector("#msg");
    if (data.code) code.textContent = data.code;
    if (data.resumeError || data.codeIssued) {
      status.className = data.resumeError ? "msg err" : "msg";
      status.textContent = data.resumeError || "Код готов. Нажмите \xABСкопировать код\xBB.";
    }
  }, [data.code, data.resumeError, data.codeIssued]);
  return <div className="pilot-reference" data-role="c" lang="ru" ref={panel} dangerouslySetInnerHTML={referenceMarkup} />;
}
const roots = /* @__PURE__ */ new WeakMap();
export default function mount({ parentElement, data, setTriggerValue }) {
  const element = parentElement.querySelector(".pilot-root");
  if (!element) return;
  document.documentElement.lang = "ru";
  let root = roots.get(element);
  if (!root) {
    root = createRoot(element);
    roots.set(element, root);
  }
  root.render(<ReferenceLanding data={data} send={setTriggerValue} />);
}
