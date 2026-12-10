import React, { useState } from 'react';
import { ShieldCheck, Send } from 'lucide-react';
import { ReviewRecord } from '../lib/expressLogic';
import { REVIEW_CATEGORY_I18N, UiLang } from '../lib/i18n';

interface ReviewsAiViewProps {
  reviews: ReviewRecord[];
  lang: UiLang;
  onReviewCreated: (review: ReviewRecord) => void;
}

const SAMPLE_PROMPTS: Record<UiLang, Array<{ label: string; text: string }>> = {
  ru: [
    {
      label: 'Пример: Сбой Kaspi + Телефон',
      text: 'Оплата через Kaspi QR прошла дважды, перезвоните мне +7 701 555 44 33 или напишите fan@mail.kz',
    },
    {
      label: 'Пример: Холодный бургер + Телефон',
      text: 'Бургер оказался холодным на выдаче, мой номер 8 777 123 45 67',
    },
    {
      label: 'Пример: Ошибка приложения',
      text: 'После подтверждения оплаты экран завис и кнопка закрытия не сработала',
    },
  ],
  kz: [
    {
      label: 'Мысал: Kaspi төлемі + Телефон',
      text: 'Kaspi QR төлемі екі рет өтті, маған +7 701 555 44 33 немесе fan@mail.kz арқылы хабарласыңыз',
    },
    {
      label: 'Мысал: Суық бургер + Телефон',
      text: 'Бургер суық болып шықты, менің нөмірім 8 777 123 45 67',
    },
    {
      label: 'Мысал: Қосымша қатесі',
      text: 'Төлемнен кейін экран қатып қалды және батырма басылмады',
    },
  ],
};

export const ReviewsAiView: React.FC<ReviewsAiViewProps> = ({ reviews, lang, onReviewCreated }) => {
  const isKz = lang === 'kz';
  const catLabels = REVIEW_CATEGORY_I18N[lang];
  const [orderCode, setOrderCode] = useState('');
  const [text, setText] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const trimmedCode = orderCode.trim();
    if (trimmedCode && !/^\d{5}$/.test(trimmedCode)) {
      setError(
        isKz
          ? 'Тапсырыс нөмірі дәл 5 саннан тұруы керек (мысалы, 48291).'
          : 'Код заказа должен состоять ровно из 5 цифр (например, 48291).'
      );
      return;
    }
    if (text.trim().length < 3) {
      setError(isKz ? 'Пікір мәтінін енгізіңіз (кемінде 3 таңба).' : 'Введите текст отзыва (минимум 3 символа).');
      return;
    }
    setSubmitting(true);
    try {
      const response = await fetch('/api/reviews', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: text.trim(),
          order_code: trimmedCode || null,
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        setError(data.detail || (isKz ? 'Пікірді сақтау мүмкін болмады.' : 'Не удалось сохранить отзыв.'));
        return;
      }
      setText('');
      setOrderCode('');
      onReviewCreated(data);
    } catch {
      setError(isKz ? 'Пікір жіберу кезінде желі қатесі орын алды.' : 'Ошибка сети при отправке отзыва.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-neutral-950 tracking-tight">
          {isKz ? 'Жанкүйерлер пікірлері' : 'Отзывы болельщиков'}
        </h1>
        <p className="text-sm text-neutral-600 mt-1 max-w-3xl">
          {isKz
            ? 'Тапсырыс туралы әсеріңізбен бөлісіңіз — жүйе жеке байланыс деректерін (телефон мен email) автоматты түрде жасырып, өтінішті тиісті қызметке бағыттайды.'
            : 'Поделитесь впечатлением о заказе — система автоматически скроет личные контакты (телефон и email) и направит обращение в нужную службу стадиона.'}
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <form
          onSubmit={handleSubmit}
          className="lg:col-span-5 bg-white border border-neutral-200 rounded-xl p-6 space-y-5"
          noValidate
        >
          <div className="space-y-1">
            <h2 className="text-lg font-bold text-neutral-950">
              {isKz ? 'Пікір қалдыру' : 'Оставить отзыв'}
            </h2>
            <p className="text-xs text-neutral-500">
              {isKz ? (
                <>
                  Телефон нөмірі автоматты түрде{' '}
                  <code className="font-mono text-neutral-800">[PHONE_REDACTED]</code> деп жасырылады.
                </>
              ) : (
                <>
                  Попробуйте указать номер телефона — он заменится на{' '}
                  <code className="font-mono text-neutral-800">[PHONE_REDACTED]</code>.
                </>
              )}
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {SAMPLE_PROMPTS[lang].map((sample) => (
              <button
                key={sample.label}
                type="button"
                onClick={() => setText(sample.text)}
                className="px-3 py-1.5 text-xs font-medium text-neutral-700 bg-neutral-100 rounded-md hover:bg-neutral-200 transition-colors cursor-pointer"
              >
                {sample.label}
              </button>
            ))}
          </div>

          <div>
            <label
              htmlFor="review-order-code"
              className="block text-xs font-medium text-neutral-700 mb-1.5"
            >
              {isKz ? 'Тапсырыс коды (міндетті емес)' : 'Код заказа (необязательно)'}
            </label>
            <input
              id="review-order-code"
              type="text"
              inputMode="numeric"
              maxLength={5}
              pattern="\d{5}"
              value={orderCode}
              onChange={(e) => setOrderCode(e.target.value.replace(/\D/g, '').slice(0, 5))}
              placeholder={isKz ? '5 сан, мысалы 48291' : '5 цифр, например 48291'}
              className="w-full px-3.5 py-2.5 text-sm font-mono bg-white border border-neutral-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-600/20 focus:border-red-600"
            />
          </div>

          <div>
            <label
              htmlFor="review-text"
              className="block text-xs font-medium text-neutral-700 mb-1.5"
            >
              {isKz ? 'Пікір мәтіні' : 'Текст отзыва'}
            </label>
            <textarea
              id="review-text"
              rows={4}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={
                isKz
                  ? 'Тағам сапасы, Kaspi QR төлемі, қосымша немесе қызмет көрсету туралы жазыңыз...'
                  : 'Напишите о качестве еды, оплате Kaspi QR, приложении или работе стойки...'
              }
              className="w-full px-3.5 py-2.5 text-sm bg-white border border-neutral-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-600/20 focus:border-red-600"
            />
          </div>

          {error && (
            <p role="alert" className="text-xs font-medium text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full inline-flex items-center justify-center gap-2 px-4 py-3 text-sm font-semibold text-white bg-neutral-900 rounded-lg hover:bg-neutral-800 transition-colors cursor-pointer disabled:opacity-50"
          >
            <Send className="w-4 h-4" aria-hidden="true" />
            <span>
              {submitting
                ? isKz
                  ? 'Жіберілуде...'
                  : 'Обработка...'
                : isKz
                  ? 'Пікір жіберу'
                  : 'Отправить отзыв'}
            </span>
          </button>
        </form>

        <section className="lg:col-span-7 bg-white border border-neutral-200 rounded-xl overflow-hidden">
          <div className="px-6 py-4 border-b border-neutral-200 flex items-center justify-between">
            <h2 className="text-base font-bold text-neutral-950">
              {isKz ? 'Жанкүйерлер пікірлері' : 'Лента отзывов'}
            </h2>
            <span className="font-mono text-xs text-neutral-500 tabular-nums">
              {isKz ? 'Барлығы' : 'Всего'}: {reviews.length}
            </span>
          </div>

          <ul className="divide-y divide-neutral-100" data-testid="reviews-list">
            {reviews.map((rev) => (
              <li key={rev.id} className="p-6 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="flex items-center gap-2 text-neutral-600">
                    <span className="font-semibold text-neutral-950">
                      {catLabels[rev.ai_category] ?? rev.ai_category}
                    </span>
                    <span aria-hidden="true">·</span>
                    <span className="font-mono tabular-nums">
                      {isKz ? 'Дәлдік' : 'Уверенность'} {Math.round(rev.confidence * 100)}%
                    </span>
                    {rev.order_code && (
                      <>
                        <span aria-hidden="true">·</span>
                        <span className="font-mono">
                          {isKz ? 'Тапсырыс' : 'Заказ'} #{rev.order_code}
                        </span>
                      </>
                    )}
                  </div>

                  <div className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-700">
                    <ShieldCheck className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>
                      {rev.pii_masked
                        ? isKz
                          ? 'Байланыс жасырылды'
                          : 'Контакты скрыты'
                        : isKz
                          ? 'Деректер қорғалған'
                          : 'Данные защищены'}
                    </span>
                  </div>
                </div>

                <p className="text-sm text-neutral-800 leading-relaxed">{rev.redacted_text}</p>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
};
