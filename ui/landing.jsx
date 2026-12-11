import React, { useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUpRight, Check, ClipboardList } from 'lucide-react';
import { roles } from './roles';

function Button({ children, className = '', ...props }) {
  return <button type="button" className={`pilot-button ${className}`} {...props}>{children}</button>;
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

  return <div className="pilot-tabs" role="tablist" aria-label="Ваша роль" onKeyDown={navigate}>
    {roles.map(({ id, label }, position) => (
      <Button key={id} id={`pilot-tab-${id}`} role="tab" aria-selected={position === index}
        aria-controls={`pilot-panel-${id}`} tabIndex={position === index ? 0 : -1}
        onClick={(event) => chooseRole(position, event.detail === 0)}>
        {label}
      </Button>
    ))}
  </div>;
}

function RoleSlide({ role, active, register }) {
  return <section className="pilot-slide" id={`pilot-panel-${role.id}`} data-role={role.id} role="tabpanel"
    aria-labelledby={`pilot-tab-${role.id}`} aria-hidden={!active || undefined} inert={!active}>
    <div className="pilot-copy">
      <h1>{role.title}{' '}<span>{role.titleEnd}</span></h1>
      <p>{role.intro}</p>
      <Button className="pilot-primary" onClick={() => register(role.id)}>
        {role.action}<ArrowUpRight size={20} aria-hidden="true" />
      </Button>
    </div>
    <figure className="pilot-art">
      <div className="pilot-photo" aria-hidden="true" />
      <figcaption className="pilot-preview">
        <div className="pilot-preview-header">
          <span><ClipboardList size={17} aria-hidden="true" />{role.preview}</span>
          <span>Демо</span>
        </div>
        <div className="pilot-preview-content">
          <h2>{role.note}</h2>
          <dl>{role.previewDetails.map(([label, value]) => <div key={label}>
            <dt>{label}</dt><dd>{value}</dd>
          </div>)}</dl>
        </div>
      </figcaption>
    </figure>
  </section>;
}

function RoleBenefits({ role }) {
  return <section className="pilot-benefits pilot-frame" id="pilot-details" aria-labelledby="pilot-details-title" tabIndex={-1}>
    <div className="pilot-benefit-intro">
      <h2 id="pilot-details-title">{role.heading}</h2>
      <p>{role.details}</p>
    </div>
    <ul className="pilot-benefit-list">
      {role.benefits.map(([title, detail], index) => <li key={title}>
        <span className="pilot-step-number tabular-nums" aria-hidden="true">{String(index + 1).padStart(2, '0')}</span>
        <div><h3>{title}</h3><p>{detail}</p></div>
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
      <div className="pilot-brand"><span className="pilot-mark" aria-hidden="true"><i /><i /><i /></span>Микропилот</div>
      <span className="pilot-region">ИТ-проекты Кубани</span>
      <a href="#pilot-details" className="pilot-header-link">Как это работает <ArrowDown size={16} aria-hidden="true" /></a>
    </header>
    <div className="pilot-dark">
      <div className="pilot-frame">
        <div className="pilot-role-row">
          <RoleTabs index={index} chooseRole={chooseRole} />
          <div className="pilot-arrows" role="group" aria-label="Смена роли">
            <Button className="pilot-arrow" aria-label="Предыдущая роль" aria-disabled={index === 0}
              onClick={(event) => { if (index > 0) chooseRole(index - 1, event.detail === 0); }}><ArrowLeft size={20} aria-hidden="true" /></Button>
            <Button className="pilot-arrow" aria-label="Следующая роль" aria-disabled={index === roles.length - 1}
              onClick={(event) => { if (index < roles.length - 1) chooseRole(index + 1, event.detail === 0); }}><ArrowRight size={20} aria-hidden="true" /></Button>
          </div>
        </div>
        <div className="pilot-viewport" onTouchStart={startSwipe} onTouchEnd={finishSwipe} onTouchCancel={() => { start.current = null; }}>
          <div className="pilot-track" data-instant={instant} style={{ transform: `translateX(${-index * 100}%)` }}>
            {roles.map((item, position) => <RoleSlide key={item.id} role={item} active={position === index} register={register} />)}
          </div>
        </div>
      </div>
    </div>
    <RoleBenefits role={role} />
    <div className="pilot-process">
      <section className="pilot-frame" aria-labelledby="pilot-process-title">
        <h2 id="pilot-process-title">Как проходит пилот</h2>
        <ol>
          {['Согласовали условия', 'Проверили результат', 'Приняли работу'].map((step) => <li key={step}><Check size={18} aria-hidden="true" />{step}</li>)}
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
