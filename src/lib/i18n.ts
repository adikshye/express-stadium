import { OrderStatus, ReviewCategory } from './expressLogic';

export type UiLang = 'ru' | 'kz';

export const CATEGORY_LABELS: Record<UiLang, Record<string, string>> = {
  ru: {
    Все: 'Все',
    Бургеры: 'Бургеры',
    Комбо: 'Комбо',
    Закуски: 'Закуски',
    Напитки: 'Напитки',
  },
  kz: {
    Все: 'Барлығы',
    Бургеры: 'Бургерлер',
    Комбо: 'Комбо',
    Закуски: 'Тіскебасар',
    Напитки: 'Сусындар',
  },
};

export const MENU_KZ_BY_ID: Record<
  number,
  { name: string; description: string; tag?: string }
> = {
  1: {
    name: 'Express Smash Бургері',
    description:
      'Қос сиыр котлеті, чеддер ірімшігі, маринадталған қияр және бриошь тоқашындағы фирмалық соус.',
    tag: 'Матч хиті',
  },
  2: {
    name: 'Стадион Гриль Хот-догы',
    description:
      'Грильдегі сиыр шұжығы, карамельденген пияз, қытырлақ шалот және дәнді қыша.',
    tag: 'Жылдам беру',
  },
  3: {
    name: 'BBQ қанаттары + Фри картобы',
    description:
      'BBQ соусындағы қытырлақ тауық қанаттары, алтын түсті фри картобы және сарымсақ соусы.',
    tag: 'Достармен бірге',
  },
  4: {
    name: 'Жанкүйер Комбосы',
    description: 'Express Smash Бургері, қытырлақ фри картобы және салқындатылған сусын 0.5 л.',
    tag: '450 ₸ үнем',
  },
  5: {
    name: 'Жидек Лимонады / Кола 0.5 л',
    description: 'Мұз бен жаңа лимон қосылған салқындатылған газдалған сусын, қақпақты стақанда.',
  },
  6: {
    name: 'Фри картобы XL',
    description: 'Теңіз тұзы мен дәмдеуіштер қосылған қытырлақ картоп, трибунаға ыңғайлы қорапта.',
  },
};

export const STATUS_LABELS_I18N: Record<UiLang, Record<OrderStatus, string>> = {
  ru: {
    new: 'Принят',
    in_progress: 'Готовится',
    ready: 'Готов к выдаче',
    completed: 'Выдан',
    cancelled: 'Отменён',
  },
  kz: {
    new: 'Қабылданды',
    in_progress: 'Дайындалуда',
    ready: 'Алуға дайын',
    completed: 'Берілді',
    cancelled: 'Бас тартылды',
  },
};

export const REVIEW_CATEGORY_I18N: Record<UiLang, Record<ReviewCategory | string, string>> = {
  ru: {
    'Food Quality': 'Качество еды',
    'Payment Issue': 'Оплата',
    Staff: 'Персонал',
    'App Bug': 'Приложение',
    'не уверен': 'Не определено (на проверке)',
    manual_triage: 'На проверке',
  },
  kz: {
    'Food Quality': 'Тағам сапасы',
    'Payment Issue': 'Төлем',
    Staff: 'Қызметкерлер',
    'App Bug': 'Қосымша',
    'не уверен': 'Санаты анықталмады (тексеруде)',
    manual_triage: 'Тексеруде',
  },
};
