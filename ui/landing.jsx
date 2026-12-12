import React, { useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowUpRight, Check, ChevronDown } from 'lucide-react';
import { roles } from './roles';

function Button({ children, className = '', ...props }) {
  return <button type="button" className={`pilot-button ${className}`} {...props}>{children}</button>;
}

function ExpandableText({ id, className, label, children }) {
  const [open, setOpen] = useState(false);
  return <div className={`${className} ${open ? 'is-open' : ''}`}>
    <button className={`${className}-toggle`} type="button" aria-expanded={open} aria-controls={id}
      onClick={() => setOpen((value) => !value)}>
      {label}<ChevronDown size={17} aria-hidden="true" />
    </button>
    <div className={`${className}-panel`} id={id} aria-hidden={!open} inert={!open}>
      <div className={`${className}-inner`}>{children}</div>
    </div>
  </div>;
}

function RoleTabs({ index, chooseRole }) {
  function navigate(event) {
    const destinations = { ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: roles.length - 1 };
    if (!Object.hasOwn(destinations, event.key)) return;
    event.preventDefault();
    const next = (destinations[event.key] + roles.length) % roles.length;
    chooseRole(next, true);
    event.currentTarget.querySelectorAll('[role="tab"]')[next].focus();
  }

  return <div className="pilot-tabs" role="tablist" aria-label="Выберите сценарий" onKeyDown={navigate}>
    {roles.map(({ id, label }, position) => (
      <Button key={id} id={`pilot-tab-${id}`} role="tab" aria-selected={position === index}
        aria-controls={`pilot-panel-${id}`} tabIndex={position === index ? 0 : -1}
        onClick={(event) => chooseRole(position, event.detail === 0)}>
        {label}
      </Button>
    ))}
  </div>;
}

function WorkspacePreview({ role }) {
  return <figure className="pilot-art" aria-labelledby={'sample-' + role.id}>
    <figcaption className="pilot-art-caption">Пример из кабинета</figcaption>
    <h2 id={'sample-' + role.id}>{role.preview}</h2>
    <p>{role.note}</p>
    <dl>
      {role.previewDetails.map(([label, value]) => <div key={label}>
        <dt>{label}</dt>
        <dd>{value}</dd>
      </div>)}
    </dl>
  </figure>;
}

function RoleSlide({ role, active, register }) {
  return <section className="pilot-slide" id={`pilot-panel-${role.id}`} data-role={role.id} role="tabpanel"
    aria-labelledby={`pilot-tab-${role.id}`} aria-hidden={!active || undefined} inert={!active}>
    <div className="pilot-copy">
      <h1>{role.title}{' '}<span>{role.titleEnd}</span></h1>
      <p>{role.intro}</p>
      <Button className="pilot-primary" onClick={() => register(role.id)}>
        {role.action}<ArrowUpRight size={18} aria-hidden="true" />
      </Button>
    </div>
    <WorkspacePreview role={role} />
  </section>;
}

function RoleBenefits({ role }) {
  return <section className="pilot-benefits pilot-frame" id="pilot-details" aria-labelledby="pilot-details-title" tabIndex={-1}>
    <div className="pilot-benefit-intro">
      <h2 id="pilot-details-title">{role.heading}</h2>
      <ExpandableText id={`scenario-details-${role.id}`} className="pilot-scenario" label="Описание сценария">
        <p>{role.details}</p>
      </ExpandableText>
    </div>
    <ul className="pilot-benefit-list">
      {role.benefits.map(([title, detail], index) => <li key={title}>
        <ExpandableText id={`benefit-details-${role.id}-${index}`} className="pilot-benefit" label={<span role="heading" aria-level="3">{title}</span>}>
          <p>{detail}</p>
        </ExpandableText>
      </li>)}
    </ul>
  </section>;
}

function Landing({ register, lastRole }) {
  const [index, setIndex] = useState(() => Math.max(0, roles.findIndex(({ id }) => id === lastRole)));
  const [instant, setInstant] = useState(false);
  const start = useRef(null);
  const role = roles[index];

  function chooseRole(next, immediate = false) {
    setInstant(immediate);
    setIndex(next);
  }

  function startSwipe(event) {
    if (event.touches.length !== 1) {
      start.current = null;
      return;
    }
    const { clientX, clientY } = event.touches[0];
    start.current = { clientX, clientY, time: performance.now() };
  }

  function finishSwipe(event) {
    const origin = start.current;
    start.current = null;
    if (!origin || event.changedTouches.length !== 1) return;
    const { clientX, clientY } = event.changedTouches[0];
    const distance = clientX - origin.clientX;
    const vertical = Math.abs(clientY - origin.clientY);
    const elapsed = Math.max(1, performance.now() - origin.time);
    const farEnough = Math.abs(distance) >= 55 || (Math.abs(distance) >= 24 && Math.abs(distance) / elapsed > 0.35);
    if (!farEnough || Math.abs(distance) <= vertical * 1.4) return;
    const next = Math.max(0, Math.min(roles.length - 1, index - Math.sign(distance)));
    if (next !== index) chooseRole(next);
  }

  return <main className="pilot" data-role={role.id} lang="ru">
    <header className="pilot-header pilot-frame">
      <a className="pilot-brand" href="#top" aria-label="Микропилот — на главную"><span className="pilot-mark" aria-hidden="true"><i /><i /><i /></span>Микропилот</a>
      <span className="pilot-region">ИТ-проекты Кубани</span>
      <nav className="pilot-nav" aria-label="Основная навигация">
        <a href="#pilot-details">Возможности</a>
        <a href="#pilot-process">Как это работает</a>
      </nav>
    </header>
    <div className="pilot-dark" id="top">
      <div className="pilot-frame">
        <div className="pilot-role-row">
          <RoleTabs index={index} chooseRole={chooseRole} />
        </div>
        <div className="pilot-viewport" onTouchStart={startSwipe} onTouchEnd={finishSwipe} onTouchCancel={() => { start.current = null; }}>
          <div className="pilot-track" data-instant={instant} style={{ transform: `translateX(${-index * 100}%)` }}>
            {roles.map((item, position) => <RoleSlide key={item.id} role={item} active={position === index} register={register} />)}
          </div>
        </div>
      </div>
    </div>
    <RoleBenefits role={role} />
    <div className="pilot-process" id="pilot-process">
      <section className="pilot-frame" aria-labelledby="pilot-process-title">
        <h2 id="pilot-process-title">Как проходит пилот</h2>
        <ol>
          {['Согласуйте условия', 'Зарезервируйте оплату', 'Проверьте и примите работу'].map((step) => <li key={step}><Check size={17} aria-hidden="true" />{step}</li>)}
        </ol>
      </section>
    </div>
    <footer className="pilot-footer pilot-frame"><span>Микропилот</span><span>Демонстрационный прототип</span></footer>
  </main>;
}

const roots = new WeakMap();

export default function mount({ parentElement, data, setTriggerValue }) {
  const element = parentElement.querySelector('.pilot-root');
  if (!element) return;
  document.documentElement.lang = 'ru';
  let root = roots.get(element);
  if (!root) {
    root = createRoot(element);
    roots.set(element, root);
  }
  root.render(<Landing lastRole={data?.lastRole} register={(role) => setTriggerValue('registration', role)} />);
}
