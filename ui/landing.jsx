import React, { useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import markup from "./reference.html";
const actions = { c: "diagnostic", p: "contractor", m: "mentor" };
const referenceMarkup = { __html: markup };
function initialize(root, send, initialData) {
  const data = initialData;
  const $ = (s) => root.querySelector(s), $$ = (s) => [...root.querySelectorAll(s)];
  const RM = matchMedia("(prefers-reduced-motion:reduce)").matches, fmt = (n) => Math.round(n).toLocaleString("ru-RU") + " \u20BD";
  const N = { c: "\u0417\u0430\u043A\u0430\u0437\u0447\u0438\u043A", p: "\u041F\u043E\u0434\u0440\u044F\u0434\u0447\u0438\u043A", m: "\u041D\u0430\u0441\u0442\u0430\u0432\u043D\u0438\u043A" }, GC = { c: "#0A84FF", p: "#BF5AF2", m: "#30C8BE" };
  function tw(a, b, ms, fn) {
    if (RM) {
      fn(b);
      return;
    }
    const t0 = performance.now();
    (function s(t) {
      const k = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - k, 3);
      fn(a + (b - a) * e);
      if (k < 1) requestAnimationFrame(s);
    })(t0);
  }
  const R = {
    c: { t: "\u041E\u043F\u0438\u0448\u0438\u0442\u0435 \u0431\u043E\u043B\u044C, \u043F\u043E\u043B\u0443\u0447\u0438\u0442\u0435 \u0437\u0430\u0434\u0430\u0447\u0443", d: "\u0414\u0438\u0430\u0433\u043D\u043E\u0441\u0442 \u0443\u0442\u043E\u0447\u043D\u0438\u0442 \u043C\u0435\u0442\u0440\u0438\u043A\u0443 \u0438 \u0434\u0430\u043D\u043D\u044B\u0435, \u0441\u043E\u0431\u0435\u0440\u0451\u0442 \u0422\u0417 \u0438 \u043F\u0440\u0435\u0434\u043B\u043E\u0436\u0438\u0442 \u0434\u043E \u0442\u0440\u0451\u0445 \u0438\u0441\u043F\u043E\u043B\u043D\u0438\u0442\u0435\u043B\u0435\u0439.", r: [["\u041C\u0435\u0442\u0440\u0438\u043A\u0430 \u0441\u0435\u0439\u0447\u0430\u0441", "42% \u0432\u0440\u0443\u0447\u043D\u0443\u044E"], ["\u0426\u0435\u043B\u044C", "\u0434\u043E 20%"], ["\u041A\u0430\u043D\u0434\u0438\u0434\u0430\u0442\u043E\u0432", "3, \u043E\u0434\u0438\u043D \u0434\u0436\u0443\u043D"], ["\u0420\u0435\u0437\u0435\u0440\u0432", "120 000 \u20BD"]], p: ["\u0414\u0435\u043D\u044C\u0433\u0438 \u0441\u043F\u0438\u0441\u044B\u0432\u0430\u044E\u0442\u0441\u044F \u043F\u043E\u0441\u043B\u0435 \u043F\u0440\u0438\u0451\u043C\u043A\u0438", "\u041F\u0438\u043B\u043E\u0442 \u043D\u0430 \u0447\u0430\u0441\u0442\u0438 \u0437\u0430\u0434\u0430\u0447\u0438: \u0440\u0438\u0441\u043A \u043C\u0435\u043D\u044C\u0448\u0435"], a: "\u0421\u043E\u0431\u0440\u0430\u0442\u044C \u0437\u0430\u0434\u0430\u0447\u0443", to: "#diag" },
    p: { t: "\u0414\u043E\u043A\u0430\u0436\u0438\u0442\u0435 \u043D\u0430\u0432\u044B\u043A \u043D\u0430 \u0440\u0435\u0430\u043B\u044C\u043D\u043E\u0439 \u0437\u0430\u0434\u0430\u0447\u0435", d: "\u041F\u0440\u0438\u043D\u0438\u043C\u0430\u0439\u0442\u0435 \u043F\u0440\u0438\u0433\u043B\u0430\u0448\u0435\u043D\u0438\u044F, \u0441\u0434\u0430\u0432\u0430\u0439\u0442\u0435 \u0440\u0435\u0437\u0443\u043B\u044C\u0442\u0430\u0442 \u0438 \u043F\u043E\u043B\u0443\u0447\u0430\u0439\u0442\u0435 \u043F\u043E\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043D\u043D\u044B\u0439 \u043A\u0435\u0439\u0441.", r: [["\u041F\u0440\u0438\u0433\u043B\u0430\u0448\u0435\u043D\u0438\u0435", "\u0410\u0432\u0442\u043E\u043E\u0442\u0432\u0435\u0442\u044B"], ["\u0421\u0440\u043E\u043A", "3 \u043D\u0435\u0434\u0435\u043B\u0438"], ["\u0421\u0443\u043C\u043C\u0430", "54 000 \u20BD"], ["\u041A\u0435\u0439\u0441", "\u043F\u043E\u0441\u043B\u0435 \u043F\u0440\u0438\u0451\u043C\u043A\u0438"]], p: ["\u041A\u043E\u043D\u043A\u0443\u0440\u0435\u043D\u0446\u0438\u044F \u0438\u0434\u0451\u0442 \u0437\u0430 \u0440\u0435\u0437\u0443\u043B\u044C\u0442\u0430\u0442, \u043D\u0435 \u0437\u0430 \u0446\u0435\u043D\u0443", "\u0414\u0436\u0443\u043D\u0443 \u043D\u0443\u0436\u043D\u0430 \u043F\u043E\u0434\u0437\u0430\u0434\u0430\u0447\u0430 \u043E\u0442 \u043D\u0430\u0441\u0442\u0430\u0432\u043D\u0438\u043A\u0430"], a: "\u041F\u043E\u0441\u043C\u043E\u0442\u0440\u0435\u0442\u044C \u0441\u0434\u0435\u043B\u043A\u0443", to: "#deal" },
    m: { t: "\u0412\u0435\u0434\u0438\u0442\u0435 \u0434\u0436\u0443\u043D\u043E\u0432 \u043A \u043F\u0435\u0440\u0432\u043E\u043C\u0443 \u043A\u0435\u0439\u0441\u0443", d: "\u041F\u043E\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0430\u0439\u0442\u0435 \u0443\u0441\u043B\u043E\u0432\u0438\u044F, \u043D\u0430\u0437\u043D\u0430\u0447\u0430\u0439\u0442\u0435 \u043F\u043E\u0434\u0437\u0430\u0434\u0430\u0447\u0438 \u0438 \u043F\u0440\u043E\u0432\u0435\u0440\u044F\u0439\u0442\u0435 \u0441\u0434\u0430\u0447\u0443 \u043F\u043E \u0447\u0435\u043A-\u043B\u0438\u0441\u0442\u0443.", r: [["\u041A\u043E\u043C\u0430\u043D\u0434\u0430", "2 \u0434\u0436\u0443\u043D\u0430"], ["\u041F\u043E\u0434\u0437\u0430\u0434\u0430\u0447\u0430", "\u0440\u0430\u0437\u043C\u0435\u0442\u043A\u0430 500"], ["\u041D\u0430 \u043F\u0440\u043E\u0432\u0435\u0440\u043A\u0435", "1 \u0441\u0434\u0430\u0447\u0430"], ["\u0414\u043E\u043B\u044F", "15% \u0440\u0435\u0437\u0435\u0440\u0432\u0430"]], p: ["\u0417\u0430\u043A\u0430\u0437\u0447\u0438\u043A \u0432\u0438\u0434\u0438\u0442 \u0432\u0430\u0448\u0435 \u0437\u0430\u043A\u043B\u044E\u0447\u0435\u043D\u0438\u0435", "\u0414\u043E\u043B\u044F \u0444\u0438\u043A\u0441\u0438\u0440\u0443\u0435\u0442\u0441\u044F \u0432 \u0443\u0441\u043B\u043E\u0432\u0438\u044F\u0445"], a: "\u041F\u043E\u0441\u043C\u043E\u0442\u0440\u0435\u0442\u044C \u0441\u0434\u0435\u043B\u043A\u0443", to: "#deal" }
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
      auto = false;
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
    { t: "\u0421\u043E\u0433\u043B\u0430\u0441\u043E\u0432\u0430\u043D\u0438\u0435 \u0443\u0441\u043B\u043E\u0432\u0438\u0439", s: "\u0423\u0441\u043B\u043E\u0432\u0438\u044F", a: { c: "\u0421\u043E\u0445\u0440\u0430\u043D\u0438\u0442\u0435 \u0443\u0441\u043B\u043E\u0432\u0438\u044F \u0438 \u0434\u043E\u0436\u0434\u0438\u0442\u0435\u0441\u044C \u0441\u043E\u0433\u043B\u0430\u0441\u0438\u044F \u0434\u0432\u043E\u0438\u0445", p: "\u041F\u043E\u0434\u0442\u0432\u0435\u0440\u0434\u0438\u0442\u0435 \u0443\u0441\u043B\u043E\u0432\u0438\u044F", m: "\u041F\u043E\u0434\u0442\u0432\u0435\u0440\u0434\u0438\u0442\u0435 \u0443\u0441\u043B\u043E\u0432\u0438\u044F" }, n: "\u0418\u0437\u043C\u0435\u043D\u0435\u043D\u0438\u0435 \u0443\u0441\u043B\u043E\u0432\u0438\u0439 \u0441\u0431\u0440\u0430\u0441\u044B\u0432\u0430\u0435\u0442 \u0441\u043E\u0433\u043B\u0430\u0441\u0438\u044F \u0438\u0441\u043F\u043E\u043B\u043D\u0438\u0442\u0435\u043B\u044F \u0438 \u043D\u0430\u0441\u0442\u0430\u0432\u043D\u0438\u043A\u0430." },
    { t: "\u041E\u043F\u043B\u0430\u0442\u0430 \u0437\u0430\u0440\u0435\u0437\u0435\u0440\u0432\u0438\u0440\u043E\u0432\u0430\u043D\u0430", s: "\u0420\u0435\u0437\u0435\u0440\u0432", a: { c: "\u041C\u043E\u0436\u043D\u043E \u0432\u0435\u0440\u043D\u0443\u0442\u044C \u0440\u0435\u0437\u0435\u0440\u0432 \u0441 \u043F\u0440\u0438\u0447\u0438\u043D\u043E\u0439", p: "\u0421\u0434\u0430\u0439\u0442\u0435 \u0440\u0430\u0431\u043E\u0442\u0443", m: "\u041D\u0430\u0437\u043D\u0430\u0447\u044C\u0442\u0435 \u043F\u043E\u0434\u0437\u0430\u0434\u0430\u0447\u0443" }, n: "\u0421\u0443\u043C\u043C\u0430 \u043B\u0435\u0436\u0438\u0442 \u0443 \u043F\u043B\u043E\u0449\u0430\u0434\u043A\u0438, \u0438\u0441\u043F\u043E\u043B\u043D\u0438\u0442\u0435\u043B\u044C \u0435\u0451 \u043F\u043E\u043A\u0430 \u043D\u0435 \u043F\u043E\u043B\u0443\u0447\u0438\u043B." },
    { t: "\u0420\u0435\u0437\u0443\u043B\u044C\u0442\u0430\u0442 \u043D\u0430 \u043F\u0440\u043E\u0432\u0435\u0440\u043A\u0435", s: "\u041F\u0440\u043E\u0432\u0435\u0440\u043A\u0430", a: { c: "\u0416\u0434\u0438\u0442\u0435 \u0437\u0430\u043A\u043B\u044E\u0447\u0435\u043D\u0438\u044F \u043D\u0430\u0441\u0442\u0430\u0432\u043D\u0438\u043A\u0430", p: "\u0416\u0434\u0438\u0442\u0435 \u043F\u0440\u043E\u0432\u0435\u0440\u043A\u0438", m: "\u041F\u0440\u043E\u0432\u0435\u0440\u044C\u0442\u0435 \u043F\u043E \u0447\u0435\u043A-\u043B\u0438\u0441\u0442\u0443" }, n: "\u041D\u0430\u0441\u0442\u0430\u0432\u043D\u0438\u043A \u0437\u0430\u043F\u043E\u043B\u043D\u044F\u0435\u0442 \u0447\u0435\u043A-\u043B\u0438\u0441\u0442 \u0438 \u043F\u0438\u0448\u0435\u0442 \u0437\u0430\u043A\u043B\u044E\u0447\u0435\u043D\u0438\u0435." },
    { t: "\u041D\u0430\u0441\u0442\u0430\u0432\u043D\u0438\u043A \u043F\u0440\u043E\u0432\u0435\u0440\u0438\u043B", s: "\u0417\u0430\u043A\u043B\u044E\u0447\u0435\u043D\u0438\u0435", a: { c: "\u041F\u0440\u0438\u043C\u0438\u0442\u0435 \u0440\u0430\u0431\u043E\u0442\u0443 \u0438\u043B\u0438 \u0432\u0435\u0440\u043D\u0438\u0442\u0435 \u043D\u0430 \u0434\u043E\u0440\u0430\u0431\u043E\u0442\u043A\u0443", p: "\u0416\u0434\u0438\u0442\u0435 \u0440\u0435\u0448\u0435\u043D\u0438\u044F \u0437\u0430\u043A\u0430\u0437\u0447\u0438\u043A\u0430", m: "\u0420\u0435\u0437\u0443\u043B\u044C\u0442\u0430\u0442 \u043F\u0435\u0440\u0435\u0434\u0430\u043D" }, n: "\u0417\u0430\u043A\u0430\u0437\u0447\u0438\u043A \u0432\u0438\u0434\u0438\u0442 \u0437\u0430\u043A\u043B\u044E\u0447\u0435\u043D\u0438\u0435 \u0438 \u0432\u0435\u0440\u0441\u0438\u044E \u0441\u0434\u0430\u0447\u0438." },
    { t: "\u0420\u0430\u0431\u043E\u0442\u0430 \u043F\u0440\u0438\u043D\u044F\u0442\u0430", s: "\u041F\u0440\u0438\u0451\u043C\u043A\u0430", a: { c: "\u0420\u0430\u0441\u043F\u0440\u0435\u0434\u0435\u043B\u0438\u0442\u0435 \u0432\u044B\u043F\u043B\u0430\u0442\u0443", p: "\u041A\u0435\u0439\u0441 \u043F\u043E\u044F\u0432\u0438\u043B\u0441\u044F \u0432 \u0432\u0430\u0448\u0435\u043C \u043F\u043E\u0440\u0442\u0444\u043E\u043B\u0438\u043E", m: "\u0416\u0434\u0438\u0442\u0435 \u0440\u0430\u0441\u043F\u0440\u0435\u0434\u0435\u043B\u0435\u043D\u0438\u044F" }, n: "\u0412 \u043F\u043E\u0440\u0442\u0444\u043E\u043B\u0438\u043E \u0438\u0441\u043F\u043E\u043B\u043D\u0438\u0442\u0435\u043B\u044F \u043E\u0434\u0438\u043D \u043F\u043E\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043D\u043D\u044B\u0439 \u043A\u0435\u0439\u0441." },
    { t: "\u0412\u044B\u043F\u043B\u0430\u0442\u0430 \u0440\u0430\u0441\u043F\u0440\u0435\u0434\u0435\u043B\u0435\u043D\u0430", s: "\u0412\u044B\u043F\u043B\u0430\u0442\u0430", a: { c: "\u0418\u0441\u0442\u043E\u0440\u0438\u044F \u0438 \u0440\u0430\u0441\u0447\u0451\u0442 \u043E\u0441\u0442\u0430\u044E\u0442\u0441\u044F \u0434\u043E\u0441\u0442\u0443\u043F\u043D\u044B", p: "\u041A\u0435\u0439\u0441 \u043E\u0441\u0442\u0430\u0451\u0442\u0441\u044F \u0432 \u043F\u043E\u0440\u0442\u0444\u043E\u043B\u0438\u043E", m: "\u0414\u043E\u043B\u044F \u043F\u043E\u043B\u0443\u0447\u0435\u043D\u0430" }, n: "\u0424\u0438\u043D\u0430\u043B\u044C\u043D\u044B\u0439 \u0441\u0442\u0430\u0442\u0443\u0441 \u0441\u0434\u0435\u043B\u043A\u0438." }
  ];
  const BR = { rework: { t: "\u041D\u0430 \u0434\u043E\u0440\u0430\u0431\u043E\u0442\u043A\u0435", a: { c: "\u041C\u043E\u0436\u043D\u043E \u0432\u0435\u0440\u043D\u0443\u0442\u044C \u0440\u0435\u0437\u0435\u0440\u0432", p: "\u0421\u0434\u0430\u0439\u0442\u0435 \u043D\u043E\u0432\u0443\u044E \u0432\u0435\u0440\u0441\u0438\u044E", m: "\u0423\u0442\u043E\u0447\u043D\u0438\u0442\u0435 \u043D\u0430\u0437\u043D\u0430\u0447\u0435\u043D\u0438\u0435" }, n: "\u0417\u0430\u043C\u0435\u0447\u0430\u043D\u0438\u0435 \u0432\u0438\u0434\u043D\u043E \u0432 \u0438\u0441\u0442\u043E\u0440\u0438\u0438 \u0441\u0434\u0430\u0447\u0438." }, refund: { t: "\u0420\u0435\u0437\u0435\u0440\u0432 \u0432\u043E\u0437\u0432\u0440\u0430\u0449\u0451\u043D", a: { c: "\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0439 \u043D\u0435\u0442", p: "\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0439 \u043D\u0435\u0442", m: "\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0439 \u043D\u0435\u0442" }, n: "\u0421\u0443\u043C\u043C\u0430 \u0438 \u043F\u0440\u0438\u0447\u0438\u043D\u0430 \u0432\u043E\u0437\u0432\u0440\u0430\u0442\u0430 \u0441\u043E\u0445\u0440\u0430\u043D\u0435\u043D\u044B. \u041A\u0435\u0439\u0441 \u043D\u0435 \u0441\u043E\u0437\u0434\u0430\u0451\u0442\u0441\u044F." } };
  const NX = ["\u0417\u0430\u0440\u0435\u0437\u0435\u0440\u0432\u0438\u0440\u043E\u0432\u0430\u0442\u044C \u043E\u043F\u043B\u0430\u0442\u0443", "\u0421\u0434\u0430\u0442\u044C \u0440\u0430\u0431\u043E\u0442\u0443", "\u041F\u0435\u0440\u0435\u0434\u0430\u0442\u044C \u0437\u0430\u043A\u0430\u0437\u0447\u0438\u043A\u0443", "\u041F\u0440\u0438\u043D\u044F\u0442\u044C \u0440\u0430\u0431\u043E\u0442\u0443", "\u0420\u0430\u0441\u043F\u0440\u0435\u0434\u0435\u043B\u0438\u0442\u044C \u0432\u044B\u043F\u043B\u0430\u0442\u0443"];
  let i = 0, br = null, cons = { c: 0, p: 0, m: 0 }, auto = true, lastKey = "", amtPrev = 0;
  $("#sns").innerHTML = S.map((s, k) => `<button class="sn" data-k="${k}"><i></i><span>${s.s}</span></button>`).join("");
  function rd() {
    const st = br ? BR[br] : S[i], all = cons.c && cons.p && cons.m, B = +$("#bud").value;
    $$(".sn").forEach((b, k) => {
      b.classList.toggle("dn", br !== "refund" && k < i);
      b.classList.toggle("cu", k === i && !br);
    });
    $("#trf").style.width = (br === "refund" ? 0 : i / 5 * 100) + "%";
    const key = br || i;
    if (key !== lastKey) {
      lastKey = key;
      const e = $("#stt");
      e.textContent = st.t;
      e.style.animation = "none";
      void e.offsetWidth;
      e.style.animation = "";
    }
    $("#stn").textContent = st.a[role] + ". " + st.n;
    $("#sws").innerHTML = i === 0 && !br ? ["c", "p", "m"].map((r) => `<div class="swr"><span>${N[r]} \u0441\u043E\u0433\u043B\u0430\u0441\u0435\u043D</span><button class="tg" role="switch" aria-checked="${!!cons[r]}" aria-label="${N[r]}: \u0441\u043E\u0433\u043B\u0430\u0441\u0438\u0435" data-r="${r}"></button></div>`).join("") : "";
    let h = "";
    if (i < 5 && !br) h += `<button class="pill" id="adv" ${i === 0 && !all ? "disabled" : ""}>${NX[i]}</button>`;
    if (br === "rework") h += '<button class="pill" id="adv2">\u0421\u0434\u0430\u0442\u044C \u043D\u043E\u0432\u0443\u044E \u0432\u0435\u0440\u0441\u0438\u044E</button>';
    if ((i === 2 || i === 3) && !br) h += '<button class="pill g" id="rw">\u0412\u0435\u0440\u043D\u0443\u0442\u044C \u043D\u0430 \u0434\u043E\u0440\u0430\u0431\u043E\u0442\u043A\u0443</button>';
    if (i === 1 || br === "rework") h += '<button class="pill g" id="rf">\u0412\u0435\u0440\u043D\u0443\u0442\u044C \u0440\u0435\u0437\u0435\u0440\u0432</button>';
    h += '<button class="pill g" id="rs">\u041D\u0430\u0447\u0430\u0442\u044C \u0437\u0430\u043D\u043E\u0432\u043E</button>';
    $("#acts").innerHTML = h;
    const to = br === "refund" || i === 0 ? 0 : B;
    tw(amtPrev, to, 700, (v) => $("#amt").textContent = fmt(v));
    amtPrev = to;
    $("#amtl").textContent = br === "refund" ? "\u0420\u0435\u0437\u0435\u0440\u0432 \u0432\u043E\u0437\u0432\u0440\u0430\u0449\u0451\u043D \u0437\u0430\u043A\u0430\u0437\u0447\u0438\u043A\u0443" : i === 0 ? "\u041E\u043F\u043B\u0430\u0442\u0430 \u0435\u0449\u0451 \u043D\u0435 \u0437\u0430\u0440\u0435\u0437\u0435\u0440\u0432\u0438\u0440\u043E\u0432\u0430\u043D\u0430" : i === 5 ? "\u0412\u044B\u043F\u043B\u0430\u0442\u0430 \u0440\u0430\u0441\u043F\u0440\u0435\u0434\u0435\u043B\u0435\u043D\u0430. \u041F\u043E\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043D\u043D\u044B\u0439 \u043A\u0435\u0439\u0441: 1" : i === 4 ? "\u041F\u0440\u0438\u043D\u044F\u0442\u043E. \u041F\u043E\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043D\u043D\u044B\u0439 \u043A\u0435\u0439\u0441: 1" : "\u0414\u0435\u043C\u043E-\u043E\u043F\u043B\u0430\u0442\u0430 \u0432 \u0440\u0435\u0437\u0435\u0440\u0432\u0435";
    $$(".tg").forEach((b) => b.onclick = () => {
      auto = false;
      cons[b.dataset.r] ^= 1;
      rd();
    });
    const on = (id, f) => {
      const e = $(id);
      if (e) e.onclick = () => {
        auto = false;
        f();
        rd();
      };
    };
    on("#adv", () => i++);
    on("#adv2", () => {
      br = null;
      i = 2;
    });
    on("#rw", () => br = "rework");
    on("#rf", () => br = "refund");
    on("#rs", () => {
      i = 0;
      br = null;
      cons = { c: 0, p: 0, m: 0 };
    });
  }
  $("#sns").onclick = (e) => {
    const b = e.target.closest(".sn");
    if (!b || br === "refund") return;
    const k = +b.dataset.k;
    if (k <= i) {
      auto = false;
      i = k;
      br = null;
      if (!k) cons = { c: 0, p: 0, m: 0 };
      rd();
    }
  };
  new IntersectionObserver((e, o) => {
    if (e[0].isIntersecting) {
      o.disconnect();
      if (RM) return;
      [() => cons.c = 1, () => cons.p = 1, () => cons.m = 1, () => i = 1, () => i = 2].forEach((f, k) => setTimeout(() => {
        if (!auto || !root.isConnected) return;
        f();
        rd();
      }, 800 + k * 900));
    }
  }, { threshold: 0.5 }).observe($("#deal"));
  const CK = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10.5l4 4 8-9" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const Q = [["\u0427\u0442\u043E \u043E\u0442\u043D\u0438\u043C\u0430\u0435\u0442 \u0431\u043E\u043B\u044C\u0448\u0435 \u0432\u0441\u0435\u0433\u043E \u0432\u0440\u0435\u043C\u0435\u043D\u0438?", ["\u041E\u0442\u0432\u0435\u0442\u044B \u043A\u043B\u0438\u0435\u043D\u0442\u0430\u043C \u0432\u0440\u0443\u0447\u043D\u0443\u044E", "\u041E\u0448\u0438\u0431\u043A\u0438 \u0432 \u043F\u0440\u0430\u0439\u0441-\u043B\u0438\u0441\u0442\u0430\u0445", "\u0421\u0431\u043E\u0440\u043A\u0430 \u043E\u0442\u0447\u0451\u0442\u043E\u0432"]], ["\u0415\u0441\u0442\u044C \u0437\u0430\u043C\u0435\u0440 \u0441\u0435\u0439\u0447\u0430\u0441?", ["\u0414\u0430, \u0435\u0441\u0442\u044C \u0446\u0438\u0444\u0440\u044B", "\u0417\u0430\u043C\u0435\u0440\u0430 \u043D\u0435\u0442"]], ["\u041A\u0430\u043A\u0438\u0435 \u0434\u0430\u043D\u043D\u044B\u0435 \u0434\u043E\u0441\u0442\u0443\u043F\u043D\u044B?", ["\u0412\u044B\u0433\u0440\u0443\u0437\u043A\u0430 CSV", "\u0414\u0430\u043D\u043D\u044B\u0445 \u043F\u043E\u043A\u0430 \u043D\u0435\u0442"]]];
  const PN = [["\u0410\u0432\u0442\u043E\u043E\u0442\u0432\u0435\u0442\u044B \u043D\u0430 \u0442\u0438\u043F\u043E\u0432\u044B\u0435 \u043E\u0431\u0440\u0430\u0449\u0435\u043D\u0438\u044F", "\u0434\u043E\u043B\u044F \u043E\u0431\u0440\u0430\u0449\u0435\u043D\u0438\u0439, \u043E\u0431\u0440\u0430\u0431\u043E\u0442\u0430\u043D\u043D\u044B\u0445 \u0432\u0440\u0443\u0447\u043D\u0443\u044E", "\u0441\u043D\u0438\u0437\u0438\u0442\u044C \u0441 42% \u0434\u043E 20%"], ["\u041F\u0440\u043E\u0432\u0435\u0440\u043A\u0430 \u043F\u0440\u0430\u0439\u0441-\u043B\u0438\u0441\u0442\u043E\u0432 \u043F\u0435\u0440\u0435\u0434 \u043F\u0443\u0431\u043B\u0438\u043A\u0430\u0446\u0438\u0435\u0439", "\u0434\u043E\u043B\u044F \u043F\u043E\u0437\u0438\u0446\u0438\u0439 \u0441 \u043E\u0448\u0438\u0431\u043A\u0430\u043C\u0438", "\u0441\u043D\u0438\u0437\u0438\u0442\u044C \u0441 8% \u0434\u043E 2%"], ["\u0410\u0432\u0442\u043E\u0441\u0431\u043E\u0440\u043A\u0430 \u0435\u0436\u0435\u043D\u0435\u0434\u0435\u043B\u044C\u043D\u043E\u0433\u043E \u043E\u0442\u0447\u0451\u0442\u0430", "\u0447\u0430\u0441\u044B \u043D\u0430 \u043F\u043E\u0434\u0433\u043E\u0442\u043E\u0432\u043A\u0443 \u043E\u0442\u0447\u0451\u0442\u0430", "\u0441\u043E\u043A\u0440\u0430\u0442\u0438\u0442\u044C \u0441 6 \u0434\u043E 1 \u0447\u0430\u0441\u0430"]];
  const CD = [["\u0414\u0430\u0440\u044C\u044F \u041D., middle", "90 000 \u20BD, 3 \u043D\u0435\u0434\u0435\u043B\u0438", "\u041F\u0440\u0430\u0432\u0438\u043B\u0430 \u0438 \u0448\u0430\u0431\u043B\u043E\u043D\u044B \u043E\u0442\u0432\u0435\u0442\u043E\u0432", 0], ["\u041A\u043E\u043C\u0430\u043D\u0434\u0430 \xAB\u0411\u0440\u0438\u0437\xBB", "120 000 \u20BD, 4 \u043D\u0435\u0434\u0435\u043B\u0438", "\u041E\u0431\u0443\u0447\u0435\u043D\u0438\u0435 \u043A\u043B\u0430\u0441\u0441\u0438\u0444\u0438\u043A\u0430\u0442\u043E\u0440\u0430", 0], ["\u0410\u0440\u0442\u0451\u043C \u041A., junior", "54 000 \u20BD, 3 \u043D\u0435\u0434\u0435\u043B\u0438", "\u041F\u043E\u0434\u0437\u0430\u0434\u0430\u0447\u0430: \u0440\u0430\u0437\u043C\u0435\u0442\u043A\u0430 500 \u043E\u0431\u0440\u0430\u0449\u0435\u043D\u0438\u0439. \u041D\u0430\u0432\u044B\u043A \u043F\u043E\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043D", 1]];
  let sel = [0, 0, 0], inv = [0, 0, 0], pv = [];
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
    const p = PN[sel[0]], v = [p[0] + ": \u043F\u0438\u043B\u043E\u0442 \u043D\u0430 \u0447\u0430\u0441\u0442\u0438 \u043F\u043E\u0442\u043E\u043A\u0430", sel[1] ? "\u041D\u0443\u0436\u0435\u043D \u0437\u0430\u043C\u0435\u0440: \u0448\u0430\u0433 \xAB\u043F\u043E\u0441\u0447\u0438\u0442\u0430\u0442\u044C \u043F\u043E\u043A\u0430\u0437\u0430\u0442\u0435\u043B\u044C \u0437\u0430 \u0434\u0432\u0435 \u043D\u0435\u0434\u0435\u043B\u0438\xBB \u0434\u043E\u0431\u0430\u0432\u043B\u0435\u043D \u0432 \u043F\u043B\u0430\u043D" : p[1], p[2], sel[2] ? "\u0421\u043E\u0431\u0440\u0430\u0442\u044C \u0432\u044B\u0433\u0440\u0443\u0437\u043A\u0443: 200 \u043E\u0431\u0435\u0437\u043B\u0438\u0447\u0435\u043D\u043D\u044B\u0445 \u043F\u0440\u0438\u043C\u0435\u0440\u043E\u0432" : "\u0412\u044B\u0433\u0440\u0443\u0437\u043A\u0430 CSV, 500 \u0441\u0442\u0440\u043E\u043A", "\u041C\u0435\u0442\u0440\u0438\u043A\u0430 \u0434\u043E\u0441\u0442\u0438\u0433\u043D\u0443\u0442\u0430 \u043D\u0430 \u0442\u0435\u0441\u0442\u043E\u0432\u043E\u0439 \u0432\u044B\u0431\u043E\u0440\u043A\u0435, \u0448\u0430\u0433\u0438 \u043F\u0440\u043E\u0432\u0435\u0440\u043A\u0438 \u0432\u043E\u0441\u043F\u0440\u043E\u0438\u0437\u0432\u043E\u0434\u044F\u0442\u0441\u044F", "\u0420\u0430\u0437\u043C\u0435\u0442\u043A\u0430 500 \u043E\u0431\u0440\u0430\u0449\u0435\u043D\u0438\u0439 \u043F\u043E \u0442\u0435\u043C\u0435"], T = ["\u041E\u0431\u044A\u0451\u043C \u0440\u0430\u0431\u043E\u0442", "\u0418\u0441\u0445\u043E\u0434\u043D\u0430\u044F \u043C\u0435\u0442\u0440\u0438\u043A\u0430", "\u0426\u0435\u043B\u044C", "\u0414\u0430\u043D\u043D\u044B\u0435", "\u041A\u0440\u0438\u0442\u0435\u0440\u0438\u0438 \u043F\u0440\u0438\u0451\u043C\u043A\u0438", "\u041F\u043E\u0434\u0437\u0430\u0434\u0430\u0447\u0430 \u0434\u043B\u044F \u0434\u0436\u0443\u043D\u0430"];
    $("#brief").innerHTML = `<h3>\u0427\u0435\u0440\u043D\u043E\u0432\u0438\u043A \u0437\u0430\u0434\u0430\u0447\u0438</h3><dl>${T.map((t, k) => `<dt>${t}</dt><dd class="${pv[k] !== void 0 && pv[k] !== v[k] ? "fl" : ""}">${v[k]}</dd>`).join("")}</dl><ul class="cand">${CD.map((c, k) => `<li><span><b>${c[0]}</b>${c[3] ? '<span class="tag">\u0434\u0436\u0443\u043D</span>' : ""}</span><button class="pill ${inv[k] ? "g" : ""}" data-k="${k}" ${inv[k] ? "disabled" : ""}>${inv[k] ? "\u041F\u0440\u0438\u0433\u043B\u0430\u0448\u0451\u043D" : "\u041F\u0440\u0438\u0433\u043B\u0430\u0441\u0438\u0442\u044C"}</button><small>${c[1]}. ${c[2]}</small></li>`).join("")}</ul>`;
    pv = v;
    $$(".cand button").forEach((b) => b.onclick = () => {
      inv[b.dataset.k] = 1;
      bf();
    });
  }
  function pay() {
    const B = +$("#bud").value, m = +$("#ms").value, C = 2 * Math.PI * 76, v = [B * (0.92 - m / 100), B * m / 100, B * 0.08];
    let c = 0;
    [1, 2, 3].forEach((n, k) => {
      const l = C * v[k] / B, e = $("#s" + n);
      e.style.strokeDasharray = `${Math.max(0, l - 3)} ${C}`;
      e.style.strokeDashoffset = -c;
      c += l;
    });
    $("#tot").textContent = fmt(B);
    $("#budV").textContent = fmt(B);
    $("#msV").textContent = m + "%";
    $("#leg").innerHTML = [["\u041F\u043E\u0434\u0440\u044F\u0434\u0447\u0438\u043A", "#BF5AF2"], ["\u041D\u0430\u0441\u0442\u0430\u0432\u043D\u0438\u043A", "#30C8BE"], ["\u041A\u043E\u043C\u0438\u0441\u0441\u0438\u044F \u043F\u043B\u043E\u0449\u0430\u0434\u043A\u0438", "#8E8E93"]].map((l, k) => `<li style="--k:${l[1]}"><span>${l[0]}</span><b>${fmt(v[k])}</b></li>`).join("");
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
      message.textContent = "\u041A\u043E\u0434 \u0441\u043A\u043E\u043F\u0438\u0440\u043E\u0432\u0430\u043D";
    } catch {
      message.textContent = "\u041D\u0435 \u0443\u0434\u0430\u043B\u043E\u0441\u044C \u0441\u043A\u043E\u043F\u0438\u0440\u043E\u0432\u0430\u0442\u044C. \u0412\u044B\u0434\u0435\u043B\u0438\u0442\u0435 \u043A\u043E\u0434 \u0432\u0440\u0443\u0447\u043D\u0443\u044E";
    }
  };
  const open = () => {
    const code = $("#inp").value.trim();
    if (code) {
      send("resume_code", code);
    } else {
      $("#msg").textContent = "\u0412\u0432\u0435\u0434\u0438\u0442\u0435 \u043A\u043E\u0434 \u0437\u0430\u044F\u0432\u043A\u0438.";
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
      lastRole: current.data.lastRole === "customer" ? "diagnostic" : current.data.lastRole
    });
  }, []);
  useEffect(() => {
    const code = panel.current.querySelector("#code");
    const status = panel.current.querySelector("#msg");
    if (data.code) code.textContent = data.code;
    if (data.resumeError || data.codeIssued) {
      status.className = data.resumeError ? "msg err" : "msg";
      status.textContent = data.resumeError || "\u041A\u043E\u0434 \u0433\u043E\u0442\u043E\u0432. \u041D\u0430\u0436\u043C\u0438\u0442\u0435 \xAB\u0421\u043A\u043E\u043F\u0438\u0440\u043E\u0432\u0430\u0442\u044C \u043A\u043E\u0434\xBB.";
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
