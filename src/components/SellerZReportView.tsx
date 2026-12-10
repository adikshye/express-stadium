import React, { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Download, RefreshCw } from 'lucide-react';

interface ZReportData {
  shift_date: string;
  pos_sync_mode: string;
  total_orders: number;
  completed_orders: number;
  active_orders: number;
  cancelled_orders: number;
  gross_revenue_kzt: number;
  payment_breakdown: Record<string, number>;
  items_sold: Array<{ name: string; quantity: number; revenue_kzt: number }>;
  reviews_summary: Record<string, number>;
  generated_at: string;
}

interface SellerZReportViewProps {
  onSynced: () => Promise<void>;
}

const REVIEW_CATEGORY_LABELS: Record<string, string> = {
  'Food Quality': 'Качество еды',
  'Payment Issue': 'Оплата Kaspi QR',
  Staff: 'Персонал и выдача',
  'App Bug': 'Работа приложения',
};

export const SellerZReportView: React.FC<SellerZReportViewProps> = ({ onSynced }) => {
  const [report, setReport] = useState<ZReportData | null>(null);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);

  const loadReport = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/reports/z-report');
      if (res.ok) {
        setReport(await res.json());
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadReport();
  }, [loadReport]);

  const handlePosSync = async () => {
    setSyncing(true);
    setSyncMessage(null);
    try {
      const res = await fetch('/api/pos/sync', { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setSyncMessage(
          `Сверка смены зафиксирована (${data.batch_id}): ${data.orders_count} заказов на ${Number(data.total_kzt).toLocaleString('ru-RU')} ₸.`
        );
        await onSynced();
      }
    } finally {
      setSyncing(false);
    }
  };

  if (loading && !report) {
    return (
      <div className="bg-white border border-neutral-200 rounded-xl p-10 text-center text-sm text-neutral-500">
        Загрузка сводки смены...
      </div>
    );
  }

  if (!report) {
    return null;
  }

  const kaspiTotal = report.payment_breakdown['Kaspi QR'] ?? report.gross_revenue_kzt;
  const totalReviews = Object.values(report.reviews_summary).reduce((s, n) => s + n, 0);

  return (
    <div className="space-y-8">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-neutral-950 tracking-tight">
            Z-отчёт и сводка смены
          </h1>
          <p className="text-sm text-neutral-600 mt-1">
            Смена {report.shift_date} · Вечерняя сверка кассы Kaspi QR, экспорт CSV для POS и сводка отзывов.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => void loadReport()}
            className="inline-flex items-center gap-2 px-3.5 py-2 text-xs font-semibold text-neutral-700 bg-white border border-neutral-300 rounded-lg hover:bg-neutral-50 cursor-pointer"
          >
            <RefreshCw className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Обновить</span>
          </button>

          <a
            href="/api/reports/z-report?format=csv"
            download={`express_z_report_${report.shift_date}.csv`}
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold text-neutral-900 bg-neutral-100 hover:bg-neutral-200 rounded-lg transition-colors"
          >
            <Download className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Скачать Z-отчёт (CSV)</span>
          </a>

          <button
            type="button"
            disabled={syncing}
            onClick={() => void handlePosSync()}
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold text-white bg-red-600 hover:bg-red-700 rounded-lg transition-colors cursor-pointer disabled:opacity-50"
          >
            <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" />
            <span>{syncing ? 'Фиксация...' : 'Зафиксировать сверку смены'}</span>
          </button>
        </div>
      </div>

      {syncMessage && (
        <div
          role="status"
          className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-sm font-medium text-emerald-900"
        >
          {syncMessage}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-neutral-200 rounded-xl p-5">
          <div className="text-xs text-neutral-500">Выручка смены</div>
          <div className="font-mono text-2xl font-extrabold text-neutral-950 mt-1.5 tabular-nums">
            {report.gross_revenue_kzt.toLocaleString('ru-RU')} ₸
          </div>
          <div className="text-xs text-neutral-500 mt-1">Без учёта отменённых</div>
        </div>

        <div className="bg-white border border-neutral-200 rounded-xl p-5">
          <div className="text-xs text-neutral-500">Kaspi QR поступления</div>
          <div className="font-mono text-2xl font-extrabold text-neutral-950 mt-1.5 tabular-nums">
            {kaspiTotal.toLocaleString('ru-RU')} ₸
          </div>
          <div className="text-xs text-neutral-500 mt-1">Готово к сверке с кассой</div>
        </div>

        <div className="bg-white border border-neutral-200 rounded-xl p-5">
          <div className="text-xs text-neutral-500">Заказы за смену</div>
          <div className="font-mono text-2xl font-extrabold text-neutral-950 mt-1.5 tabular-nums">
            {report.total_orders}
          </div>
          <div className="text-xs text-neutral-500 mt-1">
            Активных: {report.active_orders} · Выдано: {report.completed_orders} · Отмен: {report.cancelled_orders}
          </div>
        </div>

        <div className="bg-white border border-neutral-200 rounded-xl p-5">
          <div className="text-xs text-neutral-500">Отзывы болельщиков</div>
          <div className="font-mono text-2xl font-extrabold text-neutral-950 mt-1.5 tabular-nums">
            {totalReviews}
          </div>
          <div className="text-xs text-neutral-500 mt-1">Сгруппированы по 4 категориям</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <section className="lg:col-span-7 bg-white border border-neutral-200 rounded-xl overflow-hidden">
          <div className="px-6 py-4 border-b border-neutral-200">
            <h2 className="text-base font-bold text-neutral-950">Продажи по позициям меню</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="border-b border-neutral-200 bg-neutral-50 text-xs text-neutral-500">
                  <th className="py-2.5 px-6 font-medium">Блюдо</th>
                  <th className="py-2.5 px-4 font-medium text-right">Кол-во</th>
                  <th className="py-2.5 px-6 font-medium text-right">Сумма</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-100">
                {report.items_sold.length === 0 ? (
                  <tr>
                    <td colSpan={3} className="py-6 px-6 text-center text-xs text-neutral-500">
                      Пока нет оплаченных позиций за смену.
                    </td>
                  </tr>
                ) : (
                  report.items_sold.map((item) => (
                    <tr key={item.name}>
                      <td className="py-3 px-6 font-medium text-neutral-900">{item.name}</td>
                      <td className="py-3 px-4 text-right font-mono tabular-nums text-neutral-700">
                        {item.quantity}
                      </td>
                      <td className="py-3 px-6 text-right font-mono font-semibold tabular-nums text-neutral-950">
                        {item.revenue_kzt.toLocaleString('ru-RU')} ₸
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="lg:col-span-5 bg-white border border-neutral-200 rounded-xl overflow-hidden">
          <div className="px-6 py-4 border-b border-neutral-200">
            <h2 className="text-base font-bold text-neutral-950">Сводка отзывов для менеджера</h2>
          </div>
          <ul className="divide-y divide-neutral-100 p-6 space-y-3">
            {Object.keys(REVIEW_CATEGORY_LABELS).map((catKey) => (
              <li key={catKey} className="flex items-center justify-between pt-3 first:pt-0 text-sm">
                <span className="text-neutral-700">{REVIEW_CATEGORY_LABELS[catKey]}</span>
                <span className="font-mono font-bold text-neutral-950 tabular-nums">
                  {report.reviews_summary[catKey] ?? 0}
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
};
