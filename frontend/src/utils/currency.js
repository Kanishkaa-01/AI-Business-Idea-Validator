/**
 * Currency utilities for AI-Powered Business Idea Validator.
 * Maintains canonical ISO 4217 currency list, readable names, symbols, and Intl.NumberFormat helpers.
 */

export const SUPPORTED_CURRENCIES = [
  { code: 'INR', name: 'Indian Rupee', symbol: '₹', locale: 'en-IN' },
  { code: 'USD', name: 'US Dollar', symbol: '$', locale: 'en-US' },
  { code: 'EUR', name: 'Euro', symbol: '€', locale: 'de-DE' },
  { code: 'GBP', name: 'British Pound', symbol: '£', locale: 'en-GB' },
  { code: 'JPY', name: 'Japanese Yen', symbol: '¥', locale: 'ja-JP' },
  { code: 'CAD', name: 'Canadian Dollar', symbol: 'CA$', locale: 'en-CA' },
  { code: 'AUD', name: 'Australian Dollar', symbol: 'A$', locale: 'en-AU' },
  { code: 'SGD', name: 'Singapore Dollar', symbol: 'S$', locale: 'en-SG' },
  { code: 'AED', name: 'UAE Dirham', symbol: 'AED', locale: 'en-AE' },
  { code: 'CHF', name: 'Swiss Franc', symbol: 'CHF', locale: 'de-CH' },
  { code: 'CNY', name: 'Chinese Yuan', symbol: '¥', locale: 'zh-CN' },
  { code: 'HKD', name: 'Hong Kong Dollar', symbol: 'HK$', locale: 'zh-HK' },
  { code: 'NZD', name: 'New Zealand Dollar', symbol: 'NZ$', locale: 'en-NZ' },
  { code: 'SEK', name: 'Swedish Krona', symbol: 'kr', locale: 'sv-SE' },
  { code: 'KRW', name: 'South Korean Won', symbol: '₩', locale: 'ko-KR' },
  { code: 'BRL', name: 'Brazilian Real', symbol: 'R$', locale: 'pt-BR' },
  { code: 'MXN', name: 'Mexican Peso', symbol: 'MX$', locale: 'es-MX' },
  { code: 'ZAR', name: 'South African Rand', symbol: 'R', locale: 'en-ZA' },
  { code: 'SAR', name: 'Saudi Riyal', symbol: 'SAR', locale: 'ar-SA' },
  { code: 'MYR', name: 'Malaysian Ringgit', symbol: 'RM', locale: 'ms-MY' },
  { code: 'IDR', name: 'Indonesian Rupiah', symbol: 'Rp', locale: 'id-ID' },
  { code: 'THB', name: 'Thai Baht', symbol: '฿', locale: 'th-TH' },
  { code: 'TRY', name: 'Turkish Lira', symbol: '₺', locale: 'tr-TR' },
  { code: 'PLN', name: 'Polish Zloty', symbol: 'zł', locale: 'pl-PL' },
  { code: 'PHP', name: 'Philippine Peso', symbol: '₱', locale: 'en-PH' },
  { code: 'NOK', name: 'Norwegian Krone', symbol: 'kr', locale: 'nb-NO' },
  { code: 'DKK', name: 'Danish Krone', symbol: 'kr', locale: 'da-DK' },
  { code: 'VND', name: 'Vietnamese Dong', symbol: '₫', locale: 'vi-VN' },
  { code: 'EGP', name: 'Egyptian Pound', symbol: 'EGP', locale: 'ar-EG' },
  { code: 'NGN', name: 'Nigerian Naira', symbol: '₦', locale: 'en-NG' }
];

/**
 * Retrieves metadata for an ISO 4217 currency code with graceful fallback.
 */
export function getCurrencyMeta(currencyCode) {
  const code = (currencyCode || 'INR').trim().toUpperCase();
  return (
    SUPPORTED_CURRENCIES.find((c) => c.code === code) || {
      code,
      name: code,
      symbol: `${code} `,
      locale: 'en-US'
    }
  );
}

/**
 * Returns the readable symbol for a currency code.
 */
export function getCurrencySymbol(currencyCode) {
  return getCurrencyMeta(currencyCode).symbol;
}

/**
 * Formats a numeric amount using JavaScript Intl.NumberFormat with the selected ISO currency.
 * Properly formats zero-decimal currencies (JPY, KRW, VND) without decimal places.
 *
 * @param {number|string} val - Numeric value to format
 * @param {string} currencyCode - ISO 4217 currency code
 * @returns {string} Formatted localized currency string
 */
export function formatCurrencyAmount(val, currencyCode = 'INR') {
  if (val === undefined || val === null || isNaN(val)) return '—';
  const num = Number(val);
  const code = (currencyCode || 'INR').trim().toUpperCase();
  const meta = getCurrencyMeta(code);

  // Currencies that traditionally do not display minor fraction units
  const isZeroDecimal = ['JPY', 'KRW', 'VND'].includes(code);

  try {
    return new Intl.NumberFormat(meta.locale || 'en-US', {
      style: 'currency',
      currency: code,
      minimumFractionDigits: isZeroDecimal ? 0 : 0,
      maximumFractionDigits: isZeroDecimal ? 0 : 2
    }).format(num);
  } catch {
    // Robust fallback if code is not recognized by browser Intl engine
    const formattedNum = isZeroDecimal
      ? Math.round(num).toLocaleString()
      : num.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 2 });
    return `${meta.symbol}${formattedNum}`;
  }
}
