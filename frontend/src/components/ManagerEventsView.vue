<template>
  <section class="py-8">
    <div class="mb-4 flex items-center justify-between">
      <h2 class="text-xl font-semibold text-slate-50">Мои события (менеджер)</h2>
      <RouterLink
        to="/manager/events/new"
        class="rounded-lg bg-orange-500 px-4 py-2 text-xs font-medium text-slate-950 hover:bg-orange-400"
      >
        Создать событие
      </RouterLink>
    </div>

    <p v-if="!auth.isAuthenticated" class="text-sm text-slate-400">
      Войдите как менеджер, чтобы управлять событиями.
    </p>

    <div v-if="auth.isAuthenticated">
      <div v-if="loading" class="py-8 text-center text-sm text-slate-400">Загрузка...</div>
      <div v-else-if="error" class="py-8 text-center text-sm text-red-300">{{ error }}</div>

      <div v-else>
        <div class="mb-4 grid gap-3 sm:grid-cols-4">
          <input
            v-model.trim="titleFilter"
            type="text"
            placeholder="Фильтр по названию"
            class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          />
          <select
            v-model="sportFilter"
            class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          >
            <option value="all">Все виды спорта</option>
            <option v-for="sport in SPORT_TYPES" :key="sport.value" :value="sport.value">
              {{ sport.label }}
            </option>
          </select>
          <select
            v-model="statusFilter"
            class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          >
            <option value="all">Все статусы</option>
            <option v-for="status in EVENT_STATUSES" :key="status.value" :value="status.value">
              {{ status.label }}
            </option>
          </select>
          <select
            v-model.number="pageSize"
            class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          >
            <option :value="10">10 на странице</option>
            <option :value="25">25 на странице</option>
            <option :value="50">50 на странице</option>
            <option :value="100">100 на странице</option>
          </select>
        </div>

        <div v-if="events.length" class="space-y-3">
          <div
            v-for="evt in events"
            :key="evt.id"
            class="rounded-xl border border-slate-700/70 bg-slate-900/80 px-4 py-3 text-sm shadow-md shadow-black/40"
          >
            <div class="flex items-center justify-between gap-3">
              <div>
                <div class="font-semibold text-slate-50">{{ evt.title }}</div>
                <div class="text-xs text-slate-400">
                  {{ formatDate(evt.start_time) }} · {{ sportLabel(evt.sport_type) }}
                </div>
              </div>
              <div class="text-right text-xs text-slate-300">
                <div>Статус: {{ eventStatusLabel(evt.status) }}</div>
                <div>Мест: {{ evt.registered_count || 0 }} / {{ evt.capacity }}</div>
                <div
                  v-if="evt.status === 'pending_moderation' && evt.moderation_due_at"
                  class="text-[11px] text-amber-300"
                >
                  Проверка после: {{ formatDate(evt.moderation_due_at) }}
                </div>
              </div>
            </div>

            <div
              v-if="evt.status === 'pending_moderation'"
              class="mt-2 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-200"
            >
              Событие ожидает фоновую модерацию. До публикации запись пользователей недоступна.
            </div>

            <div
              v-if="evt.status === 'rejected_moderation'"
              class="mt-2 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-100"
            >
              <div class="mb-2">
                Причина отклонения:
                {{ evt.moderation_reason || "Причина не указана." }}
              </div>
              <button
                class="rounded-lg bg-red-500 px-3 py-1 text-xs font-medium text-white transition hover:bg-red-400 disabled:opacity-50"
                :disabled="recheckLoadingByEvent[evt.id]"
                @click="recheckEvent(evt.id)"
              >
                {{
                  recheckLoadingByEvent[evt.id]
                    ? "Отправка..."
                    : "Отправить на повторную модерацию"
                }}
              </button>
            </div>

            <div class="mt-3 border-t border-slate-700/60 pt-3">
              <div class="mb-3">
                <button
                  class="rounded-lg bg-slate-800 px-3 py-1 text-xs text-slate-100 transition hover:bg-slate-700"
                  @click="toggleModerationHistory(evt.id)"
                >
                  {{
                    expandedModerationHistoryEventId === evt.id
                      ? "Скрыть историю модерации"
                      : "Показать историю модерации"
                  }}
                </button>
              </div>

              <div v-if="expandedModerationHistoryEventId === evt.id" class="mb-3 rounded-lg border border-slate-700/70 bg-slate-950/50 p-2">
                <div v-if="moderationHistoryByEvent[evt.id]?.loading" class="py-2 text-xs text-slate-400">
                  Загружаю историю...
                </div>
                <div v-else-if="moderationHistoryByEvent[evt.id]?.error" class="py-2 text-xs text-red-300">
                  {{ moderationHistoryByEvent[evt.id]?.error }}
                </div>
                <div v-else-if="moderationHistoryByEvent[evt.id]?.items.length" class="space-y-2">
                  <div
                    v-for="log in moderationHistoryByEvent[evt.id].items"
                    :key="`mod-history-${evt.id}-${log.id}`"
                    class="rounded bg-slate-900 px-2 py-2 text-xs text-slate-300"
                  >
                    <div class="font-medium text-slate-100">
                      {{ moderationActionLabel(log.action) }}
                    </div>
                    <div class="text-slate-400">
                      {{ formatDate(log.created_at) }}
                      ·
                      {{ log.actor_user_email || "Автомодерация" }}
                    </div>
                    <div v-if="log.reason" class="mt-1 text-slate-300">
                      {{ log.reason }}
                    </div>
                  </div>

                  <div
                    v-if="moderationHistoryTotalPages(evt.id) > 1"
                    class="flex items-center justify-center gap-2 pt-1 text-[11px]"
                  >
                    <button
                      class="rounded bg-slate-800 px-2 py-0.5 text-slate-100 disabled:opacity-50"
                      :disabled="(moderationHistoryByEvent[evt.id]?.page || 1) === 1"
                      @click="changeModerationHistoryPage(evt.id, -1)"
                    >
                      Назад
                    </button>
                    <span class="text-slate-400">
                      {{ moderationHistoryByEvent[evt.id]?.page || 1 }} /
                      {{ moderationHistoryTotalPages(evt.id) }}
                    </span>
                    <button
                      class="rounded bg-slate-800 px-2 py-0.5 text-slate-100 disabled:opacity-50"
                      :disabled="(moderationHistoryByEvent[evt.id]?.page || 1) >= moderationHistoryTotalPages(evt.id)"
                      @click="changeModerationHistoryPage(evt.id, 1)"
                    >
                      Вперед
                    </button>
                  </div>
                </div>
                <div v-else class="py-2 text-xs text-slate-400">История пока пустая.</div>
              </div>

              <div class="mb-2 flex items-center justify-between">
                <button
                  class="rounded-lg bg-slate-800 px-3 py-1 text-xs text-slate-100 transition hover:bg-slate-700"
                  :disabled="!canManageRegistrations(evt)"
                  @click="toggleRegistrations(evt.id)"
                >
                  {{
                    expandedEventId === evt.id
                      ? "Скрыть список записавшихся"
                      : "Показать список записавшихся"
                  }}
                </button>
                <span v-if="registrationsByEvent[evt.id]" class="text-xs text-slate-400">
                  Всего: {{ registrationsByEvent[evt.id].total }}
                </span>
              </div>

              <p v-if="!canManageRegistrations(evt)" class="mb-2 text-xs text-slate-400">
                Управление записями доступно только для опубликованных мероприятий.
              </p>

              <div v-if="expandedEventId === evt.id">
                <div class="mb-2 rounded-lg border border-slate-700/70 bg-slate-950/50 p-2">
                  <label class="mb-1 block text-[10px] uppercase tracking-wide text-slate-400">
                    Добавить пользователя вручную (user_id)
                  </label>
                  <div class="flex flex-wrap items-center gap-2">
                    <input
                      :value="addUserIdByEvent[evt.id] ?? ''"
                      type="number"
                      min="1"
                      class="w-40 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-100"
                      @input="onAddUserInput(evt.id, $event)"
                    />
                    <button
                      class="rounded-lg bg-slate-800 px-3 py-1 text-xs text-slate-100 transition hover:bg-slate-700 disabled:opacity-50"
                      :disabled="addUserLoadingByEvent[evt.id]"
                      @click="addUserToEvent(evt.id)"
                    >
                      Добавить
                    </button>
                  </div>
                  <p v-if="addUserErrorByEvent[evt.id]" class="mt-1 text-xs text-red-300">
                    {{ addUserErrorByEvent[evt.id] }}
                  </p>
                </div>

                <div
                  v-if="registrationsByEvent[evt.id]?.summary"
                  class="mb-2 grid gap-2 rounded-lg border border-slate-700/70 bg-slate-950/50 p-2 text-xs text-slate-300 sm:grid-cols-3"
                >
                  <div>Пришли: {{ registrationsByEvent[evt.id]?.summary?.attended_count }}</div>
                  <div>
                    Оплатили: {{ registrationsByEvent[evt.id]?.summary?.paid_count }} /
                    {{ registrationsByEvent[evt.id]?.summary?.attended_count }}
                  </div>
                  <div>
                    Собрано: {{ registrationsByEvent[evt.id]?.summary?.collected_amount || 0 }} ₽
                  </div>
                  <div>
                    Ожидалось: {{ registrationsByEvent[evt.id]?.summary?.expected_amount || 0 }} ₽
                  </div>
                  <div>
                    К сбору:
                    {{ registrationsByEvent[evt.id]?.summary?.outstanding_amount || 0 }} ₽
                  </div>
                  <div>
                    Не оплатили:
                    {{ registrationsByEvent[evt.id]?.summary?.unpaid_attended_count || 0 }}
                  </div>
                </div>

                <div class="mb-2">
                  <label class="mb-1 block text-[10px] uppercase tracking-wide text-slate-400">
                    Фильтр по статусу
                  </label>
                  <select
                    :value="registrationsByEvent[evt.id]?.status || 'all'"
                    class="w-full rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-100 focus:border-orange-500 focus:outline-none"
                    @change="onRegistrationStatusChange(evt.id, $event)"
                  >
                    <option value="all">Все</option>
                    <option
                      v-for="status in REGISTRATION_STATUSES"
                      :key="`event-${evt.id}-reg-status-${status.value}`"
                      :value="status.value"
                    >
                      {{ status.label }}
                    </option>
                  </select>
                </div>

                <div v-if="registrationsByEvent[evt.id]?.loading" class="py-2 text-xs text-slate-400">
                  Загружаю список...
                </div>
                <div v-else-if="registrationsByEvent[evt.id]?.error" class="py-2 text-xs text-red-300">
                  {{ registrationsByEvent[evt.id]?.error }}
                </div>
                <div v-else-if="registrationsByEvent[evt.id]?.items.length" class="space-y-2">
                  <div
                    v-for="reg in registrationsByEvent[evt.id].items"
                    :key="reg.id"
                    class="rounded-lg bg-slate-950/70 px-3 py-2"
                  >
                    <div class="mb-2 flex items-center justify-between gap-2 text-xs text-slate-300">
                      <div>
                        {{ reg.user_full_name || "Без имени" }} ·
                        <span class="font-medium text-slate-100">{{ registrationStatusLabel(reg.status) }}</span>
                      </div>
                      <div class="text-right">
                        <div>Посещение: {{ reg.attended_at ? formatDate(reg.attended_at) : "нет" }}</div>
                        <div>
                          Оплата:
                          <span :class="reg.payment_status === 'paid' ? 'text-emerald-300' : 'text-amber-300'">
                            {{ reg.payment_status === "paid" ? "получена" : "не получена" }}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div class="flex flex-wrap items-center gap-2">
                      <button
                        v-if="reg.status === 'active' || reg.status === 'waitlist'"
                        class="rounded-lg bg-orange-500 px-3 py-1 text-xs font-medium text-slate-950 transition hover:bg-orange-400"
                        @click="markAttended(evt.id, reg.id)"
                      >
                        Отметить пришедшим
                      </button>

                      <button
                        v-if="reg.status === 'attended' && reg.payment_status !== 'paid'"
                        class="rounded-lg bg-emerald-600 px-3 py-1 text-xs font-medium text-slate-50 transition hover:bg-emerald-500"
                        @click="collectPayment(evt.id, reg.id, evt.price_per_person)"
                      >
                        Оплата получена
                      </button>

                      <button
                        v-if="reg.status === 'attended' && reg.payment_status === 'paid'"
                        class="rounded-lg bg-slate-700 px-3 py-1 text-xs text-slate-100 transition hover:bg-slate-600"
                        @click="resetPayment(evt.id, reg.id)"
                      >
                        Сброс оплаты
                      </button>

                      <span
                        v-if="reg.payment_status === 'paid' && reg.paid_amount !== null && reg.paid_amount !== undefined"
                        class="text-xs text-emerald-300"
                      >
                        Сумма: {{ reg.paid_amount }} ₽
                      </span>
                    </div>
                  </div>

                  <div
                    v-if="registrationTotalPages(evt.id) > 1"
                    class="flex items-center justify-center gap-2 pt-1 text-[11px]"
                  >
                    <button
                      class="rounded bg-slate-800 px-2 py-0.5 text-slate-100 disabled:opacity-50"
                      :disabled="(registrationsByEvent[evt.id]?.page || 1) === 1"
                      @click="changeRegistrationPage(evt.id, -1)"
                    >
                      Назад
                    </button>
                    <span class="text-slate-400">
                      {{ registrationsByEvent[evt.id]?.page || 1 }} /
                      {{ registrationTotalPages(evt.id) }}
                    </span>
                    <button
                      class="rounded bg-slate-800 px-2 py-0.5 text-slate-100 disabled:opacity-50"
                      :disabled="(registrationsByEvent[evt.id]?.page || 1) >= registrationTotalPages(evt.id)"
                      @click="changeRegistrationPage(evt.id, 1)"
                    >
                      Вперед
                    </button>
                  </div>
                </div>
                <div v-else class="py-2 text-xs text-slate-400">Пока никто не записался.</div>
              </div>
            </div>
          </div>
        </div>

        <div v-else class="py-8 text-center text-sm text-slate-400">
          {{ hasFilters ? "По текущим фильтрам ничего не найдено." : "У вас пока нет созданных событий." }}
        </div>

        <div v-if="totalPages > 1" class="mt-4 flex items-center justify-center gap-2 text-xs">
          <button
            class="rounded-lg bg-slate-800 px-3 py-1 text-slate-100 disabled:opacity-50"
            :disabled="page === 1"
            @click="page--"
          >
            Назад
          </button>
          <span class="text-slate-300">Страница {{ page }} / {{ totalPages }}</span>
          <button
            class="rounded-lg bg-slate-800 px-3 py-1 text-slate-100 disabled:opacity-50"
            :disabled="page === totalPages"
            @click="page++"
          >
            Вперед
          </button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import {
  collectRegistrationPayment,
  fetchEventModerationHistory,
  fetchEventRegistrations,
  fetchManagerEvents,
  managerAddRegistration,
  markRegistrationAttended,
  requestModerationRecheck,
  resetRegistrationPayment,
  type Event as EventItem,
  type EventModerationLog,
  type EventRegistration,
  type EventRegistrationSummary,
} from "@/api/events";
import { SPORT_TYPES, sportLabel, type SportType } from "@/constants/sports";
import {
  EVENT_STATUSES,
  eventStatusLabel,
  moderationActionLabel,
  REGISTRATION_STATUSES,
  registrationStatusLabel,
  type EventStatus,
  type RegistrationStatus,
} from "@/constants/domain";

type EventRegistrationsState = {
  items: EventRegistration[];
  total: number;
  page: number;
  status: RegistrationStatus | "all";
  loading: boolean;
  error: string;
  summary?: EventRegistrationSummary;
};

type ModerationHistoryState = {
  items: EventModerationLog[];
  total: number;
  page: number;
  loading: boolean;
  error: string;
};

const auth = useAuthStore();
const events = ref<EventItem[]>([]);
const total = ref(0);
const loading = ref(false);
const error = ref("");
const titleFilter = ref("");
const sportFilter = ref<SportType | "all">("all");
const statusFilter = ref<EventStatus | "all">("all");
const page = ref(1);
const pageSize = ref(10);
const expandedEventId = ref<number | null>(null);
const registrationsByEvent = ref<Record<number, EventRegistrationsState>>({});
const addUserIdByEvent = ref<Record<number, number | null>>({});
const addUserLoadingByEvent = ref<Record<number, boolean>>({});
const addUserErrorByEvent = ref<Record<number, string>>({});
const recheckLoadingByEvent = ref<Record<number, boolean>>({});
const moderationHistoryByEvent = ref<Record<number, ModerationHistoryState>>({});
const expandedModerationHistoryEventId = ref<number | null>(null);
const registrationPageSize = 8;
const moderationHistoryPageSize = 5;
let filterDebounceHandle: ReturnType<typeof setTimeout> | null = null;

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)));
const hasFilters = computed(
  () =>
    Boolean(titleFilter.value.trim()) ||
    sportFilter.value !== "all" ||
    statusFilter.value !== "all"
);

function formatDate(s: string) {
  return new Date(s).toLocaleString("ru-RU", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function canManageRegistrations(event: EventItem) {
  return event.status === "published" || (event.registered_count || 0) > 0;
}

function ensureModerationHistoryState(eventId: number): ModerationHistoryState {
  if (!moderationHistoryByEvent.value[eventId]) {
    moderationHistoryByEvent.value[eventId] = {
      items: [],
      total: 0,
      page: 1,
      loading: false,
      error: "",
    };
  }
  return moderationHistoryByEvent.value[eventId];
}

function ensureRegistrationState(eventId: number): EventRegistrationsState {
  if (!registrationsByEvent.value[eventId]) {
    registrationsByEvent.value[eventId] = {
      items: [],
      total: 0,
      page: 1,
      status: "all",
      loading: false,
      error: "",
      summary: undefined,
    };
  }
  return registrationsByEvent.value[eventId];
}

async function load() {
  if (!auth.token) return;
  loading.value = true;
  error.value = "";
  try {
    const data = await fetchManagerEvents(auth.token as string, {
      title: titleFilter.value.trim() || undefined,
      sport_type: sportFilter.value === "all" ? undefined : sportFilter.value,
      status: statusFilter.value === "all" ? undefined : statusFilter.value,
      skip: (page.value - 1) * pageSize.value,
      limit: pageSize.value,
    });
    events.value = data.items;
    total.value = data.total;
  } catch (e: any) {
    error.value = e.message || "Не удалось загрузить события";
  } finally {
    loading.value = false;
  }
}

async function loadEventRegistrations(eventId: number) {
  if (!auth.token) return;
  const state = ensureRegistrationState(eventId);
  state.loading = true;
  state.error = "";
  try {
    const data = await fetchEventRegistrations(eventId, auth.token, {
      status: state.status === "all" ? undefined : state.status,
      skip: (state.page - 1) * registrationPageSize,
      limit: registrationPageSize,
    });
    state.items = data.items;
    state.total = data.total;
    state.summary = data.summary;
  } catch (e: any) {
    state.error = e.message || "Не удалось загрузить список записавшихся";
  } finally {
    state.loading = false;
  }
}

async function loadModerationHistory(eventId: number) {
  if (!auth.token) return;
  const state = ensureModerationHistoryState(eventId);
  state.loading = true;
  state.error = "";
  try {
    const data = await fetchEventModerationHistory(eventId, auth.token, {
      skip: (state.page - 1) * moderationHistoryPageSize,
      limit: moderationHistoryPageSize,
    });
    state.items = data.items;
    state.total = data.total;
  } catch (e: any) {
    state.error = e.message || "Не удалось загрузить историю модерации";
  } finally {
    state.loading = false;
  }
}

function moderationHistoryTotalPages(eventId: number) {
  const state = ensureModerationHistoryState(eventId);
  return Math.max(1, Math.ceil(state.total / moderationHistoryPageSize));
}

async function toggleModerationHistory(eventId: number) {
  if (expandedModerationHistoryEventId.value === eventId) {
    expandedModerationHistoryEventId.value = null;
    return;
  }
  expandedModerationHistoryEventId.value = eventId;
  const state = ensureModerationHistoryState(eventId);
  if (!state.items.length && !state.loading) {
    await loadModerationHistory(eventId);
  }
}

async function changeModerationHistoryPage(eventId: number, delta: number) {
  const state = ensureModerationHistoryState(eventId);
  const nextPage = state.page + delta;
  const lastPage = moderationHistoryTotalPages(eventId);
  if (nextPage < 1 || nextPage > lastPage) return;
  state.page = nextPage;
  await loadModerationHistory(eventId);
}

async function toggleRegistrations(eventId: number) {
  const event = events.value.find((item) => item.id === eventId);
  if (!event || !canManageRegistrations(event)) return;
  if (expandedEventId.value === eventId) {
    expandedEventId.value = null;
    return;
  }
  expandedEventId.value = eventId;
  const state = ensureRegistrationState(eventId);
  if (!state.items.length && !state.loading) {
    await loadEventRegistrations(eventId);
  }
}

function registrationTotalPages(eventId: number) {
  const state = ensureRegistrationState(eventId);
  return Math.max(1, Math.ceil(state.total / registrationPageSize));
}

async function onRegistrationStatusChange(eventId: number, event: globalThis.Event) {
  const target = event.target as HTMLSelectElement;
  const state = ensureRegistrationState(eventId);
  state.status = target.value as RegistrationStatus | "all";
  state.page = 1;
  await loadEventRegistrations(eventId);
}

async function changeRegistrationPage(eventId: number, delta: number) {
  const state = ensureRegistrationState(eventId);
  const nextPage = state.page + delta;
  const lastPage = registrationTotalPages(eventId);
  if (nextPage < 1 || nextPage > lastPage) return;
  state.page = nextPage;
  await loadEventRegistrations(eventId);
}

async function markAttended(eventId: number, registrationId: number) {
  if (!auth.token) return;
  try {
    await markRegistrationAttended(eventId, registrationId, auth.token);
    await loadEventRegistrations(eventId);
  } catch (e: any) {
    error.value = e.message || "Не удалось отметить посещение";
  }
}

async function collectPayment(eventId: number, registrationId: number, defaultAmount: number) {
  if (!auth.token) return;
  try {
    await collectRegistrationPayment(eventId, registrationId, auth.token, {
      amount: defaultAmount,
    });
    await loadEventRegistrations(eventId);
  } catch (e: any) {
    error.value = e.message || "Не удалось отметить оплату";
  }
}

async function resetPayment(eventId: number, registrationId: number) {
  if (!auth.token) return;
  try {
    await resetRegistrationPayment(eventId, registrationId, auth.token);
    await loadEventRegistrations(eventId);
  } catch (e: any) {
    error.value = e.message || "Не удалось сбросить оплату";
  }
}

function onAddUserInput(eventId: number, event: globalThis.Event) {
  const target = event.target as HTMLInputElement;
  const value = Number(target.value);
  addUserIdByEvent.value[eventId] = Number.isFinite(value) && value > 0 ? value : null;
}

async function addUserToEvent(eventId: number) {
  if (!auth.token) return;
  const userId = addUserIdByEvent.value[eventId];
  if (!userId) {
    addUserErrorByEvent.value[eventId] = "Укажите корректный user_id";
    return;
  }
  addUserLoadingByEvent.value[eventId] = true;
  addUserErrorByEvent.value[eventId] = "";
  try {
    await managerAddRegistration(eventId, userId, auth.token);
    await loadEventRegistrations(eventId);
    await load();
    addUserIdByEvent.value[eventId] = null;
  } catch (e: any) {
    addUserErrorByEvent.value[eventId] = e.message || "Не удалось добавить пользователя";
  } finally {
    addUserLoadingByEvent.value[eventId] = false;
  }
}

async function recheckEvent(eventId: number) {
  if (!auth.token) return;
  recheckLoadingByEvent.value[eventId] = true;
  error.value = "";
  try {
    await requestModerationRecheck(eventId, auth.token);
    if (expandedEventId.value === eventId) {
      expandedEventId.value = null;
    }
    if (expandedModerationHistoryEventId.value === eventId) {
      await loadModerationHistory(eventId);
    }
    await load();
  } catch (e: any) {
    error.value = e.message || "Не удалось отправить на повторную модерацию";
  } finally {
    recheckLoadingByEvent.value[eventId] = false;
  }
}

function scheduleFilteredLoad() {
  if (filterDebounceHandle) clearTimeout(filterDebounceHandle);
  filterDebounceHandle = setTimeout(() => {
    load();
  }, 250);
}

onMounted(load);

watch([page, pageSize], () => {
  load();
});

watch([titleFilter, sportFilter, statusFilter], () => {
  page.value = 1;
  scheduleFilteredLoad();
});

watch(totalPages, (value) => {
  if (page.value > value) page.value = value;
});
</script>
