import React, { useEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Check, ChevronDown, ExternalLink } from 'lucide-react';
import { BrandMark, Button } from './controls';

const STEPS = [
  { name: 'Задача', step: 'task', title: 'Опишите задачу' },
  { name: 'Черновик ТЗ', step: 'brief', title: 'Уточните черновик ТЗ' },
  { name: 'Исполнители', step: 'matches', title: 'Сравните исполнителей' },
  { name: 'Пилот', step: 'pilot', title: 'Пилот' },
];

const formatNumber = new Intl.NumberFormat('ru-RU', { maximumSignificantDigits: 16 });

function Field({ title, hint, multiline = false, name, ...props }) {
  const id = `customer-field-${name}`;
  const Control = multiline ? 'textarea' : 'input';
  return <div className="customer-field">
    <label htmlFor={id}>{title}{props.required ? '' : <span> · необязательно</span>}</label>
    <Control name={name} id={id} aria-describedby={hint ? `${id}-hint` : undefined} {...props} />
    {hint && <small id={`${id}-hint`}>{hint}</small>}
  </div>;
}

function Primary({ children, ...props }) {
  return <Button className="customer-primary" {...props}>{children}<ArrowRight size={18} aria-hidden="true" /></Button>;
}

function Back({ children = 'Назад', ...props }) {
  return <Button className="customer-secondary" {...props}><ArrowLeft size={17} aria-hidden="true" />{children}</Button>;
}

function Task({ data, act, busy }) {
  const [problem, setProblem] = useState(data.problem);
  return <form className="customer-panel" onSubmit={(event) => { event.preventDefault(); act('next', { problem }); }}>
    <h2>Что нужно решить?</h2>
    <Field title="Описание проблемы" name="problem" multiline required rows={6} maxLength={1000}
      hint="Опишите, что происходит сейчас и какой результат нужен. Используйте вымышленные данные."
      placeholder="Например, заявки из CRM распределяются вручную и часть обращений остаётся без ответа."
      value={problem} onChange={(event) => setProblem(event.target.value)} disabled={busy} />
    <div className="customer-actions">
      <Primary type="submit" disabled={busy}>Перейти к черновику ТЗ</Primary>
      <Button className="customer-secondary" disabled={busy} onClick={() => setProblem(data.example)}>Подставить пример</Button>
    </div>
  </form>;
}

function SkillOptions({ legend, help, name, skills, selected, busy }) {
  return <fieldset className="customer-skill-options" disabled={busy}>
    <legend>{legend}</legend><p className="customer-muted">{help}</p>
    <div className="customer-skills">
      {Object.entries(skills).map(([value, label]) => <label key={value}>
        <input type="checkbox" name={name} value={value} defaultChecked={selected.includes(value)} />{label}
      </label>)}
    </div>
  </fieldset>;
}

function Brief({ data, act, busy }) {
  function collect(form) {
    const fields = new FormData(form);
    return {
      goal: fields.get('goal'), data: fields.get('data'), criterion: fields.get('criterion'),
      required: fields.getAll('required'), preferred: fields.getAll('preferred'),
    };
  }
  return <form className="customer-panel" onSubmit={(event) => { event.preventDefault(); act('search', collect(event.currentTarget)); }}>
    <Field title="Цель" name="goal" multiline required rows={2} maxLength={1000} defaultValue={data.draft.goal} disabled={busy} />
    <Field title="Доступные данные" name="data" multiline rows={2} maxLength={500} defaultValue={data.draft.data}
      placeholder="Например, выгрузка CRM за месяц" disabled={busy} />
    <Field title="Критерий приёмки" name="criterion" multiline rows={2} maxLength={500} defaultValue={data.draft.criterion}
      placeholder="Например, 95% заявок попадают в правильный отдел" disabled={busy} />
    <details className="customer-details" open>
      <summary>Навыки для подбора <ChevronDown size={18} aria-hidden="true" /></summary>
      <SkillOptions legend="Обязательные" name="required" help="Исполнитель должен указать все выбранные навыки."
        skills={data.skills} selected={data.required} busy={busy} />
      <SkillOptions legend="Желательные" name="preferred" help="Влияют на порядок выдачи. Проверьте навыки, предложенные по описанию."
        skills={data.skills} selected={data.preferred} busy={busy} />
    </details>
    <p className="customer-muted">При подключённом семантическом поиске текст задачи и ТЗ отправляется в Yandex AI Studio. Контактные поля заполняются отдельно.</p>
    <div className="customer-actions">
      <Primary type="submit" disabled={busy}>Найти исполнителей</Primary>
      <Back disabled={busy} onClick={(event) => act('back', collect(event.currentTarget.form))}>К описанию задачи</Back>
    </div>
  </form>;
}

function Candidate({ match, skills, choose, busy }) {
  const { profile } = match;
  const evidence = match.case || profile.portfolio;
  const { completed, accepted, reached } = profile.reputation;
  return <article className="customer-candidate">
    <div className="customer-candidate-main">
      <p className="customer-muted">{profile.kind}{profile.demo && ' · Демо-профиль'}</p>
      <h2>{profile.name}</h2>
      <p>{profile.description}</p>
      {match.skills.length > 0 && <p><strong>Совпали навыки</strong> {match.skills.map((id) => skills[id]).join(', ')}</p>}
      {profile.passed_testing_demo && <p className="customer-muted">Пройдена демо-проверка тестирования переходов</p>}
      {evidence && <div className="customer-evidence">
        <p className="customer-muted">{evidence.kind === 'pet' ? 'Пет-проект' : 'Похожий кейс'}</p>
        <strong>{evidence.title}</strong><p>{evidence.description}</p>
        {evidence.url && <a href={evidence.url} target="_blank" rel="noreferrer">Репозиторий <ExternalLink size={15} aria-hidden="true" /></a>}
      </div>}
    </div>
    <div className="customer-candidate-side">
      <h3>Результаты пилотов</h3>
      {completed ? <><p><strong>{accepted} из {completed}</strong> завершённых приняты</p>
        {accepted > 0 && <p>В {reached} из {accepted} принятых достигнут KPI</p>}</> : <p>Пилотов пока нет</p>}
      {profile.demo && <p className="customer-muted">Демо-статистика</p>}
      <Primary disabled={busy} onClick={() => choose(profile.id)} aria-label={`Выбрать исполнителя ${profile.name}`}>Выбрать</Primary>
    </div>
  </article>;
}

function Matches({ data, act, busy }) {
  const { matches, mode } = data;
  return <section aria-label="Результаты подбора">
    {mode === 'skills' && <p className="customer-mode">Подбор по навыкам. Семантический поиск для этого запуска не настроен.</p>}
    {mode === 'skills_unavailable' && <p className="customer-mode">Yandex AI Studio временно недоступен. Показаны совпадения по навыкам.</p>}
    <div className="customer-results">
      {matches.map((match) => <Candidate key={match.profile.id} match={match} skills={data.skills}
        busy={busy} choose={(contractor) => act('choose', { contractor })} />)}
      {matches.length === 0 && <div className="customer-panel">
        <h2>Подходящих исполнителей пока нет</h2>
        <p>{mode === 'no_eligible' ? 'В каталоге нет исполнителя со всеми обязательными навыками.' : 'Уточните задачу или выберите навыки, чтобы запустить подбор ещё раз.'}</p>
      </div>}
    </div>
    <div className="customer-actions"><Back disabled={busy} onClick={() => act('back')}>К черновику ТЗ</Back></div>
  </section>;
}

function Contact({ data, act, busy }) {
  const profile = data.matches.find((match) => match.profile.id === data.selection).profile;
  return <form className="customer-panel" onSubmit={(event) => {
    event.preventDefault();
    act('create', Object.fromEntries(new FormData(event.currentTarget)));
  }}>
    <p className="customer-selection"><strong>{profile.name}</strong> · {profile.kind}{profile.demo && ' · Демо-профиль'}</p>
    <div className="customer-field-grid">
      <Field title="Название компании" name="company" required maxLength={120} defaultValue={data.contact.company} disabled={busy} />
      <Field title="Рабочая почта" name="email" type="email" required maxLength={254} defaultValue={data.contact.email}
        placeholder="team@example.com" disabled={busy} />
    </div>
    <h2>Как измерим результат?</h2>
    <Field title="Показатель KPI" name="metric" required maxLength={120} placeholder="Доля потерянных переходов, %" disabled={busy} />
    <div className="customer-field-grid">
      <div className="customer-field"><label htmlFor="customer-direction">Условие достижения</label>
        <select id="customer-direction" name="direction" disabled={busy} defaultValue="min">
          <option value="min">Не выше целевого значения</option><option value="max">Не ниже целевого значения</option>
        </select>
      </div>
      <Field title="Целевое значение" name="target" inputMode="decimal" required maxLength={32} placeholder="Например, 5" disabled={busy} />
    </div>
    <p className="customer-muted">Используйте вымышленные контактные данные. Фактическое значение сравним с целью при приёмке.</p>
    <div className="customer-actions">
      <Primary type="submit" disabled={busy}>Создать пилот</Primary>
      <Back disabled={busy} onClick={() => act('back')}>К исполнителям</Back>
    </div>
  </form>;
}

const PILOT_STATUS = {
  active: 'Ждёт отчёта', submitted: 'На приёмке', accepted: 'Пилот принят', rejected: 'Пилот отклонён',
};

function Pilot({ data, act, busy }) {
  const pilot = data.pilot;
  const finished = ['accepted', 'rejected'].includes(pilot.status);
  return <section className="customer-panel" aria-label="Состояние пилота">
    <div className="customer-pilot-header"><h2>{pilot.name}</h2><span>{PILOT_STATUS[pilot.status]}</span></div>
    <dl className="customer-kpi">
      <div><dt>Показатель KPI</dt><dd>{pilot.metric}</dd></div>
      <div><dt>Цель</dt><dd>{pilot.direction === 'min' ? '≤' : '≥'} {formatNumber.format(pilot.target)}</dd></div>
      {pilot.result !== null && <div><dt>Факт</dt><dd>{formatNumber.format(pilot.result)} · {pilot.reached ? 'KPI достигнут' : 'KPI не достигнут'}</dd></div>}
    </dl>
    {pilot.report && <div className="customer-evidence"><h3>Отчёт исполнителя</h3><p>{pilot.report}</p></div>}
    {pilot.status === 'active' && <div className="customer-actions">
      {pilot.demo
        ? <Primary disabled={busy} onClick={() => act('simulate')}>Смоделировать отчёт</Primary>
        : <Primary disabled={busy} onClick={() => act('refresh')}>Проверить статус</Primary>}
    </div>}
    {pilot.status === 'submitted' && <div className="customer-actions">
      <Primary disabled={busy} onClick={() => act('accept')}>Принять пилот</Primary>
      <Button className="customer-secondary" disabled={busy} onClick={() => act('reject')}>Отклонить пилот</Button>
    </div>}
    {finished && <div className="customer-actions"><Primary disabled={busy} onClick={() => act('new')}>Описать новую задачу</Primary></div>}
  </section>;
}

const SCREENS = { task: Task, brief: Brief, matches: Matches, contact: Contact, pilot: Pilot };

export function CustomerPortal({ data, send }) {
  const [pending, setPending] = useState(null);
  const heading = useRef(null);
  const busy = pending !== null && pending.id !== data.lastEvent;
  const activeStep = STEPS.findIndex(({ step }) => step === (data.step === 'contact' ? 'pilot' : data.step));
  const title = data.step === 'contact' ? 'Согласуйте пилот' : STEPS[activeStep].title;
  const Screen = SCREENS[data.step];

  useEffect(() => { heading.current?.focus(); }, [data.step]);

  function act(action, payload = {}) {
    if (busy) return;
    const event = { id: crypto.randomUUID(), action, payload };
    setPending(event);
    send(event);
  }

  return <main className="pilot customer-portal" data-role="customer" lang="ru">
    <header className="pilot-header pilot-frame customer-header">
      <Button className="pilot-brand" disabled={busy} onClick={() => act('home')} aria-label="Микропилот — на главную"><BrandMark />Микропилот</Button>
      <span className="pilot-region">ИТ-проекты Кубани</span>
      <span className="customer-header-label">Кабинет компании</span>
    </header>
    <div className="customer-banner">
      <div className="customer-frame"><h1 tabIndex={-1} ref={heading}>{title}</h1>
        <ol className="customer-progress" aria-label="Этапы подбора">
          {STEPS.map(({ name }, index) => <li key={name} aria-current={index === activeStep ? 'step' : undefined}>
            {index < activeStep && <Check size={15} aria-hidden="true" />}{name}
          </li>)}
        </ol>
      </div>
    </div>
    <div className="customer-frame customer-content" aria-busy={busy}>
      {data.error && !busy && <p role="alert" className="customer-error">{data.error}</p>}
      <Screen key={data.step} data={data} act={act} busy={busy} />
    </div>
    <p role="status" className="customer-frame customer-status">
      {busy && (pending.action === 'search' ? 'Подбираем исполнителей…' : 'Сохраняем…')}
    </p>
  </main>;
}
