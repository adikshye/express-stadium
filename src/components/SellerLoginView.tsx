import React, { useState } from 'react';
import { Lock, ArrowLeft } from 'lucide-react';

interface SellerLoginViewProps {
  onSuccess: () => void;
  onGoGuest: () => void;
}

const STAFF_PIN = '2026';

export const SellerLoginView: React.FC<SellerLoginViewProps> = ({ onSuccess, onGoGuest }) => {
  const [pin, setPin] = useState('');
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (pin.trim() === STAFF_PIN) {
      setError(null);
      onSuccess();
      return;
    }
    setError('Неверный PIN-код смены. Попробуйте ещё раз.');
  };

  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4">
      <div className="w-full max-w-sm bg-white border border-neutral-200 rounded-2xl p-7 shadow-xs space-y-6">
        <div className="space-y-1.5 text-center">
          <div className="mx-auto w-11 h-11 rounded-xl bg-neutral-900 text-white flex items-center justify-center mb-3">
            <Lock className="w-5 h-5" aria-hidden="true" />
          </div>
          <h1 className="text-xl font-extrabold text-neutral-950 tracking-tight">
            Вход для персонала
          </h1>
          <p className="text-xs text-neutral-500">
            Панель кухни и выдачи заказов Express Stadium
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div>
            <label htmlFor="staff-pin" className="block text-xs font-medium text-neutral-700 mb-1.5">
              PIN-код смены
            </label>
            <input
              id="staff-pin"
              type="password"
              inputMode="numeric"
              autoFocus
              value={pin}
              onChange={(e) => setPin(e.target.value)}
              placeholder="Введите 4 цифры"
              className="w-full px-3.5 py-2.5 text-center font-mono text-lg tracking-[0.35em] bg-white border border-neutral-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-600/20 focus:border-red-600"
            />
            <p className="text-[11px] text-neutral-400 mt-1.5 text-center">
              PIN смены по умолчанию: <code className="font-mono text-neutral-600">2026</code>
            </p>
          </div>

          {error && (
            <p role="alert" className="text-xs font-medium text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2 text-center">
              {error}
            </p>
          )}

          <button
            type="submit"
            className="w-full py-2.5 px-4 text-sm font-semibold text-white bg-neutral-900 rounded-lg hover:bg-neutral-800 transition-colors cursor-pointer"
          >
            Войти в панель продавца
          </button>
        </form>

        <div className="pt-3 border-t border-neutral-100 text-center">
          <button
            type="button"
            onClick={onGoGuest}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-neutral-500 hover:text-neutral-900 cursor-pointer"
          >
            <ArrowLeft className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Вернуться на сайт для гостей</span>
          </button>
        </div>
      </div>
    </div>
  );
};
