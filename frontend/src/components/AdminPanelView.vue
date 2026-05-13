<template>
  <section class="py-6">
    <h2 class="text-xl font-semibold text-slate-50">Админка</h2>
    <p class="mt-1 text-xs text-slate-400">Роли, блокировка пользователей, аудит.</p>

    <div class="mt-4 grid gap-4 lg:grid-cols-2">
      <div class="rounded-xl border border-slate-700/70 bg-slate-900/80 p-4">
        <h3 class="mb-2 text-sm font-semibold text-slate-100">Пользователи</h3>
        <div class="mb-3 grid gap-2 sm:grid-cols-2">
          <input
            v-model.trim="usersQ"
            type="text"
            placeholder="Поиск email/имя"
            class="rounded bg-slate-950/70 px-2 py-1 text-xs text-slate-100"
          />
          <select
            v-model="usersRole"
            class="rounded bg-slate-950/70 px-2 py-1 text-xs text-slate-100"
          >
            <option value="all">Все роли</option>
            <option v-for="role in USER_ROLES" :key="`filter-role-${role.value}`" :value="role.value">
              {{ role.label }}
            </option>
          </select>
          <select
            v-model="usersActive"
            class="rounded bg-slate-950/70 px-2 py-1 text-xs text-slate-100"
          >
            <option value="all">Все статусы</option>
            <option value="active">Активные</option>
            <option value="inactive">Заблокированные</option>
          </select>
          <select
            v-model.number="usersPageSize"
            class="rounded bg-slate-950/70 px-2 py-1 text-xs text-slate-100"
          >
            <option :value="10">10 на странице</option>
            <option :value="25">25 на странице</option>
            <option :value="50">50 на странице</option>
            <option :value="100">100 на странице</option>
          </select>
        </div>

        <div class="space-y-2 text-xs">
          <div
            v-for="u in users"
            :key="u.id"
            class="flex items-center justify-between rounded bg-slate-950/70 px-2 py-2"
          >
            <div>
              <div class="text-slate-100">{{ u.full_name || u.email }}</div>
              <div class="text-slate-400">{{ u.email }}</div>
            </div>
            <div class="flex items-center gap-2">
              <select
                :value="u.role"
                class="rounded bg-slate-800 px-2 py-1 text-slate-100"
                @change="onRoleChange(u.id, $event)"
              >
                <option v-for="role in USER_ROLES" :key="`row-role-${u.id}-${role.value}`" :value="role.value">
                  {{ role.label }}
                </option>
              </select>
              <button
                class="rounded bg-slate-800 px-2 py-1 text-slate-100"
                @click="toggleActive(u.id, !u.is_active)"
              >
                {{ u.is_active ? "Блок" : "Разблок" }}
              </button>
            </div>
          </div>
          <div v-if="!users.length" class="py-2 text-center text-slate-400">
            Нет данных по текущим фильтрам.
          </div>
        </div>

        <div v-if="usersTotalPages > 1" class="mt-3 flex items-center justify-center gap-2 text-xs">
          <button
            class="rounded bg-slate-800 px-2 py-1 text-slate-100 disabled:opacity-50"
            :disabled="usersPage === 1"
            @click="usersPage--"
          >
            Назад
          </button>
          <span class="text-slate-300">{{ usersPage }} / {{ usersTotalPages }}</span>
          <button
            class="rounded bg-slate-800 px-2 py-1 text-slate-100 disabled:opacity-50"
            :disabled="usersPage === usersTotalPages"
            @click="usersPage++"
          >
            Вперед
          </button>
        </div>
      </div>

      <div class="rounded-xl border border-slate-700/70 bg-slate-900/80 p-4">
        <h3 class="mb-2 text-sm font-semibold text-slate-100">Аудит</h3>
        <div class="mb-3 grid gap-2 sm:grid-cols-2">
          <input
            v-model.trim="auditQ"
            type="text"
            placeholder="Поиск в details"
            class="rounded bg-slate-950/70 px-2 py-1 text-xs text-slate-100"
          />
          <input
            v-model.trim="auditAction"
            type="text"
            placeholder="Фильтр по action"
            class="rounded bg-slate-950/70 px-2 py-1 text-xs text-slate-100"
          />
        </div>
        <div class="max-h-[420px] space-y-2 overflow-auto text-xs">
          <div
            v-for="log in audit"
            :key="log.id"
            class="rounded bg-slate-950/70 px-2 py-2 text-slate-300"
          >
            <div>{{ formatDate(log.created_at) }} · {{ log.action }}</div>
            <div class="text-slate-400">
              initiator={{ log.actor_user_email || log.actor_user_id }}
              · target={{ log.target_user_email || log.target_user_id || "-" }}
              · {{ log.details || "" }}
            </div>
          </div>
          <div v-if="!audit.length" class="py-2 text-center text-slate-400">
            Нет записей аудита.
          </div>
        </div>
        <div v-if="auditTotalPages > 1" class="mt-3 flex items-center justify-center gap-2 text-xs">
          <button
            class="rounded bg-slate-800 px-2 py-1 text-slate-100 disabled:opacity-50"
            :disabled="auditPage === 1"
            @click="auditPage--"
          >
            Назад
          </button>
          <span class="text-slate-300">{{ auditPage }} / {{ auditTotalPages }}</span>
          <button
            class="rounded bg-slate-800 px-2 py-1 text-slate-100 disabled:opacity-50"
            :disabled="auditPage === auditTotalPages"
            @click="auditPage++"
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
import {
  adminListAudit,
  adminListUsers,
  adminUpdateActive,
  adminUpdateRole,
  type AuditLog,
  type UserOut,
} from "@/api/users";
import { useAuthStore } from "@/stores/auth";
import { USER_ROLES, type UserRole } from "@/constants/domain";

const auth = useAuthStore();
const users = ref<UserOut[]>([]);
const usersTotal = ref(0);
const usersQ = ref("");
const usersRole = ref<UserRole | "all">("all");
const usersActive = ref("all");
const usersPage = ref(1);
const usersPageSize = ref(25);
const audit = ref<AuditLog[]>([]);
const auditTotal = ref(0);
const auditQ = ref("");
const auditAction = ref("");
const auditPage = ref(1);
const auditPageSize = ref(25);
let usersDebounceHandle: ReturnType<typeof setTimeout> | null = null;
let auditDebounceHandle: ReturnType<typeof setTimeout> | null = null;

const usersTotalPages = computed(() =>
  Math.max(1, Math.ceil(usersTotal.value / usersPageSize.value))
);
const auditTotalPages = computed(() =>
  Math.max(1, Math.ceil(auditTotal.value / auditPageSize.value))
);

function formatDate(s: string) {
  return new Date(s).toLocaleString("ru-RU");
}

async function loadUsers() {
  if (!auth.token) return;
  const data = await adminListUsers(auth.token, {
    q: usersQ.value.trim() || undefined,
    role: usersRole.value === "all" ? undefined : usersRole.value,
    is_active:
      usersActive.value === "all"
        ? undefined
        : usersActive.value === "active",
    skip: (usersPage.value - 1) * usersPageSize.value,
    limit: usersPageSize.value,
  });
  users.value = data.items;
  usersTotal.value = data.total;
}

async function loadAudit() {
  if (!auth.token) return;
  const data = await adminListAudit(auth.token, {
    q: auditQ.value.trim() || undefined,
    action: auditAction.value.trim() || undefined,
    skip: (auditPage.value - 1) * auditPageSize.value,
    limit: auditPageSize.value,
  });
  audit.value = data.items;
  auditTotal.value = data.total;
}

async function onRoleChange(userId: number, event: globalThis.Event) {
  if (!auth.token) return;
  const target = event.target as HTMLSelectElement;
  await adminUpdateRole(auth.token, userId, target.value as UserRole);
  await Promise.all([loadUsers(), loadAudit()]);
}

async function toggleActive(userId: number, isActive: boolean) {
  if (!auth.token) return;
  await adminUpdateActive(auth.token, userId, isActive);
  await Promise.all([loadUsers(), loadAudit()]);
}

function scheduleUsersLoad() {
  if (usersDebounceHandle) clearTimeout(usersDebounceHandle);
  usersDebounceHandle = setTimeout(() => {
    loadUsers();
  }, 250);
}

function scheduleAuditLoad() {
  if (auditDebounceHandle) clearTimeout(auditDebounceHandle);
  auditDebounceHandle = setTimeout(() => {
    loadAudit();
  }, 250);
}

onMounted(async () => {
  await Promise.all([loadUsers(), loadAudit()]);
});

watch([usersPage, usersPageSize], () => {
  loadUsers();
});

watch([auditPage, auditPageSize], () => {
  loadAudit();
});

watch([usersQ, usersRole, usersActive], () => {
  usersPage.value = 1;
  scheduleUsersLoad();
});

watch([auditQ, auditAction], () => {
  auditPage.value = 1;
  scheduleAuditLoad();
});

watch(usersTotalPages, (value) => {
  if (usersPage.value > value) usersPage.value = value;
});

watch(auditTotalPages, (value) => {
  if (auditPage.value > value) auditPage.value = value;
});
</script>
