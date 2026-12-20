import { target } from '@/lib/edoctor'

const PROOF: Array<[string, string, string]> = [
  ['id=1', '798 B', 'TRUE — строка найдена, экранирование работает'],
  ["id=1'", '9 B', 'FALSE — кавычка ломает запрос, id НЕ экранируется'],
  ['id=1 AND 1=1', '798 B', 'TRUE — условие внедряется'],
  ['id=1 AND 1=2', '9 B', 'FALSE — условие внедряется'],
  ['id=1 OR 1=1', '1047 B', 'несколько строк — подтверждает SELECT из ks_news'],
]

const NOT_INJECTABLE = [
  ['get_one_project', 'id экранируется'],
  ['get_one_text_page', 'id экранируется'],
  ['search.html?q=', 'логика ответа не зависит от условия'],
  ['add_rassilka', 'только точное совпадение e-mail, LIKE/wildcards нет'],
]

const WAF = [
  '«Блокировка» payload — не отказ, а JS-challenge (страница «One moment, please...», ~12 000 B, маркер n5tcm358gv5h).',
  'Edge ставит wssplashchk ТОЛЬКО на «голый» GET — только User-Agent, без Accept, Referer, X-Requested-With, Content-Type. С любым лишним заголовком edge отвечает 200 без PHPSESSID и cookie не выдаётся — бесконечный цикл челленджа.',
  'Челлендж решается в Node без браузера: второй <script> выполняется в vm со стабами window/document/navigator, собирается GET-форма на /z0f76a1d14fd21a8fb5fd0d03e0fdc3d3cedae52f с полями wsidchk, pdata, id, ts, cttl=0.',
  'Решать челлендж нужно на свежем соединении (close + reconnect), иначе 400 Bad Request.',
  'Cookie живёт 1 час (Max-Age=3600), дальше запросы идут без челленджа.',
  'Агент-браузер челлендж не проходит (детектится headless) — работа велась только через Python-клиент.',
]

const IMPACT = [
  'Полное чтение базы данных без аутентификации: 58 таблиц, 301 колонка, точные COUNT(*) и выборка строк из 23 таблиц.',
  'Учётные записи админки (ks_be_users) — пароли хранятся в открытом виде, без хеширования: admin / qazwsx (gid=1, активен), abul / knoppix (gid=5, активен), alkuz / dmit (gid=5, отключён).',
  'Учётные записи пользователей (ks_fe_users) — 436 записей с логинами, e-mail и телефонами.',
  'Персональные данные клиентов (ks_client, 72 записи) — медицинская система.',
  'Служебные таблицы сессий и прав (ks_be_sessions — 104 записи, ks_be_permissions, ks_fe_permissions). IP-адреса хранятся как беззнаковые целые: 2130706433 = 127.0.0.1.',
  'Структура доступа: группы админов (supervisors, content managers), группы пользователей (registered, unregistered), названия прав на русском («Создавать записи», «Редактировать записи»).',
  'Таблица ks_spam (32 записи) содержит реальные адреса — kuirig@rambler.ru, vitalik_vg@mail.ru.',
  'Пароли администраторов открытым текстом — панель управления достигается без подбора: вход под учёткой из дампа даёт смену пароля любого пользователя портала, правку любой страницы сайта, справочники, базу рассылки и журнал входов администраторов (см. вкладку «Админка»).',
  'В списках админки числовые параметры пагинации уходят в SQL без кавычек — второй, независимый дефект, доступный уже с правами администратора.',
]

const FIX = [
  'Параметризовать запросы (PDO / mysqli prepared statements) — экранировать через addslashes недостаточно.',
  'Хранить пароли только в виде хеша (bcrypt/argon2) и сменить все существующие — они уже скомпрометированы.',
  'Привести PHP и MySQL в актуальные версии: 5.6.40 и 5.7.44 вне поддержки.',
  'Закрыть WAF-конфигурацию: челлендж не должен выдаваться на неавторизованные POST-обращения к index.php.',
  'Ограничить права пользователя БД bslby_edoctor@localhost до SELECT на минимум необходимых таблиц.',
  'Сменить пароль БД и инвалидировать все сессии (ks_be_sessions) после устранения уязвимости.',
]

function Section({
  title,
  children,
}: {
  title: string
  children: React.ReactNode
}) {
  return (
    <section className="border-t border-border pt-4">
      <h3 className="mb-2 font-mono text-[10px] tracking-[0.18em] text-muted-foreground uppercase">
        {title}
      </h3>
      {children}
    </section>
  )
}

export function FindingPanel() {
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <div className="rounded-md border border-critical/40 bg-critical-dim/30 p-4">
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <span className="rounded-sm bg-critical px-2 py-0.5 font-mono text-[11px] font-medium text-background">
            {target.severity}
          </span>
          <span className="font-mono text-[12px] text-foreground">
            {target.finding} — неаутентифицированная blind boolean SQLi
          </span>
        </div>
        <p>
          Параметр <code className="font-mono text-foreground">id</code> обработчика{' '}
          <code className="font-mono text-foreground">get_one_news</code> подставляется в SQL без
          экранирования. Ответ приложения различается по длине в зависимости от истинности
          внедрённого условия, что даёт полный blind-доступ к содержимому базы.
        </p>
      </div>

      <Section title="Вектор">
        <dl className="grid gap-x-4 gap-y-1 font-mono text-[12px] sm:grid-cols-[9rem_1fr]">
          <dt className="text-muted-foreground">Метод</dt>
          <dd className="text-foreground">POST https://{target.host}/index.php</dd>
          <dt className="text-muted-foreground">Тело</dt>
          <dd className="text-foreground">get_one_news=1&amp;id=&lt;payload&gt;</dd>
          <dt className="text-muted-foreground">Оракул</dt>
          <dd className="text-foreground">
            TRUE → {target.oracleTrue} B (HTML новости) · FALSE → {target.oracleFalse} B
            (&lt;h5&gt;&lt;/h5&gt;)
          </dd>
          <dt className="text-muted-foreground">Сервер</dt>
          <dd className="text-foreground">
            {target.server} · PHP {target.php} · MySQL {target.mysql}
          </dd>
          <dt className="text-muted-foreground">Пользователь БД</dt>
          <dd className="text-foreground">{target.dbUser}</dd>
        </dl>
      </Section>

      <Section title="Доказательство инъекции">
        <div className="overflow-hidden rounded-md border border-border">
          <table className="w-full border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-3 py-2 font-normal">
                  Payload
                </th>
                <th scope="col" className="w-20 px-3 py-2 font-normal">
                  Ответ
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  Вывод
                </th>
              </tr>
            </thead>
            <tbody>
              {PROOF.map(([payload, size, note]) => (
                <tr key={payload} className="border-t border-border/70">
                  <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{payload}</td>
                  <td className="px-3 py-1.5 text-ok">{size}</td>
                  <td className="px-3 py-1.5">{note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-2">
          UNION недоступен: <code className="font-mono text-foreground">id</code> подставляется в
          середину <code className="font-mono text-foreground">WHERE</code>, поэтому любой UNION
          даёт синтаксическую ошибку. Проверены 1–15 колонок, верхний и нижний регистр,{' '}
          <code className="font-mono text-foreground">/**/</code>,{' '}
          <code className="font-mono text-foreground">UNION ALL</code> — безрезультатно.
        </p>
      </Section>

      <Section title="Неинъекционные точки">
        <ul className="space-y-1 font-mono text-[12px]">
          {NOT_INJECTABLE.map(([point, note]) => (
            <li key={point} className="flex flex-wrap gap-x-2">
              <span className="text-foreground">{point}</span>
              <span className="text-muted-foreground">— {note}</span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Обход WAF">
        <ul className="list-disc space-y-1.5 pl-5">
          {WAF.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>

      <Section title="Влияние">
        <ul className="list-disc space-y-1.5 pl-5">
          {IMPACT.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>

      <Section title="Рекомендации">
        <ul className="list-disc space-y-1.5 pl-5">
          {FIX.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>
    </div>
  )
}
