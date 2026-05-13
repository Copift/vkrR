export const SPORT_TYPES = [
  { value: "football", label: "Футбол" },
  { value: "basketball", label: "Баскетбол" },
  { value: "volleyball", label: "Волейбол" },
  { value: "tennis", label: "Теннис" },
  { value: "table_tennis", label: "Настольный теннис" },
  { value: "badminton", label: "Бадминтон" },
  { value: "swimming", label: "Плавание" },
  { value: "running", label: "Бег" },
  { value: "cycling", label: "Велоспорт" },
  { value: "yoga", label: "Йога" },
  { value: "crossfit", label: "Кроссфит" },
  { value: "pilates", label: "Пилатес" },
  { value: "stretching", label: "Стретчинг" },
  { value: "hockey", label: "Хоккей" },
  { value: "boxing", label: "Бокс" },
  { value: "mma", label: "MMA" },
  { value: "dance", label: "Танцы" },
  { value: "chess", label: "Шахматы" },
  { value: "other", label: "Другое" },
] as const;

export type SportType = (typeof SPORT_TYPES)[number]["value"];

const SPORT_LABEL_MAP: Record<SportType, string> = SPORT_TYPES.reduce(
  (acc, item) => {
    acc[item.value] = item.label;
    return acc;
  },
  {} as Record<SportType, string>
);

export function sportLabel(sportType: SportType | string | null | undefined): string {
  if (!sportType) return "Событие";
  return SPORT_LABEL_MAP[sportType as SportType] || String(sportType);
}
