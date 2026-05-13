<template>
  <section class="py-6">
    <div class="mb-4 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h2 class="text-xl font-semibold text-slate-50">Ближайшие мероприятия</h2>
        <p class="mt-1 text-xs text-slate-400">
          Выбирайте тренировки, матчи и игры и записывайтесь онлайн.
        </p>
      </div>
      <div class="text-xs text-slate-400">
        Найдено: <span class="text-slate-200">{{ total }}</span>
      </div>
    </div>

    <div class="mb-4 rounded-xl border border-slate-700/70 bg-slate-900/70 p-3">
      <div class="space-y-3">
        <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-12">
        <input
          v-model.trim="titleFilter"
          type="text"
          placeholder="Поиск по названию"
          class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none lg:col-span-4"
        />
        <select
          v-model="sportFilter"
          class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none lg:col-span-3"
        >
          <option value="">Все виды спорта</option>
          <option v-for="sport in SPORT_TYPES" :key="sport.value" :value="sport.value">
            {{ sport.label }}
          </option>
        </select>
        <select
          v-model="sortKey"
          class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none lg:col-span-3"
        >
          <option value="start_asc">По дате: ближайшие</option>
          <option value="start_desc">По дате: поздние</option>
          <option value="price_asc">По цене: сначала дешевле</option>
          <option value="price_desc">По цене: сначала дороже</option>
          <option value="capacity_desc">По местам: сначала больше</option>
          <option value="created_desc">Сначала новые</option>
        </select>
        <select
          v-model.number="pageSize"
          class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none lg:col-span-2"
        >
          <option :value="10">10 на странице</option>
          <option :value="25">25 на странице</option>
          <option :value="50">50 на странице</option>
          <option :value="100">100 на странице</option>
        </select>
        </div>

        <div class="grid gap-3 lg:grid-cols-12">
        <div class="relative lg:col-span-8">
          <button
            type="button"
            class="flex w-full items-center justify-between rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
            @click="isCalendarOpen = !isCalendarOpen"
          >
            <span>{{ dateRangeLabel }}</span>
            <span class="text-xs text-slate-400">{{ calendarTitle }}</span>
          </button>
          <div
            v-if="isCalendarOpen"
            class="absolute z-20 mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 p-3 shadow-xl shadow-black/60"
          >
            <div class="mb-2 flex items-center justify-between">
              <button
                type="button"
                class="rounded bg-slate-800 px-2 py-1 text-xs text-slate-100 transition hover:bg-slate-700"
                @click="shiftCalendarMonth(-1)"
              >
                Назад
              </button>
              <div class="text-xs text-slate-300">{{ calendarTitle }}</div>
              <button
                type="button"
                class="rounded bg-slate-800 px-2 py-1 text-xs text-slate-100 transition hover:bg-slate-700"
                @click="shiftCalendarMonth(1)"
              >
                Вперед
              </button>
            </div>
            <div
              class="grid grid-cols-7 gap-1 text-center text-[10px] uppercase tracking-wide text-slate-400"
            >
              <div v-for="label in weekdayLabels" :key="label">{{ label }}</div>
            </div>
            <div class="mt-1 grid grid-cols-7 gap-1">
              <button
                v-for="day in calendarDays"
                :key="day.key"
                type="button"
                class="rounded px-2 py-1 text-xs transition"
                :class="calendarDayClasses(day)"
                @click="pickCalendarDate(day.date)"
              >
                {{ day.date.getDate() }}
              </button>
            </div>
            <div class="mt-2 flex flex-wrap gap-2">
              <button
                type="button"
                class="rounded bg-slate-800 px-2 py-1 text-[11px] text-slate-100 transition hover:bg-slate-700"
                @click="setToday"
              >
                Сегодня
              </button>
              <button
                type="button"
                class="rounded bg-slate-800 px-2 py-1 text-[11px] text-slate-100 transition hover:bg-slate-700"
                @click="setNext7Days"
              >
                7 дней
              </button>
              <button
                type="button"
                class="rounded bg-slate-800 px-2 py-1 text-[11px] text-slate-100 transition hover:bg-slate-700"
                @click="clearDates"
              >
                Сброс дат
              </button>
              <button
                type="button"
                class="ml-auto rounded bg-slate-800 px-2 py-1 text-[11px] text-slate-100 transition hover:bg-slate-700"
                @click="isCalendarOpen = false"
              >
                Готово
              </button>
            </div>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-2 lg:col-span-4 lg:justify-end">
          <button
            class="rounded-lg bg-slate-800 px-3 py-2 text-xs text-slate-100 transition hover:bg-slate-700"
            @click="setToday"
          >
            Сегодня
          </button>
          <button
            class="rounded-lg bg-slate-800 px-3 py-2 text-xs text-slate-100 transition hover:bg-slate-700"
            @click="setNext7Days"
          >
            7 дней
          </button>
          <button
            class="rounded-lg bg-slate-800 px-3 py-2 text-xs text-slate-100 transition hover:bg-slate-700"
            @click="clearDates"
          >
            Сброс дат
          </button>
          <button
            class="rounded-lg bg-slate-800 px-3 py-2 text-xs text-slate-100 transition hover:bg-slate-700"
            @click="resetAll"
          >
            Сбросить все
          </button>
        </div>
      </div>
    </div>
    </div>

    <div v-if="loading" class="py-10 text-center text-sm text-slate-400">Загрузка...</div>
    <div v-else-if="error" class="py-10 text-center text-sm text-red-300">{{ error }}</div>

    <div v-else>
      <div v-if="events.length" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <RouterLink
          v-for="evt in events"
          :key="evt.id"
          :to="`/events/${evt.id}`"
          class="flex flex-col justify-between rounded-xl border border-slate-700/70 bg-slate-900/80 p-4 shadow-md shadow-black/40 transition hover:-translate-y-1 hover:border-orange-500 hover:bg-slate-900 hover:shadow-xl"
        >
          <div>
            <div class="flex flex-wrap items-center gap-1.5">
              <span
                class="inline-flex items-center rounded-full bg-slate-800 px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.18em] text-slate-300"
              >
                {{ sportLabel(evt.sport_type) }}
              </span>
              <span
                v-if="evt.my_registration_status"
                :class="registrationBadgeClass(evt.my_registration_status)"
                class="registration-pill"
              >
                {{ registrationStatusLabel(evt.my_registration_status) }}
              </span>
            </div>
            <h3 class="mt-2 line-clamp-2 text-sm font-semibold text-slate-50">
              {{ evt.title }}
            </h3>
            <p v-if="evt.description" class="mt-1 line-clamp-3 text-xs text-slate-400">
              {{ shortDescription(evt.description) }}
            </p>
          </div>
          <div class="mt-4 flex items-center justify-between border-t border-slate-700/60 pt-3 text-xs">
            <div>
              <div class="text-[10px] uppercase tracking-wide text-slate-400">Когда</div>
              <div class="text-slate-100">{{ formatDate(evt.start_time) }}</div>
            </div>
            <div class="text-right">
              <div class="text-[10px] uppercase tracking-wide text-slate-400">Места</div>
              <div class="text-slate-100">{{ evt.registered_count || 0 }} / {{ evt.capacity }}</div>
            </div>
            <div class="text-right">
              <div class="text-[10px] uppercase tracking-wide text-slate-400">Цена</div>
              <div class="font-semibold text-orange-400">{{ evt.price_per_person }} ₽</div>
            </div>
          </div>
        </RouterLink>
      </div>

      <div v-else class="py-8 text-center text-sm text-slate-400">
        {{
          hasFilters
            ? "По текущим фильтрам ничего не найдено."
            : "Пока нет запланированных мероприятий."
        }}
      </div>

      <div
        v-if="totalPages > 1"
        class="mt-4 flex flex-wrap items-center justify-center gap-2 text-xs"
      >
        <button
          class="rounded-lg bg-slate-800 px-3 py-1 text-slate-100 disabled:opacity-50"
          :disabled="page === 1"
          @click="goFirst"
        >
          В начало
        </button>
        <button
          class="rounded-lg bg-slate-800 px-3 py-1 text-slate-100 disabled:opacity-50"
          :disabled="page === 1"
          @click="goPrev"
        >
          Назад
        </button>
        <span class="rounded-lg border border-slate-700 px-3 py-1 text-slate-300">
          Страница {{ page }} / {{ totalPages }}
        </span>
        <button
          class="rounded-lg bg-slate-800 px-3 py-1 text-slate-100 disabled:opacity-50"
          :disabled="page === totalPages"
          @click="goNext"
        >
          Вперед
        </button>
        <button
          class="rounded-lg bg-slate-800 px-3 py-1 text-slate-100 disabled:opacity-50"
          :disabled="page === totalPages"
          @click="goLast"
        >
          В конец
        </button>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import { fetchEvents, type Event } from "@/api/events";
import { SPORT_TYPES, sportLabel, type SportType } from "@/constants/sports";
import { registrationStatusLabel, type RegistrationStatus } from "@/constants/domain";
import { useAuthStore } from "@/stores/auth";

type SortKey =
  | "start_asc"
  | "start_desc"
  | "price_asc"
  | "price_desc"
  | "capacity_desc"
  | "created_desc";

type CalendarDay = {
  key: string;
  date: Date;
  isCurrentMonth: boolean;
};

const weekdayLabels = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"];

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const events = ref<Event[]>([]);
const total = ref(0);
const loading = ref(false);
const error = ref("");
const titleFilter = ref("");
const sportFilter = ref<SportType | "">("");
const dateFrom = ref("");
const dateTo = ref("");
const sortKey = ref<SortKey>("start_asc");
const page = ref(1);
const pageSize = ref(10);
const isCalendarOpen = ref(false);
const calendarCursor = ref(startOfMonth(new Date()));
let delayedReloadHandle: ReturnType<typeof setTimeout> | null = null;
let isSyncingRoute = false;
let isApplyingRouteState = false;

const hasFilters = computed(
  () =>
    Boolean(titleFilter.value.trim()) ||
    Boolean(sportFilter.value) ||
    Boolean(dateFrom.value) ||
    Boolean(dateTo.value) ||
    sortKey.value !== "start_asc"
);

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)));

const selectedFromDate = computed(() => parseYmd(dateFrom.value));
const selectedToDate = computed(() => parseYmd(dateTo.value));
const dateRangeLabel = computed(() => {
  if (!dateFrom.value && !dateTo.value) return "Период: любые даты";
  if (dateFrom.value && !dateTo.value) return `Период: ${formatRuDate(dateFrom.value)}`;
  return `Период: ${formatRuDate(dateFrom.value)} — ${formatRuDate(dateTo.value)}`;
});
const calendarTitle = computed(() =>
  calendarCursor.value.toLocaleDateString("ru-RU", { month: "long", year: "numeric" })
);
const calendarDays = computed<CalendarDay[]>(() => {
  const start = startOfWeekMonday(startOfMonth(calendarCursor.value));
  const days: CalendarDay[] = [];
  for (let i = 0; i < 42; i += 1) {
    const date = new Date(start);
    date.setDate(start.getDate() + i);
    days.push({
      key: formatYmd(date),
      date,
      isCurrentMonth: date.getMonth() === calendarCursor.value.getMonth(),
    });
  }
  return days;
});

function formatDate(s: string) {
  return new Date(s).toLocaleString("ru-RU", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function shortDescription(text?: string) {
  if (!text) return "";
  return text.length <= 80 ? text : text.slice(0, 80) + "…";
}

function registrationBadgeClass(status: RegistrationStatus): string {
  if (status === "active") return "registration-pill--active";
  if (status === "waitlist") return "registration-pill--waitlist";
  return "registration-pill--attended";
}

function localDate(dateObj: Date): string {
  const year = dateObj.getFullYear();
  const month = String(dateObj.getMonth() + 1).padStart(2, "0");
  const day = String(dateObj.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function parseYmd(value: string): Date | null {
  if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
  const [year, month, day] = value.split("-").map(Number);
  return new Date(year, month - 1, day);
}

function formatYmd(dateObj: Date): string {
  return localDate(dateObj);
}

function formatRuDate(value: string): string {
  const dateObj = parseYmd(value);
  if (!dateObj) return value;
  return dateObj.toLocaleDateString("ru-RU", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

function startOfMonth(dateObj: Date): Date {
  return new Date(dateObj.getFullYear(), dateObj.getMonth(), 1);
}

function startOfWeekMonday(dateObj: Date): Date {
  const dayIndex = (dateObj.getDay() + 6) % 7;
  const result = new Date(dateObj);
  result.setDate(result.getDate() - dayIndex);
  return result;
}

function shiftCalendarMonth(delta: number) {
  calendarCursor.value = new Date(
    calendarCursor.value.getFullYear(),
    calendarCursor.value.getMonth() + delta,
    1
  );
}

function isSameDate(a: Date | null, b: Date | null): boolean {
  if (!a || !b) return false;
  return (
    a.getFullYear() === b.getFullYear()
    && a.getMonth() === b.getMonth()
    && a.getDate() === b.getDate()
  );
}

function isDateInRange(day: Date): boolean {
  if (!selectedFromDate.value || !selectedToDate.value) return false;
  const dayTs = day.getTime();
  return dayTs > selectedFromDate.value.getTime() && dayTs < selectedToDate.value.getTime();
}

function calendarDayClasses(day: CalendarDay): string {
  const isStart = isSameDate(day.date, selectedFromDate.value);
  const isEnd = isSameDate(day.date, selectedToDate.value);
  if (isStart || isEnd) return "bg-orange-500 text-slate-950 font-semibold";
  if (isDateInRange(day.date)) return "bg-orange-500/20 text-orange-200";
  if (!day.isCurrentMonth) return "text-slate-600 hover:bg-slate-900";
  return "text-slate-200 hover:bg-slate-800";
}

function pickCalendarDate(day: Date) {
  const picked = formatYmd(day);
  if (!dateFrom.value || dateTo.value) {
    dateFrom.value = picked;
    dateTo.value = "";
    return;
  }
  if (picked < dateFrom.value) {
    dateTo.value = dateFrom.value;
    dateFrom.value = picked;
  } else {
    dateTo.value = picked;
  }
}

function toIsoStartOfDay(dateValue: string): string | undefined {
  if (!dateValue) return undefined;
  return `${dateValue}T00:00:00`;
}

function toIsoEndOfDay(dateValue: string): string | undefined {
  if (!dateValue) return undefined;
  return `${dateValue}T23:59:59`;
}

function sortParams(current: SortKey): {
  sort_by: "start_time" | "price_per_person" | "capacity" | "created_at";
  sort_order: "asc" | "desc";
} {
  switch (current) {
    case "start_desc":
      return { sort_by: "start_time", sort_order: "desc" };
    case "price_asc":
      return { sort_by: "price_per_person", sort_order: "asc" };
    case "price_desc":
      return { sort_by: "price_per_person", sort_order: "desc" };
    case "capacity_desc":
      return { sort_by: "capacity", sort_order: "desc" };
    case "created_desc":
      return { sort_by: "created_at", sort_order: "desc" };
    default:
      return { sort_by: "start_time", sort_order: "asc" };
  }
}

function goFirst() {
  if (page.value > 1) page.value = 1;
}

function goPrev() {
  if (page.value > 1) page.value -= 1;
}

function goNext() {
  if (page.value < totalPages.value) page.value += 1;
}

function goLast() {
  if (page.value < totalPages.value) page.value = totalPages.value;
}

function setToday() {
  const now = new Date();
  const day = localDate(now);
  dateFrom.value = day;
  dateTo.value = day;
  calendarCursor.value = startOfMonth(now);
}

function setNext7Days() {
  const now = new Date();
  const end = new Date();
  end.setDate(now.getDate() + 6);
  dateFrom.value = localDate(now);
  dateTo.value = localDate(end);
  calendarCursor.value = startOfMonth(now);
}

function clearDates() {
  dateFrom.value = "";
  dateTo.value = "";
}

function resetAll() {
  titleFilter.value = "";
  sportFilter.value = "";
  dateFrom.value = "";
  dateTo.value = "";
  sortKey.value = "start_asc";
  pageSize.value = 10;
  page.value = 1;
}

function syncRouteQuery() {
  const query: Record<string, string> = {};
  if (titleFilter.value.trim()) query.title = titleFilter.value.trim();
  if (sportFilter.value) query.sport = sportFilter.value;
  if (dateFrom.value) query.from = dateFrom.value;
  if (dateTo.value) query.to = dateTo.value;
  if (sortKey.value !== "start_asc") query.sort = sortKey.value;
  if (pageSize.value !== 10) query.limit = String(pageSize.value);
  if (page.value !== 1) query.page = String(page.value);

  isSyncingRoute = true;
  router.replace({ path: "/events", query }).finally(() => {
    isSyncingRoute = false;
  });
}

function applyRouteQueryState() {
  isApplyingRouteState = true;
  const { query } = route;
  titleFilter.value = typeof query.title === "string" ? query.title : "";
  const routeSportType = typeof query.sport === "string" ? query.sport : "";
  sportFilter.value = SPORT_TYPES.some((sport) => sport.value === routeSportType)
    ? (routeSportType as SportType)
    : "";
  dateFrom.value = typeof query.from === "string" ? query.from : "";
  dateTo.value = typeof query.to === "string" ? query.to : "";

  if (dateFrom.value && dateTo.value && dateFrom.value > dateTo.value) {
    const oldFrom = dateFrom.value;
    dateFrom.value = dateTo.value;
    dateTo.value = oldFrom;
  }

  const fromDate = parseYmd(dateFrom.value);
  if (fromDate) calendarCursor.value = startOfMonth(fromDate);

  const sortValue = typeof query.sort === "string" ? query.sort : "start_asc";
  const allowedSorts: SortKey[] = [
    "start_asc",
    "start_desc",
    "price_asc",
    "price_desc",
    "capacity_desc",
    "created_desc",
  ];
  sortKey.value = allowedSorts.includes(sortValue as SortKey)
    ? (sortValue as SortKey)
    : "start_asc";

  const allowedPageSizes = [10, 25, 50, 100];
  const parsedPageSize = Number(query.limit);
  pageSize.value = allowedPageSizes.includes(parsedPageSize) ? parsedPageSize : 10;

  const parsedPage = Number(query.page);
  page.value = Number.isFinite(parsedPage) && parsedPage > 0 ? Math.trunc(parsedPage) : 1;
  nextTick(() => {
    isApplyingRouteState = false;
  });
}

async function load() {
  loading.value = true;
  error.value = "";
  try {
    const sort = sortParams(sortKey.value);
    const data = await fetchEvents({
      title: titleFilter.value.trim() || undefined,
      sport_type: sportFilter.value || undefined,
      date_from: toIsoStartOfDay(dateFrom.value),
      date_to: toIsoEndOfDay(dateTo.value),
      sort_by: sort.sort_by,
      sort_order: sort.sort_order,
      skip: (page.value - 1) * pageSize.value,
      limit: pageSize.value,
    }, auth.token);
    events.value = data.items;
    total.value = data.total;
  } catch (e: any) {
    error.value = e.message || "Не удалось загрузить мероприятия";
  } finally {
    loading.value = false;
  }
}

function scheduleReload() {
  if (delayedReloadHandle) clearTimeout(delayedReloadHandle);
  delayedReloadHandle = setTimeout(() => {
    syncRouteQuery();
    load();
  }, 250);
}

onMounted(async () => {
  applyRouteQueryState();
  await load();
});

watch(
  () => route.query,
  async () => {
    if (isSyncingRoute) return;
    applyRouteQueryState();
    await load();
  }
);

watch(page, () => {
  syncRouteQuery();
  load();
});

watch([titleFilter, sportFilter, dateFrom, dateTo, sortKey, pageSize], () => {
  if (isApplyingRouteState) return;
  if (page.value !== 1) {
    page.value = 1;
    return;
  }
  scheduleReload();
});

watch(totalPages, (value) => {
  if (page.value > value) page.value = value;
});

watch(
  () => auth.token,
  () => {
    load();
  }
);
</script>
