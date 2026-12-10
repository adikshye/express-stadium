import React from 'react';
import { ShoppingBag } from 'lucide-react';

export type ActiveTab = 'storefront' | 'reviews';
export type UiLang = 'ru' | 'kz';

interface TopBarProps {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  cartCount: number;
  onCartClick: () => void;
  lang: UiLang;
  onToggleLang: (lang: UiLang) => void;
}

const NAV_LABELS: Record<UiLang, Record<ActiveTab, string>> = {
  ru: { storefront: 'Меню', reviews: 'Отзывы' },
  kz: { storefront: 'Мәзір', reviews: 'Пікірлер' },
};

const NAV_IDS: ActiveTab[] = ['storefront', 'reviews'];

export const TopBar: React.FC<TopBarProps> = ({
  activeTab,
  onSelectTab,
  cartCount,
  onCartClick,
  lang,
  onToggleLang,
}) => {
  const labels = NAV_LABELS[lang];
  return (
    <header className="md:sticky md:top-0 z-30 bg-white/95 backdrop-blur border-b border-neutral-200">
      <div className="max-w-[1200px] mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4 sm:gap-8">
        <button
          type="button"
          onClick={() => onSelectTab('storefront')}
          className="font-display text-xl font-extrabold tracking-tight text-neutral-900 whitespace-nowrap shrink-0 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-600"
        >
          Express
        </button>

        <nav
          aria-label="Основная навигация"
          className="hidden md:flex items-center gap-7"
        >
          {NAV_IDS.map((id) => {
            const isActive = activeTab === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => onSelectTab(id)}
                aria-current={isActive ? 'page' : undefined}
                className={`relative py-2 text-sm font-medium transition-colors whitespace-nowrap shrink-0 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-600 ${
                  isActive
                    ? 'text-neutral-950 font-semibold'
                    : 'text-neutral-500 hover:text-neutral-900'
                }`}
              >
                {labels[id]}
                {isActive && (
                  <span
                    aria-hidden="true"
                    className="absolute inset-x-0 bottom-0 h-0.5 bg-red-600"
                  />
                )}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2.5 shrink-0">
          <div
            role="group"
            aria-label="Язык интерфейса"
            className="inline-flex items-center p-0.5 bg-neutral-100 rounded-lg border border-neutral-200"
          >
            {(['ru', 'kz'] as const).map((code) => (
              <button
                key={code}
                type="button"
                onClick={() => onToggleLang(code)}
                className={`px-2 py-1 text-[11px] font-bold uppercase rounded-md transition-colors cursor-pointer ${
                  lang === code
                    ? 'bg-white text-neutral-950 shadow-2xs'
                    : 'text-neutral-500 hover:text-neutral-800'
                }`}
              >
                {code}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={onCartClick}
            className="inline-flex items-center gap-2 px-4 py-2 text-sm font-semibold text-white bg-red-600 rounded-lg hover:bg-red-700 active:scale-[0.99] transition-all whitespace-nowrap shrink-0 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-600"
          >
            <ShoppingBag className="w-4 h-4" aria-hidden="true" />
            <span>{lang === 'kz' ? 'Себет' : 'Корзина'}</span>
            <span className="font-mono tabular-nums" data-testid="header-cart-count">
              ({cartCount})
            </span>
          </button>
        </div>
      </div>

      {/* Mobile navigation bar */}
      <nav
        aria-label="Мобильная навигация"
        className="md:hidden grid grid-cols-2 border-t border-neutral-100 px-2"
      >
        {NAV_IDS.map((id) => {
          const isActive = activeTab === id;
          return (
            <button
              key={id}
              type="button"
              onClick={() => onSelectTab(id)}
              aria-current={isActive ? 'page' : undefined}
              className={`relative py-2.5 text-xs font-medium text-center whitespace-nowrap transition-colors cursor-pointer ${
                isActive ? 'text-neutral-950 font-semibold' : 'text-neutral-500'
              }`}
            >
              {labels[id]}
              {isActive && (
                <span aria-hidden="true" className="absolute inset-x-3 bottom-0 h-0.5 bg-red-600" />
              )}
            </button>
          );
        })}
      </nav>
    </header>
  );
};
