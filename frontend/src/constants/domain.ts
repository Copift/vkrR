export const USER_ROLES = [
  { value: "user", label: "Пользователь" },
  { value: "manager", label: "Менеджер" },
  { value: "admin", label: "Администратор" },
] as const;

export type UserRole = (typeof USER_ROLES)[number]["value"];

export const EVENT_STATUSES = [
  { value: "draft", label: "Черновик" },
  { value: "pending_moderation", label: "На модерации" },
  { value: "published", label: "Опубликовано" },
  { value: "rejected_moderation", label: "Отклонено модерацией" },
  { value: "cancelled", label: "Отменено" },
] as const;

export type EventStatus = (typeof EVENT_STATUSES)[number]["value"];

export const REGISTRATION_STATUSES = [
  { value: "active", label: "Активная" },
  { value: "waitlist", label: "Лист ожидания" },
  { value: "attended", label: "Посетил" },
  { value: "cancelled", label: "Отменена" },
] as const;

export type RegistrationStatus = (typeof REGISTRATION_STATUSES)[number]["value"];

export const PAYMENT_STATUSES = [
  { value: "unpaid", label: "Не оплачено" },
  { value: "paid", label: "Оплачено" },
] as const;

export type PaymentStatus = (typeof PAYMENT_STATUSES)[number]["value"];

function asMap<T extends readonly { value: string; label: string }[]>(items: T): Record<T[number]["value"], string> {
  return items.reduce(
    (acc, item) => {
      acc[item.value as T[number]["value"]] = item.label;
      return acc;
    },
    {} as Record<T[number]["value"], string>
  );
}

const USER_ROLE_LABEL_MAP = asMap(USER_ROLES);
const EVENT_STATUS_LABEL_MAP = asMap(EVENT_STATUSES);
const REGISTRATION_STATUS_LABEL_MAP = asMap(REGISTRATION_STATUSES);
const PAYMENT_STATUS_LABEL_MAP = asMap(PAYMENT_STATUSES);

export function userRoleLabel(value: UserRole | string | null | undefined): string {
  if (!value) return "Не задано";
  return USER_ROLE_LABEL_MAP[value as UserRole] || String(value);
}

export function eventStatusLabel(value: EventStatus | string | null | undefined): string {
  if (!value) return "Не задано";
  return EVENT_STATUS_LABEL_MAP[value as EventStatus] || String(value);
}

export function registrationStatusLabel(value: RegistrationStatus | string | null | undefined): string {
  if (!value) return "Не задано";
  return REGISTRATION_STATUS_LABEL_MAP[value as RegistrationStatus] || String(value);
}

export function paymentStatusLabel(value: PaymentStatus | string | null | undefined): string {
  if (!value) return "Не задано";
  return PAYMENT_STATUS_LABEL_MAP[value as PaymentStatus] || String(value);
}

const MODERATION_ACTION_LABEL_MAP: Record<string, string> = {
  submitted: "Отправлено на модерацию",
  recheck_requested: "Запрошена повторная модерация",
  approved: "Одобрено модератором",
  rejected: "Отклонено модератором",
  auto_approved: "Одобрено автоматически",
  auto_rejected: "Отклонено автоматически",
};

export function moderationActionLabel(value: string | null | undefined): string {
  if (!value) return "Не задано";
  return MODERATION_ACTION_LABEL_MAP[value] || value;
}
