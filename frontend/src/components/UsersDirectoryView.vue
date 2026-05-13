<template>
  <section class="py-6">
    <div class="mb-4">
      <h2 class="text-xl font-semibold text-slate-50">Пользователи</h2>
      <p class="mt-1 text-xs text-slate-400">Список пользователей, рейтинги и управление доступом.</p>
    </div>

    <p v-if="!auth.isAuthenticated" class="text-sm text-slate-400">
      Войдите, чтобы открыть список пользователей.
    </p>

    <div v-else>
      <div class="mb-4 grid gap-3 sm:grid-cols-4">
        <input
          v-model.trim="q"
          type="text"
          placeholder="Поиск email/имя"
          class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
        />
        <select
          v-model="roleFilter"
          class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
        >
          <option value="all">Все роли</option>
          <option v-for="role in USER_ROLES" :key="role.value" :value="role.value">
            {{ role.label }}
          </option>
        </select>
        <select
          v-model="activeFilter"
          class="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
        >
          <option value="all">Все статусы</option>
          <option value="active">Активные</option>
          <option value="inactive">Заблокированные</option>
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

      <div v-if="loading" class="py-8 text-center text-sm text-slate-400">Загрузка...</div>
      <div v-else-if="error" class="py-8 text-center text-sm text-red-300">{{ error }}</div>
      <div v-else-if="!users.length" class="py-8 text-center text-sm text-slate-400">
        Нет данных по текущим фильтрам.
      </div>

      <div v-else class="space-y-3">
        <div
          v-for="u in users"
          :key="u.id"
          class="rounded-xl border border-slate-700/70 bg-slate-900/80 px-4 py-3 text-sm"
        >
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div class="flex items-center gap-3">
              <img
                v-if="avatarSrc(u.avatar_url)"
                :src="avatarSrc(u.avatar_url)"
                alt="avatar"
                class="h-10 w-10 rounded-full object-cover ring-1 ring-slate-700"
              />
              <div
                v-else
                class="flex h-10 w-10 items-center justify-center rounded-full bg-slate-800 text-xs font-semibold text-slate-200 ring-1 ring-slate-700"
              >
                {{ avatarFallback(u) }}
              </div>
              <div>
                <div class="font-semibold text-slate-50">{{ u.full_name || "Без имени" }}</div>
                <div class="text-xs text-slate-400">{{ u.email }}</div>
              </div>
            </div>
            <div class="text-right text-xs text-slate-300">
              <div>Роль: {{ userRoleLabel(u.role) }}</div>
              <div>{{ u.is_active ? "Активен" : "Заблокирован" }}</div>
              <div>Рейтинг: {{ formatRating(u.rating_avg) }} ({{ u.rating_count }})</div>
            </div>
          </div>

          <div class="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-700/60 pt-3">
            <template v-if="canRate(u)">
              <select
                v-model.number="ratingByUser[u.id]"
                class="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-100"
              >
                <option :value="1">1</option>
                <option :value="2">2</option>
                <option :value="3">3</option>
                <option :value="4">4</option>
                <option :value="5">5</option>
              </select>
              <button
                class="rounded-lg bg-orange-500 px-3 py-1 text-xs font-medium text-slate-950 transition hover:bg-orange-400 disabled:opacity-50"
                :disabled="ratingLoadingByUser[u.id]"
                @click="rateUser(u.id)"
              >
                Оценить
              </button>
            </template>

            <button
              v-if="canBlock(u)"
              class="rounded-lg bg-slate-800 px-3 py-1 text-xs text-slate-100 transition hover:bg-slate-700 disabled:opacity-50"
              :disabled="blockLoadingByUser[u.id]"
              @click="toggleActive(u)"
            >
              {{ u.is_active ? "Заблокировать" : "Разблокировать" }}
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
  createUserRating,
  managerUpdateActive,
  usersDirectory,
  type UserOut,
} from "@/api/users";
import { useAuthStore } from "@/stores/auth";
import { USER_ROLES, userRoleLabel, type UserRole } from "@/constants/domain";
import { useToast } from "@/stores/toast";

const auth = useAuthStore();
const users = ref<UserOut[]>([]);
const total = ref(0);
const loading = ref(false);
const error = ref("");
const q = ref("");
const roleFilter = ref<UserRole | "all">("all");
const activeFilter = ref<"all" | "active" | "inactive">("all");
const page = ref(1);
const pageSize = ref(25);
const ratingByUser = ref<Record<number, number>>({});
const ratingLoadingByUser = ref<Record<number, boolean>>({});
const blockLoadingByUser = ref<Record<number, boolean>>({});
const toast = useToast();
const API_URL =
  (import.meta.env.VITE_API_URL || "").trim() ||
  (typeof window !== "undefined" ? window.location.origin : "");
let filterDebounceHandle: ReturnType<typeof setTimeout> | null = null;

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)));

function formatRating(value: number) {
  return Number.isFinite(value) ? value.toFixed(2) : "0.00";
}

function avatarSrc(url?: string | null): string {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://")) return url;
  return `${API_URL}${url.startsWith("/") ? url : `/${url}`}`;
}

function avatarFallback(user: UserOut): string {
  const source = (user.full_name || user.email || "").trim();
  return source ? source[0].toUpperCase() : "?";
}

function canRate(user: UserOut): boolean {
  return Boolean(auth.user && auth.user.id !== user.id);
}

function canBlock(user: UserOut): boolean {
  if (!auth.user || auth.user.id === user.id) return false;
  if (auth.user.role !== "manager" && auth.user.role !== "admin") return false;
  if (auth.user.role === "manager" && user.role === "admin") return false;
  return true;
}

async function load() {
  if (!auth.token) return;
  loading.value = true;
  error.value = "";
  try {
    const data = await usersDirectory(auth.token, {
      q: q.value.trim() || undefined,
      role: roleFilter.value === "all" ? undefined : roleFilter.value,
      is_active:
        activeFilter.value === "all" ? undefined : activeFilter.value === "active",
      skip: (page.value - 1) * pageSize.value,
      limit: pageSize.value,
    });
    users.value = data.items;
    total.value = data.total;
    for (const user of users.value) {
      if (!ratingByUser.value[user.id]) ratingByUser.value[user.id] = 5;
    }
  } catch (e: any) {
    error.value = e.message || "Не удалось загрузить список пользователей";
  } finally {
    loading.value = false;
  }
}

async function rateUser(targetUserId: number) {
  if (!auth.token) return;
  const score = ratingByUser.value[targetUserId] || 5;
  ratingLoadingByUser.value[targetUserId] = true;
  try {
    await createUserRating(auth.token, { target_user_id: targetUserId, score });
    toast.success("Оценка сохранена");
    await load();
  } catch (e: any) {
    toast.error(e.message || "Не удалось поставить оценку");
  } finally {
    ratingLoadingByUser.value[targetUserId] = false;
  }
}

async function toggleActive(user: UserOut) {
  if (!auth.token) return;
  blockLoadingByUser.value[user.id] = true;
  try {
    await managerUpdateActive(auth.token, user.id, !user.is_active);
    toast.success(user.is_active ? "Пользователь заблокирован" : "Пользователь разблокирован");
    await load();
  } catch (e: any) {
    toast.error(e.message || "Не удалось изменить статус");
  } finally {
    blockLoadingByUser.value[user.id] = false;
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

watch([q, roleFilter, activeFilter], () => {
  page.value = 1;
  scheduleFilteredLoad();
});

watch(totalPages, (value) => {
  if (page.value > value) page.value = value;
});
</script>
