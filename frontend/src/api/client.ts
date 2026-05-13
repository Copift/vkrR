const API_URL =
  (import.meta.env.VITE_API_URL || "").trim() ||
  (typeof window !== "undefined" ? window.location.origin : "");

type ValidationDetailItem = {
  loc?: Array<string | number>;
  msg?: string;
};

function translateKnownEnglishMessage(raw: string): string {
  const msg = String(raw || "").trim();
  if (!msg) return msg;

  const exactMap: Record<string, string> = {
    "Event not found": "Мероприятие не найдено.",
    "Event not found or not available": "Мероприятие не найдено или недоступно.",
    "Not enough permissions": "Недостаточно прав для этого действия.",
    "Already registered": "Вы уже записаны на это мероприятие.",
    "Registration not found": "Запись не найдена.",
    "Cannot mark cancelled registration": "Нельзя отметить отмененную запись.",
    "Cannot collect payment for cancelled registration": "Нельзя принять оплату по отмененной записи.",
    "Registration must be attended before payment collection": "Сначала нужно отметить посещение.",
    "Payment amount cannot be negative": "Сумма оплаты не может быть отрицательной.",
    "Venue not found or inactive": "Площадка не найдена или неактивна.",
    "Event is not available": "Мероприятие недоступно.",
    "Invalid token": "Недействительный токен.",
    "User not found": "Пользователь не найден.",
    "Account is disabled": "Аккаунт заблокирован.",
    "Admin only": "Доступ только для администратора.",
    "Manager or admin only": "Доступ только для менеджера или администратора.",
    "Moderator only": "Доступ только для модератора.",
    "Only moderator can change event status": "Только модератор может менять статус мероприятия.",
    "end_time must be later than start_time": "Время окончания должно быть позже времени начала.",
    "recurrence_days cannot be empty": "Нужно выбрать хотя бы один день повтора.",
    "recurrence_days must contain values from 0 to 6": "Дни повтора заданы некорректно.",
    "recurrence_weeks and recurrence_until cannot be used together":
      "Нельзя одновременно использовать количество недель и дату окончания повтора.",
    "recurrence_days requires recurrence_weeks or recurrence_until":
      "Для повторов укажите срок окончания.",
    "recurrence_weeks/recurrence_until requires recurrence_days":
      "Для срока повторов нужно выбрать дни недели.",
    "recurrence_until must not be earlier than start_time":
      "Дата окончания повторов не может быть раньше даты старта.",
    "Field required": "Поле обязательно.",
    "Not Found": "Ресурс не найден.",
  };
  if (exactMap[msg]) return exactMap[msg];

  if (msg.startsWith("Request failed with status")) {
    const code = Number(msg.replace(/[^\d]/g, ""));
    return Number.isFinite(code) ? statusFallbackMessage(code) : "Ошибка запроса.";
  }
  if (msg.startsWith("String should have at least")) return "Слишком короткое значение.";
  if (msg.startsWith("String should have at most")) return "Слишком длинное значение.";
  if (msg.startsWith("Input should be a valid datetime")) return "Некорректная дата или время.";
  if (msg.startsWith("Input should be a valid date")) return "Некорректная дата.";
  if (msg.startsWith("Input should be a valid integer")) return "Ожидается целое число.";
  if (msg.startsWith("Input should be a valid number")) return "Ожидается числовое значение.";
  if (msg.startsWith("Input should be a valid string")) return "Ожидается текстовое значение.";

  return msg;
}

function statusFallbackMessage(status: number): string {
  if (status === 400) return "Некорректный запрос.";
  if (status === 401) return "Нужна авторизация.";
  if (status === 403) return "Недостаточно прав для этого действия.";
  if (status === 404) return "Запрашиваемый ресурс не найден.";
  if (status === 409) return "Конфликт данных. Обновите страницу и повторите действие.";
  if (status === 422) return "Проверьте корректность заполненных данных.";
  if (status >= 500) return "Внутренняя ошибка сервера. Попробуйте позже.";
  return `Ошибка запроса (код ${status}).`;
}

function toRuValidationMessage(raw: string): string {
  const msg = translateKnownEnglishMessage(raw);
  if (!msg) return "Некорректное значение.";
  if (msg.startsWith("Input should be greater than")) return "Значение слишком маленькое.";
  if (msg.startsWith("Input should be less than")) return "Значение слишком большое.";
  return msg;
}

function formatFieldName(loc?: Array<string | number>): string {
  if (!Array.isArray(loc) || loc.length === 0) return "";
  const normalized = loc
    .filter((item) => item !== "body" && item !== "query" && item !== "path")
    .map((item) => String(item));
  if (!normalized.length) return "";
  return normalized.join(".");
}

function isValidationList(detail: unknown): detail is ValidationDetailItem[] {
  return Array.isArray(detail) && detail.every((item) => item && typeof item === "object");
}

export function normalizeApiErrorMessage(detail: unknown, status: number): string {
  if (typeof detail === "string" && detail.trim()) {
    return translateKnownEnglishMessage(detail);
  }

  if (isValidationList(detail)) {
    const parts = detail
      .map((item) => {
        const field = formatFieldName(item.loc);
        const msg = toRuValidationMessage(item.msg || "");
        return field ? `${field}: ${msg}` : msg;
      })
      .filter(Boolean);
    if (parts.length) return parts.join(" ");
    return statusFallbackMessage(status);
  }

  if (detail && typeof detail === "object") {
    const maybe = detail as Record<string, unknown>;
    if (typeof maybe.message === "string" && maybe.message.trim()) {
      return translateKnownEnglishMessage(maybe.message);
    }
    if (typeof maybe.error === "string" && maybe.error.trim()) {
      return translateKnownEnglishMessage(maybe.error);
    }
  }

  return statusFallbackMessage(status);
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  accessToken?: string | null
): Promise<T> {
  const headers = new Headers(options.headers);
  const isFormDataBody =
    typeof FormData !== "undefined" && options.body instanceof FormData;
  if (!headers.has("Content-Type") && !isFormDataBody) {
    headers.set("Content-Type", "application/json");
  }

  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  let res: Response;
  try {
    res = await fetch(API_URL + path, {
      ...options,
      headers,
      credentials: "include",
    });
  } catch {
    throw new Error("Не удалось подключиться к серверу. Проверьте интернет и повторите попытку.");
  }

  if (!res.ok) {
    let msg = statusFallbackMessage(res.status);
    try {
      const data = await res.json();
      msg = normalizeApiErrorMessage((data as any)?.detail ?? data, res.status);
    } catch {
      try {
        const text = await res.text();
        if (text.trim()) msg = translateKnownEnglishMessage(text.trim());
      } catch {}
    }
    throw new Error(msg);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const raw = await res.text();
  if (!raw) {
    return undefined as T;
  }

  try {
    return JSON.parse(raw) as T;
  } catch {
    return undefined as T;
  }
}
