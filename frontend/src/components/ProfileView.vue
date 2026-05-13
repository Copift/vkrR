<template>
  <section class="py-6">
    <h2 class="text-xl font-semibold text-slate-50">Профиль</h2>
    <p class="mt-1 text-xs text-slate-400">
      Редактирование данных, смена пароля, история посещений и трат.
    </p>

    <p v-if="!auth.isAuthenticated" class="mt-4 text-sm text-slate-400">
      Войдите, чтобы управлять профилем.
    </p>

    <div v-else class="mt-5 grid gap-4 lg:grid-cols-2">
      <form
        class="rounded-xl border border-slate-700/70 bg-slate-900/80 p-4"
        @submit.prevent="saveProfile"
      >
        <h3 class="mb-3 text-sm font-semibold text-slate-100">Основные данные</h3>
        <div class="mb-3 flex items-center gap-3">
          <img
            v-if="avatarSrc"
            :src="avatarSrc"
            alt="avatar"
            class="h-16 w-16 rounded-full object-cover ring-1 ring-slate-700"
          />
          <div
            v-else
            class="flex h-16 w-16 items-center justify-center rounded-full bg-slate-800 text-lg font-semibold text-slate-200 ring-1 ring-slate-700"
          >
            {{ avatarFallback }}
          </div>
          <div class="min-w-0 flex-1">
            <input
              ref="avatarInput"
              type="file"
              accept="image/png,image/jpeg,image/webp,image/gif"
              class="block w-full text-xs text-slate-300 file:mr-3 file:rounded file:border-0 file:bg-slate-800 file:px-2 file:py-1 file:text-xs file:text-slate-100"
              @change="onAvatarSelected"
            />
            <button
              type="button"
              class="mt-2 rounded-lg bg-slate-800 px-3 py-1 text-xs text-slate-100 disabled:opacity-50"
              :disabled="!avatarFile || avatarUploading"
              @click="uploadAvatar"
            >
              {{ avatarUploading ? "Загрузка..." : "Загрузить аватар" }}
            </button>
          </div>
        </div>
        <div class="space-y-2 text-sm">
          <input
            v-model="fullName"
            placeholder="ФИО"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          />
          <input
            v-model="phone"
            placeholder="Телефон"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          />
        </div>
        <button class="mt-3 rounded-lg bg-orange-500 px-3 py-1 text-xs font-medium text-slate-950">
          Сохранить
        </button>
      </form>

      <form
        class="rounded-xl border border-slate-700/70 bg-slate-900/80 p-4"
        @submit.prevent="savePassword"
      >
        <h3 class="mb-3 text-sm font-semibold text-slate-100">Смена пароля</h3>
        <div class="space-y-2 text-sm">
          <input
            v-model="oldPassword"
            type="password"
            placeholder="Старый пароль"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          />
          <input
            v-model="newPassword"
            type="password"
            placeholder="Новый пароль"
            class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-orange-500 focus:outline-none"
          />
        </div>
        <button class="mt-3 rounded-lg bg-slate-800 px-3 py-1 text-xs text-slate-100">
          Обновить пароль
        </button>
      </form>

      <div class="rounded-xl border border-slate-700/70 bg-slate-900/80 p-4 lg:col-span-2">
        <h3 class="text-sm font-semibold text-slate-100">История посещений и трат</h3>
        <div class="mt-2 flex gap-6 text-sm">
          <div>Посещено: <span class="font-semibold text-slate-50">{{ stats.attended_count }}</span></div>
          <div>Потрачено: <span class="font-semibold text-orange-300">{{ stats.total_spent }} ₽</span></div>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useAuthStore } from "@/stores/auth";
import { changePassword, fetchMyStats, updateProfile, uploadMyAvatar } from "@/api/users";
import { useToast } from "@/stores/toast";

const auth = useAuthStore();
const fullName = ref("");
const phone = ref("");
const oldPassword = ref("");
const newPassword = ref("");
const avatarFile = ref<File | null>(null);
const avatarUploading = ref(false);
const avatarInput = ref<HTMLInputElement | null>(null);
const stats = ref({ attended_count: 0, total_spent: 0 });
const toast = useToast();
const API_URL =
  (import.meta.env.VITE_API_URL || "").trim() ||
  (typeof window !== "undefined" ? window.location.origin : "");

const avatarSrc = computed(() => {
  const value = auth.user?.avatar_url || "";
  if (!value) return "";
  if (value.startsWith("http://") || value.startsWith("https://")) return value;
  return `${API_URL}${value.startsWith("/") ? value : `/${value}`}`;
});

const avatarFallback = computed(() => {
  const name = (fullName.value || auth.user?.full_name || auth.user?.email || "").trim();
  return name ? name[0].toUpperCase() : "?";
});

async function load() {
  if (!auth.token) return;
  try {
    await auth.loadMe();
    fullName.value = auth.user?.full_name || "";
    phone.value = auth.user?.phone || "";
    stats.value = await fetchMyStats(auth.token);
  } catch (e: any) {
    toast.error(e.message || "Не удалось загрузить профиль");
  }
}

async function saveProfile() {
  if (!auth.token) return;
  try {
    await updateProfile(auth.token, {
      full_name: fullName.value || undefined,
      phone: phone.value || undefined,
    });
    await auth.loadMe();
    toast.success("Профиль обновлен");
  } catch (e: any) {
    toast.error(e.message || "Не удалось обновить профиль");
  }
}

function onAvatarSelected(event: Event) {
  const target = event.target as HTMLInputElement;
  const file = target.files?.[0] || null;
  avatarFile.value = file;
}

async function uploadAvatar() {
  if (!auth.token || !avatarFile.value) return;
  avatarUploading.value = true;
  try {
    await uploadMyAvatar(auth.token, avatarFile.value);
    await auth.loadMe();
    toast.success("Аватар обновлен");
    avatarFile.value = null;
    if (avatarInput.value) avatarInput.value.value = "";
  } catch (e: any) {
    toast.error(e.message || "Не удалось загрузить аватар");
  } finally {
    avatarUploading.value = false;
  }
}

async function savePassword() {
  if (!auth.token) return;
  try {
    await changePassword(auth.token, {
      old_password: oldPassword.value,
      new_password: newPassword.value,
    });
    oldPassword.value = "";
    newPassword.value = "";
    toast.success("Пароль изменен");
  } catch (e: any) {
    toast.error(e.message || "Не удалось изменить пароль");
  }
}

onMounted(load);
</script>
