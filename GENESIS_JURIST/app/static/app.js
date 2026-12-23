/* Генезис юриста — Единая рабочая среда юриста и кабинет Собирателя */
(function () {
  'use strict';

  const DEMO_API_KEY = 'demo-gigalegal-key';

  /* =========================================================================
   * 1. STATIC REFERENCE / DESIGN DATA (screens without dedicated DB tables)
   * ========================================================================= */
  const REF = {
    parserLevels: [
      { n: 1, title: 'Фактические обстоятельства', summary: 'Договор управления МКД (ст. 162 ЖК РФ) — квалификация природы договора, наличие решения ОСС и распределение обязанностей между собственниками и управляющей организацией.', details: 'Зависит от активного кейса (DEMO-101 / DEMO-103 / DEMO-102 / DEMO-201). Обезличенный текст подгружается напрямую из SQLite.' },
      { n: 2, title: 'Общественные отношения', summary: 'Имущественно-организационные отношения по возмездному содержанию общего имущества в МКД в условиях информационной асимметрии.', details: 'Длительные коллективные отношения с участием слабой стороны (собственников).' },
      { n: 3, title: 'Субъекты и их интересы', summary: 'Собственники (предсказуемость и контроль) · УО (компенсация издержек, управляемость тарифа) · ГЖИ (соблюдение лицензионных требований).', details: 'Конфликт интересов определяет распределение бремени доказывания и диагностические вопросы до ответа.' },
      { n: 4, title: 'Правоотношения', summary: 'Смешанное обязательственно-организационное правоотношение со специальным регулированием цены и порядка изменения условий.', details: 'Нормативное ядро: ЖК РФ, ГК РФ, ПП РФ № 491, практика ВС РФ.' },
      { n: 5, title: 'Права и обязанности', summary: 'Право ОСС устанавливать условия договора (ч. 7 ст. 156, ст. 162 ЖК РФ); обязанность УО представлять обоснованные предложения и акты осмотра.', details: 'Фиксация исходных условий предшествует оценке ответственности.' },
      { n: 6, title: 'Противоречия', summary: 'Коллизия между общими нормами ГК РФ (публичность договора / свобода договора) и специальным режимом ЖК РФ, а также сдвиги в практике и методологии.', details: 'Связано с объектами сдвига (Shift Object) во внутреннем кабинете Собирателя.' },
      { n: 7, title: 'Применимое регулирование', summary: 'ст. 162, ч. 7 ст. 156 ЖК РФ; ст. 9, 14, 426 ГК РФ; п. 6 ПП РФ № 491; ПП РФ № 783 (для 44-ФЗ).', details: 'Точный перечень ссылок берётся из карточки активной консультации.' },
      { n: 8, title: 'Недостающие сведения', summary: '1) Протокол ОСС и текст договора управления. 2) Акт осмотра и сведения о самовольной замене прибора. 3) Подтверждение полного исполнения контракта (для 44-ФЗ).', details: 'В сценарии DEMO-103 диагностические вопросы задаются до формирования итогового ответа.' },
      { n: 9, title: 'Возможные правовые квалификации', summary: 'Основная квалификация — согласно актуальной подтверждённой позиции эксперта; альтернативная — базовый шаблон LLM (для сравнения и diff).', details: 'Полное сравнение доступно во вкладке Diff редактора и на экране «Внешняя платформа».' },
      { n: 10, title: 'Направления дальнейшего исследования', summary: 'Сверить с битемпоральной историей в Собирателе, провести интервью (по необходимости) и скомпилировать обновлённый SKILL.md.', details: 'Прямой переход в кабинет Собирателя и мастерскую скиллов.' }
    ],

    legalBaseDocs: [
      { id: 'npa-162', cat: 'Законодательство', ref: 'ЖК РФ, ст. 162', title: 'Договор управления многоквартирным домом', status: 'Действует', text: 'Условия договора управления многоквартирным домом устанавливаются одинаковыми для всех собственников помещений в МКД и утверждаются решением общего собрания собственников.' },
      { id: 'npa-156', cat: 'Законодательство', ref: 'ЖК РФ, ст. 156 (ч. 7, ч. 9.2)', title: 'Размер платы за содержание жилого помещения и КР на СОИ', status: 'Действует', text: 'Размер платы за содержание жилого помещения определяется на общем собрании собственников помещений с учётом предложений управляющей организации.' },
      { id: 'gk-426', cat: 'Законодательство', ref: 'ГК РФ, ст. 426 / ст. 9', title: 'Публичный договор и осуществление гражданских прав', status: 'Действует', text: 'Применение конструкции публичного договора (ст. 426 ГК РФ) к отношениям управления МКД требует проверки специального порядка заключения договора через ОСС.' },
      { id: 'pp-491', cat: 'Официальные разъяснения', ref: 'ПП РФ № 491, п. 6', title: 'Правила содержания общего имущества в МКД', status: 'Действует', text: 'В состав общего имущества включается внутридомовая система отопления, состоящая из стояков, обогревающих элементов, регулирующей и запорной арматуры до первого отключающего устройства.' },
      { id: 'pp-783', cat: 'Законодательство', ref: 'ПП РФ от 04.07.2018 № 783', title: 'Правила списания начисленных сумм неустоек (44-ФЗ)', status: 'Действует', text: 'Списание неустойки в пределах установленных порогов при полном исполнении обязательств является обязанностью заказчика.' }
    ],

    news: [
      { id: 'N-01', date: '22.12.2026', branch: 'ЖКХ · Управление МКД', importance: 'Высокая', sourcesCount: 4, title: 'Практика по договорам управления МКД: разграничение ст. 162 ЖК РФ и ст. 426 ГК РФ', summary: 'Обзор декабрьских постановлений кассации: акцент на волеизъявлении ОСС и принципе добросовестности вместо формальной ссылки на публичность договора.', linkedCase: 'DEMO-101', claimToCheck: '«Суды полностью запретили применение любых общих положений ГК РФ к договорам управления МКД»' },
      { id: 'N-02', date: '21.12.2026', branch: 'Законодательство ЖКХ', importance: 'Высокая', sourcesCount: 3, title: 'Проект изменений ПП РФ № 92 по порядку перерасчёта КР на СОИ', summary: 'Уточняется методика расчёта и роль решения ОСС при начислениях по ОДПУ выше норматива.', linkedCase: 'DEMO-102', claimToCheck: '«Перерасчёт КР на СОИ отменяется для всех домов без исключения»' },
      { id: 'N-03', date: '19.12.2026', branch: 'Судебная практика', importance: 'Средняя', sourcesCount: 2, title: 'Ответственность за залив из радиатора без запорных кранов: диагностика до ответа', summary: 'Подчёркнута роль акта осмотра и проверки самовольной замены прибора при применении п. 6 ПП РФ № 491 и ст. 14 ГК РФ.', linkedCase: 'DEMO-103', claimToCheck: '«Собственник освобождается от ответственности за залив в любом случае, если нет кранов»' },
      { id: 'N-04', date: '17.12.2026', branch: 'Закупки · 44-ФЗ', importance: 'Средняя', sourcesCount: 2, title: 'Разъяснения по списанию неустоек по ПП РФ № 783', summary: 'Подтверждена обязательность списания неустойки при соблюдении условий постановления.', linkedCase: 'DEMO-201', claimToCheck: '«ПП РФ № 783 распространяется на все штрафы без ограничения по проценту цены контракта»' }
    ],

    factchecks: [
      {
        id: 'FC-01',
        material: 'Отраслевая публикация: «Суды полностью запретили применение любых общих положений ГК РФ к договорам управления МКД»',
        verdict: 'Частично неточно (требует оговорки)',
        verdictType: 'warn',
        claims: [
          { text: 'Специальные нормы ст. 162 ЖК РФ приоритетнее при квалификации договора управления', status: 'Подтверждено', type: 'ok' },
          { text: 'Общие положения ГК РФ (включая ст. 9 и добросовестность) полностью запрещены', status: 'Опровергнуто', type: 'err' }
        ],
        evidence: 'Судебная практика исключает автоматическую квалификацию по ст. 426 ГК РФ без анализа ОСС, но продолжает применять общие принципы гражданского права (ст. 9, ст. 10 ГК РФ).',
        primarySources: ['ст. 162 ЖК РФ', 'ст. 9 ГК РФ', 'ст. 426 ГК РФ'],
        contradictions: 'Расхождение между упрощёнными заголовками в каналах и фактической мотивировкой судов.',
        conclusion: 'Необходимо точно разграничивать специальное регулирование ЖК РФ и сохраняющиеся принципы ГК РФ (ст. 9, добросовестность).'
      }
    ],

    materials: [
      {
        id: 'MAT-01',
        type: 'Авторская статья',
        title: 'Договор управления МКД: от публичности к добросовестности и воле ОСС',
        updated: '22.12.2026',
        collectorAllowed: true,
        linkedPos: 'POS-001',
        content: 'Условия договора управления МКД утверждаются решением общего собрания собственников (ст. 162 ЖК РФ). Поэтому автоматическая квалификация договора как публичного по ст. 426 ГК РФ искажает баланс интересов; ключевую роль играют свобода договора (ст. 9 ГК РФ) и принцип добросовестности.',
        revisions: [
          { ver: 'v0.1', date: '15.12.2026', note: 'Тезисный план' },
          { ver: 'v0.2', date: '22.12.2026', note: 'Дополнено аргументами из DEMO-101' }
        ]
      },
      {
        id: 'MAT-02',
        type: 'Глава практикума',
        title: 'Радиатор отопления без запорных кранов: «шов нормы» и диагностика до ответа',
        updated: '20.12.2026',
        collectorAllowed: true,
        linkedPos: 'POS-002',
        content: 'Прежде чем давать категоричный ответ по заливу, юрист обязан уточнить три факта: чей интерес защищается, составлен ли акт осмотра и проводилась ли самовольная замена прибора (ст. 14 ГК РФ, п. 6 ПП РФ № 491).',
        revisions: [
          { ver: 'v1.0', date: '20.12.2026', note: 'Утверждённая редакция' }
        ]
      },
      {
        id: 'MAT-03',
        type: 'Личная заметка',
        title: 'Черновик по КР на СОИ и проекту ПП РФ № 92',
        updated: '18.12.2026',
        collectorAllowed: false,
        linkedPos: 'POS-001',
        content: 'Внутренняя заметка (доступ Собирателя закрыт автором до окончания проверки).',
        revisions: [
          { ver: 'v0.1', date: '18.12.2026', note: 'Приватный черновик' }
        ]
      }
    ],

    polyphony: [
      { role: 'Юрист (Автор)', text: 'Коллеги, в DEMO-101 мы пересматриваем автоматическую квалификацию договора управления МКД как публичного (ст. 426 ГК РФ). Опора — ст. 162 ЖК РФ, ст. 9 ГК РФ и добросовестность. Где слабые места?' },
      { role: 'Теоретик права', text: 'Важно явно зафиксировать битемпоральность: когда позиция была осознана (recorded_time) и когда вступит в силу внешний акт (valid_time). Так не потеряется преемственность логики.' },
      { role: 'Критик', text: 'Оппонент сошлётся на обязанность УО заключать договор с каждым собственником. Нужно заранее показать, что условия формируются коллективно через ОСС, а не односторонне.' },
      { role: 'Собиратель', text: '[Наблюдение] Зафиксирован сдвиг метода (Shift Object). Рекомендуется связать извлечённую позицию с пересмотром связанных записей (needs_review) и пересобрать SKILL.md.' }
    ],

    feedbackItems: [
      { id: 'FB-01', source: 'Правка юриста (DEMO-101)', date: '22.12.2026', target: 'Скилл expert-civil-zhkh', text: 'Базовый черновик LLM не учитывал роль ОСС и принцип добросовестности.', reaction: 'Привело к сдвигу и обновлению позиции', statusType: 'ok' },
      { id: 'FB-02', source: 'Замечание практика (DEMO-103)', date: '20.12.2026', target: 'Метод диагностики', text: 'Нельзя отвечать по заливу без проверки самовольной замены радиатора.', reaction: 'Добавлены диагностические вопросы', statusType: 'ok' },
      { id: 'FB-03', source: 'Внешняя платформа (API)', date: '18.12.2026', target: 'DEMO-201 (44-ФЗ)', text: 'Запрос без X-API-Key корректно отклонён (HTTP 401).', reaction: 'Контроль доступа подтверждён', statusType: 'ok' }
    ]
  };

  /* =========================================================================
   * 2. APPLICATION STATE (Synced with real /api/v1/state)
   * ========================================================================= */
  const STATE = {
    loading: true,
    loadError: null,

    // Real backend snapshot
    profileId: 'expert-civil-zhkh',
    profile: null,
    profiles: [],
    cases: [],
    positions: [],
    shifts: [],
    positionEvents: [],
    releases: [],
    apiUsageLogs: [],
    mcpTools: [],
    scenarios: [],

    // Navigation & Layout
    screen: 'consultations',
    sidebarCollapsed: false,
    contextCollapsed: false,
    contextTab: 'norm',
    fullscreenEditor: false,
    editorFontSize: 14.5,

    // Consultations
    selectedConsultId: 'DEMO-101',
    consultTab: 'editor', // editor | diff
    consultSearch: '',
    drafts: {}, // case_id -> unsaved lawyer_answer text

    // Parser
    parserInput: '',
    parserOpenLevels: { 1: true, 6: true, 7: true, 9: true },

    // Legal base
    legalTab: 'search',
    legalCat: 'Все',
    selectedDocId: 'npa-162',
    verifierText: 'ст. 162 ЖК РФ; ч. 7 ст. 156 ЖК РФ; ст. 9 ГК РФ; ст. 426 ГК РФ; п. 6 ПП РФ № 491; ст. 999 ЖК РФ (ошибка)',

    // Tools (Deterministic)
    toolTab: 'calc',
    selectedCalc: 'decimal_api', // decimal_api | oss | art395 | gkh_peni | dates
    lastDecimalCalc: null,
    clipboardHistory: [
      { time: '14:20', text: 'ст. 162 ЖК РФ — условия договора управления МКД утверждаются ОСС' },
      { time: '14:05', text: 'п. 6 ПП РФ № 491 — первое отключающее устройство на ответвлении' }
    ],
    queryBuilderBranch: 'ЖКХ',
    queryBuilderNorm: 'ст. 162 ЖК РФ',
    queryBuilderGoal: 'Обосновать приоритет решения ОСС',

    // Legal Graphs
    selectedLegalGraph: 'norm',
    selectedGraphNode: 'N1',
    graphZoom: 1,
    graphTimeSlice: '2026',

    // News / Factcheck / Monitoring / Materials
    newsBranch: 'Все',
    selectedNewsId: 'N-01',
    factDeepOpen: false,
    selectedMatId: 'MAT-01',
    matTypeFilter: 'Все',
    monTargetPos: 'POS-001',
    monFeedback: '',

    // Discussions
    discTab: 'polyphony',
    polyMessages: JSON.parse(JSON.stringify(REF.polyphony)),
    polyVoiceActive: false,
    polySpeakingIdx: 0,
    polyTarget: 'Всем участникам',
    surveyProfile: { spec: 'Жилищное право, ЖКХ, управление МКД', related: 'Гражданское право, 44-ФЗ', style: 'От правоотношений и императивов к практике' },

    // Skills
    skillTab: 'editor', // editor | diff | test | history
    skillChangelog: 'Актуализация подтверждённых позиций экспертного профиля',
    playgroundResult: null,
    playgroundQuery: 'Является ли договор управления МКД публичным договором по ст. 426 ГК РФ?',

    // Collector Cabinet
    collectorTab: 'overview',
    selectedShiftId: 'SHIFT-101',
    selectedEventId: null,
    selectedFootprintGraph: 'positions',
    walkthroughScenario: 'DEMO-101',
    walkthroughLastResult: null,

    // Platform (API / MCP)
    platformTab: 'compare', // compare | api | logs
    apiQuery: 'Является ли договор управления МКД публичным договором по ст. 426 ГК РФ?',
    apiLastResponse: null,
    mcpSelectedTool: 'fetch_shift',
    mcpLastResponse: null,

    // Architecture
    archTab: 'map',
    archMapData: null,
    archMigrationsData: null,
    archStatusFilter: 'all',

    // Floating Collector Chat
    collectorOpen: false,
    collectorExpanded: false,
    collectorPaused: false,
    collectorLevel: 'queue',
    collectorChat: [
      { from: 'collector', time: 'сейчас', text: 'Я наблюдаю за разрешёнными материалами в режиме чтения и не изменяю ваши тексты. Сейчас в работе есть два вопроса для уточнения позиции по договору управления МКД (ст. 162 ЖК РФ и ст. 426 ГК РФ) и по делу о радиаторе без кранов.', action: { label: 'Открыть вопросы юристу', screen: 'collector', tab: 'questions' } },
      { from: 'collector', time: 'сейчас', text: 'Обращение по собственной инициативе: я заметил расхождение между базовым ответом о публичности договора и вашей более поздней позицией о роли решения ОСС. Подтвердите, следует ли закрепить эту оговорку в профессиональной инструкции?', action: { label: 'Перейти к предложениям', screen: 'collector', tab: 'proposals' } }
    ],

    // Spotlight Tour
    tourActive: false,
    tourScenarioId: 'overview',
    tourStepIdx: 0,
    tourAutoTimer: null
  };

  /* =========================================================================
   * 3. SPOTLIGHT TOUR SCENARIOS
   * ========================================================================= */
  const TOUR_SCENARIOS = [
    {
      id: 'overview',
      name: 'Обзорный тур (все разделы)',
      steps: [
        { screen: 'consultations', selector: '[data-tour="consult-main"]', title: '1. Единый рабочий кабинет юриста', text: 'Кейсы РФ подгружаются напрямую из SQLite (DEMO-101, DEMO-102, DEMO-103, DEMO-201). Редактор сохраняет правки и экспортирует настоящий .docx.' },
        { screen: 'consultations', selector: '[data-tour="context-panel"]', title: '2. Контекстная панель', text: 'Справа — ссылки, применённые позиции и быстрый доступ к Собирателю. Панель сворачивается одним нажатием.' },
        { screen: 'parser', selector: '[data-tour="parser-list"]', title: '3. Парсер ситуации (10 уровней)', text: 'Структурированное раскрытие ситуации от фактов и общественных отношений до квалификации.' },
        { screen: 'tools', selector: '[data-tour="tools-det"]', title: '4. Детерминированные инструменты', text: 'Точный серверный Decimal-калькулятор (/api/v1/calculate) и клиентские формулы ОСС / ст. 395 / пени ЖКХ без обращения к LLM.' },
        { screen: 'skills', selector: '[data-tour="skills-main"]', title: '5. Мастерская скиллов (SKILL.md + diff)', text: 'Реальная компиляция версий v1.0 → v1.1 и unified diff на основе подтверждённых позиций в SQLite.' },
        { screen: 'collector', tab: 'shift', selector: '[data-tour="collector-main"]', title: '6. Кабинет Собирателя и Shift Object', text: 'Битемпоральные сдвиги (valid_time vs recorded_time), 6-шаговый прогон с записью событий в append-only таблицу position_event.' },
        { screen: 'platform', selector: '[data-tour="platform-main"]', title: '7. Внешняя платформа (API / MCP)', text: 'Проверка строгого X-API-Key (401 без ключа / 200 OK с ключом), реальные вызовы MCP JSON-RPC 2.0 и журнал api_usage_log.' },
        { screen: 'architecture', selector: '[data-tour="arch-map"]', title: '8. Интерактивная архитектурная карта', text: 'Вся архитектура от рабочей среды до внешней платформы. Каждый блок открывает реальный экран.' }
      ]
    },
    {
      id: 'shift_flow',
      name: 'Сценарий 1. Первичное снятие слепка',
      steps: [
        { screen: 'collector', tab: 'init', selector: '[data-tour="collector-main"]', title: '12 процессов первичного слепка', text: 'Нелинейный процесс: юрист работает в кабинете, пока фоново обрабатывается архив. Без ложного процента полноты.' },
        { screen: 'collector', tab: 'gateway', selector: '[data-tour="collector-main"]', title: 'Входной шлюз Read-Only', text: 'Собиратель читает только разрешённые источники и не изменяет исходники.' }
      ]
    },
    {
      id: 'sc_consult',
      name: 'Сценарий 2. Повседневная консультация',
      steps: [
        { screen: 'consultations', selector: '[data-tour="consult-list"]', title: 'Очередь вопросов из SQLite', text: 'Выбор кейса DEMO-101, обезличенный текст, правка эксперта и экспорт .docx.' },
        { screen: 'consultations', selector: '[data-tour="consult-main"]', title: 'Diff и извлечение позиции', text: 'Правка юриста сравнивается с базовым ответом LLM и передаётся в Решатель.' }
      ]
    },
    {
      id: 'sc_news',
      name: 'Сценарий 3. Новостник и фактчекер',
      steps: [
        { screen: 'news', selector: '[data-tour="news-list"]', title: 'Отраслевая лента', text: 'Фильтрация по темам и передача утверждения на проверку в Фактчекер.' },
        { screen: 'factcheck', selector: '[data-tour="fact-main"]', title: 'Разбор утверждений', text: 'Проверка доказательств, противоречий и взвешенное заключение.' }
      ]
    },
    {
      id: 'sc_mon',
      name: 'Сценарий 4. Мониторинг НПА',
      steps: [
        { screen: 'monitoring', selector: '[data-tour="mon-main"]', title: 'Связь изменений НПА со слепком', text: 'Симуляция изменения ПП РФ № 92 реально переводит выбранную позицию в needs_review в SQLite.' }
      ]
    },
    {
      id: 'sc_poly',
      name: 'Сценарий 5. Многоголосие',
      steps: [
        { screen: 'discussions', tab: 'polyphony', selector: '[data-tour="polyphony-main"]', title: 'Многоголосие без аватаров роботов', text: 'Имена и роли участников, адресные реплики, голосовая симуляция и экспорт стенограммы.' }
      ]
    },
    {
      id: 'sc_author',
      name: 'Сценарий 6. Авторская работа',
      steps: [
        { screen: 'materials', selector: '[data-tour="mat-main"]', title: 'Авторская мастерская', text: 'Редактор, версии, связи, фильтр каталога и управление доступом Собирателя.' }
      ]
    },
    {
      id: 'sc_skills',
      name: 'Сценарий 7. Скиллы и промпты',
      steps: [
        { screen: 'skills', tab: 'diff', selector: '[data-tour="skills-main"]', title: 'Компиляция SKILL.md и diff', text: 'Сравнение версий v1.0 → v1.1 и скачивание готового файла.' },
        { screen: 'skills', tab: 'test', selector: '[data-tour="skills-main"]', title: 'Тестовый полигон A/B', text: 'Сравнение ответов до и после применения подтверждённых позиций.' }
      ]
    },
    {
      id: 'sc_shift',
      name: 'Сценарий 8. Сдвиг позиции и история',
      steps: [
        { screen: 'collector', tab: 'shift', selector: '[data-tour="collector-main"]', title: 'Shift Object (Toulmin)', text: 'Битемпоральный сдвиг valid_time vs recorded_time с полями claim, ground, warrant, rebuttal.' },
        { screen: 'collector', tab: 'history', selector: '[data-tour="collector-main"]', title: 'Битемпоральная история мышления', text: 'Отделяет дату материала, обнаружения, подтверждения и период действия нормы.' }
      ]
    },
    {
      id: 'sc_calc',
      name: 'Сценарий 9. Калькуляторы и графы',
      steps: [
        { screen: 'tools', selector: '[data-tour="tools-det"]', title: 'Детерминированные инструменты', text: 'Серверный Decimal-калькулятор, ОСС, пени ЖКХ, сроки, конструктор запросов и буфер.' },
        { screen: 'graphs', selector: '[data-tour="graphs-main"]', title: 'Правовые графы и временной срез', text: '5 типов графов с переключением временного среза 2021–2026.' }
      ]
    },
    {
      id: 'sc_export',
      name: 'Сценарий 10. Передача опыта и развитие',
      steps: [
        { screen: 'collector', tab: 'walkthrough', selector: '[data-tour="collector-main"]', title: '6-шаговый прогон на бэкенде', text: 'Шаги 1→6 реально пишут события в position_event и собирают релиз.' },
        { screen: 'collector', tab: 'qa', selector: '[data-tour="collector-main"]', title: 'Контроль качества и ограничения', text: 'Прозрачное отображение пробелов без ложной полноты.' },
        { screen: 'platform', tab: 'api', selector: '[data-tour="platform-main"]', title: 'Внешняя платформа (API / MCP)', text: 'X-API-Key (401/200) и MCP JSON-RPC 2.0.' }
      ]
    }
  ];

  /* =========================================================================
   * 4. HELPERS & API CLIENT
   * ========================================================================= */
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  function esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function showToast(msg) {
    const wrap = $('#toastWrap');
    const el = document.createElement('div');
    el.className = 'toast';
    el.textContent = msg;
    wrap.appendChild(el);
    setTimeout(() => { el.remove(); }, 3400);
  }

  async function apiFetch(url, options = {}) {
    const headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
    const res = await fetch(url, Object.assign({}, options, { headers }));
    let data = null;
    try { data = await res.json(); } catch (_) { data = null; }
    if (!res.ok) {
      const err = new Error((data && data.detail) || `HTTP ${res.status}`);
      err.status = res.status;
      err.payload = data;
      throw err;
    }
    return data;
  }

  async function loadState(profileId = STATE.profileId) {
    STATE.loading = true;
    STATE.loadError = null;
    try {
      const st = await apiFetch(`/api/v1/state?profile_id=${encodeURIComponent(profileId)}`);
      STATE.profile = st.profile;
      STATE.profileId = st.profile.profile_id;
      STATE.profiles = st.profiles || [];
      STATE.cases = st.cases || [];
      STATE.positions = st.positions || [];
      STATE.shifts = st.shifts || [];
      STATE.positionEvents = st.position_events || [];
      STATE.releases = st.releases || [];
      STATE.apiUsageLogs = st.api_usage_logs || [];
      STATE.mcpTools = st.mcp_tools || [];
      STATE.scenarios = st.scenarios || [];

      if (STATE.cases.length && !STATE.cases.find(c => c.case_id === STATE.selectedConsultId)) {
        STATE.selectedConsultId = STATE.cases[0].case_id;
      }
      const activeCase = getActiveCase();
      if (activeCase && !STATE.parserInput) STATE.parserInput = activeCase.sanitized_text || activeCase.title;
      if (STATE.shifts.length && !STATE.shifts.find(s => s.shift_id === STATE.selectedShiftId)) {
        STATE.selectedShiftId = STATE.shifts[0].shift_id;
      }
      if (STATE.positionEvents.length && !STATE.selectedEventId) {
        STATE.selectedEventId = STATE.positionEvents[0].id;
      }
      if (STATE.positions.length && !STATE.positions.find(p => p.position_id === STATE.monTargetPos)) {
        STATE.monTargetPos = STATE.positions[0].position_id;
      }
    } catch (e) {
      STATE.loadError = e.message || String(e);
    } finally {
      STATE.loading = false;
      renderAll();
    }
  }

  function getActiveCase() {
    return STATE.cases.find(c => c.case_id === STATE.selectedConsultId) || STATE.cases[0] || null;
  }

  function getDraft(c) {
    if (!c) return '';
    return Object.prototype.hasOwnProperty.call(STATE.drafts, c.case_id)
      ? STATE.drafts[c.case_id]
      : (c.lawyer_answer || '');
  }

  function navigate(screen, opts = {}) {
    STATE.screen = screen;
    if (opts.tab) {
      if (screen === 'collector') STATE.collectorTab = opts.tab;
      if (screen === 'discussions') STATE.discTab = opts.tab;
      if (screen === 'skills') STATE.skillTab = opts.tab;
      if (screen === 'tools') STATE.toolTab = opts.tab;
      if (screen === 'legalbase') STATE.legalTab = opts.tab;
      if (screen === 'platform') STATE.platformTab = opts.tab;
      if (screen === 'architecture') STATE.archTab = opts.tab;
    }
    if (opts.consultId) STATE.selectedConsultId = opts.consultId;
    renderAll();
  }

  function statusTagClass(status) {
    if (status === 'confirmed' || status === 'published') return 'ok';
    if (status === 'needs_review' || status === 'pending' || status === 'packaged') return 'warn';
    if (status === 'rejected' || status === 'superseded') return 'err';
    return '';
  }

  function statusLabelRu(status) {
    const map = {
      confirmed: 'Подтверждена',
      pending: 'Ожидает решения',
      needs_review: 'На пересмотре',
      deferred: 'Отложена',
      rejected: 'Отклонена',
      superseded: 'Заменена',
      draft: 'Черновик',
      packaged: 'Упакован',
      published: 'Опубликован'
    };
    return map[status] || status || '—';
  }

  /* =========================================================================
   * 5. SHELL & CONTEXT PANEL
   * ========================================================================= */
  function renderNav() {
    $$('.nav-item').forEach(btn => btn.classList.toggle('active', btn.dataset.screen === STATE.screen));
    $('#sidebar').classList.toggle('collapsed', STATE.sidebarCollapsed);
    $('#contextPanel').classList.toggle('collapsed', STATE.contextCollapsed);
    $('#appShell').classList.toggle('fullscreen-editor', STATE.fullscreenEditor);
    document.documentElement.style.setProperty('--editor-size', STATE.editorFontSize + 'px');

    const ver = STATE.profile ? STATE.profile.current_version : 'v1.0';
    $('#profileVersionBadge').textContent = ver;
    $('#navSkillVer').textContent = ver;
    $('#navConsultCount').textContent = STATE.cases.length ? String(STATE.cases.length) : '—';

    const c = getActiveCase();
    $('#contextCrumb').innerHTML = c
      ? `Контекст: <strong>${esc(c.case_id)} · ${esc(c.title)}</strong>`
      : 'Контекст: <strong>загрузка...</strong>';

    const sel = $('#sidebarProfileSelect');
    if (STATE.profiles.length && sel.options.length !== STATE.profiles.length) {
      sel.innerHTML = STATE.profiles.map(p => `<option value="${esc(p.profile_id)}" ${p.profile_id === STATE.profileId ? 'selected' : ''}>${esc(p.title)}</option>`).join('');
    } else if (sel.value !== STATE.profileId) {
      sel.value = STATE.profileId;
    }

    const pendingCount = STATE.positions.filter(p => p.status === 'pending' || p.status === 'needs_review').length;
    $('#notifCount').textContent = `(${pendingCount})`;
  }

  function renderContextPanel() {
    const c = getActiveCase();
    $$('.context-tab').forEach(t => t.classList.toggle('active', t.dataset.ctxTab === STATE.contextTab));
    const body = $('#contextBody');

    if (STATE.contextTab === 'norm') {
      const refs = (c && c.references) || [];
      body.innerHTML = `
        <div class="ctx-block">
          <div class="ctx-title">Нормы и ссылки (${refs.length})</div>
          ${refs.length ? refs.map(r => `
            <div class="ctx-item">
              <strong>${esc(r.citation || r.ref || r.title || 'Ссылка')}</strong>
              <div class="muted">${esc(r.status || r.note || r.summary || '')}</div>
              <div style="margin-top:4px;"><button class="btn btn-xs" data-go-screen="legalbase">Открыть в базе</button></div>
            </div>
          `).join('') : '<div class="muted">Нет привязанных ссылок</div>'}
        </div>
        <div class="ctx-block">
          <div class="ctx-title">PII-обезличивание до ИИ</div>
          ${(c && c.pii_findings && c.pii_findings.length) ? c.pii_findings.map(f => `
            <div class="ctx-item"><span class="status-tag ok">Скрыто</span> ${esc(typeof f === 'string' ? f : (f.label || f.type || JSON.stringify(f)))}</div>
          `).join('') : '<div class="muted">Синтетический текст без открытых ПДн</div>'}
        </div>
      `;
    } else if (STATE.contextTab === 'skills') {
      const ver = STATE.profile ? STATE.profile.current_version : 'v1.0';
      const topPos = STATE.positions.slice(0, 4);
      body.innerHTML = `
        <div class="ctx-block">
          <div class="ctx-title">Активный профиль и скилл</div>
          <div class="ctx-item">
            <strong class="mono">${esc(STATE.profileId)} · ${esc(ver)}</strong>
            <div class="muted">Подтверждённых позиций: ${STATE.positions.filter(p => p.status === 'confirmed').length}</div>
            <div style="margin-top:5px;"><button class="btn btn-xs" data-go-screen="skills">Открыть мастерскую</button></div>
          </div>
        </div>
        <div class="ctx-block">
          <div class="ctx-title">Позиции реестра (${STATE.positions.length})</div>
          ${topPos.map(p => `
            <div class="ctx-item">
              <strong>${esc(p.position_id)}: ${esc(p.title)}</strong>
              <div style="margin-top:3px;"><span class="status-tag ${statusTagClass(p.status)}">${esc(statusLabelRu(p.status))}</span></div>
            </div>
          `).join('')}
        </div>
      `;
    } else {
      const reviewPos = STATE.positions.filter(p => p.status === 'needs_review' || p.status === 'pending');
      const lastEvts = STATE.positionEvents.slice(0, 4);
      body.innerHTML = `
        <div class="ctx-block">
          <div class="ctx-title">Требует внимания (${reviewPos.length})</div>
          ${reviewPos.length ? reviewPos.map(p => `
            <div class="ctx-item">
              <strong>${esc(p.position_id)} · ${esc(statusLabelRu(p.status))}</strong>
              <div class="muted">${esc(p.review_reason || p.title)}</div>
            </div>
          `).join('') : '<div class="muted">Нет позиций на пересмотре</div>'}
          <div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:6px;">
            <button class="btn btn-xs btn-accent-outline" data-go-screen="collector" data-go-tab="shift">Сдвиги</button>
            <button class="btn btn-xs" data-go-screen="collector" data-go-tab="walkthrough">6-шаговый прогон</button>
          </div>
        </div>
        <div class="ctx-block">
          <div class="ctx-title">Последние события SQLite</div>
          ${lastEvts.map(e => `
            <div class="ctx-item"><span class="mono">${esc(e.event_type)}</span> · <span class="muted">${esc(e.position_id || '—')}</span></div>
          `).join('') || '<div class="muted">Журнал пуст</div>'}
        </div>
      `;
    }

    $$('[data-go-screen]', body).forEach(b => {
      b.addEventListener('click', () => navigate(b.dataset.goScreen, { tab: b.dataset.goTab }));
    });
  }

  /* =========================================================================
   * 6. SCREEN RENDERERS
   * ========================================================================= */

  // --- 1. CONSULTATIONS (Real SQLite cases) ---
  function renderConsultations(root) {
    if (STATE.loadError) {
      root.innerHTML = `<div class="screen-scroll"><div class="notice-bar err"><span>Ошибка загрузки <code>/api/v1/state</code>: ${esc(STATE.loadError)}</span><button class="btn btn-xs" id="btnRetryState">Повторить</button></div></div>`;
      $('#btnRetryState', root).addEventListener('click', () => loadState());
      return;
    }
    const c = getActiveCase();
    if (!c) {
      root.innerHTML = `<div class="screen-scroll"><div class="notice-bar">Загрузка данных рабочей среды...</div></div>`;
      return;
    }
    const filtered = STATE.cases.filter(item =>
      (item.title + ' ' + item.case_id + ' ' + (item.sanitized_text || '')).toLowerCase().includes(STATE.consultSearch.toLowerCase())
    );
    const draft = getDraft(c);

    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap">
          <h1 class="screen-title">Консультационная деятельность</h1>
          <div class="screen-sub">Рабочий экран юриста · Данные синхронизированы с SQLite (<code>/api/v1/cases/*</code>)</div>
        </div>
        <div class="screen-actions">
          <button class="btn btn-sm" id="btnConsultParse">Парсер</button>
          <button class="btn btn-sm" id="btnConsultCalc">Калькулятор</button>
          <button class="btn btn-sm" id="btnConsultVerify">Верификатор</button>
          <button class="btn btn-sm" id="btnConsultDocx">Скачать DOCX</button>
          <button class="btn btn-sm" id="btnToggleFS">${STATE.fullscreenEditor ? 'Выйти из полного экрана' : 'Полноэкранный редактор'}</button>
          <button class="btn btn-sm btn-accent" id="btnExtractPos">Извлечь позицию → Решатель</button>
        </div>
      </div>

      <div class="split-pane">
        <div class="list-pane" data-tour="consult-list">
          <div class="list-pane-head">
            <input type="text" class="input" id="consultSearchInput" placeholder="Фильтр кейсов РФ..." value="${esc(STATE.consultSearch)}" />
            <div style="display:flex;justify-content:space-between;font-size:11.5px;color:var(--text-secondary);">
              <span>Кейсов: ${filtered.length}</span>
              <span>Профиль: ${esc(STATE.profileId)}</span>
            </div>
          </div>
          <div class="list-pane-body">
            ${filtered.map(item => `
              <div class="list-item ${item.case_id === c.case_id ? 'active' : ''}" data-select-consult="${esc(item.case_id)}">
                <div class="list-item-meta" style="margin-bottom:3px;">
                  <span class="mono">${esc(item.case_id)}</span>
                  <span class="status-tag ${item.status === 'reviewed' ? 'ok' : 'warn'}">${esc(item.status || 'draft')}</span>
                </div>
                <div class="list-item-title">${esc(item.title)}</div>
              </div>
            `).join('')}
          </div>
        </div>

        <div class="work-pane" data-tour="consult-main">
          <div class="panel">
            <div class="panel-head">
              <div><span class="mono" style="margin-right:8px;">${esc(c.case_id)}</span><span class="panel-title">${esc(c.title)}</span></div>
              <span class="sim-pill">Обезличено до ИИ</span>
            </div>
            <div class="panel-body">
              <div class="field-label">Вопрос клиента (sanitized_text)</div>
              <div class="legal-prose" style="padding:10px 12px;background:var(--surface-subtle);border:1px solid var(--border);border-radius:var(--radius);margin-bottom:10px;">
                ${esc(c.sanitized_text)}
              </div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">
                <button class="btn btn-xs" id="btnApplySuggested">Подставить эталонную правку</button>
                <button class="btn btn-xs" id="btnConsultToBase">Открыть правовую базу</button>
                <button class="btn btn-xs" id="btnConsultToGraph">Правовой граф</button>
              </div>
            </div>
          </div>

          <div class="panel">
            <div class="panel-head" style="padding-bottom:0;border-bottom:none;">
              <div style="display:flex;gap:4px;">
                <button class="subtab ${STATE.consultTab === 'editor' ? 'active' : ''}" data-ctab="editor">Редактор ответа (Правка эксперта)</button>
                <button class="subtab ${STATE.consultTab === 'diff' ? 'active' : ''}" data-ctab="diff">Сравнение: Базовый ИИ ↔ Правка эксперта</button>
              </div>
              <div style="display:flex;align-items:center;gap:4px;padding-bottom:6px;">
                <span class="muted" style="font-size:11.5px;">Шрифт:</span>
                <button class="btn btn-xs" id="btnFontDec">A−</button>
                <button class="btn btn-xs" id="btnFontInc">A+</button>
              </div>
            </div>
            <div style="border-top:1px solid var(--border);" class="panel-body">
              ${STATE.consultTab === 'editor' ? `
                <textarea class="textarea editor" id="consultEditorArea">${esc(draft)}</textarea>
                <div style="display:flex;justify-content:space-between;align-items:center;margin-top:8px;flex-wrap:wrap;gap:8px;">
                  <span class="muted" style="font-size:12px;">Черновик сохраняется при переключении инструментов · Read-Only наблюдение Собирателя</span>
                  <div style="display:flex;gap:6px;">
                    <button class="btn btn-sm" id="btnConsultSave">Сохранить в SQLite</button>
                    <button class="btn btn-sm btn-accent" id="btnExtractPos2">Извлечь позицию</button>
                  </div>
                </div>
              ` : `
                <div class="two-col">
                  <div>
                    <div class="field-label">Ответ базового ИИ <span class="sim-pill warn">симуляция LLM</span></div>
                    <div class="diff-box"><div class="diff-line diff-del">- ${esc(c.base_ai_answer)}</div></div>
                  </div>
                  <div>
                    <div class="field-label">Правка эксперта (текущий черновик)</div>
                    <div class="diff-box"><div class="diff-line diff-add">+ ${esc(draft)}</div></div>
                  </div>
                </div>
              `}
            </div>
          </div>
        </div>
      </div>
    `;

    $('#consultSearchInput', root).addEventListener('input', e => {
      STATE.consultSearch = e.target.value;
      renderConsultations(root);
    });
    $$('[data-select-consult]', root).forEach(el => {
      el.addEventListener('click', () => {
        STATE.selectedConsultId = el.dataset.selectConsult;
        const next = getActiveCase();
        if (next) STATE.parserInput = next.sanitized_text || next.title;
        renderAll();
      });
    });
    $$('[data-ctab]', root).forEach(b => b.addEventListener('click', () => { STATE.consultTab = b.dataset.ctab; renderConsultations(root); }));

    const ed = $('#consultEditorArea', root);
    if (ed) ed.addEventListener('input', e => { STATE.drafts[c.case_id] = e.target.value; });

    $('#btnFontDec', root).addEventListener('click', () => { STATE.editorFontSize = Math.max(12, STATE.editorFontSize - 1); renderNav(); });
    $('#btnFontInc', root).addEventListener('click', () => { STATE.editorFontSize = Math.min(19, STATE.editorFontSize + 1); renderNav(); });
    $('#btnToggleFS', root).addEventListener('click', () => { STATE.fullscreenEditor = !STATE.fullscreenEditor; renderAll(); });
    $('#btnConsultParse', root).addEventListener('click', () => { STATE.parserInput = c.sanitized_text || c.title; navigate('parser'); });
    $('#btnConsultCalc', root).addEventListener('click', () => openQuickTool('calc'));
    $('#btnConsultVerify', root).addEventListener('click', () => navigate('legalbase', { tab: 'verifier' }));
    $('#btnConsultDocx', root).addEventListener('click', () => { window.location.href = `/api/v1/cases/${encodeURIComponent(c.case_id)}/docx`; });
    $('#btnConsultToBase', root).addEventListener('click', () => navigate('legalbase'));
    $('#btnConsultToGraph', root).addEventListener('click', () => navigate('graphs'));

    $('#btnApplySuggested', root).addEventListener('click', () => {
      if (c.suggested_edit) {
        STATE.drafts[c.case_id] = c.suggested_edit;
        STATE.consultTab = 'editor';
        showToast(`Эталонная правка подставлена для ${c.case_id}`);
        renderConsultations(root);
      }
    });

    const saveBtn = $('#btnConsultSave', root);
    if (saveBtn) saveBtn.addEventListener('click', async () => {
      try {
        await apiFetch(`/api/v1/cases/${encodeURIComponent(c.case_id)}/answer`, {
          method: 'POST',
          body: JSON.stringify({ lawyer_answer: getDraft(c) })
        });
        c.lawyer_answer = getDraft(c);
        showToast(`Ответ ${c.case_id} сохранён в SQLite`);
      } catch (e) { showToast(`Ошибка сохранения: ${e.message}`); }
    });

    const doExtract = async () => {
      try {
        const res = await apiFetch(`/api/v1/cases/${encodeURIComponent(c.case_id)}/extract-position`, {
          method: 'POST',
          body: JSON.stringify({ lawyer_answer: getDraft(c) })
        });
        STATE.collectorChat.push({
          from: 'collector',
          time: 'сейчас',
          text: `Извлечена позиция-кандидат ${res.position_id} из правки по кейсу ${c.case_id}. Событие CONFLICT_DETECTED записано в append-only журнал.`,
          action: { label: 'Открыть в Собирателе', screen: 'collector', tab: 'positions' }
        });
        showToast(`Позиция ${res.position_id} извлечена → Решатель`);
        await loadState();
      } catch (e) { showToast(`Ошибка извлечения: ${e.message}`); }
    };
    $('#btnExtractPos', root).addEventListener('click', doExtract);
    const ex2 = $('#btnExtractPos2', root);
    if (ex2) ex2.addEventListener('click', doExtract);
  }

  // --- 2. PARSER ---
  function renderParser(root) {
    const c = getActiveCase();
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap">
          <h1 class="screen-title">Парсер юридической ситуации</h1>
          <div class="screen-sub">10-уровневое раскрытие ситуации от фактов и общественных отношений до квалификации</div>
        </div>
        <div class="screen-actions">
          <span class="sim-pill warn">Симуляция разбора</span>
          <button class="btn btn-sm" id="btnParserExpandAll">Раскрыть/свернуть все</button>
          <button class="btn btn-sm" id="btnParserToConsult">В консультацию</button>
        </div>
      </div>
      <div class="screen-scroll">
        <div class="panel">
          <div class="panel-head">
            <span class="panel-title">Исходная ситуация (${c ? esc(c.case_id) : '—'})</span>
            <button class="btn btn-xs btn-accent" id="btnRunParser">Обновить разбор</button>
          </div>
          <div class="panel-body">
            <textarea class="textarea" id="parserInputArea" rows="3">${esc(STATE.parserInput || (c ? c.sanitized_text : ''))}</textarea>
          </div>
        </div>
        <div class="panel" data-tour="parser-list">
          <div class="panel-head"><span class="panel-title">Структурированное исследование (10 уровней)</span></div>
          <div class="panel-body tight">
            ${REF.parserLevels.map(lv => {
              const open = !!STATE.parserOpenLevels[lv.n];
              return `
                <div class="acc-item">
                  <button class="acc-head" data-toggle-lv="${lv.n}">
                    <span><span class="mono muted" style="margin-right:8px;">${String(lv.n).padStart(2, '0')}.</span>${esc(lv.title)}</span>
                    <span class="muted" style="font-size:12px;">${open ? 'Свернуть −' : 'Раскрыть +'}</span>
                  </button>
                  <div class="acc-body">
                    <div style="margin-bottom:${open ? '8px' : '0'};">${esc(lv.summary)}</div>
                    ${open ? `<div style="padding:8px 10px;background:var(--surface-subtle);border-left:2px solid var(--accent);font-size:12.5px;color:var(--text-secondary);">${esc(lv.details)}</div>` : ''}
                  </div>
                </div>`;
            }).join('')}
          </div>
        </div>
      </div>
    `;
    $('#parserInputArea', root).addEventListener('input', e => { STATE.parserInput = e.target.value; });
    $('#btnRunParser', root).addEventListener('click', () => {
      STATE.parserOpenLevels = { 1: true, 2: true, 6: true, 7: true, 9: true };
      showToast('Разбор ситуации обновлён (симуляция)');
      renderParser(root);
    });
    $('#btnParserExpandAll', root).addEventListener('click', () => {
      const allOpen = Object.keys(STATE.parserOpenLevels).length === 10;
      STATE.parserOpenLevels = {};
      if (!allOpen) REF.parserLevels.forEach(l => { STATE.parserOpenLevels[l.n] = true; });
      renderParser(root);
    });
    $$('[data-toggle-lv]', root).forEach(b => b.addEventListener('click', () => {
      const n = Number(b.dataset.toggleLv);
      STATE.parserOpenLevels[n] = !STATE.parserOpenLevels[n];
      renderParser(root);
    }));
    $('#btnParserToConsult', root).addEventListener('click', () => navigate('consultations'));
  }

  // --- 3. LEGAL BASE (4 tabs: search | research | compare | verifier) ---
  function renderLegalBase(root) {
    const cats = ['Все', 'Законодательство', 'Официальные разъяснения'];
    const docs = REF.legalBaseDocs.filter(d => STATE.legalCat === 'Все' || d.cat === STATE.legalCat);
    const activeDoc = REF.legalBaseDocs.find(d => d.id === STATE.selectedDocId) || docs[0];
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap">
          <h1 class="screen-title">Правовая база и исследования</h1>
          <div class="screen-sub">Поиск НПА, углублённое исследование, сравнение редакций и верификатор ссылок</div>
        </div>
        <div class="screen-actions"><span class="sim-pill warn">Симуляция проверки НПА</span></div>
      </div>
      <div class="subtabs">
        <button class="subtab ${STATE.legalTab==='search'?'active':''}" data-ltab="search">Поиск и просмотр</button>
        <button class="subtab ${STATE.legalTab==='research'?'active':''}" data-ltab="research">Исследователь</button>
        <button class="subtab ${STATE.legalTab==='compare'?'active':''}" data-ltab="compare">Сравнение редакций НПА</button>
        <button class="subtab ${STATE.legalTab==='verifier'?'active':''}" data-ltab="verifier">Верификатор ссылок</button>
      </div>
      ${STATE.legalTab === 'search' ? `
        <div class="split-pane">
          <div class="list-pane">
            <div class="list-pane-head">
              <div style="display:flex;gap:4px;flex-wrap:wrap;">
                ${cats.map(cat => `<button class="btn btn-xs ${STATE.legalCat === cat ? 'btn-accent-outline' : ''}" data-lcat="${esc(cat)}">${esc(cat)}</button>`).join('')}
              </div>
            </div>
            <div class="list-pane-body">
              ${docs.map(d => `
                <div class="list-item ${d.id === activeDoc.id ? 'active' : ''}" data-ldoc="${esc(d.id)}">
                  <div class="list-item-meta"><span>${esc(d.cat)}</span> · <span class="mono">${esc(d.status)}</span></div>
                  <div class="list-item-title">${esc(d.ref)}</div>
                  <div class="list-item-meta">${esc(d.title)}</div>
                </div>
              `).join('')}
            </div>
          </div>
          <div class="work-pane">
            <div class="panel">
              <div class="panel-head">
                <div><strong>${esc(activeDoc.ref)}</strong> — ${esc(activeDoc.title)}</div>
                <span class="status-tag ok">${esc(activeDoc.status)}</span>
              </div>
              <div class="panel-body">
                <div class="legal-prose">${esc(activeDoc.text)}</div>
                <div style="margin-top:12px;display:flex;gap:6px;flex-wrap:wrap;">
                  <button class="btn btn-sm" id="btnInsertNorm">Вставить ссылку в черновик ${esc(STATE.selectedConsultId)}</button>
                  <button class="btn btn-sm" id="btnDocToGraph">Показать в графе</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      ` : STATE.legalTab === 'research' ? `
        <div class="screen-scroll">
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Исследование: Соотношение ст. 162 ЖК РФ и ст. 426 ГК РФ</span><span class="sim-pill warn">Симуляция исследования</span></div>
            <div class="panel-body">
              <ol style="margin:0 0 12px;padding-left:18px;font-size:13px;line-height:1.6;">
                <li><strong>Специальный режим:</strong> условия договора управления утверждаются решением ОСС (ст. 162 ЖК РФ).</li>
                <li><strong>Принцип добросовестности:</strong> применяются общие начала ст. 9 ГК РФ и защита слабой стороны.</li>
                <li><strong>Диагностика:</strong> по спорам о заливе (DEMO-103) факты проверяются до правовой квалификации.</li>
              </ol>
              <div class="two-col">
                <div class="ctx-item"><strong>Аргумент в пользу позиции</strong><div class="muted">Специальная норма ЖК РФ исключает автоматическое подчинение ст. 426 ГК РФ.</div></div>
                <div class="ctx-item"><strong>Риск / возражение оппонента</strong><div class="muted">УО может ссылаться на обязанность заключать договор с каждым собственником.</div></div>
              </div>
            </div>
          </div>
        </div>
      ` : STATE.legalTab === 'compare' ? `
        <div class="screen-scroll">
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Сравнение редакций НПА (ч. 7 ст. 156 ЖК РФ / ПП РФ № 92)</span></div>
            <div class="panel-body">
              <div class="field-label">ч. 7 ст. 156 ЖК РФ (прежняя vs действующая редакция)</div>
              <div class="diff-box" style="margin-bottom:12px;">
                <div class="diff-line diff-del">- Размер платы за содержание и ремонт жилого помещения в МКД определяется на общем собрании собственников...</div>
                <div class="diff-line diff-add">+ Размер платы за содержание жилого помещения в МКД определяется на общем собрании собственников с учётом предложений управляющей организации и устанавливается на срок не менее одного года.</div>
              </div>
              <div class="field-label">Проект изменений ПП РФ № 92 (КР на СОИ)</div>
              <div class="diff-box">
                <div class="diff-line diff-ctx">  Перерасчёт размера платы за коммунальные ресурсы на содержание общего имущества.</div>
                <div class="diff-line diff-add">+ [Проект] Уточнённая методика расчёта по ОДПУ и учёт решения ОСС.</div>
              </div>
            </div>
          </div>
        </div>
      ` : `
        <div class="screen-scroll">
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Верификатор реквизитов и правовых ссылок</span><span class="sim-pill det">Детерминированная проверка</span></div>
            <div class="panel-body">
              <div class="field-label">Список ссылок для проверки</div>
              <textarea class="textarea mono" id="verifierInput" rows="2" style="margin-bottom:10px;">${esc(STATE.verifierText)}</textarea>
              <table class="tbl"><thead><tr><th>Ссылка</th><th>Статус</th><th>Комментарий</th></tr></thead><tbody>
                <tr><td class="mono">ст. 162 ЖК РФ</td><td><span class="status-tag ok">Действует</span></td><td>Реквизиты верны.</td></tr>
                <tr><td class="mono">ч. 7 ст. 156 ЖК РФ</td><td><span class="status-tag ok">Действует</span></td><td>Реквизиты верны.</td></tr>
                <tr><td class="mono">ст. 9 / ст. 426 ГК РФ</td><td><span class="status-tag ok">Действует</span></td><td>Общие положения ГК РФ.</td></tr>
                <tr><td class="mono">п. 6 ПП РФ № 491</td><td><span class="status-tag ok">Действует</span></td><td>Состав общего имущества МКД.</td></tr>
                <tr><td class="mono">ст. 999 ЖК РФ</td><td><span class="status-tag err">Ошибка</span></td><td>Норма с таким номером отсутствует в ЖК РФ.</td></tr>
              </tbody></table>
            </div>
          </div>
        </div>
      `}
    `;
    $$('[data-ltab]', root).forEach(b => b.addEventListener('click', () => { STATE.legalTab = b.dataset.ltab; renderLegalBase(root); }));
    $$('[data-lcat]', root).forEach(b => b.addEventListener('click', () => { STATE.legalCat = b.dataset.lcat; renderLegalBase(root); }));
    $$('[data-ldoc]', root).forEach(el => el.addEventListener('click', () => { STATE.selectedDocId = el.dataset.ldoc; renderLegalBase(root); }));
    const insBtn = $('#btnInsertNorm', root);
    if (insBtn) insBtn.addEventListener('click', () => {
      const c = getActiveCase();
      if (c) {
        const snippet = `${activeDoc.ref} — ${activeDoc.title}`;
        STATE.drafts[c.case_id] = getDraft(c) + `\n\n[Ссылка: ${snippet}]`;
        STATE.clipboardHistory.unshift({ time: 'сейчас', text: snippet });
        showToast(`Ссылка «${activeDoc.ref}» добавлена в черновик ${c.case_id}`);
      }
    });
    const dgBtn = $('#btnDocToGraph', root);
    if (dgBtn) dgBtn.addEventListener('click', () => navigate('graphs'));
    const vIn = $('#verifierInput', root);
    if (vIn) vIn.addEventListener('input', e => { STATE.verifierText = e.target.value; });
  }

  // --- 4. DETERMINISTIC TOOLS (Real /api/v1/calculate + client-side formulas) ---
  function renderCalcWidget(calcId, container) {
    if (calcId === 'decimal_api') {
      const c = getActiveCase();
      const defs = (c && c.calc_defaults) || { principal: '1500000.00', days: 45, annual_rate_pct: '21.00', penalty_daily_pct: '0.10' };
      container.innerHTML = `
        <div class="form-grid" style="margin-bottom:10px;">
          <div><label class="field-label">Сумма долга (руб.)</label><input class="input mono" type="text" id="apiCalcPrincipal" value="${esc(defs.principal)}" /></div>
          <div><label class="field-label">Дней просрочки</label><input class="input mono" type="number" id="apiCalcDays" value="${esc(defs.days)}" /></div>
          <div><label class="field-label">Ключевая ставка ЦБ (%)</label><input class="input mono" type="text" id="apiCalcRate" value="${esc(defs.annual_rate_pct)}" /></div>
          <div><label class="field-label">Неустойка (% в день)</label><input class="input mono" type="text" id="apiCalcPen" value="${esc(defs.penalty_daily_pct)}" /></div>
        </div>
        <div style="display:flex;gap:6px;align-items:center;margin-bottom:10px;">
          <button class="btn btn-sm btn-accent" id="btnRunDecimalApi">Рассчитать точно (Decimal · сервер)</button>
          <span class="sim-pill det">POST /api/v1/calculate</span>
        </div>
        <div id="apiCalcOut" class="notice-bar ${STATE.lastDecimalCalc ? 'ok' : ''}">
          ${STATE.lastDecimalCalc ? formatDecimalOut(STATE.lastDecimalCalc) : '<span>Нажмите «Рассчитать точно» для обращения к серверному Decimal-калькулятору.</span>'}
        </div>
      `;
      function formatDecimalOut(d) {
        return `<div><strong>Проценты (ст. 395 ГК РФ):</strong> <span class="mono">${esc(d.interest_395)} ₽</span> · <strong>Договорная неустойка:</strong> <span class="mono">${esc(d.contractual_penalty)} ₽</span> · <strong>Итого:</strong> <span class="mono">${esc(d.total_claim)} ₽</span></div>`;
      }
      $('#btnRunDecimalApi', container).addEventListener('click', async () => {
        try {
          const data = await apiFetch('/api/v1/calculate', {
            method: 'POST',
            body: JSON.stringify({
              principal: $('#apiCalcPrincipal', container).value,
              days: Number($('#apiCalcDays', container).value) || 1,
              annual_rate_pct: $('#apiCalcRate', container).value,
              penalty_daily_pct: $('#apiCalcPen', container).value
            })
          });
          STATE.lastDecimalCalc = data;
          const out = $('#apiCalcOut', container);
          out.className = 'notice-bar ok';
          out.innerHTML = formatDecimalOut(data) + `<button class="btn btn-xs" id="btnInsertDecRes">Вставить в ответ</button>`;
          $('#btnInsertDecRes', out).addEventListener('click', () => {
            insertCalcIntoConsult(`ст. 395 ГК РФ: ${data.interest_395} ₽; неустойка: ${data.contractual_penalty} ₽; итого: ${data.total_claim} ₽`);
          });
        } catch (e) { showToast(`Ошибка расчёта: ${e.message}`); }
      });
    } else if (calcId === 'oss') {
      container.innerHTML = `
        <div class="form-grid" style="margin-bottom:10px;">
          <div><label class="field-label">Общая площадь МКД (кв. м)</label><input class="input mono" type="number" id="cOssTotal" value="12400" /></div>
          <div><label class="field-label">Проголосовало (кв. м)</label><input class="input mono" type="number" id="cOssVoted" value="6820" /></div>
          <div><label class="field-label">Голосов «ЗА» (кв. м)</label><input class="input mono" type="number" id="cOssYes" value="4100" /></div>
          <div><label class="field-label">Порог вопроса</label>
            <select class="select" id="cOssThreshold">
              <option value="simple">&gt;50% от участв. (ч. 1 ст. 46 ЖК РФ)</option>
              <option value="half_total">&gt;50% от всех голосов МКД</option>
              <option value="two_thirds">≥2/3 от всех голосов МКД</option>
            </select>
          </div>
        </div>
        <div id="cOssOut" class="notice-bar ok"></div>
      `;
      const calc = () => {
        const total = Math.max(1, Number($('#cOssTotal', container).value) || 0);
        const voted = Math.max(0, Number($('#cOssVoted', container).value) || 0);
        const yes = Math.max(0, Number($('#cOssYes', container).value) || 0);
        const mode = $('#cOssThreshold', container).value;
        const quorumPct = (voted / total) * 100;
        const hasQuorum = quorumPct > 50;
        let passed = false;
        if (mode === 'simple') passed = hasQuorum && (yes > voted / 2);
        else if (mode === 'half_total') passed = hasQuorum && (yes > total / 2);
        else passed = hasQuorum && (yes >= (total * 2) / 3);
        const txt = `Кворум: ${quorumPct.toFixed(2)}% (${hasQuorum ? 'есть' : 'НЕТ'}) · «ЗА»: ${((yes/total)*100).toFixed(2)}% от МКД · Итог: ${passed ? 'ПРИНЯТО' : 'НЕ ПРИНЯТО'}`;
        const out = $('#cOssOut', container);
        out.className = 'notice-bar ' + (passed ? 'ok' : 'err');
        out.innerHTML = `<div><strong>Результат:</strong> ${esc(txt)}</div><button class="btn btn-xs" id="btnInsOss">Вставить в ответ</button>`;
        $('#btnInsOss', out).addEventListener('click', () => insertCalcIntoConsult(txt));
      };
      ['cOssTotal', 'cOssVoted', 'cOssYes', 'cOssThreshold'].forEach(id => $('#' + id, container).addEventListener('input', calc));
      calc();
    } else if (calcId === 'gkh_peni') {
      container.innerHTML = `
        <div class="form-grid" style="margin-bottom:10px;">
          <div><label class="field-label">Долг ЖКХ (руб.)</label><input class="input mono" type="number" id="cPeniSum" value="14200" /></div>
          <div><label class="field-label">Дней просрочки (с 31-го дня)</label><input class="input mono" type="number" id="cPeniDays" value="65" /></div>
          <div><label class="field-label">Ставка ЦБ (%)</label><input class="input mono" type="number" step="0.5" id="cPeniRate" value="9.5" /></div>
        </div>
        <div id="cPeniOut" class="notice-bar ok"></div>
      `;
      const calc = () => {
        const sum = Math.max(0, Number($('#cPeniSum', container).value) || 0);
        const days = Math.max(0, Number($('#cPeniDays', container).value) || 0);
        const rate = Math.max(0, Number($('#cPeniRate', container).value) || 0);
        const d300 = Math.min(days, 60);
        const d130 = Math.max(0, days - 60);
        const p = sum * (rate / 100) * (1 / 300) * d300 + sum * (rate / 100) * (1 / 130) * d130;
        const txt = `Пени по ч. 14 ст. 155 ЖК РФ: ${p.toFixed(2)} руб. (ставка ${rate}%)`;
        const out = $('#cPeniOut', container);
        out.innerHTML = `<div><strong>Результат:</strong> ${esc(txt)}</div><button class="btn btn-xs" id="btnInsPeni">Вставить в ответ</button>`;
        $('#btnInsPeni', out).addEventListener('click', () => insertCalcIntoConsult(txt));
      };
      ['cPeniSum', 'cPeniDays', 'cPeniRate'].forEach(id => $('#' + id, container).addEventListener('input', calc));
      calc();
    } else {
      container.innerHTML = `
        <div class="form-grid" style="margin-bottom:10px;">
          <div><label class="field-label">Дата начала</label><input class="input mono" type="date" id="cDateStart" value="2026-12-01" /></div>
          <div><label class="field-label">Срок (кал. дн.)</label><input class="input mono" type="number" id="cDateDays" value="30" /></div>
        </div>
        <div id="cDateOut" class="notice-bar ok"></div>
      `;
      const calc = () => {
        const s = $('#cDateStart', container).value;
        const d = Number($('#cDateDays', container).value) || 0;
        const dt = new Date(s + 'T00:00:00');
        if (isNaN(dt.getTime())) return;
        dt.setDate(dt.getDate() + d);
        const txt = `Окончание срока (+${d} дн. от ${s}): ${dt.toISOString().slice(0, 10)}`;
        const out = $('#cDateOut', container);
        out.innerHTML = `<div><strong>Результат:</strong> ${esc(txt)}</div><button class="btn btn-xs" id="btnInsDt">Вставить в ответ</button>`;
        $('#btnInsDt', out).addEventListener('click', () => insertCalcIntoConsult(txt));
      };
      ['cDateStart', 'cDateDays'].forEach(id => $('#' + id, container).addEventListener('input', calc));
      calc();
    }
  }

  function insertCalcIntoConsult(text) {
    const c = getActiveCase();
    if (!c) return;
    STATE.drafts[c.case_id] = getDraft(c) + `\n\n[Расчёт (без ИИ): ${text}]`;
    showToast(`Расчёт вставлен в черновик ${c.case_id}`);
    closeModal();
    if (STATE.screen === 'consultations') renderConsultations($('#mainArea'));
  }

  function renderTools(root) {
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap">
          <h1 class="screen-title">Детерминированные программные инструменты</h1>
          <div class="screen-sub">Точные расчёты, справочники и обработка текста — без обращения к языковой модели</div>
        </div>
        <div class="screen-actions"><span class="sim-pill det">Детерминированный алгоритм · Без ИИ</span></div>
      </div>
      <div class="subtabs">
        <button class="subtab ${STATE.toolTab === 'calc' ? 'active' : ''}" data-ttab="calc">Калькуляторы</button>
        <button class="subtab ${STATE.toolTab === 'refs' ? 'active' : ''}" data-ttab="refs">Справочники</button>
        <button class="subtab ${STATE.toolTab === 'text' ? 'active' : ''}" data-ttab="text">Нормализация текста</button>
        <button class="subtab ${STATE.toolTab === 'builder' ? 'active' : ''}" data-ttab="builder">Конструктор запросов</button>
        <button class="subtab ${STATE.toolTab === 'buffer' ? 'active' : ''}" data-ttab="buffer">История буфера (${STATE.clipboardHistory.length})</button>
      </div>
      <div class="screen-scroll" data-tour="tools-det">
        ${STATE.toolTab === 'calc' ? `
          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px;">
            <button class="btn btn-sm ${STATE.selectedCalc === 'decimal_api' ? 'btn-accent' : ''}" data-calc="decimal_api">ст. 395 ГК РФ / неустойка (Decimal · сервер)</button>
            <button class="btn btn-sm ${STATE.selectedCalc === 'oss' ? 'btn-accent' : ''}" data-calc="oss">Кворум ОСС (ЖК РФ)</button>
            <button class="btn btn-sm ${STATE.selectedCalc === 'gkh_peni' ? 'btn-accent' : ''}" data-calc="gkh_peni">Пени ЖКХ (ч. 14 ст. 155)</button>
            <button class="btn btn-sm ${STATE.selectedCalc === 'dates' ? 'btn-accent' : ''}" data-calc="dates">Сроки (ст. 191 ГК РФ)</button>
          </div>
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Рабочий калькулятор</span><span class="sim-pill det">Без ИИ</span></div>
            <div class="panel-body" id="calcHost"></div>
          </div>
        ` : STATE.toolTab === 'refs' ? `
          <div class="two-col">
            <div class="panel">
              <div class="panel-head"><span class="panel-title">Ключевая ставка ЦБ РФ</span></div>
              <div class="panel-body tight"><table class="tbl"><thead><tr><th>Период</th><th>Ставка</th></tr></thead><tbody>
                <tr><td class="mono">с 28.10.2024</td><td class="mono">21,00%</td></tr>
                <tr><td class="mono">16.09.2024 – 27.10.2024</td><td class="mono">19,00%</td></tr>
                <tr><td class="mono">Спец. потолок пеней ЖКХ</td><td class="mono">9,50%</td></tr>
              </tbody></table></div>
            </div>
            <div class="panel">
              <div class="panel-head"><span class="panel-title">Правовые сроки</span></div>
              <div class="panel-body tight"><table class="tbl"><thead><tr><th>Срок</th><th>Значение</th><th>Норма</th></tr></thead><tbody>
                <tr><td>Общий срок исковой давности</td><td class="mono">3 года</td><td class="mono">ст. 196 ГК РФ</td></tr>
                <tr><td>Обжалование решения ОСС</td><td class="mono">6 месяцев</td><td class="mono">ч. 6 ст. 46 ЖК РФ</td></tr>
                <tr><td>Уведомление о проведении ОСС</td><td class="mono">10 дней</td><td class="mono">ч. 4 ст. 45 ЖК РФ</td></tr>
              </tbody></table></div>
            </div>
          </div>
        ` : STATE.toolTab === 'builder' ? `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Конструктор правового запроса (без ИИ)</span></div>
            <div class="panel-body">
              <div class="form-grid" style="margin-bottom:10px;">
                <div><label class="field-label">Отрасль</label><input class="input" id="qbBranch" value="${esc(STATE.queryBuilderBranch)}" /></div>
                <div><label class="field-label">Ключевая норма</label><input class="input" id="qbNorm" value="${esc(STATE.queryBuilderNorm)}" /></div>
                <div><label class="field-label">Цель проверки</label><input class="input" id="qbGoal" value="${esc(STATE.queryBuilderGoal)}" /></div>
              </div>
              <div class="code-box" id="qbOut" style="margin-bottom:8px;">Отрасль: ${esc(STATE.queryBuilderBranch)} | Норма: ${esc(STATE.queryBuilderNorm)} | Цель: ${esc(STATE.queryBuilderGoal)}</div>
              <button class="btn btn-sm btn-accent" id="btnQbSave">Скопировать в буфер</button>
            </div>
          </div>
        ` : STATE.toolTab === 'buffer' ? `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">История юридического буфера</span></div>
            <div class="panel-body tight">
              <table class="tbl"><thead><tr><th>Время</th><th>Фрагмент</th><th>Действия</th></tr></thead><tbody>
                ${STATE.clipboardHistory.map((b, idx) => `<tr><td class="mono">${esc(b.time)}</td><td>${esc(b.text)}</td><td style="white-space:nowrap;"><button class="btn btn-xs" data-buf-ins="${idx}">Вставить в ответ</button></td></tr>`).join('') || '<tr><td colspan="3" class="muted">Буфер пуст.</td></tr>'}
              </tbody></table>
            </div>
          </div>
        ` : `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Нормализация ссылок, пробелов и кавычек</span></div>
            <div class="panel-body">
              <textarea class="textarea" id="textToolInput" rows="4">В соответствии   с  ст.162   ЖК РФ  и  п.6 ПП РФ No491   "общее имущество"...</textarea>
              <div style="margin:8px 0;display:flex;gap:6px;">
                <button class="btn btn-sm btn-accent" id="btnNormText">Нормализовать</button>
                <button class="btn btn-sm" id="btnCopyNormText">Копировать</button>
              </div>
              <div id="textToolOut" class="legal-prose" style="padding:10px;background:var(--surface-subtle);border:1px solid var(--border);border-radius:var(--radius);font-size:13px;">Нажмите «Нормализовать».</div>
            </div>
          </div>
        `}
      </div>
    `;
    $$('[data-ttab]', root).forEach(b => b.addEventListener('click', () => { STATE.toolTab = b.dataset.ttab; renderTools(root); }));
    $$('[data-calc]', root).forEach(b => b.addEventListener('click', () => { STATE.selectedCalc = b.dataset.calc; renderTools(root); }));
    const host = $('#calcHost', root);
    if (host) renderCalcWidget(STATE.selectedCalc, host);
    const qbSave = $('#btnQbSave', root);
    if (qbSave) {
      const syncQb = () => {
        STATE.queryBuilderBranch = $('#qbBranch', root).value;
        STATE.queryBuilderNorm = $('#qbNorm', root).value;
        STATE.queryBuilderGoal = $('#qbGoal', root).value;
        $('#qbOut', root).textContent = `Отрасль: ${STATE.queryBuilderBranch} | Норма: ${STATE.queryBuilderNorm} | Цель: ${STATE.queryBuilderGoal}`;
      };
      ['qbBranch', 'qbNorm', 'qbGoal'].forEach(id => $('#' + id, root).addEventListener('input', syncQb));
      qbSave.addEventListener('click', () => {
        const txt = $('#qbOut', root).textContent;
        STATE.clipboardHistory.unshift({ time: 'сейчас', text: txt });
        if (navigator.clipboard) navigator.clipboard.writeText(txt).catch(() => {});
        showToast('Запрос добавлен в историю буфера');
      });
    }
    $$('[data-buf-ins]', root).forEach(b => b.addEventListener('click', () => {
      const item = STATE.clipboardHistory[Number(b.dataset.bufIns)];
      if (item) insertCalcIntoConsult(item.text);
    }));
    const nb = $('#btnNormText', root);
    if (nb) {
      nb.addEventListener('click', () => {
        let t = $('#textToolInput', root).value;
        t = t.replace(/\s+/g, ' ').replace(/No\s*(\d+)/g, '№ $1').replace(/ч\.(\d+)/g, 'ч. $1').replace(/ст\.(\d+)/g, 'ст. $1').replace(/п\.(\d+)/g, 'п. $1').replace(/"([^"]+)"/g, '«$1»').trim();
        $('#textToolOut', root).textContent = t;
      });
      $('#btnCopyNormText', root).addEventListener('click', () => {
        const txt = $('#textToolOut', root).textContent;
        STATE.clipboardHistory.unshift({ time: 'сейчас', text: txt });
        if (navigator.clipboard) navigator.clipboard.writeText(txt).catch(() => {});
        showToast('Скопировано в историю буфера');
      });
    }
  }

  // --- 5. LEGAL GRAPHS ---
  function renderGraphSVG(graphType, selectedNodeId) {
    const graphs = {
      norm: {
        nodes: [
          { id: 'N1', x: 60, y: 150, w: 170, label: 'ст. 162 ЖК РФ', sub: 'Договор управления', doc: 'npa-162' },
          { id: 'N2', x: 310, y: 70, w: 170, label: 'ст. 426 ГК РФ', sub: 'Публичность (спор)', doc: 'gk-426' },
          { id: 'N3', x: 310, y: 230, w: 170, label: 'ст. 9 ГК РФ', sub: 'Свобода договора', doc: 'gk-426' },
          { id: 'N4', x: 560, y: 150, w: 185, label: 'SHIFT-101', sub: 'Сдвиг А → Б', doc: 'npa-162' }
        ],
        edges: [['N1','N2','проверяется'],['N1','N3','применяется'],['N2','N4','пересмотр'],['N3','N4','основание']]
      },
      hist: {
        nodes: [
          { id: 'H1', x: 70, y: 160, w: 175, label: 'recorded_time', sub: '2026-05-02 (фиксация)', doc: 'npa-162' },
          { id: 'H2', x: 330, y: 160, w: 175, label: 'valid_time', sub: '2026-06-15 (акт)', doc: 'npa-162' },
          { id: 'H3', x: 590, y: 160, w: 175, label: 'needs_review', sub: 'POS-001, POS-002', doc: 'npa-162' }
        ],
        edges: [['H1','H2','битемпоральный разрыв'],['H2','H3','триггер пересмотра']]
      },
      rel: {
        nodes: [
          { id: 'R1', x: 80, y: 150, w: 165, label: 'Собственники (ОСС)', sub: 'Утверждают условия', doc: 'npa-162' },
          { id: 'R2', x: 340, y: 80, w: 175, label: 'УО', sub: 'Управление МКД', doc: 'npa-162' },
          { id: 'R3', x: 340, y: 230, w: 175, label: 'ПП РФ № 491', sub: 'Общее имущество', doc: 'pp-491' }
        ],
        edges: [['R1','R2','договор'],['R2','R3','содержание']]
      },
      court: {
        nodes: [
          { id: 'C1', x: 100, y: 150, w: 190, label: 'Практика по МКД', sub: 'Приоритет решения ОСС', doc: 'npa-162' },
          { id: 'C2', x: 400, y: 150, w: 190, label: 'Шов нормы (DEMO-103)', sub: 'ст. 14 ГК / ПП № 491', doc: 'pp-491' }
        ],
        edges: [['C1','C2','метод диагностики']]
      },
      contra: {
        nodes: [
          { id: 'X1', x: 80, y: 100, w: 200, label: 'Тезис А: ст. 426 ГК РФ', sub: 'Публичный договор', doc: 'gk-426' },
          { id: 'X2', x: 80, y: 240, w: 200, label: 'Тезис Б: ст. 162 ЖК РФ', sub: 'Решение ОСС + ст. 9 ГК', doc: 'npa-162' },
          { id: 'X3', x: 420, y: 170, w: 220, label: 'SHIFT-101 / SKILL v1.1', sub: 'Связанные позиции → review', doc: 'npa-162' }
        ],
        edges: [['X1','X3','ограничено'],['X2','X3','утверждено']]
      }
    };
    const g = graphs[graphType] || graphs.norm;
    const nodeMap = Object.fromEntries(g.nodes.map(n => [n.id, n]));
    const active = nodeMap[selectedNodeId] || g.nodes[0];
    const svg = `
      <svg viewBox="0 0 860 360" style="transform:scale(${STATE.graphZoom});transform-origin:top left;">
        <defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#9AA1AA"></path></marker></defs>
        ${g.edges.map(([a, b, lbl]) => {
          const n1 = nodeMap[a], n2 = nodeMap[b];
          if (!n1 || !n2) return '';
          const x1 = n1.x + n1.w, y1 = n1.y + 26, x2 = n2.x, y2 = n2.y + 26;
          return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#CBD1D8" stroke-width="1.5" marker-end="url(#arrow)" /><text x="${(x1+x2)/2}" y="${(y1+y2)/2-6}" text-anchor="middle" font-size="11" fill="#727780">${esc(lbl)}</text>`;
        }).join('')}
        ${g.nodes.map(n => {
          const isSel = n.id === active.id;
          return `<g class="graph-node" data-gnode="${esc(n.id)}"><rect x="${n.x}" y="${n.y}" width="${n.w}" height="52" rx="4" fill="${isSel ? '#FEF7EC' : '#FFFFFF'}" stroke="${isSel ? '#D97706' : '#CBD1D8'}" stroke-width="${isSel ? '2' : '1'}" /><text x="${n.x+10}" y="${n.y+21}" font-size="12" font-weight="600" fill="#24272B">${esc(n.label)}</text><text x="${n.x+10}" y="${n.y+39}" font-size="11" fill="#727780">${esc(n.sub)}</text></g>`;
        }).join('')}
      </svg>
    `;
    return { svg, active };
  }

  function renderGraphs(root) {
    const types = [['norm','Нормативный'],['hist','Исторический'],['rel','Правоотношений'],['court','Судебный'],['contra','Противоречий']];
    const { svg, active } = renderGraphSVG(STATE.selectedLegalGraph, STATE.selectedGraphNode);
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap">
          <h1 class="screen-title">Правовые графы</h1>
          <div class="screen-sub">Отдельное исследовательское пространство узлов, связей и временных срезов</div>
        </div>
        <div class="screen-actions">
          <span class="muted" style="font-size:12px;">Временной срез:</span>
          <select class="select" id="graphTimeSlice" style="width:auto;padding:2px 6px;font-size:12px;">
            <option value="2021" ${STATE.graphTimeSlice==='2021'?'selected':''}>2021</option>
            <option value="2023" ${STATE.graphTimeSlice==='2023'?'selected':''}>2023</option>
            <option value="2025" ${STATE.graphTimeSlice==='2025'?'selected':''}>2025</option>
            <option value="2026" ${STATE.graphTimeSlice==='2026'?'selected':''}>2026 (актуальный)</option>
          </select>
          <button class="btn btn-xs" id="btnZoomOut">−</button><span class="mono">${Math.round(STATE.graphZoom*100)}%</span><button class="btn btn-xs" id="btnZoomIn">+</button>
        </div>
      </div>
      <div class="subtabs">${types.map(([id,lbl]) => `<button class="subtab ${STATE.selectedLegalGraph===id?'active':''}" data-gtype="${id}">${lbl}</button>`).join('')}</div>
      <div class="screen-scroll" data-tour="graphs-main">
        <div class="notice-bar"><span>Отображаемый временной срез: <strong class="mono">${esc(STATE.graphTimeSlice)}</strong> · ${STATE.graphTimeSlice==='2026'?'Актуальная квалификация (ст. 162 ЖК РФ + ст. 9 ГК РФ + SHIFT-101).':'Историческое состояние до фиксации сдвига 2026 года.'}</span></div>
        <div class="graph-stage">${svg}</div>
        <div class="panel" style="margin-top:12px;">
          <div class="panel-head"><span class="panel-title">Выбранный узел: ${esc(active.label)}</span><button class="btn btn-xs" id="btnNodeDoc">Открыть в базе</button></div>
          <div class="panel-body">${esc(active.sub)}</div>
        </div>
      </div>
    `;
    $$('[data-gtype]', root).forEach(b => b.addEventListener('click', () => { STATE.selectedLegalGraph = b.dataset.gtype; STATE.selectedGraphNode = ''; renderGraphs(root); }));
    $$('[data-gnode]', root).forEach(g => g.addEventListener('click', () => { STATE.selectedGraphNode = g.dataset.gnode; renderGraphs(root); }));
    $('#graphTimeSlice', root).addEventListener('change', e => { STATE.graphTimeSlice = e.target.value; renderGraphs(root); });
    $('#btnZoomOut', root).addEventListener('click', () => { STATE.graphZoom = Math.max(0.7, +(STATE.graphZoom - 0.1).toFixed(1)); renderGraphs(root); });
    $('#btnZoomIn', root).addEventListener('click', () => { STATE.graphZoom = Math.min(1.4, +(STATE.graphZoom + 0.1).toFixed(1)); renderGraphs(root); });
    $('#btnNodeDoc', root).addEventListener('click', () => { STATE.selectedDocId = active.doc; navigate('legalbase'); });
  }

  // --- 6. NEWS ---
  function renderNews(root) {
    const branches = ['Все', 'ЖКХ · Управление МКД', 'Законодательство ЖКХ', 'Судебная практика', 'Закупки · 44-ФЗ'];
    const items = REF.news.filter(n => STATE.newsBranch === 'Все' || n.branch === STATE.newsBranch);
    const active = items.find(n => n.id === STATE.selectedNewsId) || items[0];
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap"><h1 class="screen-title">Новостник</h1><div class="screen-sub">Отраслевые события с передачей в Фактчекер</div></div>
        <div class="screen-actions">${branches.map(br => `<button class="btn btn-xs ${STATE.newsBranch===br?'btn-accent-outline':''}" data-nbr="${esc(br)}">${esc(br)}</button>`).join('')}</div>
      </div>
      <div class="split-pane" data-tour="news-list">
        <div class="list-pane" style="width:340px;"><div class="list-pane-body">
          ${items.map(n => `<div class="list-item ${n.id===active.id?'active':''}" data-nid="${esc(n.id)}"><div class="list-item-meta">${esc(n.date)} · ${esc(n.branch)}</div><div class="list-item-title">${esc(n.title)}</div></div>`).join('')}
        </div></div>
        <div class="work-pane"><div class="panel"><div class="panel-head"><span class="panel-title">${esc(active.title)}</span><span class="mono">${esc(active.date)}</span></div><div class="panel-body">
          <div class="legal-prose" style="margin-bottom:10px;">${esc(active.summary)}</div>
          <div class="ctx-item" style="margin-bottom:10px;"><strong>Утверждение для проверки</strong><div>${esc(active.claimToCheck)}</div></div>
          <button class="btn btn-sm btn-accent" id="btnNewsFact">Передать в Фактчекер</button>
        </div></div></div>
      </div>
    `;
    $$('[data-nbr]', root).forEach(b => b.addEventListener('click', () => { STATE.newsBranch = b.dataset.nbr; renderNews(root); }));
    $$('[data-nid]', root).forEach(el => el.addEventListener('click', () => { STATE.selectedNewsId = el.dataset.nid; renderNews(root); }));
    $('#btnNewsFact', root).addEventListener('click', () => navigate('factcheck'));
  }

  // --- 7. FACTCHECK ---
  function renderFactcheck(root) {
    const fc = REF.factchecks[0];
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap"><h1 class="screen-title">Фактчекинг</h1><div class="screen-sub">Проверка утверждений, доказательства и противоречия</div></div>
        <div class="screen-actions"><span class="sim-pill warn">Симуляция проверки</span></div>
      </div>
      <div class="screen-scroll" data-tour="fact-main">
        <div class="panel">
          <div class="panel-head"><span class="panel-title">${esc(fc.id)}</span><span class="status-tag ${fc.verdictType}">${esc(fc.verdict)}</span></div>
          <div class="panel-body">
            <div style="padding:10px;background:var(--surface-subtle);border:1px solid var(--border);border-radius:var(--radius);margin-bottom:12px;">${esc(fc.material)}</div>
            <table class="tbl" style="margin-bottom:12px;"><thead><tr><th>Утверждение</th><th>Оценка</th></tr></thead><tbody>
              ${fc.claims.map(cl => `<tr><td>${esc(cl.text)}</td><td><span class="status-tag ${cl.type}">${esc(cl.status)}</span></td></tr>`).join('')}
            </tbody></table>
            <div class="notice-bar warn">${esc(fc.conclusion)}</div>
            <button class="btn btn-sm" id="btnFcDeep">${STATE.factDeepOpen ? 'Скрыть доказательства' : 'Раскрыть доказательства и противоречия'}</button>
            ${STATE.factDeepOpen ? `<div class="two-col" style="margin-top:10px;"><div class="ctx-item"><strong>Доказательства</strong><div>${esc(fc.evidence)}</div></div><div class="ctx-item"><strong>Противоречия</strong><div>${esc(fc.contradictions)}</div></div></div>` : ''}
          </div>
        </div>
      </div>
    `;
    $('#btnFcDeep', root).addEventListener('click', () => { STATE.factDeepOpen = !STATE.factDeepOpen; renderFactcheck(root); });
  }

  // --- 8. MONITORING (Real POST /api/v1/monitor/simulate-nla) ---
  function renderMonitoring(root) {
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap"><h1 class="screen-title">Мониторинг законодательства</h1><div class="screen-sub">Симуляция изменения НПА с реальным переводом позиции в статус <code>needs_review</code> в SQLite</div></div>
        <div class="screen-actions"><span class="sim-pill warn">Симуляция мониторинга → реальная БД</span></div>
      </div>
      <div class="screen-scroll" data-tour="mon-main">
        ${STATE.monFeedback ? `<div class="notice-bar warn">${esc(STATE.monFeedback)}</div>` : ''}
        <div class="panel">
          <div class="panel-head"><span class="panel-title">Запустить проверку изменения НПА</span></div>
          <div class="panel-body">
            <div class="form-grid" style="margin-bottom:10px;">
              <div>
                <label class="field-label">Целевая позиция в SQLite</label>
                <select class="select" id="monPosSelect">
                  ${STATE.positions.map(p => `<option value="${esc(p.position_id)}" ${p.position_id===STATE.monTargetPos?'selected':''}>${esc(p.position_id)} — ${esc(p.title)} (${esc(p.status)})</option>`).join('')}
                </select>
              </div>
              <div>
                <label class="field-label">Проект / акт</label>
                <input class="input" id="monLawTitle" value="Проект изменений ПП РФ № 92 (уточнение перерасчёта КР на СОИ)" />
              </div>
            </div>
            <button class="btn btn-sm btn-accent" id="btnSimNla">Симулировать изменение НПА (POST /api/v1/monitor/simulate-nla)</button>
          </div>
        </div>
        <div class="panel">
          <div class="panel-head"><span class="panel-title">Позиции со статусом «На пересмотре» (needs_review)</span></div>
          <div class="panel-body tight">
            <table class="tbl"><thead><tr><th>ID</th><th>Заголовок</th><th>Причина пересмотра</th></tr></thead><tbody>
              ${STATE.positions.filter(p => p.status === 'needs_review').map(p => `<tr><td class="mono">${esc(p.position_id)}</td><td>${esc(p.title)}</td><td>${esc(p.review_reason || '—')}</td></tr>`).join('') || '<tr><td colspan="3" class="muted">Нет позиций на пересмотре.</td></tr>'}
            </tbody></table>
          </div>
        </div>
      </div>
    `;
    $('#monPosSelect', root).addEventListener('change', e => { STATE.monTargetPos = e.target.value; });
    $('#btnSimNla', root).addEventListener('click', async () => {
      try {
        const res = await apiFetch('/api/v1/monitor/simulate-nla', {
          method: 'POST',
          body: JSON.stringify({
            target_position_id: $('#monPosSelect', root).value,
            law_title: $('#monLawTitle', root).value
          })
        });
        STATE.monFeedback = `Позиция ${res.position_id} переведена в статус needs_review: ${res.review_reason}`;
        showToast(`НПА-мониторинг: ${res.position_id} → needs_review`);
        await loadState();
      } catch (e) { showToast(`Ошибка: ${e.message}`); }
    });
  }

  // --- 9. MATERIALS (Real POST /api/v1/positions/from-publication) ---
  function renderMaterials(root) {
    const types = ['Все', 'Авторская статья', 'Глава практикума', 'Личная заметка'];
    const list = REF.materials.filter(m => STATE.matTypeFilter === 'Все' || m.type === STATE.matTypeFilter);
    const mat = list.find(x => x.id === STATE.selectedMatId) || list[0] || REF.materials[0];
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap"><h1 class="screen-title">Библиотека и авторская мастерская</h1><div class="screen-sub">Материалы, версии, связи и извлечение позиций в Решатель (<code>/api/v1/positions/from-publication</code>)</div></div>
        <div class="screen-actions">
          <button class="btn btn-sm" id="btnMatToggleAccess">${mat.collectorAllowed ? 'Доступ Собирателя: RO' : 'Доступ закрыт'}</button>
          <button class="btn btn-sm" id="btnMatSaveRev">Сохранить версию</button>
          <button class="btn btn-sm btn-accent" id="btnMatExtractPub">Добавить как позицию (pending)</button>
        </div>
      </div>
      <div class="split-pane" data-tour="mat-main">
        <div class="list-pane">
          <div class="list-pane-head">
            <div style="display:flex;gap:4px;flex-wrap:wrap;">
              ${types.map(t => `<button class="btn btn-xs ${STATE.matTypeFilter===t?'btn-accent-outline':''}" data-mtype="${esc(t)}">${esc(t)}</button>`).join('')}
            </div>
          </div>
          <div class="list-pane-body">
            ${list.map(item => `
              <div class="list-item ${item.id===mat.id?'active':''}" data-matid="${esc(item.id)}">
                <div class="list-item-meta">${esc(item.type)} · ${esc(item.updated)}</div>
                <div class="list-item-title">${esc(item.title)}</div>
                <div class="list-item-meta"><span class="status-tag ${item.collectorAllowed?'ok':''}">${item.collectorAllowed?'Виден Собирателю':'Приватный'}</span></div>
              </div>
            `).join('')}
          </div>
        </div>
        <div class="work-pane">
          <div class="panel">
            <div class="panel-head"><span class="panel-title">${esc(mat.title)}</span><span class="mono">Связь: ${esc(mat.linkedPos)}</span></div>
            <div class="panel-body">
              <textarea class="textarea editor" id="matEditor">${esc(mat.content)}</textarea>
              <div style="margin-top:12px;">
                <div class="field-label">История версий материала (${mat.revisions.length})</div>
                <table class="tbl"><thead><tr><th>Версия</th><th>Дата</th><th>Описание</th></tr></thead><tbody>
                  ${mat.revisions.map(r => `<tr><td class="mono">${esc(r.ver)}</td><td class="mono">${esc(r.date)}</td><td>${esc(r.note)}</td></tr>`).join('')}
                </tbody></table>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;
    $$('[data-mtype]', root).forEach(b => b.addEventListener('click', () => { STATE.matTypeFilter = b.dataset.mtype; renderMaterials(root); }));
    $$('[data-matid]', root).forEach(el => el.addEventListener('click', () => { STATE.selectedMatId = el.dataset.matid; renderMaterials(root); }));
    $('#matEditor', root).addEventListener('input', e => { mat.content = e.target.value; });
    $('#btnMatToggleAccess', root).addEventListener('click', () => { mat.collectorAllowed = !mat.collectorAllowed; renderMaterials(root); });
    $('#btnMatSaveRev', root).addEventListener('click', () => {
      mat.revisions.unshift({ ver: 'v0.' + (mat.revisions.length + 1), date: '22.12.2026', note: 'Правка автора в мастерской' });
      showToast('Версия материала сохранена');
      renderMaterials(root);
    });
    $('#btnMatExtractPub', root).addEventListener('click', async () => {
      try {
        const res = await apiFetch('/api/v1/positions/from-publication', {
          method: 'POST',
          body: JSON.stringify({ profile_id: STATE.profileId, pub_title: mat.title, excerpt: mat.content })
        });
        showToast(`Создан кандидат ${res.position_id} (из публикации)`);
        await loadState();
      } catch (e) { showToast(`Ошибка: ${e.message}`); }
    });
  }

  // --- 10. DISCUSSIONS (Interview wired to real /api/v1/positions/from-interview) ---
  function renderDiscussions(root) {
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap"><h1 class="screen-title">Обсуждения</h1><div class="screen-sub">Многоголосие, интервью (пишет в SQLite), анкета и обратная связь</div></div>
      </div>
      <div class="subtabs">
        <button class="subtab ${STATE.discTab==='polyphony'?'active':''}" data-dtab="polyphony">Многоголосие</button>
        <button class="subtab ${STATE.discTab==='interview'?'active':''}" data-dtab="interview">Интервью (в SQLite)</button>
        <button class="subtab ${STATE.discTab==='survey'?'active':''}" data-dtab="survey">Анкета / профиль</button>
        <button class="subtab ${STATE.discTab==='free'?'active':''}" data-dtab="free">Свободный диалог</button>
        <button class="subtab ${STATE.discTab==='feedback'?'active':''}" data-dtab="feedback">Обратная связь</button>
      </div>
      <div class="screen-scroll" data-tour="disc-main">
        ${STATE.discTab === 'polyphony' ? `
          <div class="panel" data-tour="polyphony-main">
            <div class="panel-head">
              <strong>Тема: Природа договора управления МКД (DEMO-101)</strong>
              <div style="display:flex;gap:6px;align-items:center;">
                <button class="btn btn-xs ${STATE.polyVoiceActive?'btn-accent':''}" id="btnPolyVoice">${STATE.polyVoiceActive ? 'Голос: пауза' : 'Симуляция голоса'}</button>
                <button class="btn btn-xs" id="btnPolyExport">Скачать стенограмму</button>
              </div>
            </div>
            <div class="panel-body">
              <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;font-size:12px;">
                <span class="muted">Участники:</span>
                <span class="status-tag">Юрист (Автор)</span>
                <span class="status-tag">Теоретик права</span>
                <span class="status-tag">Критик</span>
                <span class="status-tag warn">Собиратель</span>
              </div>
              <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:10px;">
                ${STATE.polyMessages.map((m,i) => `
                  <div class="ctx-item" style="${m.role==='Собиратель'?'border-left:3px solid var(--accent);background:var(--accent-soft);':''}">
                    <div style="display:flex;justify-content:space-between;"><strong>${esc(m.role)}</strong><span class="mono muted">#${i+1}</span></div>
                    <div>${esc(m.text)}</div>
                  </div>
                `).join('')}
              </div>
              <div style="display:flex;gap:6px;">
                <select class="select" id="polyTarget" style="width:170px;">
                  <option value="Всем участникам" ${STATE.polyTarget==='Всем участникам'?'selected':''}>Всем участникам</option>
                  <option value="Критику" ${STATE.polyTarget==='Критику'?'selected':''}>Критику</option>
                  <option value="Теоретику права" ${STATE.polyTarget==='Теоретику права'?'selected':''}>Теоретику права</option>
                  <option value="Собирателю" ${STATE.polyTarget==='Собирателю'?'selected':''}>Собирателю</option>
                </select>
                <input class="input" id="polyInput" placeholder="Добавить адресную реплику в обсуждение..." />
                <button class="btn btn-accent" id="btnPolySend">Сказать</button>
              </div>
            </div>
          </div>
        ` : STATE.discTab === 'interview' ? `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Диагностика и интервью эксперта</span><span class="sim-pill det">POST /api/v1/positions/from-interview</span></div>
            <div class="panel-body">
              <label class="field-label">Вопрос Собирателя</label>
              <input class="input" id="ivQ" value="Как оценивать отсутствие запорных кранов на радиаторе?" style="margin-bottom:8px;" />
              <label class="field-label">Ответ эксперта</label>
              <textarea class="textarea" id="ivA" rows="3" style="margin-bottom:8px;">Сначала запрашиваем акт осмотра, интерес клиента и сведения о замене прибора (ст. 14 ГК РФ, п. 6 ПП РФ № 491).</textarea>
              <button class="btn btn-sm btn-accent" id="btnIvSubmit">Сохранить как позицию (pending)</button>
            </div>
          </div>
        ` : STATE.discTab === 'survey' ? `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Анкетирование и профессиональный профиль</span><span class="muted" style="font-size:12px;">Дополнительный источник слепка</span></div>
            <div class="panel-body">
              <div class="form-grid" style="margin-bottom:10px;">
                <div><label class="field-label">Основная специализация</label><input class="input" id="svSpec" value="${esc(STATE.surveyProfile.spec)}" /></div>
                <div><label class="field-label">Смежные области</label><input class="input" id="svRel" value="${esc(STATE.surveyProfile.related)}" /></div>
                <div><label class="field-label">Стиль аргументации</label><input class="input" id="svStyle" value="${esc(STATE.surveyProfile.style)}" /></div>
              </div>
              <button class="btn btn-sm btn-accent" id="btnSvSave">Сохранить профиль</button>
            </div>
          </div>
        ` : STATE.discTab === 'free' ? `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Свободный интеллектуальный диалог</span></div>
            <div class="panel-body">
              <div class="ctx-item" style="margin-bottom:10px;"><strong>Активная тема:</strong> Пределы применения ст. 426 ГК РФ к договорам управления МКД.</div>
              <div style="display:flex;gap:6px;">
                <input class="input" id="freeIn" placeholder="Сформулировать тезис или правовую гипотезу..." />
                <button class="btn btn-sm btn-accent" id="btnFreeSend">Обсудить</button>
              </div>
            </div>
          </div>
        ` : `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Обратная связь</span></div>
            <div class="panel-body tight"><table class="tbl"><thead><tr><th>ID</th><th>Источник</th><th>Объект</th><th>Текст</th><th>Реакция</th></tr></thead><tbody>
              ${REF.feedbackItems.map(f => `<tr><td class="mono">${esc(f.id)}</td><td>${esc(f.source)}</td><td>${esc(f.target)}</td><td>${esc(f.text)}</td><td><span class="status-tag ${f.statusType}">${esc(f.reaction)}</span></td></tr>`).join('')}
            </tbody></table></div>
          </div>
        `}
      </div>
    `;
    $$('[data-dtab]', root).forEach(b => b.addEventListener('click', () => { STATE.discTab = b.dataset.dtab; renderDiscussions(root); }));
    const pv = $('#btnPolyVoice', root);
    if (pv) pv.addEventListener('click', () => { STATE.polyVoiceActive = !STATE.polyVoiceActive; renderDiscussions(root); });
    const pe = $('#btnPolyExport', root);
    if (pe) pe.addEventListener('click', () => {
      const txt = STATE.polyMessages.map((m, i) => `#${i + 1} [${m.role}]: ${m.text}`).join('\n\n');
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([txt], { type: 'text/plain;charset=utf-8' }));
      a.download = 'polyphony_transcript.txt';
      a.click();
      showToast('Стенограмма многоголосия скачана');
    });
    const pt = $('#polyTarget', root);
    if (pt) pt.addEventListener('change', e => { STATE.polyTarget = e.target.value; });
    const ps = $('#btnPolySend', root);
    if (ps) ps.addEventListener('click', () => {
      const val = $('#polyInput', root).value.trim();
      if (!val) return;
      STATE.polyMessages.push({ role: `Юрист (Автор) → ${STATE.polyTarget}`, text: val });
      STATE.polyMessages.push({ role: STATE.polyTarget === 'Критику' ? 'Критик' : 'Собиратель', text: '[Наблюдение] Реплика зафиксирована и связана с текущим профилем ' + STATE.profileId + '.' });
      renderDiscussions(root);
    });
    const svSave = $('#btnSvSave', root);
    if (svSave) svSave.addEventListener('click', () => {
      STATE.surveyProfile.spec = $('#svSpec', root).value;
      STATE.surveyProfile.related = $('#svRel', root).value;
      STATE.surveyProfile.style = $('#svStyle', root).value;
      showToast('Анкета профессионального профиля сохранена');
    });
    const fSend = $('#btnFreeSend', root);
    if (fSend) fSend.addEventListener('click', () => showToast('Тезис отправлен в свободный диалог (симуляция)'));
    const ivBtn = $('#btnIvSubmit', root);
    if (ivBtn) ivBtn.addEventListener('click', async () => {
      try {
        const res = await apiFetch('/api/v1/positions/from-interview', {
          method: 'POST',
          body: JSON.stringify({ profile_id: STATE.profileId, question: $('#ivQ', root).value, answer: $('#ivA', root).value })
        });
        showToast(`Интервью записано → создана позиция ${res.position_id} (pending)`);
        await loadState();
      } catch (e) { showToast(`Ошибка: ${e.message}`); }
    });
  }

  // --- 11. SKILLS & PROMPTS (Real SKILL.md compiler & unified diff) ---
  function renderSkills(root) {
    const latest = STATE.releases[0] || null;
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap">
          <h1 class="screen-title">Скиллы и промпты</h1>
          <div class="screen-sub">Реальная компиляция <code>SKILL.md</code> и расчёт <code>unified diff</code> из подтверждённых позиций SQLite</div>
        </div>
        <div class="screen-actions">
          <span class="sim-pill det">Реальный компилятор</span>
          <button class="btn btn-sm" id="btnExportSkillMd">Экспорт SKILL.md</button>
          <span class="status-tag ok">${esc(STATE.profile ? STATE.profile.current_version : 'v1.0')}</span>
        </div>
      </div>
      <div class="subtabs">
        <button class="subtab ${STATE.skillTab==='editor'?'active':''}" data-sktab="editor">Текущий SKILL.md</button>
        <button class="subtab ${STATE.skillTab==='diff'?'active':''}" data-sktab="diff">Unified Diff</button>
        <button class="subtab ${STATE.skillTab==='test'?'active':''}" data-sktab="test">Тестовый полигон (A/B)</button>
        <button class="subtab ${STATE.skillTab==='history'?'active':''}" data-sktab="history">Релизы (${STATE.releases.length})</button>
      </div>
      <div class="screen-scroll" data-tour="skills-main">
        <div class="panel">
          <div class="panel-head"><span class="panel-title">Скомпилировать новую версию</span><span class="mono">POST /api/v1/skills/compile</span></div>
          <div class="panel-body" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <input class="input" id="compileChangelogIn" value="${esc(STATE.skillChangelog)}" style="flex:1;min-width:240px;" />
            <button class="btn btn-sm btn-accent" id="btnCompileSkill">Скомпилировать версию</button>
          </div>
        </div>

        ${STATE.skillTab === 'editor' ? `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">${latest ? `SKILL.md (${esc(latest.version)}) · позиций: ${latest.position_count}` : 'Нет релизов'}</span></div>
            <div class="panel-body"><pre class="code-box" style="max-height:420px;">${latest ? esc(latest.skill_markdown) : '—'}</pre></div>
          </div>
        ` : STATE.skillTab === 'diff' ? `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Unified Diff с предыдущим релизом</span></div>
            <div class="panel-body">
              <div class="diff-box">${renderUnifiedDiffHtml(latest ? latest.diff_text : '')}</div>
            </div>
          </div>
        ` : STATE.skillTab === 'test' ? `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Полигон «До / После»</span><span class="sim-pill warn">Симуляция LLM</span></div>
            <div class="panel-body">
              <div style="display:flex;gap:8px;margin-bottom:10px;">
                <input class="input" id="skTestQ" value="${esc(STATE.playgroundQuery)}" />
                <button class="btn btn-sm btn-accent" id="btnSkRunTest">Сравнить</button>
              </div>
              ${STATE.playgroundResult ? `
                <div class="two-col">
                  <div class="ctx-item"><strong>До (базовая LLM)</strong><div>${esc(STATE.playgroundResult.base_llm_answer)}</div></div>
                  <div class="ctx-item" style="border-color:var(--accent-border);background:var(--accent-soft);"><strong>После (${esc(STATE.playgroundResult.profile_version)})</strong><div>${esc(STATE.playgroundResult.grounded_response)}</div></div>
                </div>
              ` : '<div class="muted">Нажмите «Сравнить» для вызова <code>/api/v1/playground/compare</code>.</div>'}
            </div>
          </div>
        ` : `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">История релизов SKILL.md</span></div>
            <div class="panel-body tight"><table class="tbl"><thead><tr><th>Версия</th><th>Позиций</th><th>Токенов (оценка)</th><th>Описание</th><th>Дата</th></tr></thead><tbody>
              ${STATE.releases.map(r => `<tr><td class="mono">${esc(r.version)}</td><td class="mono">${r.position_count}</td><td class="mono">${r.token_estimate}</td><td>${esc(r.changelog)}</td><td class="mono">${esc(r.created_at)}</td></tr>`).join('')}
            </tbody></table></div>
          </div>
        `}
      </div>
    `;
    $$('[data-sktab]', root).forEach(b => b.addEventListener('click', () => { STATE.skillTab = b.dataset.sktab; renderSkills(root); }));
    $('#compileChangelogIn', root).addEventListener('input', e => { STATE.skillChangelog = e.target.value; });
    $('#btnExportSkillMd', root).addEventListener('click', () => {
      if (!latest || !latest.skill_markdown) { showToast('Нет скомпилированного SKILL.md'); return; }
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([latest.skill_markdown], { type: 'text/markdown;charset=utf-8' }));
      a.download = `${STATE.profileId}_${latest.version}_SKILL.md`;
      a.click();
      showToast(`Экспортирован ${STATE.profileId}_${latest.version}_SKILL.md`);
    });
    $('#btnCompileSkill', root).addEventListener('click', async () => {
      try {
        const res = await apiFetch('/api/v1/skills/compile', {
          method: 'POST',
          body: JSON.stringify({ profile_id: STATE.profileId, changelog: STATE.skillChangelog })
        });
        showToast(`Скомпилирован релиз ${res.version} (${res.position_count} позиций)`);
        STATE.skillTab = 'diff';
        await loadState();
      } catch (e) { showToast(`Ошибка компиляции: ${e.message}`); }
    });
    const rt = $('#btnSkRunTest', root);
    if (rt) rt.addEventListener('click', async () => {
      try {
        STATE.playgroundQuery = $('#skTestQ', root).value;
        STATE.playgroundResult = await apiFetch('/api/v1/playground/compare', {
          method: 'POST',
          body: JSON.stringify({ profile_id: STATE.profileId, query: STATE.playgroundQuery })
        });
        renderSkills(root);
      } catch (e) { showToast(`Ошибка полигона: ${e.message}`); }
    });
  }

  function renderUnifiedDiffHtml(diffText) {
    if (!diffText || !diffText.trim()) return '<div class="diff-line diff-ctx">Нет изменений по сравнению с предыдущим релизом.</div>';
    return diffText.split('\n').map(line => {
      let cls = 'diff-ctx';
      if (line.startsWith('+') && !line.startsWith('+++')) cls = 'diff-add';
      else if (line.startsWith('-') && !line.startsWith('---')) cls = 'diff-del';
      return `<div class="diff-line ${cls}">${esc(line)}</div>`;
    }).join('');
  }

  // --- 12. COLLECTOR CABINET (All 13 tabs wired to real SQLite + reference architecture) ---
  function renderCollector(root) {
    const tabs = [
      ['overview', 'Обзор'],
      ['sources', 'Источники'],
      ['positions', `Знания (${STATE.positions.length})`],
      ['history', 'История изменений'],
      ['contradictions', 'Противоречия'],
      ['hypotheses', 'Гипотезы'],
      ['questions', 'Вопросы юристу'],
      ['confirmed', 'Подтверждено'],
      ['proposals', 'Предложения к инструкциям'],
      ['walkthrough', 'Пошаговый разбор'],
      ['shift', 'Сдвиги позиций'],
      ['graphs', 'Графы (5)'],
      ['events', 'Диагностика']
    ];
    const activeShift = STATE.shifts.find(s => s.shift_id === STATE.selectedShiftId) || STATE.shifts[0];
    const activeEvt = STATE.positionEvents.find(e => e.id === STATE.selectedEventId) || STATE.positionEvents[0];

    let bodyHtml = '';
    if (STATE.collectorTab === 'overview') {
      const pending = STATE.positions.filter(p => p.status === 'pending').length;
      const review = STATE.positions.filter(p => p.status === 'needs_review').length;
      const conf = STATE.positions.filter(p => p.status === 'confirmed').length;
      bodyHtml = `
        <div class="notice-bar">
          <span>Собиратель работает в режиме чтения: исследует разрешённые материалы, фиксирует изменения и выносит вопросы на решение юриста.</span>
          <div style="display:flex;gap:6px;">
            <button class="btn btn-xs btn-accent" data-ct="questions">Вопросы юристу</button>
            <button class="btn btn-xs" id="btnResetDemoDb">Восстановить исходные данные</button>
          </div>
        </div>
        <div class="collector-summary-grid">
          <div class="collector-summary-item" data-ct="sources"><div class="collector-summary-count">${STATE.cases.length + REF.materials.filter(m => m.collectorAllowed).length}</div><div class="collector-summary-title">Исследуемые источники</div><div class="collector-summary-desc">Открытые для чтения дела, статьи и практикумы (личные заметки закрыты).</div></div>
          <div class="collector-summary-item" data-ct="positions"><div class="collector-summary-count">${STATE.positions.length}</div><div class="collector-summary-title">Элементы знания</div><div class="collector-summary-desc">Выявленные правовые позиции, оговорки и условия применимости.</div></div>
          <div class="collector-summary-item" data-ct="history"><div class="collector-summary-count">${STATE.shifts.length}</div><div class="collector-summary-title">Исторические изменения</div><div class="collector-summary-desc">Разделение даты внешнего акта и даты осознания юристом.</div></div>
          <div class="collector-summary-item" data-ct="contradictions"><div class="collector-summary-count">${review}</div><div class="collector-summary-title">Противоречия</div><div class="collector-summary-desc">Расхождения между прежними тезисами и новыми обстоятельствами.</div></div>
          <div class="collector-summary-item" data-ct="hypotheses"><div class="collector-summary-count">2</div><div class="collector-summary-title">Конкурирующие гипотезы</div><div class="collector-summary-desc">Версии объяснения сдвигов, ожидающие оценки автора.</div></div>
          <div class="collector-summary-item" data-ct="questions"><div class="collector-summary-count">${pending + review}</div><div class="collector-summary-title">Вопросы юристу</div><div class="collector-summary-desc">Уточнения, без которых нельзя обновлять профессиональный опыт.</div></div>
          <div class="collector-summary-item" data-ct="confirmed"><div class="collector-summary-count">${conf}</div><div class="collector-summary-title">Подтверждённые результаты</div><div class="collector-summary-desc">Позиции, явно утверждённые юристом для использования.</div></div>
          <div class="collector-summary-item" data-ct="proposals"><div class="collector-summary-count">1</div><div class="collector-summary-title">Предложения к инструкциям</div><div class="collector-summary-desc">Подготовленные изменения профессиональной инструкции на утверждение.</div></div>
        </div>
        <div class="panel">
          <div class="panel-head"><span class="panel-title">Значимые изменения правовых позиций</span><button class="btn btn-xs" data-ct="shift">Подробнее</button></div>
          <div class="panel-body tight">
            ${STATE.shifts.map(s => `<div class="list-item" data-open-shift="${esc(s.shift_id)}"><div class="list-item-meta"><span class="status-tag ${statusTagClass(s.status)}">${esc(statusLabelRu(s.status))}</span></div><div class="list-item-title">${esc(s.title)}</div></div>`).join('')}
          </div>
        </div>
      `;
    } else if (STATE.collectorTab === 'sources') {
      const allowedMats = REF.materials.filter(m => m.collectorAllowed);
      const privateMats = REF.materials.filter(m => !m.collectorAllowed);
      bodyHtml = `
        <div class="notice-bar ok"><span><strong>Режим чтения:</strong> Собиратель читает только разрешённые материалы и не может изменять, удалять или публиковать ваши файлы.</span></div>
        <div class="panel"><div class="panel-head"><span class="panel-title">Подключённые источники</span></div><div class="panel-body tight"><table class="tbl"><thead><tr><th>Источник</th><th>Тип</th><th>Доступ</th><th>Объём</th></tr></thead><tbody>
          <tr><td>Архив консультаций</td><td>Рабочие дела</td><td><span class="status-tag ok">Только чтение</span></td><td>${STATE.cases.length} дел</td></tr>
          ${allowedMats.map(m => `<tr><td>${esc(m.title)}</td><td>${esc(m.type)}</td><td><span class="status-tag ok">Разрешено автором</span></td><td>Обновлено ${esc(m.updated)}</td></tr>`).join('')}
          ${privateMats.map(m => `<tr><td>${esc(m.title)}</td><td>${esc(m.type)}</td><td><span class="status-tag err">Закрыто автором</span></td><td>Исключено из анализа</td></tr>`).join('')}
        </tbody></table></div></div>
      `;
    } else if (STATE.collectorTab === 'contradictions') {
      bodyHtml = `
        <div class="notice-bar warn"><span>Обнаруженные расхождения не исправляются автоматически — они выносятся на рассмотрение юриста.</span><button class="btn btn-xs" data-ct="questions">Перейти к вопросам</button></div>
        <div class="panel"><div class="panel-head"><span class="panel-title">Зафиксированные противоречия</span></div><div class="panel-body tight"><table class="tbl"><thead><tr><th>Предмет расхождения</th><th>Стороны противоречия</th><th>Состояние</th></tr></thead><tbody>
          <tr><td><strong>Договор управления МКД</strong></td><td>Базовый тезис о публичном договоре (ст. 426 ГК РФ) расходится с ролью решения ОСС (ст. 162 ЖК РФ) и принципом добросовестности (ст. 9 ГК РФ).</td><td><span class="status-tag warn">Требует уточнения</span></td></tr>
          <tr><td><strong>КР на СОИ при перерасчёте</strong></td><td>Проект поправок к ПП РФ № 92 затрагивает ранее подтверждённую позицию по ч. 9.2 ст. 156 ЖК РФ.</td><td><span class="status-tag warn">На пересмотре</span></td></tr>
          <tr><td><strong>Залив из радиатора без кранов</strong></td><td>Упрощённый вывод об ответственности противоречит необходимости предварительной проверки акта осмотра и факта самовольной замены.</td><td><span class="status-tag warn">Нужна диагностика</span></td></tr>
        </tbody></table></div></div>
      `;
    } else if (STATE.collectorTab === 'hypotheses') {
      bodyHtml = `
        <div class="notice-bar"><span>Конкурирующие гипотезы о причинах изменения позиции. Механизм автоформирования гипотез — имитационный исследовательский сценарий.</span></div>
        <div class="two-col">
          <div class="panel"><div class="panel-head"><span class="panel-title">Гипотеза А: Специальный режим ЖК РФ</span><span class="status-tag ok">Подтверждается практикой</span></div><div class="panel-body"><p>Сдвиг вызван осознанием приоритета коллективного волеизъявления ОСС (ст. 162 ЖК РФ) над общей конструкцией публичного договора (ст. 426 ГК РФ).</p><div class="muted" style="font-size:12px;">Опора: дело о договоре управления МКД, авторская статья о добросовестности.</div></div></div>
          <div class="panel"><div class="panel-head"><span class="panel-title">Гипотеза Б: Изменение акцента доказывания</span><span class="status-tag warn">Требует проверки</span></div><div class="panel-body"><p>Позиция не отрицает общие нормы ГК РФ полностью, а лишь требует начинать анализ с добросовестности сторон и протокола ОСС.</p><div class="muted" style="font-size:12px;">Опора: обсуждение в нескольких ролях, замечания критика.</div></div></div>
        </div>
      `;
    } else if (STATE.collectorTab === 'questions') {
      bodyHtml = `
        <div class="notice-bar"><span>Собиратель задаёт уточняющие вопросы, когда обнаруживает пробел, противоречие или изменение позиции.</span><button class="btn btn-xs btn-accent" data-ct-go="discussions" data-ct-tab="interview">Открыть интервью →</button></div>
        <div class="panel"><div class="panel-head"><span class="panel-title">Открытые вопросы юристу</span></div><div class="panel-body tight"><table class="tbl"><thead><tr><th>Вопрос</th><th>Контекст</th><th>Действие</th></tr></thead><tbody>
          <tr><td><strong>Следует ли полностью отказаться от ссылки на ст. 426 ГК РФ или сохранить её как вспомогательный аргумент?</strong></td><td>Договор управления МКД</td><td><button class="btn btn-xs btn-accent-outline" data-ct-go="discussions">Обсудить</button></td></tr>
          <tr><td><strong>Какие факты обязательно запрашивать до ответа в деле о заливе из радиатора без запорных кранов?</strong></td><td>Радиатор без кранов</td><td><button class="btn btn-xs btn-accent-outline" data-ct-go="discussions">Ответить</button></td></tr>
          <tr><td><strong>Нужно ли пересмотреть позицию по КР на СОИ с учётом проекта поправок к ПП РФ № 92?</strong></td><td>Мониторинг норм</td><td><button class="btn btn-xs btn-accent-outline" data-ct="positions">К позициям</button></td></tr>
        </tbody></table></div></div>
      `;
    } else if (STATE.collectorTab === 'confirmed') {
      const confList = STATE.positions.filter(p => p.status === 'confirmed');
      bodyHtml = `
        <div class="notice-bar ok"><span>Здесь собраны только позиции, явно подтверждённые юристом. Именно они могут включаться в инструкции и передаваться во внешние системы.</span></div>
        <div class="panel"><div class="panel-head"><span class="panel-title">Подтверждённые результаты (${confList.length})</span></div><div class="panel-body tight"><table class="tbl"><thead><tr><th>Позиция</th><th>Правовое основание</th><th>Статус</th></tr></thead><tbody>
          ${confList.map(p => `<tr><td><strong>${esc(p.title)}</strong><div class="muted" style="font-size:12px;">${esc(p.rule_text)}</div></td><td class="mono">${esc(p.legal_basis)}</td><td><span class="status-tag ok">Подтверждено</span></td></tr>`).join('') || '<tr><td colspan="3" class="muted">Подтверждённых позиций пока нет.</td></tr>'}
        </tbody></table></div></div>
      `;
    } else if (STATE.collectorTab === 'proposals') {
      bodyHtml = `
        <div class="notice-bar"><span>Изменения в профессиональные инструкции не вносятся без проверки сравнения редакций и согласия юриста.</span><button class="btn btn-xs btn-accent" data-ct-go="skills">Открыть редактор инструкций →</button></div>
        <div class="panel"><div class="panel-head"><span class="panel-title">Предложения по обновлению инструкций</span><span class="status-tag warn">Ожидает утверждения</span></div><div class="panel-body">
          <p><strong>Предложение № 1 — Договор управления МКД:</strong> дополнить правило квалификации проверкой протокола ОСС (ст. 162 ЖК РФ) и оговоркой о добросовестности (ст. 9 ГК РФ) вместо автоматической ссылки на публичный договор.</p>
          <p class="muted" style="font-size:12.5px;">Основание: подтверждённый сдвиг позиции и авторская статья в мастерской. Предыдущая редакция инструкции полностью сохраняется.</p>
          <div style="display:flex;gap:8px;margin-top:8px;">
            <button class="btn btn-sm btn-accent" data-ct-go="skills">Сравнить редакции</button>
            <button class="btn btn-sm" data-ct="confirmed">Посмотреть подтверждённые позиции</button>
          </div>
        </div></div>
      `;
    } else if (STATE.collectorTab === 'walkthrough') {
      const steps = [1, 2, 3, 4, 5, 6];
      const names = ['1. Данные', '2. Даты', '3. Поиск', '4. Интервью', '5. Упаковка', '6. Результат'];
      bodyHtml = `
        <div class="panel">
          <div class="panel-head">
            <span class="panel-title">Реальный 6-шаговый прогон (SQLite + append-only события + MCP)</span>
            <select class="select" id="wtScenarioSel" style="width:auto;padding:2px 8px;font-size:12px;">
              ${(STATE.scenarios.length ? STATE.scenarios : [{id:'DEMO-101',title:'Договор управления МКД'},{id:'DEMO-103',title:'Радиатор без кранов'}]).map(sc => `<option value="${esc(sc.id)}" ${sc.id===STATE.walkthroughScenario?'selected':''}>${esc(sc.id)} — ${esc(sc.title)}</option>`).join('')}
            </select>
          </div>
          <div class="panel-body">
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px;">
              <button class="btn btn-sm btn-accent" id="btnWtStart">Шаг 1 (Сброс + Старт)</button>
              ${steps.slice(1).map((n, i) => `<button class="btn btn-sm" data-wt-step="${n}">${names[n-1]}</button>`).join('')}
            </div>
            ${STATE.walkthroughLastResult ? `
              <div class="notice-bar ok"><span><strong>Шаг ${STATE.walkthroughLastResult.step} (${esc(STATE.walkthroughLastResult.step_name)}):</strong> ${esc(STATE.walkthroughLastResult.headline)}</span><span class="mono">${esc(STATE.walkthroughLastResult.event ? STATE.walkthroughLastResult.event.event_type : '')}</span></div>
              <div style="margin-bottom:10px;">${esc(STATE.walkthroughLastResult.explanation)}</div>
              <pre class="code-box">${esc(JSON.stringify(STATE.walkthroughLastResult.data || {}, null, 2))}</pre>
            ` : '<div class="muted">Нажмите «Шаг 1 (Сброс + Старт)», затем последовательно шаги 2–6.</div>'}
          </div>
        </div>
      `;
    } else if (STATE.collectorTab === 'shift') {
      bodyHtml = `
        <div class="two-col">
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Объекты сдвига (Shift Object)</span></div>
            <div class="panel-body tight">
              ${STATE.shifts.map(s => `<div class="list-item ${activeShift && s.shift_id===activeShift.shift_id?'active':''}" data-sel-shift="${esc(s.shift_id)}"><div class="list-item-meta"><span class="mono">${esc(s.shift_id)}</span> · <span class="status-tag ${statusTagClass(s.status)}">${esc(statusLabelRu(s.status))}</span></div><div class="list-item-title">${esc(s.title)}</div><div class="list-item-meta mono">valid: ${esc(s.valid_time || '—')} · rec: ${esc(s.recorded_time || '—')}</div></div>`).join('')}
            </div>
          </div>
          <div class="panel">
            <div class="panel-head"><span class="panel-title">${activeShift ? esc(activeShift.shift_id) : 'Сдвиг'}</span></div>
            <div class="panel-body">
              ${activeShift ? `
                <div class="ctx-item"><strong>Claim (тезис)</strong><div>${esc(activeShift.claim || '—')}</div></div>
                <div class="ctx-item"><strong>Ground (основание)</strong><div>${esc(activeShift.ground || '—')}</div></div>
                <div class="ctx-item"><strong>Warrant (связующее правило)</strong><div>${esc(activeShift.warrant || '—')}</div></div>
                <div class="ctx-item"><strong>Rebuttal (исключения / ограничения)</strong><div>${esc(activeShift.rebuttal || '—')}</div></div>
              ` : '<div class="muted">Нет объектов сдвига</div>'}
            </div>
          </div>
        </div>
      `;
    } else if (STATE.collectorTab === 'positions') {
      bodyHtml = `
        <div class="panel">
          <div class="panel-head"><span class="panel-title">Реестр экспертных позиций (${STATE.profileId})</span></div>
          <div class="panel-body tight">
            <table class="tbl"><thead><tr><th>ID</th><th>Позиция</th><th>Канал</th><th>Статус</th><th>Действия</th></tr></thead><tbody>
              ${STATE.positions.map(p => `
                <tr>
                  <td class="mono">${esc(p.position_id)}<div class="muted">v${p.version}</div></td>
                  <td><strong>${esc(p.title)}</strong><div class="muted" style="font-size:12px;">${esc(p.rule_text)}</div><div class="mono muted" style="font-size:11px;">${esc(p.legal_basis)}</div></td>
                  <td class="mono">${esc(p.source_channel)}</td>
                  <td><span class="status-tag ${statusTagClass(p.status)}">${esc(statusLabelRu(p.status))}</span></td>
                  <td style="white-space:nowrap;">
                    <button class="btn btn-xs btn-ok" data-pos-act="confirmed" data-pos-id="${esc(p.position_id)}">Подтв.</button>
                    <button class="btn btn-xs" data-pos-act="deferred" data-pos-id="${esc(p.position_id)}">Отлож.</button>
                    <button class="btn btn-xs btn-err" data-pos-act="rejected" data-pos-id="${esc(p.position_id)}">Откл.</button>
                  </td>
                </tr>
              `).join('')}
            </tbody></table>
          </div>
        </div>
      `;
    } else if (STATE.collectorTab === 'events') {
      bodyHtml = `
        <div class="two-col">
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Журнал position_event (append-only)</span></div>
            <div class="panel-body tight" style="max-height:460px;overflow-y:auto;">
              ${STATE.positionEvents.map(e => `
                <div class="list-item ${activeEvt && e.id===activeEvt.id?'active':''}" data-sel-evt="${e.id}">
                  <div class="list-item-meta"><span class="mono">#${e.id}</span> · <span class="mono">${esc(e.event_type)}</span> · <span>${esc(e.position_id || '—')}</span></div>
                  <div class="list-item-meta mono">valid: ${esc(e.valid_time || '—')} · rec: ${esc(e.recorded_time || '—')}</div>
                </div>
              `).join('')}
            </div>
          </div>
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Payload события</span></div>
            <div class="panel-body"><pre class="code-box">${activeEvt ? esc(JSON.stringify(activeEvt, null, 2)) : '—'}</pre></div>
          </div>
        </div>
      `;
    } else if (STATE.collectorTab === 'init') {
      const steps = [
        ['1. Подключение разрешённых источников (Read-Only)', 'Выполнено', 'ok'],
        ['2. Первичное интервью и профилирование', 'Выполнено (дополняется)', 'ok'],
        ['3. Параллельная обработка архива консультаций', `В процессе (${STATE.cases.length} демо-кейсов)`, 'warn'],
        ['4. Анализ публикаций и авторской мастерской', `${REF.materials.filter(m=>m.collectorAllowed).length} из ${REF.materials.length} открыто`, 'ok'],
        ['5. Выделение позиций, принципов и сдвигов', `${STATE.positions.length} позиций · ${STATE.shifts.length} Shift Object`, 'ok'],
        ['6. Подтверждение редакции слепка', `${STATE.profile ? STATE.profile.current_version : 'v1.0'} (без ложного % полноты)`, 'ok']
      ];
      bodyHtml = `
        <div class="notice-bar"><span><strong>Параллельное снятие слепка:</strong> без длинного обязательного мастера и без ложного показателя «100% полноты».</span></div>
        <div class="panel"><div class="panel-body tight"><table class="tbl"><thead><tr><th>Процесс</th><th>Состояние</th></tr></thead><tbody>
          ${steps.map(([t, s, cls]) => `<tr><td>${esc(t)}</td><td><span class="status-tag ${cls}">${esc(s)}</span></td></tr>`).join('')}
        </tbody></table></div></div>
      `;
    } else if (STATE.collectorTab === 'engines') {
      bodyHtml = `
        <div class="notice-bar">Четыре двигателя работают с двусторонними обратными связями (не линейный конвейер).</div>
        <div class="two-col">
          <div class="panel"><div class="panel-head"><span class="panel-title">1. Наблюдение</span><span class="mono">⇄ 2, 3</span></div><div class="panel-body">Обнаружение правок, новых версий, событий и группировка значимых изменений.</div></div>
          <div class="panel"><div class="panel-head"><span class="panel-title">2. Смысловая экстракция</span><span class="mono">⇄ 1, 3, 4</span></div><div class="panel-body">Выделение позиций, принципов, ограничений, условий применимости и исключений.</div></div>
          <div class="panel"><div class="panel-head"><span class="panel-title">3. Исследование</span><span class="mono">⇄ 1, 2, 4</span></div><div class="panel-body">Поиск противоречий, битемпоральная проверка, связь с мониторингом НПА и историей.</div></div>
          <div class="panel"><div class="panel-head"><span class="panel-title">4. Взаимодействие с юристом</span><span class="mono">⇄ 2, 3</span></div><div class="panel-body">Интервью, уточняющие вопросы, многоголосие и подтверждение интерпретации.</div></div>
        </div>
      `;
    } else if (STATE.collectorTab === 'history') {
      bodyHtml = `
        <div class="panel">
          <div class="panel-head"><span class="panel-title">Битемпоральная история мышления (valid_time vs recorded_time)</span></div>
          <div class="panel-body tight"><table class="tbl"><thead><tr><th>Событие</th><th>Позиция</th><th>valid_time</th><th>recorded_time</th></tr></thead><tbody>
            ${STATE.positionEvents.map(e => `<tr><td class="mono">${esc(e.event_type)}</td><td class="mono">${esc(e.position_id || '—')}</td><td class="mono">${esc(e.valid_time || '—')}</td><td class="mono">${esc(e.recorded_time || '—')}</td></tr>`).join('') || '<tr><td colspan="4" class="muted">Журнал пуст.</td></tr>'}
          </tbody></table></div>
        </div>
      `;
    } else if (STATE.collectorTab === 'model') {
      bodyHtml = `
        <div class="panel">
          <div class="panel-head"><span class="panel-title">Многослойная структура профессионального слепка</span></div>
          <div class="panel-body tight"><table class="tbl"><thead><tr><th>Слой</th><th>Содержание</th><th>Источник в стенде</th></tr></thead><tbody>
            <tr><td><strong>Правовые позиции</strong></td><td>Правила квалификации, условия и исключения</td><td class="mono">position (${STATE.positions.length})</td></tr>
            <tr><td><strong>Объекты сдвига</strong></td><td>Структура Toulmin (claim / ground / warrant / rebuttal)</td><td class="mono">shift_object (${STATE.shifts.length})</td></tr>
            <tr><td><strong>Событийная история</strong></td><td>Неизменяемый битемпоральный журнал</td><td class="mono">position_event (${STATE.positionEvents.length})</td></tr>
            <tr><td><strong>Исполняемые скиллы</strong></td><td>Скомпилированные релизы и unified diff</td><td class="mono">skill_release (${STATE.releases.length})</td></tr>
          </tbody></table></div>
        </div>
      `;
    } else if (STATE.collectorTab === 'graphs') {
      const fTypes = [['sources','1. Источники'],['positions','2. Позиции'],['principles','3. Принципы'],['methods','4. Методы'],['evolution','5. Развитие']];
      const mapBase = { sources: 'rel', positions: 'norm', principles: 'contra', methods: 'court', evolution: 'hist' };
      const { svg } = renderGraphSVG(mapBase[STATE.selectedFootprintGraph] || 'norm', STATE.selectedGraphNode);
      bodyHtml = `
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
          ${fTypes.map(([id, lbl]) => `<button class="btn btn-xs ${STATE.selectedFootprintGraph===id?'btn-accent':''}" data-fg="${id}">${lbl}</button>`).join('')}
        </div>
        <div class="graph-stage" style="height:360px;">${svg}</div>
      `;
    } else if (STATE.collectorTab === 'qa') {
      const pending = STATE.positions.filter(p => p.status === 'pending').length;
      const review = STATE.positions.filter(p => p.status === 'needs_review').length;
      bodyHtml = `
        <div class="notice-bar">Контроль качества показывает реальные ограничения и пробелы, не создавая иллюзии полной достоверности.</div>
        <div class="two-col">
          <div class="panel"><div class="panel-head"><span class="panel-title">Очереди проверки</span></div><div class="panel-body">
            <div class="ctx-item"><strong>Ожидают подтверждения (pending):</strong> ${pending}</div>
            <div class="ctx-item"><strong>Требуют пересмотра (needs_review):</strong> ${review}</div>
          </div></div>
          <div class="panel"><div class="panel-head"><span class="panel-title">Источники и изоляция</span></div><div class="panel-body">
            <div class="ctx-item"><strong>Приватные черновики (скрыты от Собирателя):</strong> ${REF.materials.filter(m=>!m.collectorAllowed).length}</div>
            <div class="ctx-item"><strong>Симулированные модули:</strong> LLM-ответы, мониторинг НПА, парсер, фактчекер</div>
          </div></div>
        </div>
      `;
    } else if (STATE.collectorTab === 'gateway') {
      bodyHtml = `
        <div class="notice-bar ok"><span><strong>Read-Only:</strong> Собиратель читает разрешённые данные рабочей среды и не перезаписывает исходные материалы.</span></div>
        <div class="panel"><div class="panel-body tight"><table class="tbl"><thead><tr><th>Источник</th><th>Режим</th><th>Состояние</th></tr></thead><tbody>
          <tr><td>SQLite <code>workplace_case</code></td><td class="mono">READ-ONLY</td><td><span class="status-tag ok">Подключён (${STATE.cases.length} кейсов)</span></td></tr>
          <tr><td>SQLite <code>position_event</code></td><td class="mono">APPEND-ONLY</td><td><span class="status-tag ok">Активен (${STATE.positionEvents.length} записей)</span></td></tr>
          <tr><td>Авторская мастерская</td><td class="mono">READ-ONLY (выборочно)</td><td><span class="status-tag ok">MAT-03 скрыт</span></td></tr>
        </tbody></table></div></div>
      `;
    } else {
      bodyHtml = `
        <div class="notice-bar ok"><span><strong>Выходной шлюз:</strong> наружу передаются только <strong>confirmed</strong> позиции в составе скомпилированного <code>SKILL.md</code>. Неподтверждённые гипотезы и ПДн изолированы.</span><button class="btn btn-xs" data-ct-go="platform">Открыть внешнюю платформу →</button></div>
        <div class="panel"><div class="panel-head"><span class="panel-title">Позиции, включённые в текущий экспорт (${STATE.profile ? esc(STATE.profile.current_version) : 'v1.0'})</span></div><div class="panel-body tight"><table class="tbl"><thead><tr><th>ID</th><th>Заголовок</th><th>Статус</th></tr></thead><tbody>
          ${STATE.positions.map(p => `<tr><td class="mono">${esc(p.position_id)}</td><td>${esc(p.title)}</td><td><span class="status-tag ${statusTagClass(p.status)}">${p.status==='confirmed'?'Включена':'Исключена ('+esc(p.status)+')'}</span></td></tr>`).join('')}
        </tbody></table></div></div>
      `;
    }

    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap"><h1 class="screen-title">Внутренний кабинет Собирателя</h1><div class="screen-sub">Исследование источников, выявленные знания, противоречия, гипотезы и предложения по инструкциям</div></div>
        <div class="screen-actions"><span class="sim-pill det">Режим чтения</span><button class="btn btn-sm" id="btnColChat">Диалог</button></div>
      </div>
      <div class="subtabs">${tabs.map(([id,lbl]) => `<button class="subtab ${STATE.collectorTab===id?'active':''}" data-ctab="${id}">${lbl}</button>`).join('')}</div>
      <div class="screen-scroll" data-tour="collector-main">${bodyHtml}</div>
    `;

    $$('[data-ctab]', root).forEach(b => b.addEventListener('click', () => { STATE.collectorTab = b.dataset.ctab; renderCollector(root); }));
    $$('[data-ct]', root).forEach(b => b.addEventListener('click', () => { STATE.collectorTab = b.dataset.ct; renderCollector(root); }));
    $$('[data-ct-go]', root).forEach(b => b.addEventListener('click', () => navigate(b.dataset.ctGo)));
    $$('[data-sel-shift]', root).forEach(el => el.addEventListener('click', () => { STATE.selectedShiftId = el.dataset.selShift; renderCollector(root); }));
    $$('[data-open-shift]', root).forEach(el => el.addEventListener('click', () => { STATE.selectedShiftId = el.dataset.openShift; STATE.collectorTab = 'shift'; renderCollector(root); }));
    $$('[data-sel-evt]', root).forEach(el => el.addEventListener('click', () => { STATE.selectedEventId = Number(el.dataset.selEvt); renderCollector(root); }));
    $$('[data-fg]', root).forEach(b => b.addEventListener('click', () => { STATE.selectedFootprintGraph = b.dataset.fg; renderCollector(root); }));
    $('#btnColChat', root).addEventListener('click', () => toggleCollectorDrawer(true));

    const rBtn = $('#btnResetDemoDb', root);
    if (rBtn) rBtn.addEventListener('click', async () => {
      try {
        await apiFetch('/api/v1/demo/reset', { method: 'POST' });
        STATE.drafts = {};
        STATE.walkthroughLastResult = null;
        showToast('База данных сброшена к исходному seed');
        await loadState();
      } catch (e) { showToast(`Ошибка сброса: ${e.message}`); }
    });

    $$('[data-pos-act]', root).forEach(b => b.addEventListener('click', async () => {
      try {
        await apiFetch(`/api/v1/positions/${encodeURIComponent(b.dataset.posId)}/status`, {
          method: 'POST',
          body: JSON.stringify({ status: b.dataset.posAct })
        });
        showToast(`${b.dataset.posId} → ${b.dataset.posAct}`);
        await loadState();
      } catch (e) { showToast(`Ошибка: ${e.message}`); }
    }));

    const wtSel = $('#wtScenarioSel', root);
    if (wtSel) wtSel.addEventListener('change', e => { STATE.walkthroughScenario = e.target.value; });
    const wtStart = $('#btnWtStart', root);
    if (wtStart) wtStart.addEventListener('click', async () => {
      try {
        STATE.walkthroughLastResult = await apiFetch('/api/v1/walkthrough/start', {
          method: 'POST',
          body: JSON.stringify({ scenario_id: STATE.walkthroughScenario })
        });
        showToast(`Шаг 1 выполнен (${STATE.walkthroughScenario})`);
        await loadState();
      } catch (e) { showToast(`Ошибка шага 1: ${e.message}`); }
    });
    $$('[data-wt-step]', root).forEach(b => b.addEventListener('click', async () => {
      try {
        STATE.walkthroughLastResult = await apiFetch('/api/v1/walkthrough/step', {
          method: 'POST',
          body: JSON.stringify({ scenario_id: STATE.walkthroughScenario, step: Number(b.dataset.wtStep) })
        });
        showToast(`Шаг ${b.dataset.wtStep} выполнен`);
        await loadState();
      } catch (e) { showToast(`Ошибка шага ${b.dataset.wtStep}: ${e.message}`); }
    }));
  }

  // --- 13. EXTERNAL PLATFORM (Real REST API 401/200, MCP JSON-RPC, Playground) ---
  function renderPlatform(root) {
    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap">
          <h1 class="screen-title">Внешняя платформа</h1>
          <div class="screen-sub">Реальные вызовы <code>POST /api/v1/external/apply</code>, <code>X-API-Key</code> (401/200) и MCP JSON-RPC 2.0</div>
        </div>
        <div class="screen-actions"><span class="sim-pill ok">Версия: ${esc(STATE.profile ? STATE.profile.current_version : 'v1.0')}</span></div>
      </div>
      <div class="subtabs">
        <button class="subtab ${STATE.platformTab==='compare'?'active':''}" data-ptab="compare">Сравнение ответов</button>
        <button class="subtab ${STATE.platformTab==='api'?'active':''}" data-ptab="api">REST API и MCP</button>
        <button class="subtab ${STATE.platformTab==='logs'?'active':''}" data-ptab="logs">Журнал вызовов (${STATE.apiUsageLogs.length})</button>
      </div>
      <div class="screen-scroll" data-tour="platform-main">
        ${STATE.platformTab === 'compare' ? `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Запрос для сравнения (POST /api/v1/playground/compare)</span><span class="sim-pill warn">Симуляция LLM</span></div>
            <div class="panel-body">
              <div style="display:flex;gap:8px;margin-bottom:10px;flex-wrap:wrap;">
                <input class="input" id="pgQueryIn" value="${esc(STATE.playgroundQuery)}" style="flex:1;min-width:240px;" />
                <button class="btn btn-sm btn-accent" id="btnRunPg">Сравнить</button>
              </div>
              ${STATE.playgroundResult ? `
                <div class="two-col">
                  <div class="panel" style="margin-bottom:0;"><div class="panel-head"><span class="panel-title">Базовый ответ ИИ</span></div><div class="panel-body legal-prose">${esc(STATE.playgroundResult.base_llm_answer)}</div></div>
                  <div class="panel" style="margin-bottom:0;border-color:var(--accent-border);"><div class="panel-head" style="background:var(--accent-soft);"><span class="panel-title">Экспертный ответ (${esc(STATE.playgroundResult.profile_version)})</span></div><div class="panel-body legal-prose">${esc(STATE.playgroundResult.grounded_response)}</div></div>
                </div>
              ` : '<div class="muted">Нажмите «Сравнить».</div>'}
            </div>
          </div>
        ` : STATE.platformTab === 'api' ? `
          <div class="two-col">
            <div class="panel">
              <div class="panel-head"><span class="panel-title">REST API (требует X-API-Key)</span></div>
              <div class="panel-body">
                <textarea class="textarea" id="apiQIn" rows="2" style="margin-bottom:8px;">${esc(STATE.apiQuery)}</textarea>
                <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
                  <button class="btn btn-sm btn-ok" id="btnApiWithKey">Вызвать с ключом (200 OK)</button>
                  <button class="btn btn-sm btn-err" id="btnApiNoKey">Без ключа (401)</button>
                </div>
                <pre class="code-box">${STATE.apiLastResponse ? esc(JSON.stringify(STATE.apiLastResponse, null, 2)) : 'Нажмите кнопку вызова.'}</pre>
              </div>
            </div>
            <div class="panel">
              <div class="panel-head"><span class="panel-title">MCP JSON-RPC 2.0 (Read-Only)</span></div>
              <div class="panel-body">
                <div style="display:flex;gap:6px;margin-bottom:10px;">
                  <select class="select" id="mcpToolSel">
                    <option value="fetch_shift" ${STATE.mcpSelectedTool==='fetch_shift'?'selected':''}>fetch_shift</option>
                    <option value="search_legal_positions" ${STATE.mcpSelectedTool==='search_legal_positions'?'selected':''}>search_legal_positions</option>
                    <option value="list_profiles" ${STATE.mcpSelectedTool==='list_profiles'?'selected':''}>list_profiles</option>
                    <option value="ping" ${STATE.mcpSelectedTool==='ping'?'selected':''}>ping</option>
                  </select>
                  <button class="btn btn-sm btn-accent" id="btnCallMcp">Вызвать</button>
                </div>
                <pre class="code-box">${STATE.mcpLastResponse ? esc(JSON.stringify(STATE.mcpLastResponse, null, 2)) : 'Выберите инструмент и нажмите «Вызвать».'}</pre>
              </div>
            </div>
          </div>
        ` : `
          <div class="panel">
            <div class="panel-head"><span class="panel-title">Журнал вызовов api_usage_log</span></div>
            <div class="panel-body tight"><table class="tbl"><thead><tr><th>ID</th><th>Канал / Клиент</th><th>Профиль</th><th>Запрос</th><th>Дата</th></tr></thead><tbody>
              ${STATE.apiUsageLogs.map(l => `<tr><td class="mono">${l.log_id}</td><td>${esc(l.client_name || l.channel || 'api')}</td><td class="mono">${esc(l.profile_id || '—')}</td><td>${esc(l.query_text || l.tool_name || '—')}</td><td class="mono">${esc(l.created_at || '—')}</td></tr>`).join('') || '<tr><td colspan="5" class="muted">Журнал пуст.</td></tr>'}
            </tbody></table></div>
          </div>
        `}
      </div>
    `;
    $$('[data-ptab]', root).forEach(b => b.addEventListener('click', () => { STATE.platformTab = b.dataset.ptab; renderPlatform(root); }));

    const rPg = $('#btnRunPg', root);
    if (rPg) rPg.addEventListener('click', async () => {
      try {
        STATE.playgroundQuery = $('#pgQueryIn', root).value;
        STATE.playgroundResult = await apiFetch('/api/v1/playground/compare', {
          method: 'POST',
          body: JSON.stringify({ profile_id: STATE.profileId, query: STATE.playgroundQuery })
        });
        renderPlatform(root);
      } catch (e) { showToast(`Ошибка: ${e.message}`); }
    });

    const aOk = $('#btnApiWithKey', root);
    if (aOk) aOk.addEventListener('click', async () => {
      STATE.apiQuery = $('#apiQIn', root).value;
      try {
        const res = await apiFetch('/api/v1/external/apply', {
          method: 'POST',
          headers: { 'X-API-Key': DEMO_API_KEY },
          body: JSON.stringify({ profile_id: STATE.profileId, query: STATE.apiQuery })
        });
        STATE.apiLastResponse = { http_status: 200, body: res };
        showToast('REST API: HTTP 200 OK');
        await loadState();
      } catch (e) {
        STATE.apiLastResponse = { http_status: e.status || 500, error: e.message };
        renderPlatform(root);
      }
    });

    const aNo = $('#btnApiNoKey', root);
    if (aNo) aNo.addEventListener('click', async () => {
      STATE.apiQuery = $('#apiQIn', root).value;
      try {
        await apiFetch('/api/v1/external/apply', {
          method: 'POST',
          body: JSON.stringify({ profile_id: STATE.profileId, query: STATE.apiQuery })
        });
      } catch (e) {
        STATE.apiLastResponse = { http_status: e.status || 401, error: e.message };
        showToast(`Проверка защиты: HTTP ${e.status || 401}`);
        renderPlatform(root);
      }
    });

    const mBtn = $('#btnCallMcp', root);
    if (mBtn) mBtn.addEventListener('click', async () => {
      const tool = $('#mcpToolSel', root).value;
      STATE.mcpSelectedTool = tool;
      const args = tool === 'fetch_shift' ? { shift_id: STATE.selectedShiftId }
        : tool === 'search_legal_positions' ? { profile_id: STATE.profileId, query: STATE.apiQuery }
        : {};
      try {
        const res = await apiFetch('/api/v1/mcp/call', {
          method: 'POST',
          body: JSON.stringify({ tool_name: tool, arguments: args })
        });
        STATE.mcpLastResponse = res;
        showToast(`MCP ${tool}: выполнено`);
        await loadState();
      } catch (e) { showToast(`Ошибка MCP: ${e.message}`); }
    });
  }

  // --- 14. ARCHITECTURE MAP ---
  async function ensureArchData() {
    if (STATE.archMapData && STATE.archMigrationsData) return;
    try {
      const [mapRes, migRes] = await Promise.all([
        fetch('/api/v1/architecture/map'),
        fetch('/api/v1/architecture/migrations')
      ]);
      if (mapRes.ok) STATE.archMapData = await mapRes.json();
      if (migRes.ok) STATE.archMigrationsData = await migRes.json();
    } catch (e) {
      console.warn('Failed to load architecture data', e);
    }
  }

  function statusBadgeHtml(st) {
    if (st === 'implemented') return '<span class="sim-pill ok">implemented</span>';
    if (st === 'partial') return '<span class="sim-pill warn">partial</span>';
    if (st === 'mock') return '<span class="sim-pill warn">mock</span>';
    if (st === 'planned') return '<span class="sim-pill" style="background:#F3F4F6;color:#6B7280;border:1px solid #D1D5DB;">Ещё не реализовано</span>';
    return `<span class="sim-pill">${esc(st)}</span>`;
  }

  function renderArchitecture(root) {
    const blocks = [
      { n: '01', title: 'Рабочая среда юриста', desc: 'Консультации, Парсер, База, Decimal-калькуляторы, Графы, Новости, Фактчекер, Материалы, Обсуждения (W01–W26)', screen: 'consultations' },
      { n: '02', title: 'Входной шлюз (RO)', desc: 'Обезличивание ПДн, Read-Only доступ к источникам (G01, G04)', screen: 'collector', tab: 'gateway' },
      { n: '03', title: 'Собиратель', desc: 'Кандидаты позиций, Shift Object, 6-шаговый прогон (C01–C20)', screen: 'collector', tab: 'walkthrough' },
      { n: '04', title: 'Слепок (SQLite)', desc: 'Позиции, версии, битемпоральный append-only журнал position_event / domain_event (C19–C20)', screen: 'collector', tab: 'positions' },
      { n: '05', title: 'Выходной шлюз', desc: 'Компиляция SKILL.md, unified diff, экспорт подтверждённых позиций (G03)', screen: 'skills', tab: 'diff' },
      { n: '06', title: 'Внешняя платформа', desc: 'REST API (X-API-Key 401/200) и MCP JSON-RPC 2.0 (X01–X04)', screen: 'platform', tab: 'api' }
    ];
    if ((STATE.archTab === 'registry' || STATE.archTab === 'mocks') && (!STATE.archMapData || !STATE.archMigrationsData)) {
      ensureArchData().then(() => { if (STATE.screen === 'architecture') renderArchitecture(root); });
    }
    const archData = STATE.archMapData;
    const migData = STATE.archMigrationsData;
    const allModules = archData ? archData.nodes : [];
    const filteredModules = STATE.archStatusFilter === 'all'
      ? allModules
      : allModules.filter(m => m.status === STATE.archStatusFilter);

    root.innerHTML = `
      <div class="screen-header">
        <div class="screen-title-wrap"><h1 class="screen-title">Архитектурная карта и дизайн-система</h1><div class="screen-sub">Построено из единого реестра MODULE_REGISTRY · ${archData ? archData.total_modules + ' модулей' : 'W01–W26, C01–C20, G01–G04, X01–X04, T01–T02'}</div></div>
      </div>
      <div class="subtabs">
        <button class="subtab ${STATE.archTab==='map'?'active':''}" data-atab="map">Карта контуров</button>
        <button class="subtab ${STATE.archTab==='registry'?'active':''}" data-atab="registry">Реестр модулей${archData ? ' (' + archData.total_modules + ')' : ''}</button>
        <button class="subtab ${STATE.archTab==='mocks'?'active':''}" data-atab="mocks">Симуляции и миграции</button>
        <button class="subtab ${STATE.archTab==='spec'?'active':''}" data-atab="spec">Токены дизайна</button>
      </div>
      <div class="screen-scroll" data-tour="arch-map">
        ${STATE.archTab === 'map' ? `
          <div class="panel"><div class="panel-body">
            <div class="arch-flow">
              ${blocks.map(b => `<div class="arch-node" data-arch-go="${esc(b.screen)}" data-arch-tab="${esc(b.tab||'')}"><span class="arch-node-num">Контур ${b.n} →</span><div class="arch-node-title">${esc(b.title)}</div><div class="arch-node-desc">${esc(b.desc)}</div></div>`).join('')}
            </div>
            <div style="margin-top:12px;font-size:12px;color:var(--text-secondary);">
              Двусторонний интерактивный шлюз: <strong>G02 / C14</strong> (плавающий чат и кабинет Собирателя).
              Гид поверх всех контуров: <strong>T01 / T02</strong>.
              <button class="btn btn-xs" style="margin-left:8px;" data-atab-jump="registry">Открыть полный реестр →</button>
            </div>
          </div></div>
        ` : STATE.archTab === 'registry' ? `
          <div class="panel">
            <div class="panel-head" style="flex-wrap:wrap;gap:6px;">
              <span class="panel-title">MODULE_REGISTRY (W01–W26, C01–C20, G01–G04, X01–X04, T01–T02)</span>
              <div style="display:flex;gap:4px;flex-wrap:wrap;">
                ${['all', 'implemented', 'partial', 'mock', 'planned'].map(st => `<button class="btn btn-xs ${STATE.archStatusFilter===st?'btn-accent':''}" data-arch-filter="${st}">${st === 'all' ? 'Все' : st === 'planned' ? 'Ещё не реализовано' : st}</button>`).join('')}
              </div>
            </div>
            <div class="panel-body tight">
              ${!archData ? '<div style="padding:14px;" class="muted">Загрузка реестра из /api/v1/architecture/map...</div>' : `
                <table class="tbl">
                  <thead><tr><th>ID</th><th>Модуль</th><th>Контур</th><th>Область</th><th>API</th><th>Статус</th><th>Примечание</th></tr></thead>
                  <tbody>
                    ${filteredModules.map(m => `<tr>
                      <td class="mono"><strong>${esc(m.id)}</strong></td>
                      <td>${esc(m.title)}</td>
                      <td class="mono">${esc(m.contour)}</td>
                      <td class="mono">${esc(m.area)}</td>
                      <td class="mono" style="font-size:11.5px;">${esc(m.api_group)}</td>
                      <td>${statusBadgeHtml(m.status)}</td>
                      <td style="font-size:12px;color:var(--text-secondary);">${esc(m.notes)}</td>
                    </tr>`).join('')}
                  </tbody>
                </table>
              `}
            </div>
          </div>
        ` : STATE.archTab === 'mocks' ? `
          <div class="panel" style="margin-bottom:12px;">
            <div class="panel-head"><span class="panel-title">SQLite миграции и целостность (Stage 01)</span></div>
            <div class="panel-body tight">
              ${!migData ? '<div style="padding:14px;" class="muted">Загрузка статуса миграций...</div>' : `
                <div style="padding:10px 14px;display:flex;gap:12px;flex-wrap:wrap;border-bottom:1px solid var(--border);font-size:12px;">
                  <span>journal_mode: <code class="mono">${esc(migData.journal_mode)}</code></span>
                  <span>foreign_keys: <code class="mono">${migData.foreign_keys ? 'ON' : 'OFF'}</code></span>
                  <span>synthetic_only: <code class="mono">true</code></span>
                </div>
                <table class="tbl">
                  <thead><tr><th>Версия</th><th>Имя</th><th>Checksum</th><th>Применена</th></tr></thead>
                  <tbody>
                    ${migData.migrations.map(mg => `<tr><td class="mono">${esc(mg.version)}</td><td class="mono">${esc(mg.name)}</td><td class="mono">${esc(mg.checksum)}</td><td class="mono">${esc(mg.applied_at)}</td></tr>`).join('')}
                  </tbody>
                </table>
              `}
            </div>
          </div>
          <div class="panel">
            <div class="panel-head"><span class="panel-title">MOCK_REGISTRY — честная маркировка симуляций</span></div>
            <div class="panel-body tight">
              ${!archData ? '<div style="padding:14px;" class="muted">Загрузка...</div>' : `
                <table class="tbl">
                  <thead><tr><th>ID</th><th>Модуль</th><th>Компонент</th><th>Статус</th><th>Реально работает</th><th>Симулируется</th></tr></thead>
                  <tbody>
                    ${archData.mocks.map(mk => `<tr><td class="mono">${esc(mk.mock_id)}</td><td class="mono">${esc(mk.module_id)}</td><td>${esc(mk.component)}</td><td>${statusBadgeHtml(mk.status)}</td><td style="font-size:12px;">${esc(mk.what_is_real)}</td><td style="font-size:12px;">${esc(mk.what_is_simulated)}</td></tr>`).join('')}
                  </tbody>
                </table>
              `}
            </div>
          </div>
        ` : `
          <div class="panel"><div class="panel-head"><span class="panel-title">Цветовые токены (Редакция 2.0)</span></div><div class="panel-body tight"><table class="tbl"><tbody>
            <tr><td>Основной фон</td><td class="mono">#F6F7F8</td><td><span style="display:inline-block;width:28px;height:14px;background:#F6F7F8;border:1px solid #CBD1D8;"></span></td></tr>
            <tr><td>Поверхность</td><td class="mono">#FFFFFF</td><td><span style="display:inline-block;width:28px;height:14px;background:#FFFFFF;border:1px solid #CBD1D8;"></span></td></tr>
            <tr><td>Основной текст</td><td class="mono">#24272B</td><td><span style="display:inline-block;width:28px;height:14px;background:#24272B;"></span></td></tr>
            <tr><td>Вторичный текст</td><td class="mono">#727780</td><td><span style="display:inline-block;width:28px;height:14px;background:#727780;"></span></td></tr>
            <tr><td>Разделители</td><td class="mono">#E1E4E8</td><td><span style="display:inline-block;width:28px;height:14px;background:#E1E4E8;"></span></td></tr>
            <tr><td>Акцент</td><td class="mono">#D97706</td><td><span style="display:inline-block;width:28px;height:14px;background:#D97706;"></span></td></tr>
          </tbody></table></div></div>
        `}
      </div>
    `;
    $$('[data-atab]', root).forEach(b => b.addEventListener('click', () => { STATE.archTab = b.dataset.atab; renderArchitecture(root); }));
    $$('[data-atab-jump]', root).forEach(b => b.addEventListener('click', () => { STATE.archTab = b.dataset.atabJump; renderArchitecture(root); }));
    $$('[data-arch-filter]', root).forEach(b => b.addEventListener('click', () => { STATE.archStatusFilter = b.dataset.archFilter; renderArchitecture(root); }));
    $$('[data-arch-go]', root).forEach(el => el.addEventListener('click', () => navigate(el.dataset.archGo, { tab: el.dataset.archTab || undefined })));
  }

  /* =========================================================================
   * 7. FLOATING COLLECTOR CHAT
   * ========================================================================= */
  function renderCollectorChat() {
    const dotClass = STATE.collectorPaused ? 'paused' : 'questions';
    $('#collectorStateDot').className = 'collector-state-dot ' + dotClass;
    $('#collectorDrawerDot').className = 'collector-state-dot ' + dotClass;
    $('#collectorFabLabel').textContent = STATE.collectorPaused ? 'Собиратель · Пауза' : 'Собиратель';
    $('#collectorStatusText').textContent = STATE.collectorPaused ? 'Наблюдение приостановлено' : 'Есть вопросы юристу · Режим чтения';
    $('#btnCollectorPause').textContent = STATE.collectorPaused ? 'Возобновить' : 'Пауза';
    $('#collectorDrawer').classList.toggle('hidden', !STATE.collectorOpen);
    $('#collectorDrawer').classList.toggle('expanded', STATE.collectorExpanded);
    $('#collectorLevelSelect').value = STATE.collectorLevel;

    const host = $('#collectorMessages');
    host.innerHTML = STATE.collectorChat.map((m, idx) => `
      <div class="msg-bubble ${m.from === 'user' ? 'user' : ''}">
        <div class="msg-meta"><strong>${m.from === 'user' ? 'Юрист' : 'Собиратель'}</strong><span class="mono">${esc(m.time)}</span></div>
        <div>${esc(m.text)}</div>
        ${m.action ? `<div style="margin-top:6px;"><button class="btn btn-xs btn-accent-outline" data-chat-act="${idx}">${esc(m.action.label)} →</button></div>` : ''}
      </div>
    `).join('');
    host.scrollTop = host.scrollHeight;
    $$('[data-chat-act]', host).forEach(b => b.addEventListener('click', () => {
      const act = STATE.collectorChat[Number(b.dataset.chatAct)].action;
      if (act) navigate(act.screen, { tab: act.tab });
    }));
  }

  function toggleCollectorDrawer(force) {
    STATE.collectorOpen = typeof force === 'boolean' ? force : !STATE.collectorOpen;
    renderCollectorChat();
  }

  function sendCollectorMessage() {
    const inp = $('#collectorInput');
    const txt = inp.value.trim();
    if (!txt) return;
    inp.value = '';
    STATE.collectorChat.push({ from: 'user', time: 'сейчас', text: txt });
    STATE.collectorChat.push({
      from: 'collector', time: 'сейчас',
      text: `Принято. В профиле ${STATE.profileId} сейчас ${STATE.positions.length} позиций и ${STATE.positionEvents.length} событий в журнале.`,
      action: { label: 'Открыть позиции', screen: 'collector', tab: 'positions' }
    });
    renderCollectorChat();
  }

  /* =========================================================================
   * 8. MODALS (Command Palette, Quick Calculator, Settings, Notifications)
   * ========================================================================= */
  function openModal(title, renderFn) {
    $('#modalTitle').textContent = title;
    const body = $('#modalBody');
    body.innerHTML = '';
    renderFn(body);
    $('#modalBackdrop').classList.remove('hidden');
  }
  function closeModal() { $('#modalBackdrop').classList.add('hidden'); }

  function openCommandPalette() {
    const commands = [
      { label: 'Консультации (SQLite)', screen: 'consultations' },
      { label: 'Парсер юридической ситуации (10 уровней)', screen: 'parser' },
      { label: 'Быстрый калькулятор (Decimal · без ИИ)', action: () => openQuickTool('calc') },
      { label: 'Правовая база', screen: 'legalbase' },
      { label: 'Правовые графы (5)', screen: 'graphs' },
      { label: 'Новостник', screen: 'news' },
      { label: 'Фактчекинг', screen: 'factcheck' },
      { label: 'Мониторинг НПА (simulate-nla)', screen: 'monitoring' },
      { label: 'Материалы (авторская мастерская)', screen: 'materials' },
      { label: 'Обсуждения / Многоголосие / Интервью', screen: 'discussions', tab: 'interview' },
      { label: 'Скиллы и промпты (SKILL.md + diff)', screen: 'skills' },
      { label: 'Собиратель · 6-шаговый прогон', screen: 'collector', tab: 'walkthrough' },
      { label: 'Собиратель · Shift Object', screen: 'collector', tab: 'shift' },
      { label: 'Внешняя платформа (API / MCP)', screen: 'platform', tab: 'api' },
      { label: 'Архитектурная карта', screen: 'architecture' },
      { label: 'Запустить демо-гид (Spotlight)', action: () => { closeModal(); startTour('overview'); } }
    ];
    openModal('Поиск и быстрые команды (Ctrl+K)', body => {
      body.innerHTML = `<input class="input" id="cmdSearchIn" placeholder="Поиск..." style="margin-bottom:10px;" /><div id="cmdList" style="border:1px solid var(--border);border-radius:var(--radius);overflow:hidden;"></div>`;
      const renderList = q => {
        const list = commands.filter(c => c.label.toLowerCase().includes(q.toLowerCase()));
        const host = $('#cmdList', body);
        host.innerHTML = list.map((c, i) => `<div class="list-item" data-cmd-idx="${i}" style="padding:8px 12px;">${esc(c.label)}</div>`).join('') || '<div style="padding:10px;color:var(--text-secondary);">Ничего не найдено</div>';
        $$('[data-cmd-idx]', host).forEach(el => el.addEventListener('click', () => {
          const cmd = list[Number(el.dataset.cmdIdx)];
          closeModal();
          if (cmd.action) cmd.action();
          else navigate(cmd.screen, { tab: cmd.tab });
        }));
      };
      const inp = $('#cmdSearchIn', body);
      inp.addEventListener('input', e => renderList(e.target.value));
      renderList('');
      setTimeout(() => inp.focus(), 20);
    });
  }

  function openQuickTool(kind) {
    if (kind === 'calc') {
      openModal('Быстрый калькулятор (без потери черновика)', body => {
        body.innerHTML = `
          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
            <button class="btn btn-xs btn-accent" data-qcalc="decimal_api">Decimal (сервер)</button>
            <button class="btn btn-xs" data-qcalc="oss">Кворум ОСС</button>
            <button class="btn btn-xs" data-qcalc="gkh_peni">Пени ЖКХ</button>
            <button class="btn btn-xs" data-qcalc="dates">Сроки</button>
          </div>
          <div id="qCalcHost"></div>
        `;
        const host = $('#qCalcHost', body);
        renderCalcWidget('decimal_api', host);
        $$('[data-qcalc]', body).forEach(b => b.addEventListener('click', () => {
          $$('[data-qcalc]', body).forEach(x => x.classList.remove('btn-accent'));
          b.classList.add('btn-accent');
          renderCalcWidget(b.dataset.qcalc, host);
        }));
      });
    } else if (kind === 'parser') navigate('parser');
    else if (kind === 'factcheck') navigate('factcheck');
  }

  function openSettingsModal() {
    openModal('Настройки рабочей среды и Собирателя', body => {
      body.innerHTML = `
        <div class="form-grid" style="margin-bottom:14px;">
          <div>
            <label class="field-label">Размер шрифта редактора (${STATE.editorFontSize}px)</label>
            <input type="range" min="12" max="19" step="0.5" value="${STATE.editorFontSize}" id="setFontRange" style="width:100%;" />
          </div>
          <div>
            <label class="field-label">Уровень участия Собирателя</label>
            <select class="select" id="setColLevel">
              <option value="silent" ${STATE.collectorLevel==='silent'?'selected':''}>Тихая фиксация</option>
              <option value="queue" ${STATE.collectorLevel==='queue'?'selected':''}>Вопросы в очереди</option>
              <option value="immediate" ${STATE.collectorLevel==='immediate'?'selected':''}>Предлагать обсуждение сразу</option>
            </select>
          </div>
        </div>
        <details style="border-top:1px solid var(--border);padding-top:12px;">
          <summary style="cursor:pointer;font-size:12.5px;font-weight:500;color:var(--text-secondary);">Диагностические разделы и расширенные модули</summary>
          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:10px;">
            <button class="btn btn-xs" data-open-legacy="btnStage02Hub">Рабочие модули</button>
            <button class="btn btn-xs" data-open-legacy="btnStage03Hub">Мастерская</button>
            <button class="btn btn-xs" data-open-legacy="btnStage04Hub">Шлюз Собирателя</button>
            <button class="btn btn-xs" data-open-legacy="btnStage05Hub">Версии и графы опыта</button>
            <button class="btn btn-xs" data-open-legacy="btnStage06Hub">Внешняя передача</button>
            <button class="btn btn-xs" data-open-legacy="btnStage07Hub">Диагностика прогонов</button>
          </div>
        </details>
      `;
      $('#setFontRange', body).addEventListener('input', e => { STATE.editorFontSize = Number(e.target.value); renderNav(); });
      $('#setColLevel', body).addEventListener('change', e => { STATE.collectorLevel = e.target.value; renderCollectorChat(); });
      $$('[data-open-legacy]', body).forEach(b => b.addEventListener('click', () => {
        closeModal();
        const target = document.getElementById(b.dataset.openLegacy);
        if (target) target.click();
        else if (b.dataset.openLegacy === 'btnStage07Hub' && window.GenesisDemoEngine) window.GenesisDemoEngine.openHub();
      }));
    });
  }

  function openNotificationsModal() {
    const items = STATE.positions.filter(p => p.status === 'pending' || p.status === 'needs_review');
    openModal('Позиции, требующие внимания', body => {
      body.innerHTML = items.length ? items.map(p => `
        <div class="list-item" data-np="${esc(p.position_id)}">
          <div class="list-item-meta"><span class="mono">${esc(p.position_id)}</span> · <span class="status-tag ${statusTagClass(p.status)}">${esc(statusLabelRu(p.status))}</span></div>
          <div class="list-item-title">${esc(p.title)}</div>
        </div>
      `).join('') : '<div class="muted">Нет позиций, требующих внимания.</div>';
      $$('[data-np]', body).forEach(el => el.addEventListener('click', () => { closeModal(); navigate('collector', { tab: 'positions' }); }));
    });
  }

  /* =========================================================================
   * 9. SPOTLIGHT DEMO GUIDE
   * ========================================================================= */
  function startTour(scenarioId = 'overview') {
    stopTourAuto();
    STATE.tourActive = true;
    STATE.tourScenarioId = scenarioId;
    STATE.tourStepIdx = 0;
    $('#tourScenarioSelect').innerHTML = TOUR_SCENARIOS.map(s => `<option value="${esc(s.id)}" ${s.id===scenarioId?'selected':''}>${esc(s.name)}</option>`).join('');
    applyTourStep();
  }
  function stopTourAuto() {
    if (STATE.tourAutoTimer) { clearInterval(STATE.tourAutoTimer); STATE.tourAutoTimer = null; }
    $('#btnTourAuto').textContent = 'Автопоказ';
  }
  function closeTour() {
    stopTourAuto();
    STATE.tourActive = false;
    $('#tourDimmer').classList.add('hidden');
    $('#tourRing').classList.add('hidden');
    $('#tourCard').classList.add('hidden');
  }
  function applyTourStep() {
    const sc = TOUR_SCENARIOS.find(s => s.id === STATE.tourScenarioId) || TOUR_SCENARIOS[0];
    STATE.tourStepIdx = Math.max(0, Math.min(sc.steps.length - 1, STATE.tourStepIdx));
    const step = sc.steps[STATE.tourStepIdx];
    navigate(step.screen, { tab: step.tab });
    setTimeout(() => {
      $('#tourDimmer').classList.remove('hidden');
      $('#tourCard').classList.remove('hidden');
      $('#tourScenarioLabel').textContent = sc.name;
      $('#tourStepMeta').textContent = `Шаг ${STATE.tourStepIdx + 1} из ${sc.steps.length}`;
      $('#tourStepTitle').textContent = step.title;
      $('#tourStepText').textContent = step.text;
      $('#tourProgressBar').style.width = (((STATE.tourStepIdx + 1) / sc.steps.length) * 100) + '%';
      $('#btnTourPrev').disabled = STATE.tourStepIdx === 0;
      $('#btnTourNext').textContent = STATE.tourStepIdx === sc.steps.length - 1 ? 'Завершить' : 'Далее →';

      const target = document.querySelector(step.selector);
      const ring = $('#tourRing');
      const card = $('#tourCard');
      if (target) {
        const r = target.getBoundingClientRect();
        ring.classList.remove('hidden');
        ring.style.left = Math.max(4, r.left - 3) + 'px';
        ring.style.top = Math.max(4, r.top - 3) + 'px';
        ring.style.width = Math.min(window.innerWidth - 8, r.width + 6) + 'px';
        ring.style.height = Math.min(window.innerHeight - 8, r.height + 6) + 'px';
        const cardW = card.offsetWidth || 390;
        const cardH = card.offsetHeight || 320;
        const left = (r.right > window.innerWidth - cardW - 30 && r.bottom > window.innerHeight - cardH - 30) ? 24 : window.innerWidth - cardW - 22;
        card.style.left = Math.max(12, Math.min(window.innerWidth - cardW - 12, left)) + 'px';
        card.style.top = Math.max(54, window.innerHeight - cardH - 18) + 'px';
      } else {
        ring.classList.add('hidden');
        const cardW = card.offsetWidth || 390;
        card.style.left = Math.max(12, window.innerWidth - cardW - 22) + 'px';
        card.style.top = '64px';
      }
    }, 60);
  }

  /* =========================================================================
   * 10. MASTER RENDER & WIRING
   * ========================================================================= */
  function renderScreen() {
    const main = $('#mainArea');
    switch (STATE.screen) {
      case 'consultations': renderConsultations(main); break;
      case 'parser': renderParser(main); break;
      case 'legalbase': renderLegalBase(main); break;
      case 'tools': renderTools(main); break;
      case 'graphs': renderGraphs(main); break;
      case 'news': renderNews(main); break;
      case 'factcheck': renderFactcheck(main); break;
      case 'monitoring': renderMonitoring(main); break;
      case 'materials': renderMaterials(main); break;
      case 'discussions': renderDiscussions(main); break;
      case 'skills': renderSkills(main); break;
      case 'collector': renderCollector(main); break;
      case 'platform': renderPlatform(main); break;
      case 'architecture': renderArchitecture(main); break;
      default: renderConsultations(main);
    }
  }

  function renderAll() {
    renderNav();
    renderScreen();
    renderContextPanel();
    renderCollectorChat();
  }

  // Events
  $('#btnToggleSidebar').addEventListener('click', () => { STATE.sidebarCollapsed = !STATE.sidebarCollapsed; renderNav(); });
  $('#btnBrandHome').addEventListener('click', () => navigate('consultations'));
  $('#btnOpenCmd').addEventListener('click', openCommandPalette);
  $('#btnArchMap').addEventListener('click', () => navigate('architecture', { tab: 'map' }));
  $('#btnStartTour').addEventListener('click', () => startTour('overview'));
  $('#btnNotifications').addEventListener('click', openNotificationsModal);
  $('#btnSettings').addEventListener('click', openSettingsModal);
  $('#btnToggleContext').addEventListener('click', () => { STATE.contextCollapsed = !STATE.contextCollapsed; renderNav(); });
  $('#btnCloseContext').addEventListener('click', () => { STATE.contextCollapsed = true; renderNav(); });
  $('#sidebarProfileSelect').addEventListener('change', e => loadState(e.target.value));

  $$('.nav-item').forEach(b => b.addEventListener('click', () => navigate(b.dataset.screen)));
  $$('[data-quick-tool]').forEach(b => b.addEventListener('click', () => openQuickTool(b.dataset.quickTool)));
  $$('.context-tab').forEach(t => t.addEventListener('click', () => { STATE.contextTab = t.dataset.ctxTab; renderContextPanel(); }));

  $('#collectorFab').addEventListener('click', () => toggleCollectorDrawer());
  $('#btnCollectorClose').addEventListener('click', () => toggleCollectorDrawer(false));
  $('#btnCollectorResize').addEventListener('click', () => { STATE.collectorExpanded = !STATE.collectorExpanded; renderCollectorChat(); });
  $('#btnCollectorCabinet').addEventListener('click', () => { toggleCollectorDrawer(false); navigate('collector', { tab: 'overview' }); });
  $('#btnCollectorPause').addEventListener('click', () => { STATE.collectorPaused = !STATE.collectorPaused; renderCollectorChat(); });
  $('#collectorLevelSelect').addEventListener('change', e => { STATE.collectorLevel = e.target.value; });
  $('#btnCollectorSend').addEventListener('click', sendCollectorMessage);
  $('#collectorInput').addEventListener('keydown', e => { if (e.key === 'Enter') sendCollectorMessage(); });
  $('#btnCollectorVoice').addEventListener('click', () => { $('#collectorInput').value = 'Какие позиции сейчас требуют пересмотра?'; });

  $('#btnModalClose').addEventListener('click', closeModal);
  $('#modalBackdrop').addEventListener('click', e => { if (e.target.id === 'modalBackdrop') closeModal(); });

  $('#btnTourClose').addEventListener('click', closeTour);
  $('#tourScenarioSelect').addEventListener('change', e => startTour(e.target.value));
  $('#btnTourPrev').addEventListener('click', () => { STATE.tourStepIdx--; applyTourStep(); });
  $('#btnTourNext').addEventListener('click', () => {
    const sc = TOUR_SCENARIOS.find(s => s.id === STATE.tourScenarioId) || TOUR_SCENARIOS[0];
    if (STATE.tourStepIdx >= sc.steps.length - 1) closeTour();
    else { STATE.tourStepIdx++; applyTourStep(); }
  });
  $('#btnTourRestart').addEventListener('click', () => { STATE.tourStepIdx = 0; applyTourStep(); });
  $('#btnTourAuto').addEventListener('click', () => {
    if (STATE.tourAutoTimer) { stopTourAuto(); return; }
    $('#btnTourAuto').textContent = 'Пауза';
    STATE.tourAutoTimer = setInterval(() => {
      const sc = TOUR_SCENARIOS.find(s => s.id === STATE.tourScenarioId) || TOUR_SCENARIOS[0];
      if (STATE.tourStepIdx >= sc.steps.length - 1) { stopTourAuto(); return; }
      STATE.tourStepIdx++; applyTourStep();
    }, 4500);
  });

  // Drag resizers for Sidebar & Context panel
  function bindPanelResizer(handleId, cssVar, minW, maxW, isRight) {
    const handle = $('#' + handleId);
    if (!handle) return;
    let dragging = false;
    handle.addEventListener('mousedown', e => {
      e.preventDefault();
      dragging = true;
      handle.classList.add('dragging');
      document.body.style.cursor = 'col-resize';
    });
    document.addEventListener('mousemove', e => {
      if (!dragging) return;
      const w = isRight ? (window.innerWidth - e.clientX) : e.clientX;
      const clamped = Math.max(minW, Math.min(maxW, w));
      document.documentElement.style.setProperty(cssVar, clamped + 'px');
    });
    document.addEventListener('mouseup', () => {
      if (!dragging) return;
      dragging = false;
      handle.classList.remove('dragging');
      document.body.style.cursor = '';
    });
  }
  bindPanelResizer('resizerSidebar', '--sidebar-w', 160, 360, false);
  bindPanelResizer('resizerContext', '--context-w', 220, 480, true);

  document.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openCommandPalette(); }
    else if (e.key === 'Escape') { closeModal(); if (STATE.tourActive) closeTour(); }
  });
  window.addEventListener('resize', () => { if (STATE.tourActive) applyTourStep(); });

  if (window.innerWidth < 1180) STATE.contextCollapsed = true;
  if (window.innerWidth < 900) STATE.sidebarCollapsed = true;

  loadState();
})();
