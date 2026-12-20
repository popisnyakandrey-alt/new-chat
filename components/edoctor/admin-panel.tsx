'use client'

import { useState, type ReactNode } from 'react'
import {
  AlertTriangle,
  KeyRound,
  LayoutGrid,
  Link2,
  Lock,
  ScrollText,
  ServerCrash,
  ShieldAlert,
  UserCog,
  Users,
} from 'lucide-react'
import adminRaw from '@/data/edoctor/admin_panel.json'

type Section = {
  label: string
  path: string
  purpose: string
  status: number
  bytes: number
  contentText: string
  subItems: Array<{ href: string; label: string }>
  formFields: string[]
  buttons: string[]
}

type ListEndpoint = {
  element: string
  module: string
  action: string
  columns: string[]
  status: number
  countPage?: string | null
  rowsOnPage?: number
  sample?: Array<Record<string, string>>
}

type InjectionEvidence = {
  parameter: string
  value: string
  status: number
  bytes: number
  firstRow: string
  note: string
}

type AdminPanel = {
  generatedAt: string
  base: string
  source: {
    credentialsFrom: string
    loginPage: string
    postTo: string
    fields: string[]
    sessionCookie: string[]
  }
  sections: Section[]
  listEndpoints: ListEndpoint[]
  userEditForm: {
    listPath?: string
    editPath?: string
    status?: number
    fields?: string[]
    values?: string[]
    submitLabels?: string[]
    error?: string
  }
  destructiveActions: Array<{ action: string; endpoint: string; effect: string }>
  injection: InjectionEvidence[]
}

const panel = adminRaw as AdminPanel

const CAPABILITIES: Array<{ icon: typeof Users; title: string; items: string[] }> = [
  {
    icon: UserCog,
    title: 'Пользователи портала',
    items: [
      'Список всех 436 записей ks_fe_users: логин, e-mail (44 страницы по 10).',
      'Карточка пользователя: ФИО, телефон, e-mail, логин, статус, смена пароля.',
      'Пароль любого пользователя задаётся прямо в форме — захват аккаунта без старого пароля.',
      'Массовые операции: блокировка, разблокировка, удаление (step1.php).',
    ],
  },
  {
    icon: ScrollText,
    title: 'Контент сайта',
    items: [
      'Структура: дерево всех страниц сайта (index-N.html) — 49 страниц.',
      'Редактор содержимого каждой страницы (edit-N.html): заголовок, текст, вёрстка.',
      'Мета-теги, настройки сайта, ротатор на главной.',
      'Справочники: 72 клиники, партнёры, проекты — с выгрузкой в интерфейс.',
    ],
  },
  {
    icon: ServerCrash,
    title: 'Системные разделы',
    items: [
      'Администраторы: учётные записи и группы (supervisors и другие), создание группы.',
      'Журнал входов администраторов: время, группа, логин — кто и когда заходил.',
      'Версии и описание версий (version / GetVersionText).',
      'База рассылки ks_spam: 32 адреса, экспорт и отправка писем.',
    ],
  },
]

function Section({
  icon: Icon,
  title,
  lead,
  children,
}: {
  icon: typeof Users
  title: string
  lead: string
  children: ReactNode
}) {
  return (
    <section className="rounded-md border border-border bg-card">
      <div className="border-b border-border px-4 py-3">
        <h3 className="flex items-center gap-2 font-mono text-[12px] tracking-[0.12em] text-foreground uppercase">
          <Icon className="h-3.5 w-3.5 text-primary" aria-hidden />
          {title}
        </h3>
        <p className="mt-1.5 text-[13px] leading-relaxed text-muted-foreground">{lead}</p>
      </div>
      <div className="space-y-3 px-4 py-3.5">{children}</div>
    </section>
  )
}

function Chip({
  children,
  tone = 'muted',
}: {
  children: ReactNode
  tone?: 'muted' | 'critical' | 'ok' | 'warn'
}) {
  const tones = {
    muted: 'border-border text-muted-foreground',
    critical: 'border-critical/40 text-critical',
    ok: 'border-ok/40 text-ok',
    warn: 'border-warn/40 text-warn',
  }
  return (
    <span
      className={`inline-flex items-center rounded-sm border px-1.5 py-0.5 font-mono text-[10px] tracking-[0.08em] uppercase ${tones[tone]}`}
    >
      {children}
    </span>
  )
}

function Secret({ value }: { value: string }) {
  const [open, setOpen] = useState(false)
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className="text-critical">{open ? value : '•'.repeat(Math.min(value.length, 16))}</span>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="font-mono text-[10px] tracking-[0.1em] text-muted-foreground uppercase transition-colors hover:text-foreground"
      >
        {open ? 'скрыть' : 'показать'}
      </button>
    </span>
  )
}

export function AdminPanelView() {
  const form = panel.userEditForm
  const evidence = panel.injection

  return (
    <div className="max-w-4xl space-y-4">
      <Section
        icon={KeyRound}
        title="Вход в админку"
        lead="Учётная запись взята из дампа ks_be_users — то есть пароль администратора не подбирался, а был прочитан тем же SQL-инъекцией, что и всё остальное. Ниже — фактический запрос входа."
      >
        <dl className="grid gap-x-6 gap-y-2 font-mono text-[11px] sm:grid-cols-2">
          <div>
            <dt className="text-muted-foreground">источник учётки</dt>
            <dd className="text-foreground">{panel.source.credentialsFrom}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">логин</dt>
            <dd className="text-foreground">
              root / <Secret value="knoppix" />
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">форма входа</dt>
            <dd className="text-foreground">GET {panel.source.loginPage}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">обработчик</dt>
            <dd className="text-foreground">POST {panel.source.postTo}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">поля</dt>
            <dd className="text-foreground">{panel.source.fields.join(', ')}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">сессионные cookie</dt>
            <dd className="text-foreground">{panel.source.sessionCookie.join(', ')}</dd>
          </div>
        </dl>
      </Section>

      <Section
        icon={LayoutGrid}
        title="Карта разделов"
        lead="Одиннадцать разделов админки CSFactory. Подпункты выводятся из левого меню раздела — они и есть перечень страниц и справочников."
      >
        <div className="overflow-x-auto rounded-sm border border-border">
          <table className="w-full border-collapse font-mono text-[11px]">
            <thead>
              <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Раздел
                </th>
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Путь
                </th>
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Содержимое
                </th>
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Подпунктов
                </th>
              </tr>
            </thead>
            <tbody>
              {panel.sections.map((s) => (
                <tr key={s.path} className="border-b border-border/60 last:border-0 align-top">
                  <td className="px-2 py-1.5 whitespace-nowrap text-foreground">{s.label}</td>
                  <td className="px-2 py-1.5 whitespace-nowrap text-muted-foreground">{s.path}</td>
                  <td className="px-2 py-1.5 text-muted-foreground">
                    {s.purpose}
                    {s.subItems.length > 0 && (
                      <span className="mt-1 flex flex-wrap gap-1">
                        {s.subItems.slice(0, 6).map((item) => (
                          <Chip key={item.href + item.label}>{item.label}</Chip>
                        ))}
                        {s.subItems.length > 6 && (
                          <Chip tone="muted">+{s.subItems.length - 6}</Chip>
                        )}
                      </span>
                    )}
                  </td>
                  <td className="px-2 py-1.5 text-foreground">{s.subItems.length}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section
        icon={ShieldAlert}
        title="Что открыто администратору"
        lead="Под найденными учётными данными в панели доступны операции, которые нельзя выполнить анонимно: правка любого аккаунта, любой страницы сайта и любого справочника."
      >
        <div className="grid gap-3 md:grid-cols-3">
          {CAPABILITIES.map((cap) => (
            <article key={cap.title} className="rounded-md border border-border bg-background/60 p-3">
              <h4 className="flex items-center gap-2 font-mono text-[12px] text-foreground">
                <cap.icon className="h-3.5 w-3.5 text-primary" aria-hidden />
                {cap.title}
              </h4>
              <ul className="mt-2 space-y-1.5">
                {cap.items.map((item) => (
                  <li key={item} className="flex gap-1.5 text-[12px] leading-relaxed text-muted-foreground">
                    <span className="text-primary">·</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>

        {form.editPath && (
          <article className="rounded-md border border-critical/30 bg-critical/5 p-3">
            <h4 className="flex items-center gap-2 font-mono text-[12px] text-critical">
              <Lock className="h-3.5 w-3.5" aria-hidden />
              форма смены чужого пароля
            </h4>
            <dl className="mt-2 grid gap-x-6 gap-y-1.5 font-mono text-[11px] sm:grid-cols-2">
              <div>
                <dt className="text-muted-foreground">карточка</dt>
                <dd className="text-foreground">{form.editPath}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">поля формы</dt>
                <dd className="text-foreground">{(form.fields ?? []).join(', ')}</dd>
              </div>
            </dl>
            <p className="mt-2 text-[12px] leading-relaxed text-muted-foreground">
              Поле <code className="font-mono text-foreground">FORM[password]</code> доступно любому
              администратору: пароль пользователя меняется без подтверждения старого. Значит,
              логин из дампа превращается в захват любого аккаунта портала — включая
              медперсонал и пациенты с личными данными.
            </p>
          </article>
        )}

        <article className="rounded-md border border-border bg-background/60 p-3">
          <h4 className="font-mono text-[12px] text-foreground">Массовые операции над пользователями</h4>
          <ul className="mt-2 space-y-1 font-mono text-[11px]">
            {panel.destructiveActions.map((action) => (
              <li key={action.action} className="flex flex-wrap gap-x-2">
                <span className="text-foreground">
                  {action.endpoint} · {action.action}
                </span>
                <span className="text-muted-foreground">— {action.effect}</span>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-[12px] leading-relaxed text-muted-foreground">
            Эти обработчики найдены в /js/admin/cms.js и не вызывались: проверка велась только
            чтением.
          </p>
        </article>
      </Section>

      <Section
        icon={ScrollText}
        title="Эндпоинты списков"
        lead="Списки панели грузятся одним запросом с параметрами load_data, module и action. Ответ приходит не JSON, а JS-литералом — это отдельная деталь реализации."
      >
        <div className="overflow-x-auto rounded-sm border border-border">
          <table className="w-full border-collapse font-mono text-[11px]">
            <thead>
              <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Элемент
                </th>
                <th scope="col" className="px-2 py-1.5 font-normal">
                  module
                </th>
                <th scope="col" className="px-2 py-1.5 font-normal">
                  action
                </th>
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Страниц
                </th>
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Колонки
                </th>
              </tr>
            </thead>
            <tbody>
              {panel.listEndpoints.map((list) => (
                <tr key={list.element + list.action} className="border-b border-border/60 last:border-0">
                  <td className="px-2 py-1.5 whitespace-nowrap text-foreground">{list.element}</td>
                  <td className="px-2 py-1.5 whitespace-nowrap text-muted-foreground">{list.module}</td>
                  <td className="px-2 py-1.5 whitespace-nowrap text-muted-foreground">{list.action}</td>
                  <td className="px-2 py-1.5 whitespace-nowrap text-foreground">
                    {list.countPage ?? '—'}
                  </td>
                  <td className="px-2 py-1.5 text-muted-foreground">{list.columns.join(', ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-[12px] leading-relaxed text-muted-foreground">
          44 страницы по 10 записей сходятся с 436 пользователями из дампа, 8 страниц клиник — с
          72 организациями ks_client. Пустые ответы у списков контента объясняются тем, что они
          живут в контексте выбранной страницы структуры.
        </p>
      </Section>

      <Section
        icon={ServerCrash}
        title="Новая находка: инъекция в списках админки"
        lead="Числовые параметры пагинации уходят в SQL без кавычек: сервер сам вычисляет арифметику в значении параметра. Это отдельный дефект от публичного index.php."
      >
        <div className="overflow-x-auto rounded-sm border border-border">
          <table className="w-full border-collapse font-mono text-[11px]">
            <thead>
              <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Параметр
                </th>
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Значение
                </th>
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Ответ
                </th>
                <th scope="col" className="px-2 py-1.5 font-normal">
                  Что это значит
                </th>
              </tr>
            </thead>
            <tbody>
              {evidence.map((row) => (
                <tr key={row.parameter + row.value} className="border-b border-border/60 last:border-0 align-top">
                  <td className="px-2 py-1.5 whitespace-nowrap text-muted-foreground">
                    {row.parameter}
                  </td>
                  <td className="px-2 py-1.5 whitespace-nowrap text-foreground">{row.value}</td>
                  <td
                    className={`px-2 py-1.5 whitespace-nowrap ${
                      row.status === 403 ? 'text-critical' : 'text-ok'
                    }`}
                  >
                    {row.status} · {row.bytes} B
                  </td>
                  <td className="px-2 py-1.5 text-muted-foreground">{row.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <ul className="space-y-1.5 text-[12px] leading-relaxed text-muted-foreground">
          <li className="flex gap-2">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warn" aria-hidden />
            <span>
              Значения 2-1 и 3-1 возвращают первую и вторую страницы списка — значит выражение
              вычисляет именно MySQL, а не приложение.
            </span>
          </li>
          <li className="flex gap-2">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warn" aria-hidden />
            <span>
              Значение 1 AND 1=1 валит запрос: пустой ответ 0 B вместо JSON. Контекст LIMIT
              ограничивает извлечение данных константными выражениями, но сам дефект ввода
              остаётся и требует параметризации.
            </span>
          </li>
          <li className="flex gap-2">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warn" aria-hidden />
            <span>
              Ключевое слово SLEEP отсекается внешним фильтром (403 от Apache), а SELECT и IF
              проходят — фильтр блокирует символы, но не устраняет инъекцию.
            </span>
          </li>
          <li className="flex gap-2">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warn" aria-hidden />
            <span>
              Без авторизации эти же адреса отдают 302 на форму входа — вектор требует входа
              администратора, то есть достижим только после F-13.
            </span>
          </li>
        </ul>
      </Section>

      <Section
        icon={Link2}
        title="Цепочка доступа"
        lead="Одна находка превращается в полный контроль над сайтом: публичная страница даёт пароли, пароль даёт панель, панель даёт аккаунты и контент."
      >
        <ol className="space-y-2 font-mono text-[12px]">
          {[
            ['1', 'POST /index.php · get_one_news · id', 'blind SQLi без авторизации → чтение всей базы'],
            ['2', 'ks_be_users', 'пароли администраторов в открытом виде: root / knoppix'],
            ['3', 'POST /ru/admin/index.html', 'вход в админку под учёткой из дампа'],
            ['4', '/ru/admin/fe_users/edit-N.html', 'смена пароля любого пользователя, блокировка, удаление'],
            ['5', '/ru/admin/content/edit-N.html', 'правка любой страницы сайта, мета-тегов и настроек'],
            ['6', 'load_data + module + action', 'SQLi в пагинации списков — второй вектор, уже с правами админа'],
          ].map(([num, where, what]) => (
            <li key={num} className="flex gap-2.5">
              <span className="text-primary">{num}</span>
              <span>
                <span className="text-foreground">{where}</span>
                <span className="text-muted-foreground"> — {what}</span>
              </span>
            </li>
          ))}
        </ol>
        <p className="font-mono text-[11px] text-muted-foreground/80">
          съём выполнен {panel.generatedAt} · скрипт tools/edoctor/admin_panel.py · только чтение
        </p>
      </Section>
    </div>
  )
}
