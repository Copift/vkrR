<template>
  <section class="py-6">
    <div class="mb-4">
      <h2 class="text-xl font-semibold text-slate-50">Модерация мероприятий</h2>
      <p class="mt-1 text-xs text-slate-400">
        Проверка и публикация событий менеджеров.
      </p>
    </div>

    <p v-if="!auth.isAuthenticated" class="text-sm text-slate-400">
      Нужна авторизация.
    </p>

    <p v-else-if="auth.user?.role !== 'admin'" class="text-sm text-red-300">
      Доступ только для модератора.
    </p>

    <div v-else>
      <div class="mb-4 grid gap-3 sm:grid-cols-4">
        <input
          v-model.trim="titleFilter"
          type="text"
          placeholder="Поиск по названию"
          class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
        />
        <select
          v-model="statusFilter"
          class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
        >
          <option value="pending_moderation">На модерации</option>
          <option value="rejected_moderation">Отклоненные</option>
          <option value="published">Опубликованные</option>
          <option value="all">Все статусы</option>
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
        <div class="flex items-center justify-end text-xs text-slate-400">
          Найдено: <span class="ml-1 text-slate-200">{{ total }}</span>
        </div>
      </div>

      <div v-if="loading" class="py-8 text-center text-sm text-slate-400">Загрузка...</div>
      <div v-else-if="error" class="py-8 text-center text-sm text-red-300">{{ error }}</div>
      <div v-else-if="!events.length" class="py-8 text-center text-sm text-slate-400">
        {{ hasFilters ? "По фильтрам ничего не найдено." : "Очередь модерации пуста." }}
      </div>

      <div v-else class="space-y-3">
        <div
          v-for="evt in events"
          :key="evt.id"
          class="rounded-xl border border-slate-700/70 bg-slate-900/80 px-4 py-3 text-sm shadow-md shadow-black/40"
        >
          <div class="flex items-start justify-between gap-3">
            <div>
              <div class="font-semibold text-slate-50">{{ evt.title }}</div>
              <div class="text-xs text-slate-400">
                {{ formatDate(evt.start_time) }} · manager_id={{ evt.manager_id }}
              </div>
            </div>
            <div class="text-right text-xs text-slate-300">
              <div>Статус: {{ eventStatusLabel(evt.status) }}</div>
              <div>Мест: {{ evt.registered_count || 0 }} / {{ evt.capacity }}</div>
            </div>
          </div>

          <p v-if="evt.description" class="mt-2 text-xs text-slate-300">
            {{ evt.description }}
          </p>

          <div v-if="evt.status === 'pending_moderation' && evt.moderation_due_at" class="mt-2 text-xs text-amber-300">
            Автопроверка после: {{ formatDate(evt.moderation_due_at) }}
          </div>

          <div v-if="evt.status === 'rejected_moderation'" class="mt-2 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-100">
            Причина: {{ evt.moderation_reason || "не указана" }}
          </div>

          <div class="mt-2">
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

          <div
            v-if="expandedModerationHistoryEventId === evt.id"
            class="mt-2 rounded-lg border border-slate-700/70 bg-slate-950/60 p-2"
          >
            <div v-if="moderationHistoryByEvent[evt.id]?.loading" class="py-2 text-xs text-slate-400">
              Загружаю историю...
            </div>
            <div v-else-if="moderationHistoryByEvent[evt.id]?.error" class="py-2 text-xs text-red-300">
              {{ moderationHistoryByEvent[evt.id]?.error }}
            </div>
            <div v-else-if="moderationHistoryByEvent[evt.id]?.items.length" class="space-y-2">
              <div
                v-for="log in moderationHistoryByEvent[evt.id].items"
                :key="`moderation-log-${evt.id}-${log.id}`"
                class="rounded bg-slate-900 px-2 py-2 text-xs text-slate-300"
              >
                <div class="font-medium text-slate-100">{{ moderationActionLabel(log.action) }}</div>
                <div class="text-slate-400">
                  {{ formatDate(log.created_at) }} · {{ log.actor_user_email || "Автомодерация" }}
                </div>
                <div v-if="log.reason" class="mt-1 text-slate-300">{{ log.reason }}</div>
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

          <div class="mt-3 grid gap-2 sm:grid-cols-[1fr_auto_auto]">
            <input
              v-model.trim="rejectReasonByEvent[evt.id]"
              type="text"
              placeholder="Причина отклонения (необязательно)"
              class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 focus:border-orange-500 focus:outline-none"
            />
            <button
              class="rounded-lg bg-red-500 px-3 py-2 text-xs font-medium text-white transition hover:bg-red-400 disabled:opacity-50"
              :disabled="approveLoadingByEvent[evt.id] || rejectLoadingByEvent[evt.id]"
              @click="rejectEvent(evt.id)"
            >
              {{ rejectLoadingByEvent[evt.id] ? "Отклонение..." : "Отклонить" }}
            </button>
            <button
              class="rounded-lg bg-emerald-600 px-3 py-2 text-xs font-medium text-white transition hover:bg-emerald-500 disabled:opacity-50"
              :disabled="approveLoadingByEvent[evt.id] || rejectLoadingByEvent[evt.id]"
              @click="approveEvent(evt.id)"
            >
              {{ approveLoadingByEvent[evt.id] ? "Публикация..." : "Одобрить" }}
            </button>
          </div>
        </div>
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
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import {
  fetchEventModerationHistory,
  fetchModerationQueue,
  moderationApproveEvent,
  moderationRejectEvent,
  type Event as EventItem,
  type EventModerationLog,
} from "@/api/events";
import {
  eventStatusLabel,
  moderationActionLabel,
  type EventStatus,
} from "@/constants/domain";
import { useAuthStore } from "@/stores/auth";

const auth = useAuthStore();
const events = ref<EventItem[]>([]);
const total = ref(0);
const loading = ref(false);
const error = ref("");
const titleFilter = ref("");
const statusFilter = ref<EventStatus | "all">("pending_moderation");
const page = ref(1);
const pageSize = ref(25);
const rejectReasonByEvent = ref<Record<number, string>>({});
const approveLoadingByEvent = ref<Record<number, boolean>>({});
const rejectLoadingByEvent = ref<Record<number, boolean>>({});
const moderationHistoryByEvent = ref<Record<number, {
  items: EventModerationLog[];
  total: number;
  page: number;
  loading: boolean;
  error: string;
}>>({});
const expandedModerationHistoryEventId = ref<number | null>(null);
const moderationHistoryPageSize = 5;
let filterDebounceHandle: ReturnType<typeof setTimeout> | null = null;

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)));
const hasFilters = computed(
  () => Boolean(titleFilter.value.trim()) || statusFilter.value !== "pending_moderation"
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

function ensureModerationHistoryState(eventId: number) {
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

async function load() {
  if (!auth.token || auth.user?.role !== "admin") return;
  loading.value = true;
  error.value = "";
  try {
    const data = await fetchModerationQueue(auth.token, {
      title: titleFilter.value.trim() || undefined,
      status: statusFilter.value === "all" ? undefined : statusFilter.value,
      skip: (page.value - 1) * pageSize.value,
      limit: pageSize.value,
    });
    events.value = data.items;
    total.value = data.total;
  } catch (e: any) {
    error.value = e.message || "Не удалось загрузить очередь модерации";
  } finally {
    loading.value = false;
  }
}

async function approveEvent(eventId: number) {
  if (!auth.token) return;
  approveLoadingByEvent.value[eventId] = true;
  error.value = "";
  try {
    await moderationApproveEvent(eventId, auth.token);
    if (expandedModerationHistoryEventId.value === eventId) {
      await loadModerationHistory(eventId);
    }
    await load();
  } catch (e: any) {
    error.value = e.message || "Не удалось опубликовать событие";
  } finally {
    approveLoadingByEvent.value[eventId] = false;
  }
}

async function rejectEvent(eventId: number) {
  if (!auth.token) return;
  rejectLoadingByEvent.value[eventId] = true;
  error.value = "";
  try {
    await moderationRejectEvent(eventId, auth.token, {
      reason: rejectReasonByEvent.value[eventId] || undefined,
    });
    rejectReasonByEvent.value[eventId] = "";
    if (expandedModerationHistoryEventId.value === eventId) {
      await loadModerationHistory(eventId);
    }
    await load();
  } catch (e: any) {
    error.value = e.message || "Не удалось отклонить событие";
  } finally {
    rejectLoadingByEvent.value[eventId] = false;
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

watch([titleFilter, statusFilter], () => {
  page.value = 1;
  scheduleFilteredLoad();
});

watch(totalPages, (value) => {
  if (page.value > value) page.value = value;
});
</script>
