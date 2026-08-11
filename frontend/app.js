const state = {
  currentRunId: null,
  currentRun: null,
  baseline: null,
  playback: null,
  presentationTimers: []
};

const PLAYBACK_LAYERS = [
  ["zones", "Зоны"],
  ["mainFlow", "Основной поток"],
  ["supportFlow", "Вспомогательный поток"],
  ["exceptionFlow", "Поток исключений"],
  ["wasteFlow", "Поток отходов"],
  ["robotFlow", "Поток роботов"],
  ["manualFlow", "Ручной поток"],
  ["truckFlow", "Поток машин"],
  ["equipment", "Оборудование"],
  ["buffers", "Буферы"],
  ["gates", "Ворота"],
  ["corridors", "Коридоры"],
  ["heatmap", "Карта загрузки"],
  ["timeline", "Хронология"],
  ["labels", "Подписи"]
];

const PLAYBACK_DEFAULT_LAYERS = {
  zones: true,
  mainFlow: true,
  supportFlow: false,
  exceptionFlow: false,
  wasteFlow: false,
  robotFlow: false,
  manualFlow: false,
  truckFlow: true,
  equipment: false,
  buffers: false,
  gates: false,
  corridors: false,
  heatmap: true,
  timeline: true,
  labels: true
};

const PLAYBACK_PRESENTATION_LAYERS = {
  ...PLAYBACK_DEFAULT_LAYERS,
  supportFlow: false,
  exceptionFlow: false,
  wasteFlow: false,
  robotFlow: false,
  manualFlow: false,
  equipment: false,
  buffers: false,
  gates: false,
  corridors: false
};

const PLAYBACK_ZOOM_FACTORS = {
  fit: 0,
  "0.25": 0.25,
  "0.5": 0.5,
  "1": 1,
  "2": 2,
  "4": 4
};

const CONNECTION_KINDS = {
  main: "Основной поток",
  support: "Вспомогательный поток",
  exception: "Поток исключений",
  waste: "Поток отходов",
  robot: "Поток роботов",
  manual: "Ручной поток",
  truck: "Поток машин"
};

const LAYOUT_VIEWPORT = {
  width: 1280,
  height: 720,
  x: 40,
  y: 38,
  innerWidth: 1200,
  innerHeight: 628
};

const STATUS_LABELS = Object.freeze({
  accepted: "Принято",
  blocked: "Заблокировано",
  busy: "Занят",
  completed: "Завершено",
  critical: "Критично",
  excellent: "Отлично",
  failed: "Ошибка",
  idle: "Свободен",
  normal: "Норма",
  ok: "Норма",
  passed: "Пройдено",
  repair: "Ремонт",
  running: "Выполняется",
  not_validated: "Не проверено",
  unavailable: "Недоступно",
  validated: "Проверено",
  verified: "Проверено",
  warning: "Предупреждение"
});

const RUN_TYPE_LABELS = Object.freeze({
  baseline: "Базовый прогон",
  experiment: "Эксперимент",
  optimization: "Оптимизация",
  smoke: "Проверочный прогон",
  sweep: "Параметрический анализ"
});

const SCENARIO_LABELS = Object.freeze({
  baseline: "Базовый сценарий",
  smoke_baseline: "Проверочный базовый сценарий",
  more_sorters: "Больше сортировочных модулей",
  "more sorters": "Больше сортировочных модулей",
  more_operators: "Больше операторов",
  "more operators": "Больше операторов",
  larger_outbound_buffer: "Увеличенный буфер отгрузки",
  "larger outbound buffer": "Увеличенный буфер отгрузки",
  shorter_truck_cycle: "Сокращённый цикл машины",
  "shorter truck cycle": "Сокращённый цикл машины",
  higher_queue_capacity: "Увеличенная ёмкость очередей",
  "higher queue capacity": "Увеличенная ёмкость очередей",
  higher_packing_speed: "Повышенная скорость упаковки",
  "higher packing speed": "Повышенная скорость упаковки",
  higher_closing_speed: "Повышенная скорость закрытия КТЯ",
  "higher closing speed": "Повышенная скорость закрытия КТЯ"
});

const KPI_LABELS = Object.freeze({
  items_per_hour: "Производительность по товарам",
  kty_per_hour: "Производительность по КТЯ",
  pallets_per_hour: "Производительность по палетам",
  trucks_per_hour: "Производительность по машинам",
  cycle_time: "Средняя длительность операции",
  lead_time: "Длительность прогона",
  queue_waiting_time: "Ожидание в очереди",
  resource_waiting_time: "Ожидание ресурса",
  execution_time: "Время выполнения",
  travel_time: "Время перемещения",
  blocking_time: "Время блокировки",
  starvation_time: "Время простоя без работы",
  buffer_occupancy: "Заполнение буферов",
  queue_occupancy: "Заполнение очередей",
  sorter_utilization: "Загрузка сортировочных модулей",
  operator_utilization: "Загрузка операторов",
  robot_utilization: "Загрузка роботов",
  gate_utilization: "Загрузка ворот",
  truck_utilization: "Загрузка машин",
  empty_kty_availability: "Доступность пустых КТЯ",
  new_kty_consumption: "Расход новых КТЯ",
  waste_generation: "Образование отходов КТЯ",
  resource_busy_time: "Время занятости ресурсов",
  resource_idle_time: "Время простоя ресурсов",
  completed_trucks: "Отправленные машины",
  truck_dispatch_events: "Отправки машин",
  truck_capacity_equivalents: "Эквивалент вместимости машин",
  completed_pallets: "Готовые палеты",
  completed_items: "Обработанные товары",
  exception_items_completed: "Товары после обработки исключений",
  completed_kty: "Готовые КТЯ",
  average_kty_fill: "Среднее заполнение КТЯ",
  average_pallet_fill: "Среднее заполнение палет",
  truck_fill_percent: "Заполнение машин",
  warehouse_throughput: "Пропускная способность склада",
  outbound_sla: "Есть завершённая отгрузка"
});

const UNIT_LABELS = Object.freeze({
  "items/hour": "товаров/ч",
  "kty/hour": "КТЯ/ч",
  "pallets/hour": "палет/ч",
  "trucks/hour": "машин/ч",
  hours: "ч",
  entities: "объектов",
  ratio: "доля",
  kty: "КТЯ",
  trucks: "машин",
  events: "событий",
  "truck equivalents": "эквивалентов машины",
  pallets: "палет",
  items: "товаров",
  percent: "%",
  utilization: "доля загрузки",
  occupancy: "заполнение",
  duration: "длительность",
  KTY: "КТЯ",
  KTY_per_hour: "КТЯ/ч",
  items_per_hour: "товаров/ч",
  pallet_per_hour: "палет/ч",
  truck_per_hour: "машин/ч",
  pallet: "палета",
  outbound_pallet: "выходная палета",
  destination_group: "группа направлений",
  gate_staging: "зона накопления у ворот",
  operator_lane: "полоса операторов",
  robot_lane: "полоса роботов",
  service_lane: "сервисная полоса",
  truck_lane: "полоса машин",
  logical_area: "логическая зона",
  ItemBatch: "партия товаров",
  DamagedKTY: "повреждённые КТЯ"
});

const SOURCE_LABELS = Object.freeze({
  warehouse_state: "Состояние склада",
  "metrics.operation_duration": "Метрики длительности операций",
  "runtime.clock": "Виртуальные часы модели",
  "metrics.queue_wait_time": "Метрики ожидания в очереди",
  "metrics.resource_wait_time": "Метрики ожидания ресурсов",
  "metrics.execution_time": "Метрики времени выполнения",
  "metrics.travel_time": "Метрики времени перемещения",
  "metrics.blocking_time": "Метрики времени блокировки",
  "metrics.starvation_time": "Метрики простоя без работы",
  "metrics.processed_items": "События завершения товаров",
  "metrics.processed_kty": "События завершения КТЯ",
  "metrics.processed_pallets": "События формирования палет",
  "metrics.processed_trucks": "События отправки машин",
  "runtime.queues": "Очереди модели",
  resource_statistics: "Статистика ресурсов",
  "warehouse-buffer-empty-kty": "Буфер пустых КТЯ"
});

const EVENT_LABELS = Object.freeze({
  BarcodeRead: "Штрихкод считан",
  InboundBatchArrived: "Входная партия прибыла",
  InboundPalletArrived: "Входная палета прибыла",
  ItemAssigned: "Товару назначено направление",
  ItemsExtracted: "Товары извлечены",
  KTYCompleted: "Обработка КТЯ завершена",
  KTYFilled: "КТЯ заполнен",
  KTYFillTimeout: "Истёк срок заполнения КТЯ",
  KTYOpened: "КТЯ открыт",
  KTYSealed: "КТЯ закрыт",
  NewKTYCreated: "Новый КТЯ сформирован",
  OperationalComplete: "Операция завершена",
  OperationalStart: "Операция начата",
  PalletCreated: "Палета сформирована",
  PalletOpened: "Палета вскрыта",
  ReusableKTYAccepted: "Оборотный КТЯ принят",
  SortingCompleted: "Сортировка завершена",
  TruckAssigned: "Машина назначена",
  TruckDeparted: "Машина отправлена",
  TruckLoaded: "Машина загружена",
  WasteGenerated: "Отходы сформированы",
  WasteRemoved: "Отходы удалены"
});

const OPERATION_LABELS = Object.freeze({
  closing: "Закрытие КТЯ",
  compaction: "Уплотнение",
  extraction: "Извлечение",
  identification: "Идентификация",
  inbound: "Приёмка",
  kty_opening: "Вскрытие КТЯ",
  new_kty_forming: "Формирование нового КТЯ",
  packing: "Упаковка",
  pallet_opening: "Вскрытие палет",
  palletization: "Палетирование",
  reusable_kty_validation: "Проверка оборотного КТЯ",
  repair: "Ремонт",
  sorting: "Сортировка",
  truck_loading: "Погрузка машины",
  waste_removal: "Удаление отходов"
});

const PHASE_LABELS = Object.freeze({
  execution_finished: "Выполнение завершено",
  execution_started: "Выполнение начато",
  operation_completed: "Операция завершена",
  queue_enter: "Вход в очередь",
  queue_exit: "Выход из очереди",
  resource_released: "Ресурс освобождён",
  resource_reserved: "Ресурс зарезервирован",
  travel_finished: "Перемещение завершено",
  travel_started: "Перемещение начато",
  waiting_resource: "Ожидание ресурса"
});

const HEATMAP_LABELS = Object.freeze({
  queue: "Загрузка очередей",
  buffer: "Заполнение буферов",
  sorter: "Загрузка сортировочных модулей",
  operator: "Загрузка операторов",
  robot: "Загрузка роботов",
  gate: "Загрузка ворот",
  travel: "Длительность перемещений",
  destination: "Нагрузка по направлениям"
});

const PARAMETER_LABELS = Object.freeze({
  destination_count: "Число направлений",
  item_max_weight_kg: "Максимальная масса товара, кг",
  items_per_hour: "Производительность, товаров/ч",
  items_per_kty: "Товаров в КТЯ",
  kty_damage_ratio: "Доля повреждённых КТЯ",
  kty_height_mm: "Высота КТЯ, мм",
  kty_length_mm: "Длина КТЯ, мм",
  kty_max_weight_kg: "Максимальная масса КТЯ, кг",
  kty_pallets_per_truck: "Палет с КТЯ в машине",
  kty_per_hour: "Производительность, КТЯ/ч",
  kty_per_pallet: "КТЯ на палете",
  kty_reuse_ratio: "Доля оборотных КТЯ",
  kty_width_mm: "Ширина КТЯ, мм",
  outbound_capacity_items_per_hour: "Пропускная способность отгрузки, товаров/ч",
  outbound_gate_count: "Число выходных ворот",
  pallets_per_hour: "Производительность, палет/ч",
  truck_cycle_hours: "Цикл машины, ч"
});

const ZONE_NAME_LABELS = Object.freeze({
  "Closing Line A": "Линия закрытия КТЯ А",
  "Closing Line B": "Линия закрытия КТЯ Б",
  "Cold Output Cluster": "Кластер холодных направлений",
  "Empty KTY Buffer": "Буфер пустых КТЯ",
  "Exception Area": "Зона исключений",
  "Expansion Reserve": "Резерв расширения",
  Extraction: "Извлечение",
  "Gate Group 1": "Группа ворот 1",
  "Gate Group 2": "Группа ворот 2",
  "Gate Group 3": "Группа ворот 3",
  "Gate Group 4": "Группа ворот 4",
  "Hot Output Cluster A": "Кластер горячих направлений А",
  "Hot Output Cluster B": "Кластер горячих направлений Б",
  Identification: "Идентификация",
  "Inbound Buffer": "Входной буфер",
  "Induction Bank 1": "Банк подачи 1",
  "Induction Bank 2": "Банк подачи 2",
  "KTY Opening": "Вскрытие КТЯ",
  "Maintenance Radials": "Радиальные проходы обслуживания",
  "Maintenance Ring": "Контур обслуживания",
  "Manual Corridor": "Коридор персонала",
  "New KTY Former": "Формирователь новых КТЯ",
  "Outbound Buffer Fan": "Распределительный буфер отгрузки",
  "Packing Cluster A": "Кластер упаковки А",
  "Packing Cluster B": "Кластер упаковки Б",
  "Pallet Opening": "Вскрытие палет",
  Palletization: "Палетирование",
  "Reserve Induction": "Резерв подачи",
  "Robot Corridor": "Коридор роботов",
  "Sorter Cluster": "Кластер сортировочных модулей",
  "Truck Corridor": "Коридор машин",
  "Truck Loading": "Погрузка машин",
  "Waste Buffer": "Буфер отходов"
});

const ROLE_LABELS = Object.freeze({
  "Barcode identification and exception pull-off before induction.": "Считывание штрихкода и отвод исключений до подачи в сортировочный модуль.",
  "Barcode, nonsort and manual exception pull-off with protected return.": "Отвод ошибок штрихкода, несортируемых товаров и ручных исключений с защищённым возвратом.",
  "Central modular sorter core for high-rate destination assignment.": "Центральный модульный узел высокопроизводительного распределения по направлениям.",
  "Central supply of reusable and new KTY for packing clusters.": "Централизованная подача оборотных и новых КТЯ в кластеры упаковки.",
  "Cold destination consolidation with controlled partial-fill policy.": "Консолидация холодных направлений с управляемым неполным заполнением.",
  "Convert KTY contents into ItemBatch without item-level expansion.": "Преобразование содержимого КТЯ в партию товаров без создания отдельных сущностей товаров.",
  "Dock loading and truck departure interface.": "Зона погрузки и отправки машин.",
  "Fill KTY for hot output group A and nearby route groups.": "Заполнение КТЯ для горячей группы А и близких маршрутных групп.",
  "Fill KTY for hot output group B and cold consolidation.": "Заполнение КТЯ для горячей группы Б и холодной консолидации.",
  "Form new replacement KTY for the 20% new/damaged flow.": "Формирование новых КТЯ для 20-процентного потока замены повреждённой тары.",
  "Future induction capacity, bypass or degraded-mode induction.": "Резерв подачи для расширения, обходного маршрута или работы при отказе.",
  "Gate staging group for gates 13-18.": "Зона накопления для ворот 13–18.",
  "Gate staging group for gates 1-6.": "Зона накопления для ворот 1–6.",
  "Gate staging group for gates 19-24.": "Зона накопления для ворот 19–24.",
  "Gate staging group for gates 7-12.": "Зона накопления для ворот 7–12.",
  "Group sealed KTY into outbound pallets by route, wave and gate group.": "Формирование выходных палет из закрытых КТЯ по маршруту, волне и группе ворот.",
  "High-volume output group for hot destinations.": "Высокопроизводительная выходная группа горячих направлений.",
  "Hold damaged KTY and waste outside the main sorter flow.": "Накопление повреждённых КТЯ и отходов вне основного потока сортировочных модулей.",
  "Modeled system boundary after inbound unloading.": "Моделируемая граница системы после входной разгрузки.",
  "Open KTY, separate reusable/damaged boxes and release contents.": "Вскрытие КТЯ, разделение оборотной и повреждённой тары, передача содержимого.",
  "Outer support loop for AMR/robot support movement.": "Внешний вспомогательный контур перемещения AMR и роботов.",
  "Perimeter/ring maintenance access to critical equipment.": "Кольцевой сервисный доступ к критическому оборудованию.",
  "Primary induction bank feeding the sorter cluster.": "Основной банк подачи в кластер сортировочных модулей.",
  "Protected operator access for opening, exception, packing and closing.": "Защищённый доступ операторов к вскрытию КТЯ, обработке исключений, упаковке и закрытию КТЯ.",
  "Protected truck-side corridor outside manual and robot paths.": "Защищённый коридор машин вне путей операторов и роботов.",
  "Radial access from maintenance ring to sorter, induction and output modules.": "Радиальный доступ от контура обслуживания к сортировочным модулям, модулям подачи и выходным модулям.",
  "Reserved logical space for future induction, output, packing and staging modules.": "Логический резерв для будущих модулей подачи, выхода, упаковки и накопления.",
  "Route-grouped buffer fan feeding 24 gate staging lanes.": "Распределительный буфер по маршрутным группам для 24 полос накопления у ворот.",
  "Seal full KTY from Packing Cluster A.": "Закрытие заполненных КТЯ из кластера упаковки А.",
  "Seal full KTY from Packing Cluster B.": "Закрытие заполненных КТЯ из кластера упаковки Б.",
  "Second high-volume output group for hot destinations.": "Вторая высокопроизводительная выходная группа горячих направлений.",
  "Second induction bank feeding the sorter cluster.": "Второй банк подачи в кластер сортировочных модулей.",
  "Unwrap inbound pallets and release KTY.": "Снятие упаковки с входных палет и передача КТЯ."
});

const SCHEMA_VALUE_LABELS = Object.freeze({
  "Variant E - Hybrid Sorter Cluster": "Вариант E — гибридный кластер сортировочных модулей",
  zone: "Зона",
  connection: "Связь",
  equipment: "Оборудование",
  buffer: "Буфер",
  gate: "Ворота",
  corridor: "Коридор",
  outbound_gate: "Выходные ворота",
  truck: "Машина",
  operator: "Оператор",
  event: "Событие",
  operation: "Операция",
  closing_line: "Линия закрытия",
  cold_output_cluster: "Кластер холодных направлений",
  exception_area: "Зона исключений",
  expansion_reserve: "Резерв расширения",
  extraction: "Извлечение",
  hot_output_cluster: "Кластер горячих направлений",
  identification: "Идентификация",
  induction_bank: "Банк подачи",
  kty_opening: "Вскрытие КТЯ",
  maintenance_radials: "Радиальные проходы обслуживания",
  maintenance_ring: "Контур обслуживания",
  new_kty_former: "Формирователь новых КТЯ",
  outbound_buffer_fan: "Распределительный буфер отгрузки",
  packing_cluster: "Кластер упаковки",
  pallet_opening: "Вскрытие палет",
  palletization: "Палетирование",
  sorter_cluster: "Кластер сортировочных модулей",
  truck_loading: "Погрузка машин",
  outbound_truck_cycle: "Цикл машин на отгрузке",
  amr_forklift_manual: "AMR, погрузчик и ручное перемещение",
  chute_conveyor_manual_support: "Желоб, конвейер и ручная поддержка",
  conveyor_amr_manual: "Конвейер, AMR и ручное перемещение",
  conveyor_forklift_amr: "Конвейер, погрузчик и AMR",
  conveyor_forklift_manual_pallet_mover: "Конвейер, погрузчик и ручное перемещение палет",
  conveyor_induction_module: "Конвейерный модуль подачи",
  conveyor_manual: "Конвейер и ручное перемещение",
  conveyor_manual_induction_feed: "Конвейерная и ручная подача",
  conveyor_manual_kty_handling: "Конвейерная и ручная обработка КТЯ",
  conveyor_manual_pallet_build_feed: "Конвейерная и ручная подача на формирование палет",
  dock_loading: "Погрузка в зоне отгрузки",
  forklift_conveyor_pallet_mover: "Погрузчик, конвейер и перемещение палет",
  manual_amr_exception_lane: "Ручная полоса исключений с AMR",
  manual_conveyor_cell_transfer: "Ручная и конвейерная передача между ячейками",
  sorter_discharge: "Выход сортировочного модуля",
  sorter_induction: "Подача в сортировочный модуль",
  main_item_batch_flow: "Основной поток партий товаров",
  main_kty_and_reuse_flow: "Основной поток КТЯ и возврата",
  main_kty_flow: "Основной поток КТЯ",
  main_kty_pallet_flow: "Основной поток палет с КТЯ",
  main_sortable_and_exception_split: "Разделение сортируемого потока и исключений",
  main_sortable_flow: "Основной сортируемый поток",
  cold_destination_flow: "Поток холодных направлений",
  hot_destination_flow: "Поток горячих направлений",
  cold_packing_flow: "Холодный поток упаковки",
  hot_packing_flow: "Горячий поток упаковки",
  hot_cold_packing_flow: "Горячий и холодный поток упаковки",
  critical_outbound_flow: "Критический поток отгрузки",
  damaged_kty_waste: "Поток повреждённых КТЯ и отходов",
  empty_kty_supply: "Подача пустых КТЯ",
  empty_kty_support_flow: "Вспомогательный поток пустых КТЯ",
  exception_flow: "Поток исключений",
  full_kty_flow: "Поток заполненных КТЯ",
  future_capacity: "Резерв мощности",
  gate_staging_flow: "Поток накопления у ворот",
  maintenance_support_flow: "Сервисный поток обслуживания",
  manual_support_flow: "Вспомогательный ручной поток",
  new_kty_supply: "Подача новых КТЯ",
  new_kty_support_flow: "Вспомогательный поток новых КТЯ",
  outbound_pallet_flow: "Поток выходных палет",
  resilience_flow: "Резервный поток",
  reusable_kty_return: "Возврат оборотных КТЯ",
  sealed_kty_flow: "Поток закрытых КТЯ",
  support_transport_flow: "Вспомогательный транспортный поток",
  truck_loading_flow: "Поток погрузки машин",
  truck_support_flow: "Вспомогательный поток машин",
  waste_exception_flow: "Поток отходов и исключений",
  barcode_scanners: "Сканеры штрихкодов",
  box_closers: "Установки закрытия КТЯ",
  box_formers: "Формирователи КТЯ",
  box_openers: "Установки вскрытия КТЯ",
  conveyors: "Конвейеры",
  empty_kty_conveyor: "Конвейер пустых КТЯ",
  exception_stations: "Посты обработки исключений",
  extraction_cells: "Ячейки извлечения",
  gate_group: "Группа ворот",
  induction_modules: "Модули подачи",
  maintenance_access: "Сервисный доступ",
  operators: "Операторы",
  output_modules: "Выходные модули",
  packing_islands: "Острова упаковки",
  packing_operators: "Операторы упаковки",
  pallet_opening_stations: "Посты вскрытия палет",
  palletizers: "Палетизаторы",
  reserve_induction: "Резерв подачи",
  robots: "Роботы",
  sorter_modules: "Сортировочные модули",
  truck_loading_lanes: "Полосы погрузки машин",
  waste_removal: "Удаление отходов",
  empty_kty_buffer: "Буфер пустых КТЯ",
  exception_buffer: "Буфер исключений",
  full_kty_buffer: "Буфер заполненных КТЯ",
  gate_buffer: "Буфер ворот",
  inbound_buffer: "Входной буфер",
  new_kty_buffer: "Буфер новых КТЯ",
  opening_buffer: "Буфер открытия",
  outbound_buffer: "Буфер отгрузки",
  packing_buffer: "Буфер упаковки",
  palletization_buffer: "Буфер палетирования",
  sorter_input_buffer: "Входной буфер сортировочного модуля",
  sorter_output_buffer: "Выходной буфер сортировочного модуля",
  waste_buffer: "Буфер отходов",
  emergency_corridor: "Эвакуационный коридор",
  maintenance_corridor: "Сервисный коридор",
  manual_corridor: "Коридор ручного перемещения",
  robot_corridor: "Коридор роботов",
  truck_corridor: "Коридор машин",
  code_defined: "Задано в модели",
  site_plan_defined: "Задано планом площадки",
  two_way: "Двустороннее движение",
  two_way_controlled: "Управляемое двустороннее движение",
  controlled_access: "Контролируемый доступ",
  must_remain_clear: "Должен оставаться свободным",
  protected_crossing_only: "Только защищённое пересечение",
  separate_from_manual_and_robot: "Отдельно от путей операторов и роботов",
  separate_from_truck_and_robot_high_flow: "Отдельно от машин и интенсивного потока роботов"
});

const IDENTIFIER_TOKEN_LABELS = Object.freeze({
  access: "доступ",
  adjacent: "смежно",
  amr: "AMR",
  and: "и",
  at: "по",
  barcode: "штрихкод",
  bank: "банк",
  balanced: "равномерное",
  box: "КТЯ",
  buffer: "буфер",
  capacity: "ёмкость",
  closer: "закрытие",
  cluster: "кластер",
  cold: "холодные",
  closing: "закрытие",
  config: "конфигурация",
  conveyor: "конвейер",
  critical: "критическое",
  cycle: "цикл",
  damaged: "повреждённые",
  by: "по",
  demand: "потребность",
  destination: "направление",
  destinations: "направлений",
  dock: "док",
  each: "на каждые",
  empty: "пустые",
  equipment: "оборудование",
  example: "пример",
  exception: "исключения",
  expandable: "расширяемые",
  extraction: "извлечение",
  finite: "ограниченная",
  flow: "поток",
  forklift: "погрузчик",
  formula: "формула",
  former: "формирователь",
  from: "от",
  full: "заполненные",
  future: "будущее",
  fan: "распределение",
  gate: "ворота",
  gates: "ворот",
  grouping: "группировка",
  handling: "обработка",
  high: "высокая",
  hot: "горячие",
  hour: "ч",
  identification: "идентификация",
  induction: "подача",
  input: "входной",
  islands: "острова",
  item: "товар",
  items: "товаров",
  kty: "КТЯ",
  lane: "полоса",
  lanes: "полосы",
  line: "линия",
  loading: "погрузка",
  logical: "логические",
  loop: "контур",
  main: "основной",
  maintenance: "обслуживание",
  manual: "ручной",
  match: "соответствие",
  module: "модуль",
  modules: "модули",
  mover: "перемещение",
  new: "новые",
  of: "из",
  opening: "открытие",
  operator: "оператор",
  operators: "операторы",
  outbound: "отгрузка",
  output: "выходной",
  outputs: "выходные",
  packing: "упаковка",
  pallet: "палета",
  pallets: "палет",
  palletization: "палетирование",
  per: "на",
  policy: "правило",
  positions: "позиции",
  protected: "защищённый",
  probability: "вероятность",
  queue: "очередь",
  recovery: "восстановление",
  recommended: "рекомендуемые",
  repair: "ремонт",
  reserve: "резерв",
  reusable: "оборотные",
  robot: "робот",
  route: "маршрут",
  scenario: "сценарий",
  scanner: "сканер",
  sealed: "закрытые",
  segment: "сегмент",
  selected: "выбрано",
  share: "доля",
  shared: "общие",
  site: "площадка",
  sorter: "сортировочный модуль",
  sorting: "сортировка",
  staging: "накопление",
  station: "пост",
  stations: "посты",
  support: "вспомогательный",
  supply: "подача",
  total: "всего",
  transfer: "передача",
  truck: "машина",
  trucks: "машин",
  runtime: "исполняемая модель",
  context: "контекст",
  to: "к",
  only: "только",
  perimeter: "периметр",
  core: "ядро",
  waste: "отходы",
  yard: "двор"
});

function localizeStatus(value) {
  const key = String(value ?? "").toLowerCase();
  return STATUS_LABELS[key] || String(value ?? "-");
}

function localizeRunType(value) {
  return RUN_TYPE_LABELS[String(value ?? "").toLowerCase()] || localizeIdentifier(value);
}

function localizeScenario(value) {
  const key = String(value ?? "").toLowerCase().replace(/[- ]+/g, "_");
  return SCENARIO_LABELS[key] || localizeIdentifier(value);
}

function localizeKpi(value) {
  return KPI_LABELS[String(value ?? "")] || localizeIdentifier(value);
}

function localizeUnit(value) {
  return UNIT_LABELS[String(value ?? "")] || localizeIdentifier(value);
}

function localizeSource(value) {
  return SOURCE_LABELS[String(value ?? "")] || localizeIdentifier(value);
}

function localizeEventType(value) {
  return EVENT_LABELS[String(value ?? "")] || localizeIdentifier(value);
}

function localizeOperation(value) {
  return OPERATION_LABELS[String(value ?? "")] || localizeIdentifier(value);
}

function localizePhase(value) {
  return PHASE_LABELS[String(value ?? "")] || localizeStatus(value);
}

function localizeHeatmap(value) {
  return HEATMAP_LABELS[String(value ?? "").toLowerCase()] || localizeIdentifier(value);
}

function localizeSchemaValue(value) {
  const text = String(value ?? "");
  return ZONE_NAME_LABELS[text] || ROLE_LABELS[text] || SCHEMA_VALUE_LABELS[text] || localizeIdentifier(text);
}

function localizeEntityLabel(value) {
  const text = String(value ?? "");
  let match = text.match(/^operation-queue-(.+)$/);
  if (match) return `Очередь: ${localizeOperation(match[1].replace(/-/g, "_"))}`;
  match = text.match(/^warehouse-buffer-(.+)$/);
  if (match) return `Буфер: ${localizeSchemaValue(`${match[1].replace(/-/g, "_")}_buffer`)}`;
  match = text.match(/^sorter-(.+)$/);
  if (match) return `Сортировочный модуль ${match[1]}`;
  match = text.match(/^operator-(.+)$/);
  if (match) return `Оператор ${match[1]}`;
  match = text.match(/^robot-(.+)$/);
  if (match) return `Робот ${match[1]}`;
  match = text.match(/^gate-(.+)$/);
  if (match) return `Ворота ${match[1]}`;
  match = text.match(/^destination-(.+)$/);
  if (match) return `Направление ${match[1]}`;
  return OPERATION_LABELS[text] || localizeIdentifier(text);
}

function localizeIdentifier(value) {
  const text = String(value ?? "");
  if (!text) return "-";
  const exact = SCHEMA_VALUE_LABELS[text] || KPI_LABELS[text] || PARAMETER_LABELS[text]
    || OPERATION_LABELS[text] || PHASE_LABELS[text] || HEATMAP_LABELS[text];
  if (exact) return exact;
  return text
    .replace(/([a-zа-я])([A-ZА-Я])/g, "$1 $2")
    .split(/[_-]+/)
    .filter(Boolean)
    .map((token) => IDENTIFIER_TOKEN_LABELS[token.toLowerCase()] || token)
    .join(" ");
}

function localizeCapacityReference(value) {
  let text = String(value ?? "-");
  const exact = {
    selected_18_modules_at_10000_items_per_hour_example: "выбрано 18 модулей по 10 000 товаров/ч (пример)",
    selected_18_runtime_modules: "18 модулей в исполняемой конфигурации",
    selected_6_of_12_runtime_closers: "6 из 12 установок закрытия КТЯ в исполняемой конфигурации",
    selected_139_shared_runtime_operators: "139 общих операторских позиций в исполняемой конфигурации",
    selected_15_runtime_openers: "15 установок вскрытия КТЯ в исполняемой конфигурации",
    selected_6_runtime_formers: "6 формирователей КТЯ в исполняемой конфигурации",
    selected_6_runtime_waste_positions: "6 позиций удаления отходов в исполняемой конфигурации",
    recommended_12_modules_at_10000_items_per_hour_example: "рекомендуется 12 модулей по 10 000 товаров/ч (пример)",
    hot_destinations_40_of_80: "40 из 80 горячих направлений",
    box_closing_capacity_a: "пропускная способность линии закрытия А",
    box_closing_capacity_b: "пропускная способность линии закрытия Б",
    "24_gates_2_hour_cycle_12_trucks_per_hour": "24 ворот · цикл 2 ч · 12 машин/ч"
  }[text];
  if (exact) return exact;
  text = text
    .replace(/(\d+(?:\.\d+)?)_items_per_hour/gi, (_, number) => `${format(Number(number))} товаров/ч`)
    .replace(/(\d+(?:\.\d+)?)_KTY_per_hour/gi, (_, number) => `${format(Number(number))} КТЯ/ч`)
    .replace(/(\d+(?:\.\d+)?)_pallets_per_hour/gi, (_, number) => `${format(Number(number))} палет/ч`)
    .replace(/(\d+(?:\.\d+)?)_trucks_per_hour/gi, (_, number) => `${format(Number(number))} машин/ч`)
    .replace(/(\d+(?:\.\d+)?)_truck_per_hour/gi, (_, number) => `${format(Number(number))} машины/ч`);
  return localizeIdentifier(text);
}

function localizeMatrixReference(value, kind) {
  const text = String(value ?? "-");
  let match = text.match(/^TRAVEL_MATRIX_FINAL:([A-Z0-9]+)->([A-Z0-9]+)$/i);
  if (match) return `основная матрица перемещений: ${match[1]} → ${match[2]}`;
  match = text.match(/^RELATIONSHIP_MATRIX:([A-Z0-9]+)-([A-Z0-9]+)=([A-Z0-9]+)$/i);
  if (match) return `матрица смежности: ${match[1]}—${match[2]} = ${match[3]}`;
  return `${kind === "travel" ? "матрица перемещений" : "матрица связей"}: ${localizeIdentifier(text)}`;
}

function localizeRecommendationType(value) {
  return ({
    increase_gate_count: "Увеличить пропускную способность ворот",
    increase_truck_frequency: "Повысить частоту подачи машин",
    increase_operator_count: "Увеличить число операторов"
  })[String(value ?? "")] || localizeIdentifier(value);
}

function localizeRecommendationAction(value) {
  const text = String(value ?? "");
  let match = text.match(/^Increase available outbound gate capacity for (.+)\.$/);
  if (match) return `Увеличить доступную пропускную способность выходных ворот № ${match[1].replace(/^gate-/, "")}.`;
  match = text.match(/^Increase available operator capacity around (.+)\.$/);
  if (match) return `Увеличить доступную численность операторов в зоне оператора № ${match[1].replace(/^operator-/, "")}.`;
  if (text === "Reduce truck cycle, add truck waves, or improve loading regularity.") {
    return "Сократить цикл машины, добавить окна отгрузки или выровнять ритм погрузки.";
  }
  return localizeFreeText(text);
}

function localizeRecommendationBenefit(value) {
  const text = String(value ?? "");
  if (text === "Engineering hypothesis: relieve the supporting constraint, then measure the KPI delta in a controlled experiment.") {
    return "Инженерная гипотеза: устранить ограничение и измерить изменение KPI в контролируемом эксперименте.";
  }
  return localizeFreeText(text);
}

function localizeEvidenceType(value) {
  if (value === "heuristic_impact_proxy_not_measured_gain") {
    return "Эвристическая оценка влияния, не измеренный прирост";
  }
  if (!value) return "Не указано";
  return localizeIdentifier(value);
}

function localizeBottleneckExplanation(value) {
  const text = String(value ?? "");
  let match = text.match(/^(.+) utilization or state limits downstream throughput; impact score ([\d.]+)\.$/);
  if (match) return `Загрузка или состояние ${match[1]} ограничивает дальнейшую пропускную способность; оценка влияния ${match[2]}.`;
  match = text.match(/^Outbound truck cycle constrains shipped flow; impact score ([\d.]+)\.$/);
  if (match) return `Цикл машин ограничивает отгружаемый поток; оценка влияния ${match[1]}.`;
  return localizeFreeText(text);
}

function localizeFreeText(value) {
  const text = String(value ?? "");
  const exact = {
    accepted: "Принято",
    normal: "Норма",
    "not specified": "Не указано",
    "future expansion supported": "Предусмотрено расширение",
    "fixed facility boundary": "Фиксированная граница объекта",
    "active bottleneck contribution": "Вклад в текущее узкое место",
    "finite queue capacity": "Ограниченная ёмкость очереди",
    "Execution report analytics differ from result analytics.": "Аналитика в отчёте выполнения отличается от аналитики результата.",
    "Optimization result has no candidate evidence.": "В результате оптимизации отсутствуют доказательства по вариантам.",
    "Configuration, simulation, analytics, experiment and optimization views are consistent.": "Конфигурация, моделирование, аналитика, эксперимент и оптимизация согласованы.",
    "Simulation result is not completed.": "Моделирование не завершено.",
    "Simulation validation status did not pass.": "Результат проверки моделирования отрицательный.",
    "Execution report is not completed.": "Отчёт выполнения не завершён.",
    "Timeline contains no events.": "Хронология не содержит событий.",
    "KPI cannot be negative.": "KPI не может быть отрицательным.",
    "Simulation completion, timeline, conservation counters and KPI sign checks passed.": "Проверены завершение моделирования, хронология, балансовые счётчики и знаки KPI.",
    "Configuration snapshot is missing.": "Отсутствует снимок конфигурации.",
    "Analytics KPI payload is missing.": "Отсутствуют данные аналитических KPI.",
    "Execution report is missing.": "Отсутствует отчёт выполнения.",
    "Timeline summary is missing or empty.": "Сводка хронологии отсутствует или пуста.",
    "Configuration, timeline, analytics and execution report are present.": "Конфигурация, хронология, аналитика и отчёт выполнения присутствуют.",
    "KTY reuse and damage ratios must sum to 1.": "Сумма долей оборотных и повреждённых КТЯ должна быть равна 1.",
    "Outbound theoretical capacity is below target item flow.": "Теоретическая пропускная способность отгрузки ниже целевого потока товаров.",
    "P2 flow-balance, KTY, pallet and outbound equations are internally consistent.": "Баланс потоков P2 и расчёты КТЯ, палет и отгрузки внутренне согласованы."
  }[text];
  if (exact) return exact;
  let match = text.match(/^(.+) differs across layers\.$/);
  if (match) return `Параметр «${PARAMETER_LABELS[match[1]] || localizeIdentifier(match[1])}» различается между слоями.`;
  match = text.match(/^(.+) cannot be negative\.$/);
  if (match) return `Показатель «${localizeIdentifier(match[1])}» не может быть отрицательным.`;
  match = text.match(/^Analytical equation mismatch: expected (.+), actual (.+)\.$/);
  if (match) return `Расхождение аналитического расчёта: ожидается ${match[1]}, получено ${match[2]}.`;
  return localizeIdentifier(text);
}

function formatDateTime(value) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return new Intl.DateTimeFormat("ru-RU", {
    dateStyle: "short",
    timeStyle: "medium",
    timeZone: "Europe/Moscow"
  }).format(date);
}

function friendlyErrorMessage() {
  return "Не удалось выполнить операцию. Проверьте параметры и состояние сервиса.";
}

const api = {
  async get(path) {
    const response = await fetch(path);
    return parseResponse(response);
  },
  async post(path, payload) {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    return parseResponse(response);
  }
};

async function parseResponse(response) {
  if (!response.ok) {
    let detail = {};
    try {
      detail = await response.json();
    } catch (_) {
      detail = { detail: response.statusText };
    }
    throw new Error(JSON.stringify(detail));
  }
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("text/csv")) {
    return response.text();
  }
  return response.json();
}

function $(id) {
  return document.getElementById(id);
}

function numberValue(id) {
  return Number($(id).value);
}

function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.add("visible");
  window.setTimeout(() => toast.classList.remove("visible"), 3200);
}

function setBusy(button, busy) {
  button.disabled = busy;
}

async function withBusy(button, action) {
  setBusy(button, true);
  try {
    await action();
  } catch (error) {
    console.error(error);
    showToast(friendlyErrorMessage(error));
  } finally {
    setBusy(button, false);
  }
}

function switchSection(sectionId) {
  document.querySelectorAll(".nav-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.section === sectionId);
  });
  document.querySelectorAll(".page-section").forEach((section) => {
    section.classList.toggle("active", section.id === sectionId);
  });
}

async function initialize() {
  document.querySelectorAll(".nav-button").forEach((button) => {
    button.addEventListener("click", () => switchSection(button.dataset.section));
  });
  state.playback = new PlaybackRuntime();
  bindButtons();
  await state.playback.loadLayoutSchema();
  await loadHealth();
  await loadBaseline();
  renderEmptyState();
}

function bindButtons() {
  $("demoModeButton").addEventListener("click", () => withBusy($("demoModeButton"), runDemoMode));
  $("presentationModeButton").addEventListener("click", () => withBusy($("presentationModeButton"), runPresentationMode));
  $("refreshButton").addEventListener("click", () => withBusy($("refreshButton"), refreshCurrentRun));
  $("runSmokeButton").addEventListener("click", () => withBusy($("runSmokeButton"), runSmoke));
  $("runBaselineButton").addEventListener("click", () => withBusy($("runBaselineButton"), runBaseline));
  $("runExperimentButton").addEventListener("click", () => withBusy($("runExperimentButton"), runExperiment));
  $("runSweepButton").addEventListener("click", () => withBusy($("runSweepButton"), runSweep));
  $("runOptimizationButton").addEventListener("click", () => withBusy($("runOptimizationButton"), runOptimization));
  $("applyTimelineFilter").addEventListener("click", renderTimeline);
  $("loadJsonExportButton").addEventListener("click", () => withBusy($("loadJsonExportButton"), loadJsonExport));
  $("loadCsvExportButton").addEventListener("click", () => withBusy($("loadCsvExportButton"), loadCsvExport));
  bindPlaybackButtons();
}

function bindPlaybackButtons() {
  $("playbackPlay").addEventListener("click", () => state.playback.play());
  $("playbackPause").addEventListener("click", () => state.playback.pause());
  $("playbackReset").addEventListener("click", () => state.playback.reset());
  $("playbackStep").addEventListener("click", () => state.playback.step());
  $("playbackBeginning").addEventListener("click", () => state.playback.jumpToBeginning());
  $("playbackEnd").addEventListener("click", () => state.playback.jumpToEnd());
  $("playbackSlider").addEventListener("input", (event) => state.playback.scrub(Number(event.target.value)));
  $("playbackSpeed").addEventListener("change", (event) => state.playback.setSpeed(Number(event.target.value)));
  $("playbackFilter").addEventListener("change", (event) => state.playback.setFilter(event.target.value));
  $("playbackHeatmap").addEventListener("change", (event) => state.playback.setHeatmap(event.target.value));
  $("playbackZoom").addEventListener("change", (event) => state.playback.setZoom(event.target.value));
  $("playbackViewport").addEventListener("scroll", () => state.playback.updateViewportFromElement($("playbackViewport")));
  $("playbackLayerControls").addEventListener("change", (event) => {
    if (event.target.matches("[data-layer]")) {
      state.playback.setLayer(event.target.dataset.layer, event.target.checked);
    }
  });
  $("playbackLegend").addEventListener("click", (event) => {
    const button = event.target.closest("[data-legend-layer]");
    if (button) {
      state.playback.toggleLayer(button.dataset.legendLayer);
    }
  });
}

async function loadHealth() {
  const health = await api.get("/health");
  $("healthBadge").textContent = health.status === "ok" ? "готово" : "недоступно";
}

async function loadBaseline() {
  state.baseline = await api.get("/api/config/baseline");
  renderBaseline();
}

function renderBaseline() {
  const values = [
    ["Товаров/ч", state.baseline.items_per_hour],
    ["КТЯ/ч", state.baseline.kty_per_hour],
    ["Палет/ч", state.baseline.pallets_per_hour],
    ["Направления", state.baseline.destination_count],
    ["Выходные ворота", state.baseline.outbound_gate_count],
    ["Цикл машины, ч", state.baseline.truck_cycle_hours]
  ];
  $("baselineCards").innerHTML = values.map(([label, value]) => metricCard(label, format(value))).join("");
  renderKeyValueTable("modelStatusTable", {
    "Состояние цифрового двойника": "Исполняемая модель с маршрутизацией по направлениям и визуализацией из схемы",
    "Расчётная производительность": "100 000 товаров/ч",
    "Логика отгрузки": "24 ворот, 16 палет с КТЯ на машину, цикл 2 ч",
    "Маршрутизация товаров": "Смешанные входные партии; выходные КТЯ накапливаются отдельно по направлениям",
    "Закрытие КТЯ": "При полном заполнении, по тайм-ауту 0,5 ч или детерминированно в конце прогона",
    "Демонстрационный сценарий": "Сокращённая проверочная нагрузка; официальная конфигурация не изменяется",
    "Логика машин": "20 КТЯ на палете, 16 палет с КТЯ на машину, неполная последняя загрузка отмечается отдельно",
    "Доказательство планировки": "План 160 × 130 м с размерами; расчётная площадь 20 800 м² соответствует официальному ориентиру",
    "Логика интерфейса": "Только чтение схемы и хронологии"
  });
}

function renderEmptyState() {
  renderCurrentRun();
  renderPlayback();
  renderTable("analyticsTable", ["KPI", "Значение", "Единица", "Источник"], []);
  renderTable("bottleneckTable", ["Приоритет", "Источник", "Влияние", "Доверие", "Затронутые KPI"], []);
  renderTable("recommendationTable", ["Тип", "Действие", "Ожидаемый эффект", "Оценка влияния", "Доверие", "Основание"], []);
  renderTable("timelineTable", ["Время", "Событие", "Объект", "Ресурс", "Результат"], []);
  renderTable("calibrationTable", ["Параметр", "Ожидается", "Получено", "Отклонение, %", "Состояние"], []);
  renderTable("criticalFindingTable", ["Замечание", "Критичность", "Сообщение"], []);
}

async function runDemoMode() {
  switchSection("simulation");
  await runSmoke();
  switchSection("playback");
  state.playback.applyDefaultView();
  state.playback.play();
  showToast("Демонстрационный сценарий завершён. Воспроизведение начато.");
}

async function runPresentationMode() {
  clearPresentationTimers();
  switchSection("simulation");
  await runSmoke();
  switchSection("playback");
  state.playback.applyPresentationView();
  state.playback.play();
  schedulePresentationStep(2800, "analytics");
  schedulePresentationStep(5200, "bottlenecks");
  schedulePresentationStep(7600, "recommendations");
  schedulePresentationAction(9800, async () => {
    switchSection("optimization");
    await runOptimization();
  });
  schedulePresentationStep(13200, "validation");
  showToast("Режим презентации запущен.");
}

function schedulePresentationStep(delayMs, section) {
  schedulePresentationAction(delayMs, () => switchSection(section));
}

function schedulePresentationAction(delayMs, action) {
  const timer = window.setTimeout(() => {
    Promise.resolve(action()).catch((error) => {
      console.error(error);
      showToast("Не удалось перейти к следующему этапу презентации.");
    });
  }, delayMs);
  state.presentationTimers.push(timer);
}

function clearPresentationTimers() {
  state.presentationTimers.forEach((timer) => window.clearTimeout(timer));
  state.presentationTimers = [];
}

async function runSmoke() {
  const run = await api.post("/api/simulation/smoke/run", simulationPayload());
  setCurrentRun(run);
}

async function runBaseline() {
  const run = await api.post("/api/simulation/baseline/run", simulationPayload());
  setCurrentRun(run);
}

async function runExperiment() {
  const selected = Array.from($("experimentScenarios").selectedOptions).map((option) => option.value);
  const run = await api.post("/api/experiments/run", {
    inbound_pallets: numberValue("experimentPallets"),
    seed: numberValue("experimentSeed"),
    max_events: numberValue("simMaxEvents"),
    scenario_ids: selected.length ? selected : ["baseline", "more_sorters"]
  });
  setCurrentRun(run);
  switchSection("experiments");
}

async function runSweep() {
  const run = await api.post("/api/experiments/sweep", {
    inbound_pallets: numberValue("experimentPallets"),
    seed: numberValue("experimentSeed"),
    max_events: numberValue("simMaxEvents"),
    parameter: "sorter_count",
    values: [18, 19]
  });
  setCurrentRun(run);
  switchSection("experiments");
}

async function runOptimization() {
  const run = await api.post("/api/optimization/run", {
    max_candidates: numberValue("optCandidates"),
    max_evaluations: numberValue("optEvaluations"),
    inbound_pallets: numberValue("optPallets"),
    max_events: numberValue("simMaxEvents"),
    seed: numberValue("simSeed")
  });
  setCurrentRun(run);
  switchSection("optimization");
}

function simulationPayload() {
  return {
    inbound_pallets: numberValue("simPallets"),
    seed: numberValue("simSeed"),
    max_events: numberValue("simMaxEvents")
  };
}

async function refreshCurrentRun() {
  if (!state.currentRunId) {
    showToast("Нет текущего прогона.");
    return;
  }
  const run = await api.get(`/api/results/${state.currentRunId}`);
  setCurrentRun(run);
}

function setCurrentRun(run) {
  state.currentRunId = run.run_id;
  state.currentRun = run;
  state.playback.load(run);
  renderAll();
  showToast(`${localizeRunType(run.run_type)}: завершено.`);
}

function renderAll() {
  renderCurrentRun();
  renderSimulationSummary();
  renderExperimentOutput();
  renderOptimization();
  renderAnalytics();
  renderBottlenecks();
  renderRecommendations();
  renderPlayback();
  renderTimeline();
  renderHeatmaps();
  renderValidation();
}

function renderCurrentRun() {
  const run = state.currentRun;
  const rows = run
    ? {
        "Прогон": run.run_id,
        "Тип": localizeRunType(run.run_type),
        "Состояние": localizeStatus(run.status),
        "Создан": formatDateTime(run.created_at),
        "Завершён": formatDateTime(run.completed_at)
      }
    : { "Прогон": "-", "Тип": "-", "Состояние": "-", "Создан": "-", "Завершён": "-" };
  const html = Object.entries(rows).map(([key, value]) => `<dt>${escapeHtml(key)}</dt><dd>${escapeHtml(String(value))}</dd>`).join("");
  $("currentRunSummary").innerHTML = html;
}

function renderSimulationSummary() {
  const summary = state.currentRun?.summary || {};
  const routing = summary.routing_evidence || {};
  const values = [
    ["Выполнено событий", summary.events_executed],
    ["Виртуальное время, ч", summary.virtual_time],
    ["Обработано товаров", summary.items_completed],
    ["Принято КТЯ", summary.inbound_kty_completed],
    ["Обработано сущностей КТЯ", summary.kty_entities_completed],
    ["Отправлено машин", summary.truck_dispatch_events],
    ["Эквивалент вместимости машин", summary.truck_capacity_equivalents],
    ["Доверие", summary.acceptance?.confidence],
    ["Смешанные входные КТЯ", routing.mixed_destination_batch_count],
    ["Выходные КТЯ", routing.output_kty_count],
    ["Одно направление на КТЯ", routing.destination_pure_output_kty],
    ["Баланс товаров", routing.item_conservation]
  ];
  $("simulationSummary").innerHTML = values.map(([label, value]) => metricCard(label, format(value))).join("");
}

function renderExperimentOutput() {
  const exports = state.currentRun?.exports || {};
  const results = exports.results || [];
  const rows = results.map((result) => ({
    "Сценарий": localizeScenario(result.scenario_id),
    "Состояние": localizeStatus(result.status),
    "Инженерная оценка": format(result.engineering_score),
    "Длительность, ч": format(result.duration),
    "Обработано товаров": kpiValue(result.analytics, "completed_items")
  }));
  renderObjectTable("experimentTable", rows);
}

function renderOptimization() {
  const ranking = state.currentRun?.optimization_result?.ranking || [];
  const rows = ranking.map((item) => ({
    "Место": item.rank,
    "Вариант": item.candidate_id,
    "Итоговая оценка": format(item.score),
    "Целевая функция": format(item.objective_score),
    "Инженерная оценка": format(item.engineering_score),
    "Допустим": item.feasible ? "Да" : "Нет"
  }));
  renderObjectTable("optimizationTable", rows);
}

function renderAnalytics() {
  const kpis = state.currentRun?.analytics?.kpis || {};
  const rows = Object.entries(kpis).map(([name, windows]) => {
    const entire = windows.entire_simulation || {};
    const interval = windows["1_minute"] || windows["1_hour"] || windows["12_hours"] || windows["24_hours"];
    const sources = [...new Set([interval?.source, entire.source].filter(Boolean))]
      .map(localizeSource)
      .join(" / ");
    return {
      KPI: localizeKpi(name),
      "Последняя 1 мин": formatKpiWindow(windows["1_minute"]),
      "Последний 1 ч": formatKpiWindow(windows["1_hour"]),
      "Последние 12 ч": formatKpiWindow(windows["12_hours"]),
      "Последние 24 ч": formatKpiWindow(windows["24_hours"]),
      "Весь прогон": format(entire.value),
      "Единица": localizeUnit(entire.unit || ""),
      "Источники": sources || "-"
    };
  });
  renderObjectTable("analyticsTable", rows);
}

function formatKpiWindow(window) {
  if (!window) return "-";
  if (window.summary?.count === 0) return `${format(window.value)} (нет событий)`;
  return format(window.value);
}

function renderBottlenecks() {
  const items = state.currentRun?.analytics?.bottlenecks || [];
  const rows = items.map((item) => ({
    "Приоритет": item.rank,
    "Источник": `${localizeSchemaValue(item.source_type)}: ${localizeEntityLabel(item.source_id)}`,
    "Влияние": format(item.impact_score),
    "Доверие": format(item.confidence),
    "Затронутые KPI": (item.affected_kpi || []).map(localizeKpi).join(", ")
  }));
  renderObjectTable("bottleneckTable", rows);
}

function renderRecommendations() {
  const items = state.currentRun?.analytics?.recommendations || [];
  const rows = items.map((item) => ({
    "Тип": localizeRecommendationType(item.recommendation_type),
    "Действие": localizeRecommendationAction(item.action),
    "Ожидаемый эффект": localizeRecommendationBenefit(item.expected_benefit),
    "Оценка влияния": format(item.estimated_gain),
    "Доверие": format(item.confidence),
    "Основание": item.supporting_bottleneck || "",
    "Тип доказательства": localizeEvidenceType(item.evidence_type)
  }));
  renderObjectTable("recommendationTable", rows);
}

function renderTimeline() {
  const timeline = state.currentRun?.timeline?.events || [];
  const eventFilter = $("timelineEventFilter").value.toLowerCase();
  const entityFilter = $("timelineEntityFilter").value.toLowerCase();
  const resourceFilter = $("timelineResourceFilter").value.toLowerCase();
  const filtered = timeline.filter((entry) => {
    const eventOk = !eventFilter
      || String(entry.event_type || "").toLowerCase().includes(eventFilter)
      || localizeEventType(entry.event_type).toLowerCase().includes(eventFilter);
    const entityOk = !entityFilter || String(entry.entity_id || "").toLowerCase().includes(entityFilter);
    const resourceOk = !resourceFilter || String(entry.resource_id || "").toLowerCase().includes(resourceFilter);
    return eventOk && entityOk && resourceOk;
  }).slice(0, 250);
  const rows = filtered.map((entry) => ({
    "Время": format(entry.simulation_time),
    "Событие": localizeEventType(entry.event_type),
    "Объект": entry.entity_id || "",
    "Ресурс": entry.resource_id || "",
    "Результат": localizeStatus(entry.result)
  }));
  renderObjectTable("timelineTable", rows);
}

function renderHeatmaps() {
  const datasets = state.currentRun?.heatmaps || [];
  $("heatmapContainer").innerHTML = datasets.map((dataset) => {
    const cells = (dataset.cells || []).slice(0, 80).map((cell) => {
      const value = Number(cell.value || cell.utilization || 0);
      const color = heatColor(value);
      const rawId = String(cell.id || "");
      const localizedId = localizeEntityLabel(rawId);
      return `<div class="heat-cell" style="background:${color}" title="${escapeHtml(localizedId)}"><strong>${escapeHtml(localizedId)}</strong><br>${format(value)}</div>`;
    }).join("");
    return `<section class="heatmap-block"><h3>${escapeHtml(localizeHeatmap(dataset.heatmap_type))} (${escapeHtml(localizeUnit(dataset.unit))})</h3><div class="heatmap-cells">${cells || "Нет данных"}</div></section>`;
  }).join("");
}

function renderValidation() {
  const calibration = state.currentRun?.calibration_report || {};
  const summary = calibration.parameter_summary || {};
  const confidence = calibration.confidence_summary || [];
  const overall = confidence.find((item) => item.category === "overall_engineering_confidence");
  $("validationCards").innerHTML = [
    ["Результат проверки", localizeStatus(state.currentRun?.summary?.acceptance?.status || "-")],
    ["Общее доверие", overall?.score],
    ["Официальные параметры", summary.official_parameters],
    ["Расчётные параметры", summary.derived_parameters],
    ["Строки калибровки", summary.calibration_rows],
    ["Критические замечания", (calibration.critical_findings || []).length]
  ].map(([label, value]) => metricCard(label, format(value))).join("");
  renderObjectTable("calibrationTable", (calibration.calibration_results || []).map((row) => ({
    "Параметр": PARAMETER_LABELS[row.parameter] || localizeIdentifier(row.parameter),
    "Ожидается": format(row.expected_value),
    "Получено": format(row.observed_value),
    "Отклонение, %": format(row.difference_percent),
    "Состояние": localizeStatus(row.validation_status)
  })));
  renderObjectTable("criticalFindingTable", (calibration.critical_findings || []).map((finding) => ({
    "Замечание": finding.finding_id,
    "Критичность": localizeStatus(finding.severity),
    "Сообщение": localizeFreeText(finding.message)
  })));
}

function renderPlayback() {
  state.playback?.render();
}

const PLAYBACK_FILTERS = {
  all: () => true,
  sorting: (record) => zoneType(record.stageId).includes("sorter"),
  packing: (record) => zoneType(record.stageId).includes("packing"),
  outbound: (record) => /outbound|gate|truck/.test(zoneType(record.stageId)),
  robot: (record) => record.resourceIds.some((id) => id.toLowerCase().includes("robot")),
  queue: (record) => Boolean(record.queueId),
  failure: (record) => record.text.includes("fail") || record.text.includes("repair"),
  bottleneck: (record, runtime) => Boolean(runtime.currentBottleneckForTime(record.time)),
  recommendation: (record, runtime) => runtime.recommendations.length > 0 && runtime.currentBottleneckForTime(record.time)
};

class PlaybackClock {
  constructor() {
    this.currentTime = 0;
    this.maxTime = 0;
    this.speed = 1;
    this.running = false;
    this.lastFrame = null;
  }

  reset(maxTime = 0) {
    this.currentTime = 0;
    this.maxTime = maxTime;
    this.running = false;
    this.lastFrame = null;
  }

  setSpeed(speed) {
    this.speed = speed > 0 ? speed : 1;
  }

  jump(time) {
    this.currentTime = clamp(time, 0, this.maxTime);
    this.lastFrame = null;
  }

  tick(timestamp) {
    if (!this.running) {
      this.lastFrame = timestamp;
      return false;
    }
    if (this.lastFrame === null) {
      this.lastFrame = timestamp;
      return true;
    }
    const deltaSeconds = Math.max(0, (timestamp - this.lastFrame) / 1000);
    this.lastFrame = timestamp;
    this.currentTime = clamp(this.currentTime + deltaSeconds * this.speed, 0, this.maxTime);
    if (this.currentTime >= this.maxTime) {
      this.running = false;
    }
    return true;
  }
}

class PlaybackState {
  constructor() {
    this.run = null;
    this.records = [];
    this.filter = "all";
    this.heatmap = "none";
    this.zoom = "fit";
    this.layers = { ...PLAYBACK_DEFAULT_LAYERS };
    this.viewport = { x: 0, y: 0, width: 1, height: 1 };
    this.presentationMode = false;
  }

  load(run) {
    this.run = run;
    this.records = this.mergeRecords(run);
  }

  applyLayers(layers) {
    this.layers = { ...this.layers, ...layers };
  }

  mergeRecords(run) {
    const eventRecords = (run?.timeline?.events || []).map((entry) => this.eventRecord(entry));
    const operationRecords = (run?.timeline?.operations || []).map((entry) => this.operationRecord(entry));
    return [...eventRecords, ...operationRecords].sort((left, right) => left.time - right.time || left.order - right.order);
  }

  eventRecord(entry) {
    const type = String(entry.event_type || "event");
    const stageId = stageFor(`${type} ${entry.queue || ""} ${entry.resource_id || ""}`);
    return {
      kind: "event",
      order: Number(entry.sequence_id || 0),
      time: Number(entry.simulation_time || 0),
      type,
      phase: entry.result || "ok",
      text: `${type} ${entry.result || ""}`.toLowerCase(),
      stageId,
      entityId: entry.entity_id || "",
      entityType: entry.entity_type || "",
      resourceIds: entry.resource_id ? [entry.resource_id] : [],
      queueId: entry.queue || "",
      result: entry.result || "ok",
      duration: Number(entry.duration || 0)
    };
  }

  operationRecord(entry) {
    const type = String(entry.operation_type || "operation");
    const phase = String(entry.phase || "");
    const stageId = stageFor(`${type} ${phase} ${entry.queue_id || ""} ${(entry.resource_ids || []).join(" ")}`);
    return {
      kind: "operation",
      order: 0,
      time: Number(entry.simulation_time || 0),
      type,
      phase,
      text: `${type} ${phase} ${entry.result || ""}`.toLowerCase(),
      stageId,
      entityId: "",
      entityType: "",
      resourceIds: Array.from(entry.resource_ids || []),
      queueId: entry.queue_id || "",
      result: entry.result || "ok",
      duration: Number(entry.service_duration || 0) + Number(entry.travel_duration || 0) + Number(entry.waiting_duration || 0),
      waiting: Number(entry.waiting_duration || 0),
      service: Number(entry.service_duration || 0),
      travel: Number(entry.travel_duration || 0)
    };
  }
}

class PlaybackFilters {
  constructor(stateModel) {
    this.stateModel = stateModel;
  }

  recordsAt(time, runtime) {
    const predicate = PLAYBACK_FILTERS[this.stateModel.filter] || PLAYBACK_FILTERS.all;
    return this.stateModel.records.filter((record) => record.time <= time && predicate(record, runtime));
  }
}

class PlaybackSpeedController {
  constructor(clock) {
    this.clock = clock;
  }

  setSpeed(speed) {
    this.clock.setSpeed(speed);
  }
}

class PlaybackSelection {
  constructor() {
    this.selected = null;
  }

  select(type, id, payload = {}) {
    this.selected = { type, id, payload };
  }
}

class PlaybackStatistics {
  constructor(runtime) {
    this.runtime = runtime;
  }

  current(records) {
    const summary = this.runtime.stateModel.run?.summary || {};
    const time = this.runtime.clock.currentTime;
    const progress = this.runtime.clock.maxTime ? time / this.runtime.clock.maxTime : 0;
    const activeQueues = new Set(records.filter((record) => record.queueId).map((record) => record.queueId));
    const busyResources = new Set(records.flatMap((record) => record.resourceIds));
    const bottleneck = this.runtime.currentBottleneckForTime(time);
    const throughput = time > 0 ? Number(summary.items_completed || 0) * progress / time : 0;
    return {
      "Время моделирования, ч": format(time),
      "Ход воспроизведения": `${Math.round(progress * 100)}%`,
      "Обработано товаров": format(Number(summary.items_completed || 0) * progress),
      "Обработано КТЯ": format(Number(summary.inbound_kty_completed || 0) * progress),
      "Обработано палет": format(Number(summary.inbound_kty_completed || 0) * progress / 20),
      "Обработано машин": format(Number(summary.truck_dispatch_events || 0) * progress),
      "Активные очереди": activeQueues.size,
      "Занятые ресурсы": busyResources.size,
      "Текущее узкое место": bottleneck ? localizeEntityLabel(bottleneck.source_id) : "-",
      "Текущая производительность": format(throughput),
      "Текущая загрузка": format(this.runtime.averageUtilization()),
      "Текущая блокировка": format(kpiEntire(this.runtime.stateModel.run, "blocking_time"))
    };
  }
}

class LayoutGraphRenderer {
  constructor(runtime) {
    this.runtime = runtime;
    this.schema = null;
    this.zoneById = new Map();
    this.equipmentById = new Map();
    this.bufferById = new Map();
    this.connectionById = new Map();
    this.layoutBounds = null;
    this.visualBoxes = new Map();
  }

  load(schema) {
    this.schema = schema;
    this.zoneById = new Map((schema?.zones || []).map((zone) => [zone.zone_id, zone]));
    this.equipmentById = new Map((schema?.equipment || []).map((equipment) => [equipment.equipment_id, equipment]));
    this.bufferById = new Map((schema?.buffers || []).map((buffer) => [buffer.buffer_id, buffer]));
    this.connectionById = new Map((schema?.connections || []).map((connection) => [connection.connection_id, connection]));
    this.layoutBounds = this.computeLayoutBounds();
    this.visualBoxes = this.computeVisualBoxes();
  }

  zones() {
    return this.schema?.zones || [];
  }

  connections() {
    return this.schema?.connections || [];
  }

  buffers() {
    return this.schema?.buffers || [];
  }

  equipment() {
    return this.schema?.equipment || [];
  }

  corridors() {
    return this.schema?.corridors || [];
  }

  gates() {
    return this.schema?.gates || [];
  }

  object(type, id) {
    if (type === "zone") {
      return this.zoneById.get(id);
    }
    if (type === "connection") {
      return this.connectionById.get(id);
    }
    if (type === "buffer") {
      return this.bufferById.get(id);
    }
    if (type === "equipment") {
      return this.equipmentById.get(id);
    }
    if (type === "gate") {
      return this.gates().find((gate) => gate.gate_id === id);
    }
    if (type === "corridor") {
      return this.corridors().find((corridor) => corridor.corridor_id === id);
    }
    return null;
  }

  view(zone) {
    const visualBox = this.visualBoxes.get(zone?.zone_id);
    if (visualBox) {
      return {
        x: visualBox.x,
        y: visualBox.y,
        width: visualBox.width,
        height: visualBox.height,
        rotation: Number(zone?.coordinates?.rotation || 0)
      };
    }
    const coordinates = zone?.coordinates || {};
    const x1 = this.projectX(Number(coordinates.logical_x || 0));
    const y1 = this.projectY(Number(coordinates.logical_y || 0));
    const x2 = this.projectX(Number(coordinates.logical_x || 0) + Number(coordinates.logical_width || 0.04));
    const y2 = this.projectY(Number(coordinates.logical_y || 0) + Number(coordinates.logical_height || 0.04));
    let width = Math.max(34, Math.abs(x2 - x1) * LAYOUT_VIEWPORT.innerWidth);
    let height = Math.max(22, Math.abs(y2 - y1) * LAYOUT_VIEWPORT.innerHeight);
    const scale = this.zoneVisualScale(zone);
    const centerX = LAYOUT_VIEWPORT.x + Math.min(x1, x2) * LAYOUT_VIEWPORT.innerWidth + width / 2;
    const centerY = LAYOUT_VIEWPORT.y + Math.min(y1, y2) * LAYOUT_VIEWPORT.innerHeight + height / 2;
    width *= scale;
    height *= scale;
    return {
      x: clamp(centerX - width / 2, 26, LAYOUT_VIEWPORT.width - width - 26),
      y: clamp(centerY - height / 2, 32, LAYOUT_VIEWPORT.height - height - 32),
      width,
      height,
      rotation: Number(coordinates.rotation || 0)
    };
  }

  computeVisualBoxes() {
    const boxes = new Map();
    this.zones().forEach((zone) => {
      boxes.set(zone.zone_id, this.projectedBox(zone));
    });
    this.resolveVisualCollisions(boxes);
    this.alignDockGeometry(boxes);
    return boxes;
  }

  alignDockGeometry(boxes) {
    const gateGroupIds = new Set(this.gates().map((gate) => gate.gate_group));
    const gateBoxes = [...gateGroupIds].map((zoneId) => boxes.get(zoneId)).filter(Boolean);
    const truckZone = this.zones().find((zone) => String(zone.zone_type || "").toLowerCase() === "truck_loading");
    const truckBox = truckZone ? boxes.get(truckZone.zone_id) : null;
    if (!gateBoxes.length || !truckBox) return;
    const left = Math.min(truckBox.x, ...gateBoxes.map((box) => box.x));
    const right = Math.max(truckBox.x + truckBox.width, ...gateBoxes.map((box) => box.x + box.width));
    truckBox.x = clamp(left, 28, LAYOUT_VIEWPORT.width - 28);
    truckBox.width = Math.min(LAYOUT_VIEWPORT.width - truckBox.x - 28, right - truckBox.x);
    const clearance = 8;
    const maximumTruckY = LAYOUT_VIEWPORT.height - truckBox.height - 36;
    let gateBottom = Math.max(...gateBoxes.map((box) => box.y + box.height));
    const desiredTruckY = gateBottom + clearance;
    if (desiredTruckY > maximumTruckY) {
      const shift = desiredTruckY - maximumTruckY;
      gateBoxes.forEach((box) => {
        box.y = Math.max(36, box.y - shift);
      });
      gateBottom = Math.max(...gateBoxes.map((box) => box.y + box.height));
    }
    truckBox.y = clamp(Math.max(truckBox.y, gateBottom + clearance), 36, maximumTruckY);
  }

  resolveVisualCollisions(boxes) {
    const zones = this.zones().filter((zone) => !this.structuralSupport(zone));
    const gap = 8;
    for (let pass = 0; pass < 80; pass += 1) {
      let changed = false;
      for (let leftIndex = 0; leftIndex < zones.length; leftIndex += 1) {
        for (let rightIndex = leftIndex + 1; rightIndex < zones.length; rightIndex += 1) {
          const leftZone = zones[leftIndex];
          const rightZone = zones[rightIndex];
          const left = boxes.get(leftZone.zone_id);
          const right = boxes.get(rightZone.zone_id);
          const overlapX = Math.min(left.x + left.width, right.x + right.width) - Math.max(left.x, right.x) + gap;
          const overlapY = Math.min(left.y + left.height, right.y + right.height) - Math.max(left.y, right.y) + gap;
          if (overlapX <= 0 || overlapY <= 0) continue;

          const leftCoordinates = leftZone.coordinates || {};
          const rightCoordinates = rightZone.coordinates || {};
          const schemaDx = this.coordinateCenter(leftCoordinates, "x") - this.coordinateCenter(rightCoordinates, "x");
          const schemaDy = this.coordinateCenter(leftCoordinates, "y") - this.coordinateCenter(rightCoordinates, "y");
          const useHorizontal = Math.abs(schemaDx) >= Math.abs(schemaDy);
          const delta = useHorizontal ? overlapX : overlapY;
          const direction = (useHorizontal ? schemaDx : schemaDy) <= 0 ? -1 : 1;
          const leftMobility = this.collisionMobility(leftZone);
          const rightMobility = this.collisionMobility(rightZone);
          const mobility = Math.max(0.01, leftMobility + rightMobility);
          const leftShift = delta * (leftMobility / mobility) * direction;
          const rightShift = -delta * (rightMobility / mobility) * direction;
          if (useHorizontal) {
            left.x += leftShift;
            right.x += rightShift;
          } else {
            left.y += leftShift;
            right.y += rightShift;
          }
          this.clampVisualBox(left);
          this.clampVisualBox(right);
          changed = true;
        }
      }
      if (!changed) break;
    }
  }

  coordinateCenter(coordinates, axis) {
    const coordinate = Number(coordinates[`logical_${axis}`] || 0);
    const size = Number(coordinates[`logical_${axis === "x" ? "width" : "height"}`] || 0.04);
    return coordinate + size / 2;
  }

  structuralSupport(zone) {
    return /maintenance|corridor|radial|expansion/.test(String(zone?.zone_type || "").toLowerCase());
  }

  collisionMobility(zone) {
    const type = String(zone?.zone_type || "").toLowerCase();
    if (type === "sorter_cluster") return 0.12;
    if (type === "truck_loading") return 0.35;
    if (/outbound_buffer_fan|palletization/.test(type)) return 0.55;
    return 1;
  }

  clampVisualBox(box) {
    box.x = clamp(box.x, 28, LAYOUT_VIEWPORT.width - box.width - 28);
    box.y = clamp(box.y, 36, LAYOUT_VIEWPORT.height - box.height - 36);
  }

  projectedBox(zone) {
    const coordinates = zone?.coordinates || {};
    const x1 = LAYOUT_VIEWPORT.x + this.projectX(Number(coordinates.logical_x || 0)) * LAYOUT_VIEWPORT.innerWidth;
    const y1 = LAYOUT_VIEWPORT.y + this.projectY(Number(coordinates.logical_y || 0)) * LAYOUT_VIEWPORT.innerHeight;
    const x2 = LAYOUT_VIEWPORT.x + this.projectX(Number(coordinates.logical_x || 0) + Number(coordinates.logical_width || 0.04)) * LAYOUT_VIEWPORT.innerWidth;
    const y2 = LAYOUT_VIEWPORT.y + this.projectY(Number(coordinates.logical_y || 0) + Number(coordinates.logical_height || 0.04)) * LAYOUT_VIEWPORT.innerHeight;
    const minimum = this.minimumZoneSize(zone);
    let width = Math.max(minimum.width, Math.abs(x2 - x1));
    let height = Math.max(minimum.height, Math.abs(y2 - y1));
    const scale = this.zoneVisualScale(zone);
    const centerX = (x1 + x2) / 2;
    const centerY = (y1 + y2) / 2;
    width *= scale;
    height *= scale;
    return {
      x: clamp(centerX - width / 2, 28, LAYOUT_VIEWPORT.width - width - 28),
      y: clamp(centerY - height / 2, 36, LAYOUT_VIEWPORT.height - height - 36),
      width,
      height
    };
  }

  minimumZoneSize(zone) {
    const type = String(zone?.zone_type || "").toLowerCase();
    if (type === "sorter_cluster") return { width: 154, height: 142 };
    if (/hot_output_cluster|cold_output_cluster/.test(type)) return { width: 112, height: 54 };
    if (type === "packing_cluster") return { width: 112, height: 62 };
    if (type === "closing_line") return { width: 98, height: 48 };
    if (type === "palletization") return { width: 118, height: 52 };
    if (type === "outbound_buffer_fan") return { width: 142, height: 60 };
    if (type === "gate_group") return { width: 104, height: 48 };
    if (type === "truck_loading") return { width: 440, height: 30 };
    if (/inbound_buffer|induction_bank/.test(type)) return { width: 104, height: 62 };
    if (/opening|extraction|identification/.test(type)) return { width: 92, height: 58 };
    if (/empty_kty_buffer|new_kty_former|waste_buffer|exception_area/.test(type)) return { width: 102, height: 46 };
    if (/corridor/.test(type)) return { width: 42, height: 18 };
    return { width: 72, height: 40 };
  }

  computeLayoutBounds() {
    const boxes = this.zones().map((zone) => zone.coordinates || {});
    const minX = Math.min(...boxes.map((box) => Number(box.logical_x || 0)));
    const minY = Math.min(...boxes.map((box) => Number(box.logical_y || 0)));
    const maxX = Math.max(...boxes.map((box) => Number(box.logical_x || 0) + Number(box.logical_width || 0.04)));
    const maxY = Math.max(...boxes.map((box) => Number(box.logical_y || 0) + Number(box.logical_height || 0.04)));
    const sorter = this.zones().find((zone) => String(zone.zone_type || "").toLowerCase().includes("sorter_cluster"));
    const sorterCoordinates = sorter?.coordinates || {};
    const focusX = sorter
      ? Number(sorterCoordinates.logical_x || 0) + Number(sorterCoordinates.logical_width || 0.04) / 2
      : (minX + maxX) / 2;
    return {
      minX: Math.max(0, minX - 0.018),
      minY: Math.max(0, minY - 0.025),
      maxX: Math.min(1, maxX + 0.018),
      maxY: Math.min(1, maxY + 0.025),
      focusX
    };
  }

  projectX(value) {
    const bounds = this.layoutBounds || { minX: 0, maxX: 1, focusX: 0.5 };
    const leftSpan = Math.max(0.05, bounds.focusX - bounds.minX);
    const rightSpan = Math.max(0.05, bounds.maxX - bounds.focusX);
    if (value <= bounds.focusX) {
      return 0.055 + ((value - bounds.minX) / leftSpan) * 0.445;
    }
    return 0.5 + ((value - bounds.focusX) / rightSpan) * 0.445;
  }

  projectY(value) {
    const bounds = this.layoutBounds || { minY: 0, maxY: 1 };
    const span = Math.max(0.05, bounds.maxY - bounds.minY);
    return 0.055 + ((value - bounds.minY) / span) * 0.89;
  }

  zoneVisualScale(zone) {
    const type = String(zone?.zone_type || "").toLowerCase();
    const flow = String(zone?.flow_class || "").toLowerCase();
    if (type.includes("sorter_cluster")) {
      return 1.18;
    }
    if (/packing_cluster|hot_output|cold_output/.test(type)) {
      return 1.08;
    }
    if (/outbound|gate_group|truck_loading|palletization/.test(type) || flow.includes("critical_outbound")) {
      return 1.06;
    }
    if (/maintenance|corridor|expansion|reserve/.test(type)) {
      return 0.84;
    }
    return 1;
  }

  center(zoneOrId) {
    const zone = typeof zoneOrId === "string" ? this.zoneById.get(zoneOrId) : zoneOrId;
    const box = this.view(zone);
    return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
  }

  anchor(fromZoneOrId, toZoneOrId) {
    const fromZone = typeof fromZoneOrId === "string" ? this.zoneById.get(fromZoneOrId) : fromZoneOrId;
    const toZone = typeof toZoneOrId === "string" ? this.zoneById.get(toZoneOrId) : toZoneOrId;
    const fromBox = this.view(fromZone);
    const toBox = this.view(toZone);
    const fromCenter = { x: fromBox.x + fromBox.width / 2, y: fromBox.y + fromBox.height / 2 };
    const toCenter = { x: toBox.x + toBox.width / 2, y: toBox.y + toBox.height / 2 };
    const dx = toCenter.x - fromCenter.x;
    const dy = toCenter.y - fromCenter.y;
    if (Math.abs(dx) >= Math.abs(dy)) {
      return {
        from: { x: dx >= 0 ? fromBox.x + fromBox.width : fromBox.x, y: fromCenter.y },
        to: { x: dx >= 0 ? toBox.x : toBox.x + toBox.width, y: toCenter.y }
      };
    }
    return {
      from: { x: fromCenter.x, y: dy >= 0 ? fromBox.y + fromBox.height : fromBox.y },
      to: { x: toCenter.x, y: dy >= 0 ? toBox.y : toBox.y + toBox.height }
    };
  }

  connectionPolyline(connection, index = 0) {
    const fromZone = this.zoneById.get(connection.from_zone);
    const toZone = this.zoneById.get(connection.to_zone);
    if (!fromZone || !toZone) {
      return [];
    }
    const fromType = String(fromZone.zone_type || "").toLowerCase();
    const toType = String(toZone.zone_type || "").toLowerCase();
    const kind = this.connectionKind(connection);
    if (toType === "gate_group" && fromType === "outbound_buffer_fan") {
      return this.dockFanPolyline(fromZone, toZone);
    }
    if (fromType === "gate_group" && toType === "truck_loading") {
      return this.gateToTruckPolyline(fromZone, toZone);
    }
    if (fromType === "identification" && toType === "induction_bank") {
      return this.inductionSplitPolyline(fromZone, toZone);
    }
    if (fromType === "sorter_cluster" && /output_cluster/.test(toType)) {
      return this.fanOutHorizontalPolyline(fromZone, toZone);
    }
    if (/output_cluster/.test(fromType) && toType === "packing_cluster") {
      if (Math.abs(this.center(fromZone).y - this.center(toZone).y) > 28) {
        return this.lowerElbowPolyline(fromZone, toZone);
      }
      return this.shortHorizontalPolyline(fromZone, toZone);
    }
    if (fromType === "packing_cluster" && toType === "closing_line") {
      return this.verticalPolyline(fromZone, toZone);
    }
    if (fromType === "closing_line" && toType === "palletization") {
      return this.downstreamMergePolyline(fromZone, toZone);
    }
    if (fromType === "palletization" && toType === "outbound_buffer_fan") {
      return this.returnPolyline(fromZone, toZone);
    }
    if (kind !== "main" && kind !== "truck") {
      return this.supportPolyline(fromZone, toZone, index);
    }
    const { from, to } = this.anchor(fromZone, toZone);
    const offset = ((index % 3) - 1) * 4;
    if (Math.abs(to.x - from.x) >= Math.abs(to.y - from.y)) {
      const midX = (from.x + to.x) / 2 + offset;
      return [from, { x: midX, y: from.y }, { x: midX, y: to.y }, to];
    }
    const midY = (from.y + to.y) / 2 + offset;
    return [from, { x: from.x, y: midY }, { x: to.x, y: midY }, to];
  }

  boxPoint(zone, side) {
    const box = this.view(zone);
    if (side === "left") {
      return { x: box.x, y: box.y + box.height / 2 };
    }
    if (side === "right") {
      return { x: box.x + box.width, y: box.y + box.height / 2 };
    }
    if (side === "top") {
      return { x: box.x + box.width / 2, y: box.y };
    }
    if (side === "bottom") {
      return { x: box.x + box.width / 2, y: box.y + box.height };
    }
    return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
  }

  shortHorizontalPolyline(fromZone, toZone) {
    const from = this.boxPoint(fromZone, "right");
    const to = this.boxPoint(toZone, "left");
    const busX = from.x + Math.max(12, (to.x - from.x) / 2);
    return [from, { x: busX, y: from.y }, { x: busX, y: to.y }, to];
  }

  fanOutHorizontalPolyline(fromZone, toZone) {
    const fromBox = this.view(fromZone);
    const to = this.boxPoint(toZone, "left");
    const from = {
      x: fromBox.x + fromBox.width,
      y: clamp(to.y, fromBox.y + 12, fromBox.y + fromBox.height - 12)
    };
    return [from, to];
  }

  lowerElbowPolyline(fromZone, toZone) {
    const from = this.boxPoint(fromZone, "bottom");
    const to = this.boxPoint(toZone, "left");
    const laneY = to.y;
    return [from, { x: from.x, y: laneY }, to];
  }

  verticalPolyline(fromZone, toZone) {
    const fromBox = this.view(fromZone);
    const toBox = this.view(toZone);
    const downward = toBox.y >= fromBox.y + fromBox.height / 2;
    const from = this.boxPoint(fromZone, downward ? "bottom" : "top");
    const to = this.boxPoint(toZone, downward ? "top" : "bottom");
    const midY = (from.y + to.y) / 2;
    return [from, { x: from.x, y: midY }, { x: to.x, y: midY }, to];
  }

  downstreamMergePolyline(fromZone, toZone) {
    const from = this.boxPoint(fromZone, "right");
    const to = this.boxPoint(toZone, "right");
    const fromBox = this.view(fromZone);
    const toBox = this.view(toZone);
    const outerX = clamp(Math.max(fromBox.x + fromBox.width, toBox.x + toBox.width) + 24, 52, 1238);
    return [from, { x: outerX, y: from.y }, { x: outerX, y: to.y }, to];
  }

  returnPolyline(fromZone, toZone) {
    const from = this.boxPoint(fromZone, "left");
    const to = this.boxPoint(toZone, "right");
    const midX = (from.x + to.x) / 2;
    return [from, { x: midX, y: from.y }, { x: midX, y: to.y }, to];
  }

  inductionSplitPolyline(fromZone, toZone) {
    const from = this.boxPoint(fromZone, "right");
    const to = this.boxPoint(toZone, "left");
    const busX = from.x + Math.max(14, (to.x - from.x) / 2);
    return [from, { x: busX, y: from.y }, { x: busX, y: to.y }, to];
  }

  dockFanPolyline(fromZone, toZone) {
    const fromBox = this.view(fromZone);
    const toBox = this.view(toZone);
    const from = this.boxPoint(fromZone, "bottom");
    const to = this.boxPoint(toZone, "top");
    const downstreamBottom = this.zones()
      .filter((zone) => /palletization/.test(String(zone.zone_type || "").toLowerCase()))
      .map((zone) => {
        const box = this.view(zone);
        return box.y + box.height;
      })
      .reduce((maximum, value) => Math.max(maximum, value), fromBox.y + fromBox.height);
    const laneY = Math.max(from.y + 8, downstreamBottom + 8);
    return [from, { x: from.x, y: laneY }, { x: to.x, y: laneY }, to];
  }

  gateToTruckPolyline(fromZone, toZone) {
    const from = this.boxPoint(fromZone, "bottom");
    const toBox = this.view(toZone);
    const to = {
      x: clamp(from.x, toBox.x + 12, toBox.x + toBox.width - 12),
      y: toBox.y
    };
    return [from, to];
  }

  supportPolyline(fromZone, toZone, index) {
    const { from, to } = this.anchor(fromZone, toZone);
    const upperLane = Math.min(from.y, to.y) < 250;
    const laneY = upperLane
      ? clamp(Math.min(from.y, to.y) - 26 - (index % 2) * 10, 74, 638)
      : clamp(Math.max(from.y, to.y) + 26 + (index % 2) * 10, 74, 638);
    return [from, { x: from.x, y: laneY }, { x: to.x, y: laneY }, to];
  }

  incomingConnection(zoneId) {
    return this.connections().find((item) => item.to_zone === zoneId);
  }

  zoneKeywords(zone) {
    return [
      zone.zone_id,
      zone.zone_type,
      zone.zone_name,
      zone.flow_class,
      zone.hot_cold_group,
      ...(zone.equipment || []),
      ...(zone.buffers || []),
      ...(zone.supported_units || [])
    ].map((value) => String(value || "").toLowerCase().replace(/[^a-z0-9]+/g, " ")).join(" ");
  }

  zoneFor(text) {
    const normalized = String(text || "").toLowerCase().replace(/[^a-z0-9]+/g, " ");
    if (!normalized.trim()) {
      return this.zones()[0]?.zone_id || "";
    }
    let best = null;
    let bestScore = 0;
    this.zones().forEach((zone) => {
      const keywords = this.zoneKeywords(zone);
      const tokens = normalized.split(/\s+/).filter((token) => token.length > 2);
      const keywordTokens = keywords.split(/\s+/).filter((token) => token.length > 2);
      const score = tokens.reduce((total, token) => {
        const matched = keywordTokens.some((keyword) => keyword.includes(token) || token.includes(keyword));
        return total + (matched ? 1 : 0);
      }, 0);
      if (score > bestScore) {
        best = zone;
        bestScore = score;
      }
    });
    return best?.zone_id || this.zones()[0]?.zone_id || "";
  }

  previousZone(zoneId) {
    const connection = this.connections().find((item) => item.to_zone === zoneId);
    return connection?.from_zone || zoneId;
  }

  stageMatchesBottleneck(zone, bottleneck) {
    if (!zone || !bottleneck) {
      return false;
    }
    const text = `${bottleneck.source_type || ""} ${bottleneck.source_id || ""} ${bottleneck.explanation || ""} ${bottleneck.reason || ""}`;
    const normalized = text.toLowerCase().replace(/[^a-z0-9]+/g, " ");
    return this.zoneKeywords(zone).split(/\s+/).some((keyword) => keyword.length > 2 && normalized.includes(keyword));
  }

  connectionKind(connection) {
    const flow = String(connection?.flow_class || "").toLowerCase();
    const mode = String(connection?.transport_mode || "").toLowerCase();
    if (/waste|damaged/.test(flow)) {
      return "waste";
    }
    if (/exception|nonsort/.test(flow)) {
      return "exception";
    }
    if (/truck|gate_staging|critical_outbound/.test(flow) || /truck|dock/.test(mode)) {
      return "truck";
    }
    if (/main|hot|cold|packing|full|sealed|pallet|outbound|induction|sorter|kty_flow|item_batch/.test(flow)) {
      return "main";
    }
    if (/robot|amr/.test(flow) || /robot|amr/.test(mode)) {
      return "robot";
    }
    if (/manual|operator/.test(flow) || /manual|forklift/.test(mode)) {
      return "manual";
    }
    if (/empty|new_kty|reusable|support|resilience|future/.test(flow)) {
      return "support";
    }
    return "main";
  }

  connectionLayer(connection) {
    const kind = this.connectionKind(connection);
    return `${kind}Flow`;
  }
}

class ZoneRenderer {
  constructor(layout) {
    this.layout = layout;
  }

  render(zone, context) {
    const box = this.layout.graph.view(zone);
    const heat = context.heatFor(zone.zone_id);
    const queue = context.queueCounts[zone.zone_id] || 0;
    const load = heat ?? context.utilization[zone.zone_id] ?? 0;
    const active = context.activeZones.has(zone.zone_id);
    const bottleneck = context.isBottleneck(zone);
    const status = bottleneck ? "bottleneck" : load > 0.8 ? "high" : active ? "busy" : "idle";
    const type = String(zone.zone_type || "").toLowerCase();
    const support = this.layout.isSupportZone(zone) ? "support" : "";
    const typeClass = `zone-${type.replace(/[^a-z0-9]+/g, "-")}`;
    const importantLabel = this.layout.isPrimaryZone(zone) || bottleneck || context.zoomFactor >= 1.5;
    const visibleLabel = context.labelVisible(zone);
    const labelClass = `${visibleLabel ? "label-primary" : "label-detail"} ${context.layers.labels ? "" : "hidden"}`;
    const labelLength = box.width >= 138 ? 24 : box.width >= 88 ? 18 : 13;
    const localizedZoneName = localizeSchemaValue(zone.zone_name);
    const labelLines = wrapLabel(localizedZoneName, labelLength, box.height >= 46 ? 2 : 1);
    const labelY = box.y + box.height / 2 - ((labelLines.length - 1) * 5) + 3;
    const labelMarkup = labelLines
      .map((line, index) => `<tspan x="${box.x + box.width / 2}" dy="${index === 0 ? 0 : 11}">${escapeHtml(line)}</tspan>`)
      .join("");
    const metricVisible = context.layers.labels
      && visibleLabel
      && importantLabel
      && (bottleneck || context.zoomFactor >= 1.5)
      && !(type === "gate_group" && context.layers.gates);
    const heatOverlay = heat !== null && heat !== undefined
      ? `<rect class="layout-heatmap-tint" x="${box.x + 2}" y="${box.y + 2}" width="${Math.max(0, box.width - 4)}" height="${Math.max(0, box.height - 4)}" rx="6" opacity="${clamp(Number(heat || 0), 0.12, 0.72)}" />`
      : "";
    return `<g class="layout-node ${status} ${support} ${typeClass}" data-layout-type="zone" data-layout-id="${escapeHtml(zone.zone_id)}" data-tooltip="${escapeHtml(this.layout.tooltipFor("zone", zone.zone_id, context))}" tabindex="0">
      <rect x="${box.x}" y="${box.y}" width="${box.width}" height="${box.height}" rx="7" />
      ${heatOverlay}
      <title>${escapeHtml(localizedZoneName)} (${escapeHtml(localizeSchemaValue(zone.zone_type))})</title>
      <text class="${labelClass}" x="${box.x + box.width / 2}" y="${labelY}" text-anchor="middle">${labelMarkup}</text>
      <text class="label-metric ${metricVisible ? "" : "hidden"}" x="${box.x + box.width / 2}" y="${box.y + box.height - 8}" text-anchor="middle">Оч. ${queue} · Загр. ${format(load)}</text>
    </g>`;
  }
}

class ConnectionRenderer {
  constructor(layout) {
    this.layout = layout;
  }

  render(connection, index) {
    const points = this.layout.graph.connectionPolyline(connection, index);
    if (points.length < 2) {
      return "";
    }
    const width = 1.5 + Number(connection.flow_weight || 0) * 2.5;
    const kind = this.layout.graph.connectionKind(connection);
    const d = points.map((point, pointIndex) => `${pointIndex === 0 ? "M" : "L"} ${point.x} ${point.y}`).join(" ");
    return `<path class="layout-connection flow-${escapeHtml(kind)}" data-layout-type="connection" data-layout-id="${escapeHtml(connection.connection_id)}" data-tooltip="${escapeHtml(this.layout.tooltipFor("connection", connection.connection_id))}" d="${d}" style="stroke-width:${width}">
      <title>${escapeHtml(connection.connection_id)} ${escapeHtml(localizeSchemaValue(connection.distance_class || ""))}</title>
    </path>`;
  }
}

class BufferRenderer {
  constructor(layout) {
    this.layout = layout;
  }

  render(buffer, index) {
    const producer = firstZoneRef(buffer.producer_zone);
    const consumer = firstZoneRef(buffer.consumer_zone);
    const from = this.layout.graph.zoneById.has(producer) ? this.layout.graph.center(producer) : this.layout.graph.center(consumer);
    const to = this.layout.graph.zoneById.has(consumer) ? this.layout.graph.center(consumer) : from;
    const x = (from.x + to.x) / 2 + ((index % 3) - 1) * 8;
    const y = (from.y + to.y) / 2 + (Math.floor(index / 3) % 2) * 8;
    return `<rect class="layout-buffer" data-layout-type="buffer" data-layout-id="${escapeHtml(buffer.buffer_id)}" data-tooltip="${escapeHtml(this.layout.tooltipFor("buffer", buffer.buffer_id))}" x="${x - 9}" y="${y - 9}" width="18" height="18" rx="4">
      <title>${escapeHtml(buffer.buffer_id)} ${escapeHtml(localizeSchemaValue(buffer.buffer_type))}</title>
    </rect>`;
  }
}

class EquipmentRenderer {
  constructor(layout) {
    this.layout = layout;
  }

  render(equipment, index) {
    const zoneId = (equipment.zone_refs || [])[0];
    const zone = this.layout.graph.zoneById.get(zoneId);
    if (!zone) {
      return "";
    }
    const box = this.layout.graph.view(zone);
    const x = box.x + 10 + (index % 4) * 12;
    const y = box.y + box.height - 18 - (Math.floor(index / 4) % 2) * 12;
    return `<circle class="layout-equipment" data-layout-type="equipment" data-layout-id="${escapeHtml(equipment.equipment_id)}" data-tooltip="${escapeHtml(this.layout.tooltipFor("equipment", equipment.equipment_id))}" cx="${x}" cy="${y}" r="5">
      <title>${escapeHtml(equipment.equipment_id)} ${escapeHtml(localizeSchemaValue(equipment.equipment_type))}</title>
    </circle>`;
  }
}

class GateRenderer {
  constructor(layout) {
    this.layout = layout;
  }

  render(gate, index) {
    const group = this.layout.graph.zoneById.get(gate.gate_group);
    if (!group) {
      return "";
    }
    const box = this.layout.graph.view(group);
    const groupIndex = this.layout.graph.gates().filter((item) => item.gate_group === gate.gate_group).findIndex((item) => item.gate_id === gate.gate_id);
    const column = Math.max(0, groupIndex) % 6;
    const markerWidth = Math.max(5, Math.min(10, (box.width - 28) / 6));
    const markerHeight = 7;
    const gapX = (box.width - markerWidth * 6) / 7;
    const x = box.x + gapX + column * (markerWidth + gapX);
    const y = box.y + box.height - 12;
    return `<rect class="layout-gate" data-layout-type="gate" data-layout-id="${escapeHtml(gate.gate_id)}" data-tooltip="${escapeHtml(this.layout.tooltipFor("gate", gate.gate_id))}" x="${x}" y="${y}" width="${markerWidth}" height="${markerHeight}" rx="1.5">
      <title>${escapeHtml(gate.gate_id)} ${escapeHtml(gate.gate_group)}</title>
    </rect>`;
  }
}

class CorridorRenderer {
  constructor(layout) {
    this.layout = layout;
  }

  render(corridor) {
    const points = (corridor.zone_refs || [])
      .filter((zoneId) => this.layout.graph.zoneById.has(zoneId))
      .map((zoneId) => this.layout.graph.center(zoneId));
    if (points.length < 2) {
      return "";
    }
    const d = points.map((point) => `${point.x},${point.y}`).join(" ");
    return `<polyline class="layout-corridor ${escapeHtml(corridor.corridor_type || "")}" data-layout-type="corridor" data-layout-id="${escapeHtml(corridor.corridor_id)}" data-tooltip="${escapeHtml(this.layout.tooltipFor("corridor", corridor.corridor_id))}" points="${d}">
      <title>${escapeHtml(corridor.corridor_id)} ${escapeHtml(localizeSchemaValue(corridor.crossing_policy || ""))}</title>
    </polyline>`;
  }
}

class LabelRenderer {
  constructor(layout) {
    this.layout = layout;
  }

  render(schema) {
    return `<text x="34" y="26" class="playback-caption">${escapeHtml(localizeSchemaValue(schema.layout_name || schema.layout_id))} — каноническая схема планировки</text>
      <text x="34" y="704" class="playback-caption">Зоны, связи, буферы, оборудование, коридоры и 24 ворот построены по данным схемы.</text>`;
  }
}

class LayoutRenderer {
  constructor(runtime) {
    this.runtime = runtime;
    this.graph = new LayoutGraphRenderer(runtime);
    this.zones = new ZoneRenderer(this);
    this.connections = new ConnectionRenderer(this);
    this.buffers = new BufferRenderer(this);
    this.equipment = new EquipmentRenderer(this);
    this.gates = new GateRenderer(this);
    this.corridors = new CorridorRenderer(this);
    this.labels = new LabelRenderer(this);
  }

  load(schema) {
    this.graph.load(schema);
  }

  emptySvg() {
    if (this.graph.schema) {
      return this.svg([]);
    }
    return `<svg viewBox="0 0 1280 720" role="img" aria-label="Пустое воспроизведение склада"><text x="40" y="160">Схема планировки не загружена.</text></svg>`;
  }

  svg(records) {
    const schema = this.graph.schema;
    if (!schema) {
      return this.emptySvg();
    }
    const context = this.context(records);
    const corridors = this.visible("corridors") ? this.graph.corridors().map((corridor) => this.corridors.render(corridor)).join("") : "";
    const connections = this.graph.connections()
      .filter((connection) => this.connectionVisible(connection))
      .map((connection, index) => this.connections.render(connection, index))
      .join("");
    const buffers = this.visible("buffers") ? this.graph.buffers().map((buffer, index) => this.buffers.render(buffer, index)).join("") : "";
    const visibleZones = this.graph.zones().filter((zone) => this.zoneVisible(zone));
    const supportZoneNodes = visibleZones.filter((zone) => this.isSupportZone(zone)).map((zone) => this.zones.render(zone, context)).join("");
    const zoneNodes = visibleZones.filter((zone) => !this.isSupportZone(zone)).map((zone) => this.zones.render(zone, context)).join("");
    const equipment = this.visible("equipment") ? this.graph.equipment().map((item, index) => this.equipment.render(item, index)).join("") : "";
    const gates = this.visible("gates") ? this.graph.gates().map((gate, index) => this.gates.render(gate, index)).join("") : "";
    const tokens = this.visible("timeline") ? this.flowTokens(records) : "";
    const labelClass = this.visible("labels") ? "" : "labels-hidden";
    return `<svg class="layout-svg ${labelClass}" style="${this.zoomStyle()}" viewBox="0 0 1280 720" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Воспроизведение складской планировки, построенной по схеме">
      <rect x="18" y="18" width="1244" height="684" rx="10" class="layout-floor" />
      ${supportZoneNodes}
      ${this.dockBand()}
      ${corridors}
      ${connections}
      ${tokens}
      ${buffers}
      ${zoneNodes}
      ${equipment}
      ${gates}
      ${this.labels.render(schema)}
    </svg>`;
  }

  context(records) {
    const activeZones = new Set(records.slice(-40).map((record) => record.stageId));
    const queueCounts = records.reduce((counts, record) => {
      if (record.queueId) {
        counts[record.stageId] = (counts[record.stageId] || 0) + 1;
      }
      return counts;
    }, {});
    const utilization = {};
    const heatmaps = this.runtime.stateModel.run?.heatmaps || [];
    const resourceHeatmap = heatmaps.find((dataset) => ["resource", "sorter", "operator", "gate"].includes(String(dataset.heatmap_type || "").toLowerCase()));
    (resourceHeatmap?.cells || []).forEach((cell) => {
      const zoneId = this.graph.zoneFor(String(cell.id || ""));
      utilization[zoneId] = Math.max(utilization[zoneId] || 0, Number(cell.value || cell.utilization || 0));
    });
    const bottleneck = this.runtime.currentBottleneckForTime(this.runtime.clock.currentTime);
    const visibleLabels = this.visibleLabelIds(bottleneck);
    return {
      layers: this.runtime.stateModel.layers,
      zoomFactor: this.zoomFactor(),
      activeZones,
      queueCounts,
      utilization,
      heatFor: (zoneId) => !this.visible("heatmap") || this.runtime.stateModel.heatmap === "none" ? null : this.runtime.heatValue(zoneId),
      isBottleneck: (zone) => this.graph.stageMatchesBottleneck(zone, bottleneck),
      labelVisible: (zone) => visibleLabels.has(zone.zone_id)
    };
  }

  visible(layer) {
    return Boolean(this.runtime.stateModel.layers[layer]);
  }

  connectionVisible(connection) {
    return this.visible(this.graph.connectionLayer(connection));
  }

  zoneVisible(zone) {
    if (!this.visible("zones")) {
      return false;
    }
    const type = String(zone?.zone_type || "").toLowerCase();
    if (this.runtime.stateModel.presentationMode) {
      return this.isPrimaryZone(zone);
    }
    if (this.isSupportZone(zone)) {
      return this.visible("corridors");
    }
    if (/reserve_induction|empty_kty|new_kty/.test(type)) {
      return this.visible("supportFlow");
    }
    if (/waste/.test(type)) {
      return this.visible("wasteFlow");
    }
    if (/exception/.test(type)) {
      return this.visible("exceptionFlow");
    }
    return true;
  }

  zoomFactor() {
    return PLAYBACK_ZOOM_FACTORS[this.runtime.stateModel.zoom] || 0;
  }

  zoomStyle() {
    const factor = this.zoomFactor();
    return factor
      ? `width:${Math.round(1280 * factor)}px;height:auto`
      : "width:100%;height:100%";
  }

  isPrimaryZone(zone) {
    const flow = String(zone?.flow_class || "").toLowerCase();
    const type = String(zone?.zone_type || "").toLowerCase();
    return /main|sortable|packing|closing|pallet|outbound|gate|truck|hot|cold|critical/.test(`${flow} ${type}`)
      && !/corridor|maintenance|reserve|expansion/.test(type);
  }

  isSupportZone(zone) {
    return /corridor|maintenance|reserve|expansion|truck_corridor/.test(String(zone?.zone_type || "").toLowerCase());
  }

  zoneImportance(zone, bottleneck = null) {
    const type = String(zone?.zone_type || "").toLowerCase();
    const flow = String(zone?.flow_class || "").toLowerCase();
    if (this.graph.stageMatchesBottleneck(zone, bottleneck)) {
      return 120;
    }
    if (type.includes("sorter_cluster")) {
      return 110;
    }
    if (/packing_cluster/.test(type)) {
      return 92;
    }
    if (/outbound|gate_group|truck_loading/.test(type) || flow.includes("critical_outbound")) {
      return 88;
    }
    if (/hot_output|cold_output|closing_line|palletization/.test(type)) {
      return 82;
    }
    if (/inbound|opening|extraction|identification|induction/.test(type) || flow.includes("main")) {
      return 76;
    }
    if (/empty_kty|new_kty|exception|waste/.test(type)) {
      return 45;
    }
    return 20;
  }

  visibleLabelIds(bottleneck) {
    if (!this.visible("labels")) {
      return new Set();
    }
    const zoom = this.zoomFactor();
    const placed = [];
    const labels = new Set();
    this.graph.zones()
      .map((zone) => ({ zone, importance: this.zoneImportance(zone, bottleneck) }))
      .sort((left, right) => right.importance - left.importance)
      .forEach(({ zone, importance }) => {
        if (zoom < 1 && importance < 74) {
          return;
        }
        if (this.isSupportZone(zone) && zoom < 2) {
          return;
        }
        const box = this.graph.view(zone);
        const textWidth = Math.min(Math.max(72, box.width + 8), String(zone.zone_name || "").length * 5.4 + 12);
        const labelBox = {
          x: box.x + box.width / 2 - textWidth / 2,
          y: box.y + (box.height >= 56 ? 8 : box.height / 2 - 8),
          width: textWidth,
          height: 17
        };
        const overlaps = placed.some((other) => rectanglesOverlap(labelBox, other));
        if (!overlaps || importance >= 100) {
          labels.add(zone.zone_id);
          placed.push(labelBox);
        }
      });
    return labels;
  }

  dockBand() {
    const dockZones = this.graph.zones().filter((zone) => /gate_group|truck_loading/.test(String(zone.zone_type || "").toLowerCase()));
    if (!dockZones.length) {
      return "";
    }
    const boxes = dockZones.map((zone) => this.graph.view(zone));
    const minX = Math.min(...boxes.map((box) => box.x)) - 12;
    const minY = Math.min(...boxes.map((box) => box.y)) - 16;
    const maxX = Math.max(...boxes.map((box) => box.x + box.width)) + 14;
    const maxY = Math.max(...boxes.map((box) => box.y + box.height)) + 16;
    const laneLines = [1, 2, 3, 4].map((item) => {
      const y = minY + item * ((maxY - minY) / 5);
      return `<line class="layout-dock-lane" x1="${minX + 8}" y1="${y}" x2="${maxX - 8}" y2="${y}" />`;
    }).join("");
    return `<g class="layout-dock-group">
      <rect class="layout-dock-band" x="${minX}" y="${minY}" width="${maxX - minX}" height="${maxY - minY}" rx="10" />
      ${laneLines}
      <text class="layout-dock-label" x="${minX + 10}" y="${minY + 18}">Зона отгрузки</text>
    </g>`;
  }

  tooltipFor(type, id, context = null) {
    const object = this.graph.object(type, id);
    if (!object) {
      return `${localizeSchemaValue(type)}: ${id}`;
    }
    if (type === "zone") {
      const queue = context?.queueCounts?.[id] || 0;
      const heat = context ? context.heatFor(id) : null;
      const equipment = (object.equipment || []).join(", ") || "-";
      const buffers = (object.buffers || []).join(", ") || "-";
      const bottleneck = context?.isBottleneck?.(object) ? "Вклад в текущее узкое место" : "Норма";
      const connected = (object.adjacent_zones || []).join(", ") || "-";
      return `Зона: ${localizeSchemaValue(object.zone_name)}
Назначение: ${localizeSchemaValue(object.role)}
Производительность: ${formatCapacity(object.capacity)}
Текущий KPI: загрузка ${format(heat)}, очередь ${queue}
Использование: ${format(context?.utilization?.[id])}
Связанное оборудование: ${equipment}
Связанные буферы: ${buffers}
Связанные зоны: ${connected}
Состояние узкого места: ${bottleneck}
Класс потока: ${localizeSchemaValue(object.flow_class)}
Класс расстояния: ${localizeSchemaValue(object.distance_class)}
Инженерное примечание: ${object.future_expandable ? "Предусмотрено расширение" : "Фиксированная граница объекта"}`;
    }
    if (type === "connection") {
      return `Связь: ${object.connection_id}
Вид потока: ${CONNECTION_KINDS[this.graph.connectionKind(object)]}
Класс потока: ${localizeSchemaValue(object.flow_class)}
Вес потока: ${format(object.flow_weight)}
Способ перемещения: ${localizeSchemaValue(object.transport_mode)}
Класс расстояния: ${localizeSchemaValue(object.distance_class)}
Источник времени перемещения: ${localizeMatrixReference(object.travel_cost_reference, "travel")}
Источник смежности: ${localizeMatrixReference(object.relationship_reference, "relationship")}`;
    }
    if (type === "equipment") {
      return `Оборудование: ${object.equipment_id}
Тип: ${localizeSchemaValue(object.equipment_type)}
Назначенные зоны: ${(object.zone_refs || []).join(", ")}
Производительность: ${localizeCapacityReference(object.capacity_reference)}
Количество: ${localizeCapacityReference(object.count_reference)}
Техническое состояние: Норма`;
    }
    if (type === "buffer") {
      return `Буфер: ${object.buffer_id}
Тип: ${localizeSchemaValue(object.buffer_type)}
Зона-источник: ${object.producer_zone}
Зона-получатель: ${object.consumer_zone}
Ёмкость: ${localizeCapacityReference(object.capacity_reference)}
Риск блокировки: определяется ограниченной ёмкостью очереди
Класс потока: ${localizeSchemaValue(object.flow_class)}`;
    }
    if (type === "gate") {
      return `Ворота: ${object.gate_id}
Группа ворот: ${object.gate_group}
Цикл машины: ${format(object.truck_cycle_hours)} ч
Палет с КТЯ на машину: ${format(object.kty_pallets_per_truck)}
Буфер накопления: ${object.staging_buffer}
Ёмкость накопления: ${object.staging_kty_pallets_min}–${object.staging_kty_pallets_max} палет с КТЯ`;
    }
    if (type === "corridor") {
      return `Коридор: ${object.corridor_id}
Тип: ${localizeSchemaValue(object.corridor_type)}
Направление: ${localizeSchemaValue(object.direction)}
Правило пересечения: ${localizeSchemaValue(object.crossing_policy)}`;
    }
    return `${localizeSchemaValue(type)}: ${id}`;
  }

  miniMap(records) {
    const context = this.context(records);
    const zones = this.graph.zones().filter((zone) => this.zoneVisible(zone)).map((zone) => {
      const box = this.graph.view(zone);
      const bottleneck = context.isBottleneck(zone);
      const active = context.activeZones.has(zone.zone_id);
      const cls = bottleneck ? "bottleneck" : active ? "active" : "idle";
      return `<rect class="${cls}" x="${box.x / 5.2}" y="${box.y / 5.2}" width="${box.width / 5.2}" height="${box.height / 5.2}" rx="2" />`;
    }).join("");
    const viewport = this.runtime.stateModel.viewport;
    const viewRect = `<rect class="viewport" x="${viewport.x * 246}" y="${viewport.y * 138}" width="${Math.max(12, viewport.width * 246)}" height="${Math.max(8, viewport.height * 138)}" rx="3" />`;
    return `<svg class="minimap-svg" viewBox="0 0 246 138" role="img" aria-label="Мини-карта планировки">${zones}${viewRect}</svg>`;
  }

  flowTokens(records) {
    return records
      .filter((record) => {
        const zone = this.graph.zoneById.get(record.stageId);
        return zone && this.zoneVisible(zone) && Boolean(this.graph.incomingConnection(record.stageId));
      })
      .slice(-18)
      .map((record, index) => {
      const connection = this.graph.incomingConnection(record.stageId);
      const rawPulse = ((this.runtime.clock.currentTime * Math.max(0.1, this.runtime.clock.speed) + index * 0.17) % 1);
      const pulse = 0.22 + rawPulse * 0.56;
      const point = connection
        ? pointAlongPolyline(this.graph.connectionPolyline(connection, index), pulse)
        : this.graph.center(record.stageId);
      const x = point.x;
      const y = point.y + ((index % 3) - 1) * 2;
      return `<circle cx="${x}" cy="${y}" r="6" class="flow-token ${record.kind}">
        <title>${escapeHtml(record.kind === "event" ? localizeEventType(record.type) : localizeOperation(record.type))} ${escapeHtml(localizePhase(record.phase))}</title>
      </circle>`;
      }).join("");
  }
}

class PlaybackRenderer {
  constructor(runtime) {
    this.runtime = runtime;
  }

  render() {
    this.renderLayerControls();
    this.renderLegend();
    const run = this.runtime.stateModel.run;
    if (!run) {
      $("playbackViewport").innerHTML = this.emptySvg();
      $("playbackStats").innerHTML = [["Время моделирования, ч", "-"], ["Ход воспроизведения", "-"], ["Текущее узкое место", "-"]]
        .map(([label, value]) => metricCard(label, value)).join("");
      renderObjectTable("playbackResourceTable", []);
      renderObjectTable("playbackRecordTable", []);
      $("playbackMiniMap").innerHTML = this.runtime.layoutRenderer.miniMap([]);
      $("playbackBottleneck").innerHTML = "Прогон не загружен.";
      $("playbackRecommendation").innerHTML = "Рекомендаций пока нет.";
      $("playbackValidation").innerHTML = "Результатов проверки пока нет.";
      $("playbackSelection").innerHTML = "Выполните прогон и выберите узел или ресурс.";
      return;
    }
    const records = this.runtime.filters.recordsAt(this.runtime.clock.currentTime, this.runtime);
    const recent = records.slice(-60);
    $("playbackStats").innerHTML = Object.entries(this.runtime.statistics.current(records))
      .map(([label, value]) => metricCard(label, value)).join("");
    $("playbackViewport").innerHTML = this.svg(records);
    this.runtime.updateViewportFromElement($("playbackViewport"), false);
    this.renderMiniMap(records);
    this.bindSvgSelection();
    this.renderSidePanels(records);
    this.renderResources(records);
    this.renderRecords(recent);
    $("playbackSlider").value = this.runtime.clock.maxTime ? Math.round((this.runtime.clock.currentTime / this.runtime.clock.maxTime) * 1000) : 0;
  }

  emptySvg() {
    return this.runtime.layoutRenderer.emptySvg();
  }

  svg(records) {
    return this.runtime.layoutRenderer.svg(records);
  }

  bindSvgSelection() {
    document.querySelectorAll("[data-layout-type]").forEach((node) => {
      node.addEventListener("click", () => {
        this.runtime.selection.select(node.dataset.layoutType, node.dataset.layoutId, this.runtime.stageDetails(node.dataset.layoutId));
        this.renderSidePanels(this.runtime.filters.recordsAt(this.runtime.clock.currentTime, this.runtime));
      });
      node.addEventListener("pointerenter", (event) => this.showTooltip(node, event));
      node.addEventListener("pointermove", (event) => this.moveTooltip(event));
      node.addEventListener("pointerleave", () => this.hideTooltip());
      node.addEventListener("focus", (event) => this.showTooltip(node, event));
      node.addEventListener("blur", () => this.hideTooltip());
    });
  }

  showTooltip(node, event) {
    const tooltip = $("layoutTooltip");
    tooltip.textContent = node.dataset.tooltip || `${localizeSchemaValue(node.dataset.layoutType)}: ${node.dataset.layoutId}`;
    tooltip.classList.add("visible");
    this.moveTooltip(event);
  }

  moveTooltip(event) {
    const tooltip = $("layoutTooltip");
    const x = Number.isFinite(event.clientX) ? event.clientX : window.innerWidth / 2;
    const y = Number.isFinite(event.clientY) ? event.clientY : 120;
    tooltip.style.left = `${Math.min(window.innerWidth - 340, x + 14)}px`;
    tooltip.style.top = `${Math.max(12, y + 14)}px`;
  }

  hideTooltip() {
    $("layoutTooltip").classList.remove("visible");
  }

  renderSidePanels(records) {
    const bottleneck = this.runtime.currentBottleneckForTime(this.runtime.clock.currentTime) || this.runtime.bottlenecks[0];
    const recommendation = this.runtime.recommendationFor(bottleneck);
    const acceptance = this.runtime.stateModel.run?.summary?.acceptance || {};
    $("playbackBottleneck").innerHTML = bottleneck
      ? `<dl><dt>Источник</dt><dd>${escapeHtml(localizeSchemaValue(bottleneck.source_type || ""))}: ${escapeHtml(localizeEntityLabel(bottleneck.source_id || ""))}</dd><dt>Причина</dt><dd>${escapeHtml(localizeBottleneckExplanation(bottleneck.explanation || bottleneck.reason || ""))}</dd><dt>Влияние</dt><dd>${format(bottleneck.impact_score)}</dd></dl>`
      : "Активных узких мест нет.";
    $("playbackRecommendation").innerHTML = recommendation
      ? `<dl><dt>Действие</dt><dd>${escapeHtml(localizeRecommendationAction(recommendation.action || ""))}</dd><dt>Ожидаемый эффект</dt><dd>${escapeHtml(localizeRecommendationBenefit(recommendation.expected_benefit || ""))}</dd><dt>Основание</dt><dd>${escapeHtml(recommendation.supporting_bottleneck || "")}</dd></dl>`
      : "Доступных рекомендаций нет.";
    $("playbackValidation").innerHTML = `<dl><dt>Состояние</dt><dd>${escapeHtml(localizeStatus(acceptance.status || "-"))}</dd><dt>Доверие</dt><dd>${format(acceptance.confidence)}</dd><dt>Предупреждения</dt><dd>${(this.runtime.stateModel.run?.calibration_report?.warnings || []).length}</dd></dl>`;
    $("playbackSelection").innerHTML = this.selectionHtml(records);
  }

  selectionHtml(records) {
    const selected = this.runtime.selection.selected;
    if (!selected) {
      return "Выберите узел схемы, ворота, буфер, коридор или оборудование, чтобы просмотреть связанные события.";
    }
    return `<dl>${this.runtime.selectionDetails(selected.type, selected.id, records)
      .map(([label, value]) => `<dt>${escapeHtml(label)}</dt><dd>${escapeHtml(String(value ?? "-"))}</dd>`)
      .join("")}</dl>`;
  }

  renderLayerControls() {
    $("playbackLayerControls").innerHTML = PLAYBACK_LAYERS.map(([key, label]) => {
      const checked = this.runtime.stateModel.layers[key] ? "checked" : "";
      return `<label><input type="checkbox" data-layer="${escapeHtml(key)}" ${checked} /> ${escapeHtml(label)}</label>`;
    }).join("");
  }

  renderLegend() {
    $("playbackLegend").innerHTML = Object.entries(CONNECTION_KINDS).map(([kind, label]) => {
      const layer = `${kind}Flow`;
      const active = this.runtime.stateModel.layers[layer] ? "active" : "";
      return `<button type="button" class="legend-item ${active}" data-legend-layer="${escapeHtml(layer)}"><span class="legend-line flow-${escapeHtml(kind)}"></span>${escapeHtml(label)}</button>`;
    }).join("");
  }

  renderMiniMap(records = null) {
    const currentRecords = records || this.runtime.filters.recordsAt(this.runtime.clock.currentTime, this.runtime);
    $("playbackMiniMap").innerHTML = this.runtime.layoutRenderer.miniMap(currentRecords);
  }

  renderResources(records) {
    const resourceRows = Array.from(this.runtime.resourceSnapshots(records).values()).slice(0, 40).map((resource) => ({
      "Ресурс": resource.id,
      "Состояние": localizeStatus(resource.state),
      "Загрузка": format(resource.utilization),
      "Занято": resource.busy,
      "Блокировки": resource.blocked,
      "События": resource.events
    }));
    renderObjectTable("playbackResourceTable", resourceRows);
  }

  renderRecords(records) {
    renderObjectTable("playbackRecordTable", records.slice(-40).reverse().map((record) => ({
      "Время": format(record.time),
      "Запись": record.kind === "event" ? "Событие" : "Операция",
      "Этап": record.stageId,
      "Тип": record.kind === "event" ? localizeEventType(record.type) : localizeOperation(record.type),
      "Фаза": localizePhase(record.phase),
      "Очередь": record.queueId,
      "Ресурс": record.resourceIds.join(", "),
      "Результат": localizeStatus(record.result)
    })));
  }
}

class TimelinePlayer {
  constructor(runtime) {
    this.runtime = runtime;
    this.frame = null;
  }

  play() {
    if (!this.runtime.stateModel.run) {
      showToast("Сначала выполните моделирование.");
      return;
    }
    this.runtime.clock.running = true;
    this.frame = window.requestAnimationFrame((time) => this.loop(time));
  }

  pause() {
    this.runtime.clock.running = false;
    if (this.frame !== null) {
      window.cancelAnimationFrame(this.frame);
      this.frame = null;
    }
    this.runtime.render();
  }

  loop(timestamp) {
    if (this.runtime.clock.tick(timestamp)) {
      this.runtime.render();
    }
    if (this.runtime.clock.running) {
      this.frame = window.requestAnimationFrame((time) => this.loop(time));
    }
  }
}

class PlaybackController {
  constructor(runtime) {
    this.runtime = runtime;
  }

  reset() {
    this.runtime.clock.jump(0);
    this.runtime.player.pause();
  }

  step() {
    const step = this.runtime.clock.maxTime ? this.runtime.clock.maxTime / 50 : 0.1;
    this.runtime.clock.jump(this.runtime.clock.currentTime + step);
    this.runtime.render();
  }
}

class PlaybackRuntime {
  constructor() {
    this.clock = new PlaybackClock();
    this.stateModel = new PlaybackState();
    this.filters = new PlaybackFilters(this.stateModel);
    this.speedController = new PlaybackSpeedController(this.clock);
    this.selection = new PlaybackSelection();
    this.statistics = new PlaybackStatistics(this);
    this.layoutRenderer = new LayoutRenderer(this);
    this.renderer = new PlaybackRenderer(this);
    this.player = new TimelinePlayer(this);
    this.controller = new PlaybackController(this);
    this.bottlenecks = [];
    this.recommendations = [];
  }

  async loadLayoutSchema() {
    const schema = await api.get("/api/layout/schema");
    this.layoutRenderer.load(schema);
  }

  load(run) {
    this.player.pause();
    this.stateModel.load(run);
    this.bottlenecks = run?.analytics?.bottlenecks || [];
    this.recommendations = run?.analytics?.recommendations || [];
    const maxTime = Math.max(0, ...this.stateModel.records.map((record) => record.time), Number(run?.summary?.virtual_time || 0));
    this.clock.reset(maxTime);
    this.selection.selected = null;
  }

  play() {
    this.player.play();
  }

  pause() {
    this.player.pause();
  }

  reset() {
    this.controller.reset();
  }

  step() {
    this.controller.step();
  }

  jumpToBeginning() {
    this.clock.jump(0);
    this.render();
  }

  jumpToEnd() {
    this.clock.jump(this.clock.maxTime);
    this.render();
  }

  scrub(value) {
    const ratio = clamp(value / 1000, 0, 1);
    this.clock.jump(this.clock.maxTime * ratio);
    this.render();
  }

  setSpeed(speed) {
    this.speedController.setSpeed(speed);
  }

  setFilter(filter) {
    this.stateModel.filter = filter;
    this.render();
  }

  setHeatmap(heatmap) {
    this.stateModel.heatmap = heatmap;
    this.render();
  }

  updateViewportFromElement(element, renderMiniMap = true) {
    if (!element) {
      return;
    }
    const scrollWidth = Math.max(1, element.scrollWidth || element.clientWidth || 1);
    const scrollHeight = Math.max(1, element.scrollHeight || element.clientHeight || 1);
    this.stateModel.viewport = {
      x: clamp((element.scrollLeft || 0) / scrollWidth, 0, 1),
      y: clamp((element.scrollTop || 0) / scrollHeight, 0, 1),
      width: clamp((element.clientWidth || scrollWidth) / scrollWidth, 0, 1),
      height: clamp((element.clientHeight || scrollHeight) / scrollHeight, 0, 1)
    };
    if (renderMiniMap) {
      this.renderer.renderMiniMap();
    }
  }

  setZoom(zoom) {
    this.stateModel.zoom = PLAYBACK_ZOOM_FACTORS[zoom] !== undefined ? zoom : "fit";
    this.render();
  }

  setLayer(layer, visible) {
    if (this.stateModel.layers[layer] === undefined) {
      return;
    }
    this.stateModel.layers[layer] = Boolean(visible);
    this.render();
  }

  toggleLayer(layer) {
    if (this.stateModel.layers[layer] === undefined) {
      return;
    }
    this.stateModel.layers[layer] = !this.stateModel.layers[layer];
    this.render();
  }

  applyDefaultView() {
    this.stateModel.applyLayers(PLAYBACK_DEFAULT_LAYERS);
    this.stateModel.zoom = "fit";
    this.stateModel.presentationMode = false;
    $("playbackZoom").value = "fit";
    this.render();
  }

  applyPresentationView() {
    this.stateModel.applyLayers(PLAYBACK_PRESENTATION_LAYERS);
    this.stateModel.zoom = "fit";
    this.stateModel.presentationMode = true;
    $("playbackZoom").value = "fit";
    this.render();
  }

  render() {
    this.renderer.render();
  }

  currentBottleneckForTime(time) {
    return this.bottlenecks.find((item) => {
      const start = Number(item.start_time || 0);
      const finish = item.finish_time === null || item.finish_time === undefined ? Infinity : Number(item.finish_time);
      return time >= start && time <= finish;
    });
  }

  recommendationFor(bottleneck) {
    if (!bottleneck) {
      return this.recommendations[0];
    }
    return this.recommendations.find((item) => item.supporting_bottleneck === bottleneck.bottleneck_id) || this.recommendations[0];
  }

  heatValue(stageId) {
    const selected = this.stateModel.heatmap;
    if (selected === "none") {
      return null;
    }
    const datasets = this.stateModel.run?.heatmaps || [];
    const dataset = datasets.find((item) => String(item.heatmap_type || "").toLowerCase().includes(selected));
    const cells = dataset?.cells || [];
    const matching = cells.filter((cell) => stageFor(String(cell.id || cell.label || "")) === stageId);
    if (!matching.length) {
      return 0;
    }
    return Math.max(...matching.map((cell) => Number(cell.value || cell.utilization || 0)));
  }

  averageUtilization() {
    const datasets = this.stateModel.run?.heatmaps || [];
    const cells = datasets.flatMap((dataset) => dataset.cells || []);
    const values = cells.map((cell) => Number(cell.value || cell.utilization || 0)).filter((value) => Number.isFinite(value));
    return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : 0;
  }

  stageDetails(stageId) {
    const zone = this.layoutRenderer.graph.zoneById.get(stageId);
    return {
      heat: this.heatValue(stageId),
      zone_type: zone?.zone_type,
      zone_name: zone?.zone_name,
      bottleneck: this.bottlenecks.find((item) => stageMatchesBottleneck(zone, item))
    };
  }

  selectionDetails(type, id, records) {
    const graph = this.layoutRenderer.graph;
    const object = graph.object(type, id);
    const stageRecords = records.filter((record) => record.stageId === id);
    const queues = Array.from(new Set(stageRecords.map((record) => record.queueId).filter(Boolean))).join(", ") || "-";
    if (!object) {
      return [["Тип", localizeSchemaValue(type)], ["Идентификатор", id], ["События", stageRecords.length], ["Очереди", queues]];
    }
    if (type === "zone") {
      const incoming = graph.connections().filter((connection) => connection.to_zone === id).map((connection) => connection.connection_id);
      const outgoing = graph.connections().filter((connection) => connection.from_zone === id).map((connection) => connection.connection_id);
      const connectedZones = new Set([
        ...(object.adjacent_zones || []),
        ...outgoing.map((connectionId) => graph.connectionById.get(connectionId)?.to_zone).filter(Boolean),
        ...incoming.map((connectionId) => graph.connectionById.get(connectionId)?.from_zone).filter(Boolean)
      ]);
      const bottleneck = this.bottlenecks.find((item) => graph.stageMatchesBottleneck(object, item));
      const recommendation = this.recommendationFor(bottleneck);
      const acceptance = this.stateModel.run?.summary?.acceptance || {};
      return [
        ["Тип", "Зона"],
        ["Идентификатор", object.zone_id],
        ["Название", localizeSchemaValue(object.zone_name)],
        ["Назначение", localizeSchemaValue(object.role)],
        ["Производительность", formatCapacity(object.capacity)],
        ["Сигнал KPI", `загрузка ${format(this.heatValue(id))}, событий очереди ${stageRecords.length}`],
        ["Класс потока", localizeSchemaValue(object.flow_class)],
        ["Класс расстояния", localizeSchemaValue(object.distance_class)],
        ["Входящие связи", incoming.join(", ") || "-"],
        ["Исходящие связи", outgoing.join(", ") || "-"],
        ["Связанные зоны", Array.from(connectedZones).join(", ") || "-"],
        ["Связанное оборудование", (object.equipment || []).join(", ") || "-"],
        ["Связанные буферы", (object.buffers || []).join(", ") || "-"],
        ["Связь с узким местом", bottleneck ? `Узкое место ${bottleneck.bottleneck_id || bottleneck.source_id}` : "Активных признаков узкого места нет"],
        ["Статистика хронологии", `${stageRecords.length} событий, очереди: ${queues}`],
        ["Рекомендация", recommendation ? localizeRecommendationAction(recommendation.action) : "-"],
        ["Проверка", localizeStatus(acceptance.status || "-")]
      ];
    }
    if (type === "connection") {
      return [
        ["Тип", "Связь"],
        ["Идентификатор", object.connection_id],
        ["Класс потока", localizeSchemaValue(object.flow_class)],
        ["Вид потока", CONNECTION_KINDS[graph.connectionKind(object)]],
        ["Вес потока", format(object.flow_weight)],
        ["Способ перемещения", localizeSchemaValue(object.transport_mode)],
        ["Класс расстояния", localizeSchemaValue(object.distance_class)],
        ["Приоритет", format(object.priority)],
        ["Источник времени перемещения", localizeMatrixReference(object.travel_cost_reference, "travel")],
        ["Источник смежности", localizeMatrixReference(object.relationship_reference, "relationship")]
      ];
    }
    if (type === "equipment") {
      const resource = this.resourceSnapshots(records).get(id);
      return [
        ["Тип", "Оборудование"],
        ["Идентификатор", object.equipment_id],
        ["Тип оборудования", localizeSchemaValue(object.equipment_type)],
        ["Текущее состояние", resource ? localizeStatus(resource.state) : "Неактивно в текущем интервале"],
        ["Производительность", localizeCapacityReference(object.capacity_reference)],
        ["Количество", localizeCapacityReference(object.count_reference)],
        ["Назначенные зоны", (object.zone_refs || []).join(", ") || "-"],
        ["Загрузка", format(resource?.utilization)],
        ["Техническое состояние", resource?.state === "repair" ? "Ремонт" : "Норма"]
      ];
    }
    if (type === "buffer") {
      const producer = firstZoneRef(object.producer_zone);
      const consumer = firstZoneRef(object.consumer_zone);
      const occupancy = records.filter((record) => record.queueId === object.buffer_id || record.stageId === consumer).length;
      return [
        ["Тип", "Буфер"],
        ["Идентификатор", object.buffer_id],
        ["Тип буфера", localizeSchemaValue(object.buffer_type)],
        ["Зона-источник", object.producer_zone],
        ["Зона-получатель", object.consumer_zone],
        ["Ёмкость", localizeCapacityReference(object.capacity_reference)],
        ["Текущий сигнал заполнения", occupancy],
        ["Класс потока", localizeSchemaValue(object.flow_class)],
        ["Риск блокировки", occupancy > 10 ? "Повышенный" : "Норма"],
        ["Основная зона-источник", producer],
        ["Основная зона-получатель", consumer]
      ];
    }
    if (type === "gate") {
      return [
        ["Тип", "Ворота"],
        ["Идентификатор", object.gate_id],
        ["Группа ворот", object.gate_group],
        ["Текущая машина", "Определяется по событиям отгрузки"],
        ["Загрузка", format(this.heatValue(object.gate_group))],
        ["Назначенные маршруты", "Маршрутные группы сценария"],
        ["Буфер накопления", object.staging_buffer],
        ["Цикл машины", `${format(object.truck_cycle_hours)} ч`],
        ["Палет с КТЯ на машину", object.kty_pallets_per_truck],
        ["Ёмкость накопления", `${object.staging_kty_pallets_min}–${object.staging_kty_pallets_max} палет с КТЯ`]
      ];
    }
    if (type === "corridor") {
      return [
        ["Тип", "Коридор"],
        ["Идентификатор", object.corridor_id],
        ["Тип коридора", localizeSchemaValue(object.corridor_type)],
        ["Направление", localizeSchemaValue(object.direction)],
        ["Правило пересечения", localizeSchemaValue(object.crossing_policy)],
        ["Маршрут по зонам", (object.zone_refs || []).join(", ")],
        ["Запрещённые пересечения", (object.forbidden_crossings || []).map(localizeSchemaValue).join(", ") || "-"]
      ];
    }
    return [["Тип", localizeSchemaValue(type)], ["Идентификатор", id]];
  }

  resourceSnapshots(records) {
    const snapshots = new Map();
    records.forEach((record) => {
      record.resourceIds.forEach((resourceId) => {
        const key = resourceId || "неизвестный-ресурс";
        const snapshot = snapshots.get(key) || { id: key, state: "idle", utilization: 0, busy: 0, blocked: 0, events: 0 };
        snapshot.events += 1;
        if (record.phase.includes("blocked") || record.text.includes("blocked")) {
          snapshot.state = "blocked";
          snapshot.blocked += 1;
        } else if (record.phase.includes("repair") || record.text.includes("repair")) {
          snapshot.state = "repair";
        } else if (record.phase.includes("failed") || record.text.includes("fail")) {
          snapshot.state = "failed";
        } else if (record.phase || record.kind === "operation") {
          snapshot.state = "busy";
          snapshot.busy += 1;
        }
        snapshot.utilization = Math.min(1, snapshot.busy / Math.max(1, snapshot.events));
        snapshots.set(key, snapshot);
      });
    });
    return snapshots;
  }
}

async function loadJsonExport() {
  if (!state.currentRunId) {
    showToast("Нет текущего прогона.");
    return;
  }
  const data = await api.get(`/api/results/${state.currentRunId}/export/json`);
  $("exportOutput").textContent = JSON.stringify(data, null, 2);
}

async function loadCsvExport() {
  if (!state.currentRunId) {
    showToast("Нет текущего прогона.");
    return;
  }
  const response = await fetch(`/api/results/${state.currentRunId}/export/csv`);
  if (!response.ok) {
    throw new Error(await response.text());
  }
  $("exportOutput").textContent = await response.text();
}

function metricCard(label, value) {
  return `<article class="metric-card"><div class="label">${escapeHtml(label)}</div><div class="value">${escapeHtml(String(value ?? "-"))}</div></article>`;
}

function renderKeyValueTable(tableId, values) {
  $(tableId).innerHTML = Object.entries(values).map(([key, value]) => `<tr><th>${escapeHtml(key)}</th><td>${escapeHtml(String(value))}</td></tr>`).join("");
}

function renderObjectTable(tableId, rows) {
  if (!rows.length) {
    $(tableId).innerHTML = "<tbody><tr><td>Данных пока нет</td></tr></tbody>";
    return;
  }
  const columns = Object.keys(rows[0]);
  renderTable(tableId, columns, rows.map((row) => columns.map((column) => row[column])));
}

function renderTable(tableId, columns, rows) {
  const head = `<thead><tr>${columns.map((column) => `<th>${escapeHtml(column)}</th>`).join("")}</tr></thead>`;
  const body = rows.length
    ? rows.map((row) => `<tr>${row.map((value) => `<td>${escapeHtml(String(value ?? ""))}</td>`).join("")}</tr>`).join("")
    : `<tr><td colspan="${columns.length}">Данных пока нет</td></tr>`;
  $(tableId).innerHTML = `${head}<tbody>${body}</tbody>`;
}

function kpiValue(analytics, name) {
  return format(analytics?.kpis?.[name]?.entire_simulation?.value);
}

function kpiEntire(run, name) {
  return run?.analytics?.kpis?.[name]?.entire_simulation?.value ?? 0;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function firstZoneRef(value) {
  if (Array.isArray(value)) return value[0] || "";
  return String(value || "").split(",").map((part) => part.trim()).filter(Boolean)[0] || "";
}

function shortLabel(value, length) {
  const text = String(value || "");
  return text.length > length ? `${text.slice(0, Math.max(1, length - 1))}…` : text;
}

function wrapLabel(value, lineLength, maxLines = 2) {
  const words = String(value || "").trim().split(/\s+/).filter(Boolean);
  if (!words.length) return [""];
  const lines = [];
  for (const word of words) {
    const current = lines[lines.length - 1];
    if (!current || (current.length + word.length + 1 > lineLength && lines.length < maxLines)) {
      lines.push(word);
    } else {
      lines[lines.length - 1] = `${current} ${word}`;
    }
  }
  if (lines.length > maxLines) {
    const retained = lines.slice(0, maxLines);
    retained[maxLines - 1] = shortLabel(lines.slice(maxLines - 1).join(" "), lineLength);
    return retained;
  }
  return lines.map((line) => shortLabel(line, lineLength));
}

function formatCapacity(capacity) {
  if (!capacity) {
    return "-";
  }
  if (typeof capacity === "string" || typeof capacity === "number") {
    return localizeCapacityReference(capacity);
  }
  const reference = capacity.reference || capacity.capacity_reference || "-";
  const localizedReference = localizeCapacityReference(reference);
  const localizedUnit = capacity.unit ? localizeUnit(capacity.unit) : "";
  const alreadyContainsUnit = localizedUnit && (
    localizedReference.toLowerCase().includes(localizedUnit.toLowerCase())
    || (localizedReference.includes("/ч") && localizedUnit.includes("/ч"))
  );
  return `${localizedReference}${localizedUnit && !alreadyContainsUnit ? ` · ${localizedUnit}` : ""}`;
}

function rectanglesOverlap(left, right) {
  return left.x < right.x + right.width
    && left.x + left.width > right.x
    && left.y < right.y + right.height
    && left.y + left.height > right.y;
}

function pointAlongPolyline(points, ratio) {
  if (!points.length) {
    return { x: 0, y: 0 };
  }
  if (points.length === 1) {
    return points[0];
  }
  const segments = [];
  let total = 0;
  for (let index = 1; index < points.length; index += 1) {
    const start = points[index - 1];
    const end = points[index];
    const length = Math.hypot(end.x - start.x, end.y - start.y);
    segments.push({ start, end, length });
    total += length;
  }
  let distance = clamp(ratio, 0, 1) * total;
  for (const segment of segments) {
    if (distance <= segment.length || segment === segments[segments.length - 1]) {
      const local = segment.length ? distance / segment.length : 0;
      return {
        x: segment.start.x + (segment.end.x - segment.start.x) * local,
        y: segment.start.y + (segment.end.y - segment.start.y) * local
      };
    }
    distance -= segment.length;
  }
  return points[points.length - 1];
}

function stageFor(text) {
  return state.playback?.layoutRenderer?.graph?.zoneFor(text) || "";
}

function zoneType(zoneId) {
  const zone = state.playback?.layoutRenderer?.graph?.zoneById?.get(zoneId);
  return String(zone?.zone_type || zoneId || "").toLowerCase();
}

function stageMatchesBottleneck(stage, bottleneck) {
  return Boolean(state.playback?.layoutRenderer?.graph?.stageMatchesBottleneck(stage, bottleneck));
}

function format(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  if (typeof value === "number") {
    return new Intl.NumberFormat("ru-RU", {
      maximumFractionDigits: 3,
      minimumFractionDigits: 0,
      useGrouping: true
    }).format(value);
  }
  if (typeof value === "boolean") return value ? "Да" : "Нет";
  return String(value);
}

function heatColor(value) {
  const bounded = Math.max(0, Math.min(1, Number(value) || 0));
  if (bounded > 0.8) {
    return "#a43838";
  }
  if (bounded > 0.55) {
    return "#a46410";
  }
  if (bounded > 0.25) {
    return "#2156a3";
  }
  return "#1d7a58";
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    "\"": "&quot;",
    "'": "&#039;"
  }[char]));
}

initialize();
