import React, { useId, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  ArrowLeft, ArrowUpRight, BadgeCheck, BriefcaseBusiness, ChevronDown, ClipboardList, FolderOpen,
  Mail, MessageSquareText, UserRound, UsersRound,
} from 'lucide-react';
import { roles } from './roles';

function Button({ children, className = '', ...props }) {
  return <button type="button" className={`pilot-button ${className}`} {...props}>{children}</button>;
}

function Brand({ onHome }) {
  const mark = <><span className="pilot-mark" aria-hidden="true" />Резонанс</>;
  return onHome
    ? <Button className="pilot-brand" onClick={onHome} aria-label="Резонанс — на главную">{mark}</Button>
    : <a className="pilot-brand" href="#top" aria-label="Резонанс — на главную">{mark}</a>;
}

function SiteHeader({ onHome, children }) {
  return <header className="pilot-header">
    <div className="pilot-frame pilot-header-inner">
      <Brand onHome={onHome} />
      {children}
      <span className="pilot-demo">Деморежим</span>
    </div>
  </header>;
}

function WindowBar({ children }) {
  return <div className="pilot-window-bar">
    <span className="pilot-window-dots" aria-hidden="true"><i /><i /><i /></span>
    <span>{children}</span>
  </div>;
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

function RoleTabs({ index, chooseRole, workspace = false }) {
  function navigate(event) {
    const destinations = { ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: roles.length - 1 };
    if (!Object.hasOwn(destinations, event.key)) return;
    event.preventDefault();
    const next = (destinations[event.key] + roles.length) % roles.length;
    chooseRole(next, true);
    event.currentTarget.querySelectorAll('button')[next].focus();
  }

  return <div className="pilot-tabs" role={workspace ? 'group' : 'tablist'}
    aria-label="Выберите роль" onKeyDown={navigate} style={{ '--selected-role': index }}>
    <span className="pilot-tab-indicator" aria-hidden="true" />
    {roles.map(({ id, label }, position) => (
      <Button key={id}
        {...(workspace ? { 'aria-pressed': position === index } : {
          id: `pilot-tab-${id}`, role: 'tab', 'aria-selected': position === index,
          'aria-controls': `pilot-panel-${id}`,
        })}
        tabIndex={position === index ? 0 : -1}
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
      <h2>{role.title}{' '}{role.titleEnd}</h2>
      <p>{role.intro}</p>
      <Button className="pilot-primary" onClick={() => register(role.id)}>
        {role.action}<ArrowUpRight size={18} aria-hidden="true" />
      </Button>
    </div>
    <figure className="pilot-preview">
      <figcaption>{role.preview}</figcaption>
      <p>{role.note}</p>
      <dl>
        {role.previewDetails.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
      </dl>
    </figure>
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

const processWave = `M0 36 ${Array(8).fill('q18.75 -50 37.5 0t37.5 0').join(' ')}`;

function PilotProcess() {
  return <section className="pilot-process" id="pilot-process" aria-labelledby="pilot-process-title">
    <div className="pilot-process-inner">
      <h2 id="pilot-process-title">Как проходит пилот</h2>
      <div className="pilot-process-timeline">
        <div className="pilot-process-rail" aria-hidden="true">
          <svg className="pilot-process-wave" viewBox="0 0 600 72" preserveAspectRatio="none" focusable="false">
            <path d={processWave} vectorEffect="non-scaling-stroke" />
          </svg>
        </div>
        <ol>
          {['Согласовали условия', 'Проверили результат', 'Приняли работу'].map((step, index) =>
            <li key={step}><span className="pilot-process-marker" aria-hidden="true">{index + 1}</span>{step}</li>
          )}
        </ol>
      </div>
    </div>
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
    <SiteHeader>
      <nav className="pilot-nav" aria-label="Основная навигация">
        <a href="#pilot-details">Возможности</a>
        <a href="#pilot-process">Как это работает</a>
      </nav>
    </SiteHeader>
    <div className="pilot-hero" id="top">
      <div className="pilot-frame">
        <h1><span>РЕЗОНАНС</span></h1>
        <p className="pilot-lead">Площадка для компаний, специалистов и ИТ-команд Кубани. Согласуйте небольшую задачу, проверьте результат с наставником и примите работу.</p>
        <div className="pilot-hero-actions">
          <Button className="pilot-primary" onClick={() => register(role.id)}>
            {role.action}
          </Button>
          <a className="pilot-text-link" href="#pilot-process">Как это работает <ArrowUpRight size={16} aria-hidden="true" /></a>
        </div>
        <div id="pilot-demo" className="pilot-demo-window">
          <WindowBar>демо</WindowBar>
          <RoleTabs index={index} chooseRole={chooseRole} />
          <div className="pilot-viewport" onTouchStart={startSwipe} onTouchEnd={finishSwipe} onTouchCancel={() => { start.current = null; }}>
            <div className="pilot-track" data-instant={instant} style={{ transform: `translateX(${-index * 100}%)` }}>
              {roles.map((item, position) => <RoleSlide key={item.id} role={item} active={position === index} register={register} />)}
            </div>
          </div>
        </div>
      </div>
    </div>
    <RoleBenefits role={role} />
    <PilotProcess />
    <footer className="pilot-footer pilot-frame"><span>Демонстрационный прототип</span></footer>
  </main>;
}

function WorkspaceHeader({ role, navigate }) {
  const index = roles.findIndex(({ id }) => id === role);
  return <div className="pilot pilot-workspace-header" lang="ru" data-role={role}>
    <SiteHeader onHome={() => navigate('home')}>
      <Button className="pilot-back" onClick={() => navigate('home')}>
        <ArrowLeft size={17} aria-hidden="true" />На главную
      </Button>
    </SiteHeader>
    <div className="pilot-workspace-window">
      <WindowBar>Микропилот · рабочее пространство</WindowBar>
      <RoleTabs index={index} workspace chooseRole={(next) => {
        if (next !== index) navigate(roles[next].id);
      }} />
      <p className="pilot-workspace-note">Демо-пространство с вымышленными данными. Переключайте роли, чтобы пройти одну сделку с трёх сторон.</p>
    </div>
  </div>;
}

const cabinetIcons = {
  diagnostic: MessageSquareText,
  profile: UserRound,
  invitations: Mail,
  pilots: BriefcaseBusiness,
  portfolio: FolderOpen,
  skills: BadgeCheck,
  experience: ClipboardList,
  team: UsersRound,
};

function CabinetNavigation({ cabinet, navigate }) {
  const labelId = useId();
  return <aside className="pilot pilot-cabinet" data-role={cabinet.role}>
    <nav aria-labelledby={labelId}>
      <p id={labelId} className="pilot-cabinet-title">Разделы кабинета</p>
      <ul className="pilot-cabinet-links">
        {cabinet.links.map(([id, label]) => {
          const Icon = cabinetIcons[id];
          return <li key={id}>
            <Button className="pilot-cabinet-link"
              aria-current={id === cabinet.current ? 'page' : undefined}
              onClick={() => navigate(id)}>
              <Icon size={18} strokeWidth={1.75} aria-hidden="true" />
              <span>{label}</span>
            </Button>
          </li>;
        })}
      </ul>
    </nav>
  </aside>;
}

const dealStages = [
  ['agreement', 'Условия'],
  ['reserved', 'Резерв'],
  ['submitted', 'Проверка'],
  ['reviewed', 'Заключение'],
  ['accepted', 'Приёмка'],
  ['paid', 'Выплата'],
];

function DealStatus({ deal }) {
  const stage = deal.status === 'revision' ? 'submitted' : deal.status;
  return <section className="pilot pilot-deal" aria-label="Статус сделки">
    <ol className="pilot-deal-steps">
      {dealStages.map(([id, label]) => <li key={id}
        aria-current={id === stage ? 'step' : undefined}
        className={deal.history.includes(id) ? 'is-reached' : undefined}>
        {label}
      </li>)}
    </ol>
    <p className="pilot-deal-status">{deal.label}</p>
    <p className="pilot-deal-note">Демо-сделка. Все суммы виртуальные.</p>
  </section>;
}

function PaymentBreakdown({ payment }) {
  let end = 0;
  const segments = payment.parts.map(({ id, share }) => {
    const start = end;
    end += share * 100;
    return `var(--payment-${id}) ${start}% ${end}%`;
  });
  return <section className="pilot pilot-payment" aria-label="Оплата в демо">
    <div className="pilot-payment-ring" aria-hidden="true"
      style={{ '--payment-ring': `conic-gradient(${segments.join(', ')})` }} />
    <div>
      <h3>Оплата в демо</h3>
      <dl>
        <div><dt>Бюджет работ</dt><dd>{payment.budget}</dd></div>
        <div className="pilot-payment-total"><dt>Всего к резервированию</dt><dd>{payment.reserved}</dd></div>
        {payment.parts.map(({ id, label, value }) =>
          <div className="pilot-payment-part" data-part={id} key={id}>
            <dt>{label}</dt><dd>{value}</dd>
          </div>
        )}
      </dl>
    </div>
  </section>;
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
  const navigate = (target) => setTriggerValue('navigation', target);
  if (data?.cabinet) {
    root.render(<CabinetNavigation cabinet={data.cabinet} navigate={navigate} />);
    return;
  }
  if (data?.payment) {
    root.render(<PaymentBreakdown payment={data.payment} />);
    return;
  }
  if (data?.deal) {
    root.render(<DealStatus deal={data.deal} />);
    return;
  }
  root.render(data?.workspaceRole
    ? <WorkspaceHeader role={data.workspaceRole} navigate={navigate} />
    : <Landing lastRole={data?.lastRole} register={navigate} />);
}
