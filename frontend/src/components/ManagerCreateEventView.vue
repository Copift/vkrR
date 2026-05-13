<template>
  <section class="py-6">
    <div class="mb-5">
      <h2 class="text-xl font-semibold text-slate-50">Создать мероприятие</h2>
      <p class="mt-1 text-xs text-slate-400">
        Выберите существующий зал или создайте новый, затем заполните параметры события.
      </p>
    </div>

    <p v-if="!auth.isAuthenticated" class="text-sm text-slate-400">
      Нужно войти аккаунтом менеджера.
    </p>

    <form
      v-else
      class="space-y-5 rounded-xl border border-slate-700/70 bg-slate-900/80 p-5 shadow-md shadow-black/40"
      @submit.prevent="onSubmit"
    >
      <div class="grid gap-3 sm:grid-cols-2">
        <button
          type="button"
          class="rounded-lg border px-3 py-2 text-sm transition"
          :class="
            venueMode === 'existing'
              ? 'border-orange-500 bg-orange-500/10 text-orange-300'
              : 'border-slate-700 text-slate-300 hover:border-slate-500'
          "
          @click="venueMode = 'existing'"
        >
          Выбрать существующий зал
        </button>
        <button
          type="button"
          class="rounded-lg border px-3 py-2 text-sm transition"
          :class="
            venueMode === 'new'
              ? 'border-orange-500 bg-orange-500/10 text-orange-300'
              : 'border-slate-700 text-slate-300 hover:border-slate-500'
          "
          @click="venueMode = 'new'"
        >
          Создать новый зал
        </button>
      </div>

      <div v-if="venueMode === 'existing'">
        <div class="mb-2 grid gap-2 sm:grid-cols-3">
          <input
            v-model.trim="venueSearch"
            type="text"
            placeholder="Поиск зала"
            class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none sm:col-span-2"
          />
          <select
            v-model.number="venuePageSize"
            class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          >
            <option :value="10">10 на странице</option>
            <option :value="25">25 на странице</option>
            <option :value="50">50 на странице</option>
            <option :value="100">100 на странице</option>
          </select>
        </div>
        <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">Зал</label>
        <select
          v-model.number="venueId"
          class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          required
        >
          <option :value="null" disabled>Выберите зал</option>
          <option v-for="v in venues" :key="v.id" :value="v.id">
            {{ v.name }} — {{ v.address }}
          </option>
        </select>
        <div class="mt-2 flex items-center justify-between text-xs text-slate-400">
          <span v-if="venuesLoading">Загрузка залов...</span>
          <span v-else>Найдено: {{ venuesTotal }}</span>
          <div v-if="venueTotalPages > 1" class="flex items-center gap-2">
            <button
              type="button"
              class="rounded bg-slate-800 px-2 py-1 text-slate-100 disabled:opacity-50"
              :disabled="venuePage === 1"
              @click="venuePage--"
            >
              Назад
            </button>
            <span>{{ venuePage }} / {{ venueTotalPages }}</span>
            <button
              type="button"
              class="rounded bg-slate-800 px-2 py-1 text-slate-100 disabled:opacity-50"
              :disabled="venuePage === venueTotalPages"
              @click="venuePage++"
            >
              Вперед
            </button>
          </div>
        </div>
      </div>

      <div v-else class="grid gap-3 sm:grid-cols-2">
        <div class="sm:col-span-2">
          <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">
            Название зала
          </label>
          <input
            v-model.trim="newVenue.name"
            type="text"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
            required
          />
        </div>
        <div>
          <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">Адрес</label>
          <input
            v-model.trim="newVenue.address"
            type="text"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
            required
          />
        </div>
        <div class="sm:col-span-2">
          <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">
            Описание зала
          </label>
          <textarea
            v-model.trim="newVenue.description"
            rows="2"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          />
        </div>
        <div class="sm:col-span-2">
          <div class="mb-1 text-xs uppercase tracking-wide text-slate-400">Виды спорта в зале</div>
          <div class="grid gap-2 sm:grid-cols-3">
            <label
              v-for="sport in SPORT_TYPES"
              :key="`new-venue-sport-${sport.value}`"
              class="flex items-center gap-2 rounded border border-slate-700 px-2 py-1 text-xs text-slate-200"
            >
              <input
                v-model="newVenue.sports"
                type="checkbox"
                :value="sport.value"
              />
              {{ sport.label }}
            </label>
          </div>
        </div>
      </div>

      <div class="grid gap-3 sm:grid-cols-2">
        <div class="sm:col-span-2">
          <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">
            Название события
          </label>
          <input
            v-model.trim="title"
            type="text"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
            required
          />
        </div>
        <div>
          <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">
            Вид спорта
          </label>
          <select
            v-model="sportType"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
            required
          >
            <option value="" disabled>Выберите вид спорта</option>
            <option v-for="sport in SPORT_TYPES" :key="sport.value" :value="sport.value">
              {{ sport.label }}
            </option>
          </select>
        </div>
        <div>
          <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">
            Цена за участие (₽)
          </label>
          <input
            v-model.number="pricePerPerson"
            type="number"
            min="0"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
            required
          />
        </div>
        <div>
          <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">Начало</label>
          <input
            v-model="startTime"
            type="datetime-local"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
            required
          />
        </div>
        <div>
          <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">Конец</label>
          <input
            v-model="endTime"
            type="datetime-local"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
            required
          />
        </div>
        <div>
          <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">
            Макс. участников
          </label>
          <input
            v-model.number="capacity"
            type="number"
            min="1"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
            required
          />
        </div>
        <div class="sm:col-span-2">
          <label class="mb-1 block text-xs uppercase tracking-wide text-slate-400">
            Описание события
          </label>
          <textarea
            v-model.trim="description"
            rows="3"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          />
        </div>

        <div class="sm:col-span-2 rounded-lg border border-slate-700/60 p-3">
          <div class="mb-2 flex flex-wrap items-center justify-between gap-2">
            <label class="block text-xs uppercase tracking-wide text-slate-400">
              Автоповтор
            </label>
            <div class="flex rounded-md border border-slate-700 bg-slate-950 p-0.5 text-xs">
              <button
                type="button"
                class="rounded px-2 py-1 transition"
                :class="
                  !repeatEnabled
                    ? 'bg-slate-700 text-slate-100'
                    : 'text-slate-400 hover:text-slate-200'
                "
                @click="repeatEnabled = false"
              >
                Без повтора
              </button>
              <button
                type="button"
                class="rounded px-2 py-1 transition"
                :class="
                  repeatEnabled
                    ? 'bg-orange-500 text-slate-950'
                    : 'text-slate-400 hover:text-slate-200'
                "
                @click="enableRepeatMode"
              >
                Повторять
              </button>
            </div>
          </div>

          <div v-if="repeatEnabled" class="space-y-3">
            <div>
              <div class="mb-1 text-[11px] uppercase tracking-wide text-slate-400">
                Дни недели
              </div>
              <div class="flex flex-wrap gap-2 text-xs">
                <label
                  v-for="d in weekdays"
                  :key="d.value"
                  class="flex items-center gap-1 rounded border border-slate-700 px-2 py-1 text-slate-200"
                >
                  <input
                    v-model="recurrenceDays"
                    type="checkbox"
                    :value="d.value"
                    @change="recurrenceDaysTouched = true"
                  />
                  {{ d.label }}
                </label>
              </div>
            </div>

            <div>
              <div class="mb-1 text-[11px] uppercase tracking-wide text-slate-400">
                До какой даты повторять
              </div>
              <div class="flex flex-wrap gap-2 text-xs">
                <button
                  type="button"
                  class="rounded border px-2 py-1 transition"
                  :class="
                    recurrencePreset === 'end_of_month'
                      ? 'border-orange-500 bg-orange-500/10 text-orange-300'
                      : 'border-slate-700 text-slate-300 hover:border-slate-500'
                  "
                  @click="recurrencePreset = 'end_of_month'"
                >
                  До конца месяца
                </button>
                <button
                  type="button"
                  class="rounded border px-2 py-1 transition"
                  :class="
                    recurrencePreset === 'end_of_next_month'
                      ? 'border-orange-500 bg-orange-500/10 text-orange-300'
                      : 'border-slate-700 text-slate-300 hover:border-slate-500'
                  "
                  @click="recurrencePreset = 'end_of_next_month'"
                >
                  До конца следующего
                </button>
                <button
                  type="button"
                  class="rounded border px-2 py-1 transition"
                  :class="
                    recurrencePreset === 'plus_3_months'
                      ? 'border-orange-500 bg-orange-500/10 text-orange-300'
                      : 'border-slate-700 text-slate-300 hover:border-slate-500'
                  "
                  @click="recurrencePreset = 'plus_3_months'"
                >
                  +3 месяца
                </button>
                <button
                  type="button"
                  class="rounded border px-2 py-1 transition"
                  :class="
                    recurrencePreset === 'custom'
                      ? 'border-orange-500 bg-orange-500/10 text-orange-300'
                      : 'border-slate-700 text-slate-300 hover:border-slate-500'
                  "
                  @click="recurrencePreset = 'custom'"
                >
                  Своя дата
                </button>
              </div>
            </div>

            <div v-if="recurrencePreset === 'custom'" class="max-w-xs">
              <label class="mb-1 block text-[11px] uppercase tracking-wide text-slate-400">
                Конечная дата
              </label>
              <input
                v-model="customRecurrenceUntil"
                type="date"
                class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
              />
            </div>

            <div class="rounded bg-slate-950/70 px-3 py-2 text-xs text-slate-300">
              <div>Конец повторов: {{ recurrenceUntilDateLabel }}</div>
              <div>Будет создано событий: {{ projectedEventsCount }}</div>
            </div>
          </div>
        </div>
      </div>

      <div class="flex justify-end">
        <button
          type="submit"
          :disabled="submitting"
          class="rounded-lg bg-orange-500 px-4 py-2 text-xs font-medium text-slate-950 transition hover:bg-orange-400 disabled:cursor-not-allowed disabled:opacity-70"
        >
          {{ submitting ? "Создание..." : "Создать мероприятие" }}
        </button>
      </div>
    </form>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { createEvent } from "@/api/events";
import { createVenue, fetchVenuesPage, type Venue } from "@/api/venues";
import { SPORT_TYPES, type SportType } from "@/constants/sports";
import { useToast } from "@/stores/toast";

type RecurrencePreset = "end_of_month" | "end_of_next_month" | "plus_3_months" | "custom";

const auth = useAuthStore();
const router = useRouter();
const toast = useToast();

const venueMode = ref<"existing" | "new">("existing");
const venues = ref<Venue[]>([]);
const venuesTotal = ref(0);
const venueId = ref<number | null>(null);
const venueSearch = ref("");
const venuePage = ref(1);
const venuePageSize = ref(25);
const venuesLoading = ref(false);

const title = ref("");
const sportType = ref<SportType | "">("");
const startTime = ref("");
const endTime = ref("");
const pricePerPerson = ref<number | null>(null);
const capacity = ref<number | null>(null);
const description = ref("");

const repeatEnabled = ref(false);
const recurrenceDays = ref<number[]>([]);
const recurrencePreset = ref<RecurrencePreset>("end_of_next_month");
const customRecurrenceUntil = ref("");
const recurrenceDaysTouched = ref(false);

const weekdays = [
  { value: 0, label: "Пн" },
  { value: 1, label: "Вт" },
  { value: 2, label: "Ср" },
  { value: 3, label: "Чт" },
  { value: 4, label: "Пт" },
  { value: 5, label: "Сб" },
  { value: 6, label: "Вс" },
];

const newVenue = ref({
  name: "",
  address: "",
  description: "",
  sports: [] as SportType[],
});

const submitting = ref(false);
let venueSearchDebounceHandle: ReturnType<typeof setTimeout> | null = null;

const venueTotalPages = computed(() =>
  Math.max(1, Math.ceil(venuesTotal.value / venuePageSize.value))
);

const recurrenceUntilDate = computed(() => {
  if (!repeatEnabled.value) return null;
  const anchor = getAnchorDate();
  if (recurrencePreset.value === "custom") {
    return customRecurrenceUntil.value || null;
  }
  if (recurrencePreset.value === "end_of_month") {
    return formatDateYmd(endOfMonth(anchor, 0));
  }
  if (recurrencePreset.value === "plus_3_months") {
    return formatDateYmd(endOfMonth(anchor, 3));
  }
  return formatDateYmd(endOfMonth(anchor, 1));
});

const recurrenceUntilDateLabel = computed(() =>
  recurrenceUntilDate.value ? formatDateRu(recurrenceUntilDate.value) : "не задана"
);

const projectedEventsCount = computed(() => {
  if (!repeatEnabled.value) return 1;
  if (!startTime.value || !endTime.value) return 1;
  const until = recurrenceUntilDate.value;
  if (!until) return 1;

  const start = new Date(startTime.value);
  const untilDate = parseYmd(until);
  if (!Number.isFinite(start.getTime()) || !untilDate) return 1;

  const dayKeys = new Set<string>([formatDateYmd(start)]);
  const weekdaySet = new Set(
    (recurrenceDays.value.length ? recurrenceDays.value : [jsDayToBackend(start.getDay())]).map(
      Number
    )
  );
  const startDay = new Date(start.getFullYear(), start.getMonth(), start.getDate());
  const daysDiff = Math.max(
    0,
    Math.floor((untilDate.getTime() - startDay.getTime()) / (24 * 60 * 60 * 1000))
  );
  const safeDaysDiff = Math.min(daysDiff, 366);

  for (let offset = 0; offset <= safeDaysDiff; offset += 1) {
    const candidate = new Date(start);
    candidate.setDate(start.getDate() + offset);
    if (candidate < start) continue;
    if (weekdaySet.has(candidate.getDay() === 0 ? 6 : candidate.getDay() - 1)) {
      dayKeys.add(formatDateYmd(candidate));
    }
  }
  return dayKeys.size;
});

function toISO(dateTimeLocal: string): string {
  return new Date(dateTimeLocal).toISOString();
}

function toISODateEnd(dateValue: string): string {
  return new Date(`${dateValue}T23:59:59`).toISOString();
}

function parseYmd(value: string): Date | null {
  if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
  const [y, m, d] = value.split("-").map(Number);
  return new Date(y, m - 1, d);
}

function formatDateYmd(dateObj: Date): string {
  const y = dateObj.getFullYear();
  const m = String(dateObj.getMonth() + 1).padStart(2, "0");
  const d = String(dateObj.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function formatDateRu(dateValue: string): string {
  const parsed = parseYmd(dateValue);
  if (!parsed) return dateValue;
  return parsed.toLocaleDateString("ru-RU", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

function jsDayToBackend(jsDay: number): number {
  return jsDay === 0 ? 6 : jsDay - 1;
}

function getAnchorDate(): Date {
  if (startTime.value) {
    const parsed = new Date(startTime.value);
    if (Number.isFinite(parsed.getTime())) return parsed;
  }
  return new Date();
}

function endOfMonth(anchor: Date, monthOffset: number): Date {
  return new Date(anchor.getFullYear(), anchor.getMonth() + monthOffset + 1, 0);
}

function ensureRecurrenceDays() {
  if (recurrenceDays.value.length > 0) return;
  const anchor = getAnchorDate();
  recurrenceDays.value = [jsDayToBackend(anchor.getDay())];
}

function enableRepeatMode() {
  repeatEnabled.value = true;
  ensureRecurrenceDays();
}

async function loadVenues() {
  venuesLoading.value = true;
  try {
    const data = await fetchVenuesPage({
      q: venueSearch.value.trim() || undefined,
      skip: (venuePage.value - 1) * venuePageSize.value,
      limit: venuePageSize.value,
    });
    venues.value = data.items;
    venuesTotal.value = data.total;
    if (venueId.value && !venues.value.some((v) => v.id === venueId.value)) {
      venueId.value = venues.value[0]?.id ?? null;
    } else if (!venueId.value && venues.value.length > 0) {
      venueId.value = venues.value[0].id;
    }
  } catch (e: any) {
    toast.error(e.message || "Не удалось загрузить список залов");
  } finally {
    venuesLoading.value = false;
  }
}

async function resolveVenueId(): Promise<number> {
  if (venueMode.value === "existing") {
    if (!venueId.value) throw new Error("Выберите существующий зал.");
    return Number(venueId.value);
  }
  if (!auth.token) throw new Error("Нужно войти.");
  const createdVenue = await createVenue(
    {
      name: newVenue.value.name,
      address: newVenue.value.address,
      description: newVenue.value.description || undefined,
      sports: newVenue.value.sports.length ? [...newVenue.value.sports] : undefined,
    },
    auth.token
  );
  venues.value = [createdVenue, ...venues.value];
  venueId.value = createdVenue.id;
  return createdVenue.id;
}

async function onSubmit() {
  if (!auth.token) {
    toast.error("Нужно войти.");
    return;
  }

  if (new Date(endTime.value).getTime() <= new Date(startTime.value).getTime()) {
    toast.error("Время окончания должно быть позже времени начала.");
    return;
  }

  let recurrencePayloadDays: number[] | undefined;
  let recurrencePayloadUntil: string | undefined;
  if (repeatEnabled.value) {
    ensureRecurrenceDays();
    const until = recurrenceUntilDate.value;
    if (!until) {
      toast.error("Укажите дату окончания повторов.");
      return;
    }
    const untilDate = parseYmd(until);
    const startDate = new Date(startTime.value);
    const startDay = new Date(startDate.getFullYear(), startDate.getMonth(), startDate.getDate());
    if (untilDate && untilDate < startDay) {
      toast.error("Дата окончания повторов должна быть не раньше даты старта.");
      return;
    }
    recurrencePayloadDays = [...new Set(recurrenceDays.value)].sort((a, b) => a - b);
    recurrencePayloadUntil = toISODateEnd(until);
  }

  submitting.value = true;
  try {
    const selectedVenueId = await resolveVenueId();
    const body = {
      venue_id: selectedVenueId,
      title: title.value,
      sport_type: sportType.value,
      start_time: toISO(startTime.value),
      end_time: toISO(endTime.value),
      price_per_person: Number(pricePerPerson.value),
      capacity: Number(capacity.value),
      description: description.value,
      recurrence_days: recurrencePayloadDays,
      recurrence_until: recurrencePayloadUntil,
    };

    await createEvent(body, auth.token as string);
    toast.success("Событие создано.");
    setTimeout(() => router.push("/manager/events"), 1000);
  } catch (e: any) {
    toast.error(e.message || "Ошибка создания");
  } finally {
    submitting.value = false;
  }
}

onMounted(async () => {
  await loadVenues();
  ensureRecurrenceDays();
});

watch([venuePage, venuePageSize], () => {
  loadVenues();
});

watch(venueTotalPages, (value) => {
  if (venuePage.value > value) venuePage.value = value;
});

watch(venueSearch, () => {
  if (venueSearchDebounceHandle) clearTimeout(venueSearchDebounceHandle);
  venuePage.value = 1;
  venueSearchDebounceHandle = setTimeout(() => {
    loadVenues();
  }, 250);
});

watch(startTime, () => {
  if (recurrenceDaysTouched.value) return;
  const anchor = getAnchorDate();
  recurrenceDays.value = [jsDayToBackend(anchor.getDay())];
});

watch(repeatEnabled, (enabled) => {
  if (enabled) ensureRecurrenceDays();
});
</script>
