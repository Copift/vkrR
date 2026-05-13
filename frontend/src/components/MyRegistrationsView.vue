<template>
  <section class="py-6">
    <div class="mb-4">
      <h2 class="text-xl font-semibold text-slate-50">Мои записи</h2>
      <p class="mt-1 text-xs text-slate-400">События, на которые вы записаны.</p>
    </div>

    <p v-if="!auth.isAuthenticated" class="text-sm text-slate-400">
      Войдите, чтобы увидеть свои записи.
    </p>

    <div v-if="auth.isAuthenticated">
      <div v-if="loading" class="py-10 text-center text-sm text-slate-400">Загрузка...</div>
      <div v-else-if="error" class="py-10 text-center text-sm text-red-300">{{ error }}</div>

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
            <option v-for="status in REGISTRATION_STATUSES" :key="status.value" :value="status.value">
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

        <div v-if="registrations.length" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div
            v-for="reg in registrations"
            :key="reg.id"
            class="flex flex-col justify-between rounded-xl border border-slate-700/70 bg-slate-900/80 p-4 shadow-md shadow-black/40"
          >
            <RouterLink
              :to="`/events/${reg.event_id}`"
              class="block transition hover:-translate-y-0.5"
            >
              <span
                class="inline-flex items-center rounded-full bg-slate-800 px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.18em] text-slate-300"
              >
                {{ sportLabel(reg.event_sport_type) }}
              </span>
              <h3 class="mt-2 text-sm font-semibold text-slate-50 line-clamp-2">
                {{ reg.event_title || `Событие #${reg.event_id}` }}
              </h3>
              <p v-if="reg.event_description" class="mt-1 text-xs text-slate-400 line-clamp-3">
                {{ shortDescription(reg.event_description) }}
              </p>
            </RouterLink>

            <div class="mt-4 border-t border-slate-700/60 pt-3 text-xs">
              <div class="mb-3 flex items-center justify-between">
                <div>
                  <div class="text-slate-400 uppercase tracking-wide text-[10px]">Когда</div>
                  <div class="text-slate-100">
                    {{ reg.event_start_time ? formatDate(reg.event_start_time) : "Дата уточняется" }}
                  </div>
                </div>
                <div class="text-right">
                  <div class="text-slate-400 uppercase tracking-wide text-[10px]">Статус</div>
                  <div class="font-semibold text-emerald-400">{{ registrationStatusLabel(reg.status) }}</div>
                </div>
              </div>
              <button
                v-if="reg.status === 'active' || reg.status === 'waitlist'"
                class="w-full rounded-lg bg-slate-800 px-3 py-2 text-xs text-slate-100 transition hover:bg-slate-700"
                @click="cancel(reg.event_id)"
              >
                Отменить запись
              </button>
            </div>
          </div>
        </div>

        <div v-else class="py-10 text-center text-sm text-slate-400">
          {{ hasFilters ? "По текущим фильтрам ничего не найдено." : "Пока нет активных записей." }}
        </div>

        <div
          v-if="totalPages > 1"
          class="mt-4 flex items-center justify-center gap-2 text-xs"
        >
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
import { fetchMyRegistrations, type EventRegistration } from "@/api/events";
import { apiRequest } from "@/api/client";
import { SPORT_TYPES, sportLabel, type SportType } from "@/constants/sports";
import {
  REGISTRATION_STATUSES,
  registrationStatusLabel,
  type RegistrationStatus,
} from "@/constants/domain";

const auth = useAuthStore();
const registrations = ref<EventRegistration[]>([]);
const total = ref(0);
const loading = ref(false);
const error = ref("");
const titleFilter = ref("");
const sportFilter = ref<SportType | "all">("all");
const statusFilter = ref<RegistrationStatus | "all">("all");
const page = ref(1);
const pageSize = ref(10);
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
    hour: "2-digit",
    minute: "2-digit",
  });
}

function shortDescription(text?: string | null) {
  if (!text) return "";
  return text.length <= 80 ? text : text.slice(0, 80) + "…";
}

async function load() {
  if (!auth.token) return;
  loading.value = true;
  error.value = "";
  try {
    const data = await fetchMyRegistrations(auth.token as string, {
      title: titleFilter.value.trim() || undefined,
      sport_type: sportFilter.value === "all" ? undefined : sportFilter.value,
      status: statusFilter.value === "all" ? undefined : statusFilter.value,
      skip: (page.value - 1) * pageSize.value,
      limit: pageSize.value,
    });
    registrations.value = data.items;
    total.value = data.total;
  } catch (e: any) {
    error.value = e.message || "Не удалось загрузить записи";
  } finally {
    loading.value = false;
  }
}

async function cancel(eventId: number) {
  if (!auth.token) return;
  try {
    await apiRequest(`/api/events/${eventId}/cancel`, { method: "POST" }, auth.token);
    await load();
  } catch (e: any) {
    error.value = e.message || "Не удалось отменить запись";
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
