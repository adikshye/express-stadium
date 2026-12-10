import React, { useCallback, useEffect, useState } from 'react';
import { ActiveTab, TopBar, UiLang } from './components/TopBar';
import { CartEntry, StorefrontView } from './components/StorefrontView';
import { SellerKanbanView } from './components/SellerKanbanView';
import { SellerLoginView } from './components/SellerLoginView';
import { SellerZReportView } from './components/SellerZReportView';
import { ReviewsAiView } from './components/ReviewsAiView';
import {
  AuditLogEntry,
  MENU_ITEMS,
  MenuItem,
  OrderRecord,
  ReviewRecord,
  WIP_LIMIT,
} from './lib/expressLogic';

const CART_STORAGE_KEY = 'express_stadium_cart_v2';
const RECENT_ORDERS_KEY = 'express_stadium_recent_orders_v2';
const SELLER_AUTH_KEY = 'express_seller_auth_v1';

function isSellerPath(): boolean {
  return typeof window !== 'undefined' && window.location.pathname.startsWith('/seller');
}

function readStoredJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

export default function App() {
  const [mode, setMode] = useState<'guest' | 'seller'>(() => (isSellerPath() ? 'seller' : 'guest'));
  const [sellerAuthed, setSellerAuthed] = useState<boolean>(() => {
    try {
      return sessionStorage.getItem(SELLER_AUTH_KEY) === '1';
    } catch {
      return false;
    }
  });
  const [activeTab, setActiveTab] = useState<ActiveTab>('storefront');
  const [sellerTab, setSellerTab] = useState<'kanban' | 'zreport'>('kanban');
  const [lang, setLang] = useState<UiLang>(() => {
    try {
      return localStorage.getItem('express_lang') === 'kz' ? 'kz' : 'ru';
    } catch {
      return 'ru';
    }
  });

  const handleToggleLang = (nextLang: UiLang) => {
    setLang(nextLang);
    try {
      localStorage.setItem('express_lang', nextLang);
    } catch {
      // Ignore storage errors
    }
  };

  useEffect(() => {
    const onPopState = () => setMode(isSellerPath() ? 'seller' : 'guest');
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  const navigateMode = (next: 'guest' | 'seller') => {
    const targetPath = next === 'seller' ? '/seller' : '/';
    if (window.location.pathname !== targetPath) {
      window.history.pushState({}, '', targetPath);
    }
    setMode(next);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleSellerLogin = () => {
    try {
      sessionStorage.setItem(SELLER_AUTH_KEY, '1');
    } catch {
      // Ignore storage errors
    }
    setSellerAuthed(true);
  };

  const handleSellerLogout = () => {
    try {
      sessionStorage.removeItem(SELLER_AUTH_KEY);
    } catch {
      // Ignore storage errors
    }
    setSellerAuthed(false);
    navigateMode('guest');
  };
  const [menu, setMenu] = useState<MenuItem[]>(MENU_ITEMS);
  const [cart, setCart] = useState<CartEntry[]>(() => readStoredJson(CART_STORAGE_KEY, []));
  const [recentOrders, setRecentOrders] = useState<OrderRecord[]>(() =>
    readStoredJson(RECENT_ORDERS_KEY, [])
  );
  const [orders, setOrders] = useState<OrderRecord[]>([]);
  const [wipCount, setWipCount] = useState<number>(0);
  const [wipLimit, setWipLimit] = useState<number>(WIP_LIMIT);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [reviews, setReviews] = useState<ReviewRecord[]>([]);

  useEffect(() => {
    localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cart));
  }, [cart]);

  useEffect(() => {
    localStorage.setItem(RECENT_ORDERS_KEY, JSON.stringify(recentOrders));
  }, [recentOrders]);

  const fetchOrdersAndAudit = useCallback(async () => {
    try {
      const [ordersRes, auditRes] = await Promise.all([
        fetch('/api/orders', { cache: 'no-store' }),
        fetch('/api/audit', { cache: 'no-store' }),
      ]);
      if (ordersRes.ok) {
        const data = await ordersRes.json();
        setOrders(data.orders);
        setWipCount(data.wip_count);
        setWipLimit(data.wip_limit);
        // Sync live statuses into customer's locally stored recent orders
        setRecentOrders((prev) =>
          prev.map((localOrder) => {
            const serverMatch = (data.orders as OrderRecord[]).find(
              (o) => o.id === localOrder.id || o.pickup_code === localOrder.pickup_code
            );
            return serverMatch ? serverMatch : localOrder;
          })
        );
      }
      if (auditRes.ok) {
        setAuditLogs(await auditRes.json());
      }
    } catch {
      // Keep cached state when offline
    }
  }, []);

  // Poll live order statuses every 3 seconds + on tab focus/visibility change
  useEffect(() => {
    const intervalId = window.setInterval(() => {
      void fetchOrdersAndAudit();
    }, 3000);
    const onFocusOrVisible = () => {
      if (document.visibilityState === 'visible') {
        void fetchOrdersAndAudit();
      }
    };
    window.addEventListener('focus', onFocusOrVisible);
    document.addEventListener('visibilitychange', onFocusOrVisible);
    return () => {
      window.clearInterval(intervalId);
      window.removeEventListener('focus', onFocusOrVisible);
      document.removeEventListener('visibilitychange', onFocusOrVisible);
    };
  }, [fetchOrdersAndAudit]);

  useEffect(() => {
    void fetchOrdersAndAudit();
  }, [mode, fetchOrdersAndAudit]);

  useEffect(() => {
    let mounted = true;
    async function bootstrap() {
      try {
        const [menuRes, reviewsRes] = await Promise.all([
          fetch('/api/menu'),
          fetch('/api/reviews'),
        ]);
        if (!mounted) return;
        if (menuRes.ok) setMenu(await menuRes.json());
        if (reviewsRes.ok) setReviews(await reviewsRes.json());
        await fetchOrdersAndAudit();
      } catch {
        // Keep initial seed menu if offline
      }
    }
    bootstrap();
    return () => {
      mounted = false;
    };
  }, [fetchOrdersAndAudit]);

  const handleAddToCart = (menuItemId: number) => {
    setCart((prev) => {
      const existing = prev.find((c) => c.menu_item_id === menuItemId);
      if (existing) {
        return prev.map((c) =>
          c.menu_item_id === menuItemId ? { ...c, quantity: Math.min(20, c.quantity + 1) } : c
        );
      }
      return [...prev, { menu_item_id: menuItemId, quantity: 1 }];
    });
  };

  const handleUpdateQty = (menuItemId: number, delta: number) => {
    setCart((prev) =>
      prev
        .map((c) =>
          c.menu_item_id === menuItemId ? { ...c, quantity: c.quantity + delta } : c
        )
        .filter((c) => c.quantity > 0)
    );
  };

  const handleRemoveFromCart = (menuItemId: number) => {
    setCart((prev) => prev.filter((c) => c.menu_item_id !== menuItemId));
  };

  const handleOrderCreated = (order: OrderRecord) => {
    setCart([]);
    setRecentOrders((prev) => [order, ...prev].slice(0, 10));
    void fetchOrdersAndAudit();
  };

  const handleCancelOrder = async (orderId: string) => {
    try {
      const response = await fetch(`/api/orders/${orderId}/status`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 'cancelled', actor: 'customer' }),
      });
      if (response.ok) {
        const updated = (await response.json()) as OrderRecord;
        setRecentOrders((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
        await fetchOrdersAndAudit();
      }
    } catch {
      // Ignore network errors silently
    }
  };

  const handleReviewCreated = (review: ReviewRecord) => {
    setReviews((prev) => [review, ...prev]);
  };

  const handleCartClick = () => {
    setActiveTab('storefront');
    window.requestAnimationFrame(() => {
      document.getElementById('cart-checkout-panel')?.scrollIntoView({ behavior: 'smooth' });
    });
  };

  const totalCartItems = cart.reduce((sum, item) => sum + item.quantity, 0);

  if (mode === 'seller') {
    return (
      <div className="min-h-screen flex flex-col bg-[#F8F9FA] text-[#111827]">
        <header className="sticky top-0 z-30 bg-neutral-950 text-white border-b border-neutral-800">
          <div className="max-w-[1200px] mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2.5">
                <span className="font-display text-lg font-extrabold tracking-tight">Express</span>
                <span className="text-xs px-2 py-0.5 rounded bg-red-600/20 text-red-300 font-semibold">
                  Панель продавца
                </span>
              </div>
              {sellerAuthed && (
                <nav className="hidden sm:flex items-center gap-1 ml-2">
                  <button
                    type="button"
                    onClick={() => setSellerTab('kanban')}
                    className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition-colors cursor-pointer ${
                      sellerTab === 'kanban'
                        ? 'bg-neutral-800 text-white'
                        : 'text-neutral-400 hover:text-white'
                    }`}
                  >
                    Кухня (Kanban)
                  </button>
                  <button
                    type="button"
                    onClick={() => setSellerTab('zreport')}
                    className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition-colors cursor-pointer ${
                      sellerTab === 'zreport'
                        ? 'bg-neutral-800 text-white'
                        : 'text-neutral-400 hover:text-white'
                    }`}
                  >
                    Z-отчёт и сводка
                  </button>
                </nav>
              )}
            </div>
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => navigateMode('guest')}
                className="text-xs font-medium text-neutral-300 hover:text-white cursor-pointer"
              >
                Сайт для гостей
              </button>
              {sellerAuthed && (
                <button
                  type="button"
                  onClick={handleSellerLogout}
                  className="px-3 py-1.5 text-xs font-semibold bg-neutral-800 hover:bg-neutral-700 rounded-lg cursor-pointer"
                >
                  Выйти
                </button>
              )}
            </div>
          </div>
          {sellerAuthed && (
            <nav className="sm:hidden grid grid-cols-2 border-t border-neutral-800 px-2">
              <button
                type="button"
                onClick={() => setSellerTab('kanban')}
                className={`py-2 text-xs font-semibold cursor-pointer ${
                  sellerTab === 'kanban' ? 'text-white border-b-2 border-red-500' : 'text-neutral-400'
                }`}
              >
                Кухня (Kanban)
              </button>
              <button
                type="button"
                onClick={() => setSellerTab('zreport')}
                className={`py-2 text-xs font-semibold cursor-pointer ${
                  sellerTab === 'zreport' ? 'text-white border-b-2 border-red-500' : 'text-neutral-400'
                }`}
              >
                Z-отчёт и сводка
              </button>
            </nav>
          )}
        </header>

        <main className="flex-1 max-w-[1200px] w-full mx-auto px-4 sm:px-6 py-8 sm:py-10">
          {sellerAuthed ? (
            sellerTab === 'kanban' ? (
              <SellerKanbanView
                orders={orders}
                wipCount={wipCount}
                wipLimit={wipLimit}
                auditLogs={auditLogs}
                onRefresh={fetchOrdersAndAudit}
                onStatusUpdated={fetchOrdersAndAudit}
              />
            ) : (
              <SellerZReportView onSynced={fetchOrdersAndAudit} />
            )
          ) : (
            <SellerLoginView
              onSuccess={handleSellerLogin}
              onGoGuest={() => navigateMode('guest')}
            />
          )}
        </main>
      </div>
    );
  }

  const readyGuestOrders = recentOrders.filter((ord) => ord.status === 'ready');

  return (
    <div className="min-h-screen flex flex-col bg-[#F8F9FA] text-[#111827]">
      <TopBar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        cartCount={totalCartItems}
        onCartClick={handleCartClick}
        lang={lang}
        onToggleLang={handleToggleLang}
      />

      {readyGuestOrders.length > 0 && (
        <div
          role="status"
          aria-live="polite"
          className="bg-emerald-600 text-white border-b border-emerald-700"
        >
          <div className="max-w-[1200px] mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-2 text-sm font-semibold">
            <span>
              {lang === 'kz'
                ? `Тапсырыс #${readyGuestOrders[0].pickup_code} алуға дайын! ${readyGuestOrders[0].sector} үстеліне келіңіз.`
                : `Заказ #${readyGuestOrders[0].pickup_code} готов к выдаче! Подойдите к ${readyGuestOrders[0].sector}.`}
            </span>
            <span className="font-mono text-xs bg-emerald-700/80 px-2.5 py-1 rounded-md">
              #{readyGuestOrders[0].pickup_code}
            </span>
          </div>
        </div>
      )}

      <main className="flex-1 max-w-[1200px] w-full mx-auto px-4 sm:px-6 py-8 sm:py-10">
        {activeTab === 'storefront' && (
          <StorefrontView
            menu={menu}
            cart={cart}
            recentOrders={recentOrders}
            lang={lang}
            onAddToCart={handleAddToCart}
            onUpdateQty={handleUpdateQty}
            onRemoveFromCart={handleRemoveFromCart}
            onOrderCreated={handleOrderCreated}
            onCancelOrder={handleCancelOrder}
          />
        )}

        {activeTab === 'reviews' && (
          <ReviewsAiView reviews={reviews} lang={lang} onReviewCreated={handleReviewCreated} />
        )}
      </main>

      <footer className="border-t border-neutral-200 bg-white mt-12">
        <div className="max-w-[1200px] mx-auto px-4 sm:px-6 py-6 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-neutral-500">
          <span>
            {lang === 'kz'
              ? 'Express Stadium · Стадионда кезексіз тамаққа тапсырыс'
              : 'Express Stadium · Предзаказ еды на стадионе без очередей'}
          </span>
          <div className="flex items-center gap-4">
            <button
              type="button"
              onClick={() => setActiveTab('storefront')}
              className="hover:text-neutral-900 cursor-pointer"
            >
              {lang === 'kz' ? 'Мәзір' : 'Меню'}
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('reviews')}
              className="hover:text-neutral-900 cursor-pointer"
            >
              {lang === 'kz' ? 'Пікірлер' : 'Отзывы'}
            </button>
            <button
              type="button"
              onClick={() => navigateMode('seller')}
              className="text-neutral-400 hover:text-neutral-700 cursor-pointer"
            >
              {lang === 'kz' ? 'Қызметкерлерге кіру' : 'Вход для персонала'}
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}
