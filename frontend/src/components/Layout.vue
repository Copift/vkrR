<template>
  <div :class="['min-h-screen', themeClass]">
    <header
      class="sticky top-0 z-20 border-b border-slate-700/70 bg-slate-950/90 backdrop-blur"
    >
      <div class="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
        <div class="flex items-baseline gap-2">
          <RouterLink
            to="/events"
            class="text-lg font-semibold tracking-[0.18em] uppercase text-slate-50 hover:text-orange-400"
          >
            dipl
          </RouterLink>
          <span class="text-xs text-slate-400">
            спортивные мероприятия
          </span>
        </div>
        <nav class="flex items-center gap-2 text-sm">
          <RouterLink
            to="/events"
            class="px-3 py-1 rounded-full text-slate-200 hover:bg-slate-800/80"
            active-class="bg-slate-800 text-slate-50"
          >
            События
          </RouterLink>
          <RouterLink
            to="/profile/events"
            class="px-3 py-1 rounded-full text-slate-200 hover:bg-slate-800/80"
            active-class="bg-slate-800 text-slate-50"
          >
            Мои записи
          </RouterLink>
          <RouterLink
            to="/profile"
            class="px-3 py-1 rounded-full text-slate-200 hover:bg-slate-800/80"
            active-class="bg-slate-800 text-slate-50"
          >
            Профиль
          </RouterLink>
          <RouterLink
            v-if="auth.user?.role === 'manager' || auth.user?.role === 'admin'"
            to="/users"
            class="px-3 py-1 rounded-full text-slate-200 hover:bg-slate-800/80"
            active-class="bg-slate-800 text-slate-50"
          >
            Пользователи
          </RouterLink>
          <RouterLink
            v-if="auth.user?.role === 'manager' || auth.user?.role === 'admin'"
            to="/manager/events"
            class="px-3 py-1 rounded-full text-slate-200 hover:bg-slate-800/80"
            active-class="bg-slate-800 text-slate-50"
          >
            Менеджер
          </RouterLink>
          <RouterLink
            v-if="auth.user?.role === 'admin'"
            to="/moderation/events"
            class="px-3 py-1 rounded-full text-slate-200 hover:bg-slate-800/80"
            active-class="bg-slate-800 text-slate-50"
          >
            Модерация
          </RouterLink>
          <RouterLink
            v-if="auth.user?.role === 'admin'"
            to="/admin"
            class="px-3 py-1 rounded-full text-slate-200 hover:bg-slate-800/80"
            active-class="bg-slate-800 text-slate-50"
          >
            Админка
          </RouterLink>

          <RouterLink
            v-if="auth.sessionResolved && !auth.isAuthenticated"
            to="/login"
            class="px-3 py-1 rounded-full text-slate-100 hover:bg-slate-800/80"
          >
            Вход
          </RouterLink>
          <RouterLink
            v-if="auth.sessionResolved && !auth.isAuthenticated"
            to="/register"
            class="px-3 py-1 rounded-full border border-slate-600 text-slate-100 hover:bg-slate-800/80"
          >
            Регистрация
          </RouterLink>
          <button
            class="theme-toggle"
            :aria-label="isLight ? 'Включить темную тему' : 'Включить светлую тему'"
            :title="isLight ? 'Темная тема' : 'Светлая тема'"
            @click="toggleTheme"
          >
            <span class="theme-toggle__track" :class="{ 'is-light': isLight }">
              <span class="theme-toggle__thumb" :class="{ 'is-light': isLight }">
                {{ isLight ? "☀" : "🌙" }}
              </span>
            </span>
          </button>
          <button
            v-if="auth.isAuthenticated"
            class="px-3 py-1 rounded-full bg-orange-500 text-slate-950 hover:bg-orange-400"
            @click="handleLogout"
          >
            Выйти
          </button>
        </nav>
      </div>
    </header>

    <main class="mx-auto mt-6 max-w-5xl rounded-2xl bg-gradient-to-b from-slate-900 to-slate-950 px-4 pb-10 shadow-xl shadow-black/60">
      <RouterView />
    </main>
    <AppToastContainer />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink, RouterView, useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import AppToastContainer from "@/components/AppToastContainer.vue";

const auth = useAuthStore();
const router = useRouter();
const isLight = ref(false);
const THEME_KEY = "dipl_theme";

const themeClass = computed(() =>
  isLight.value
    ? "theme-light bg-slate-100 text-slate-900"
    : "theme-dark bg-slate-950 text-slate-50"
);

async function handleLogout() {
  await auth.logout();
  router.push("/events");
}

function toggleTheme() {
  isLight.value = !isLight.value;
}

onMounted(() => {
  auth.loadMe();
  isLight.value = localStorage.getItem(THEME_KEY) === "light";
});

watch(isLight, (value) => {
  localStorage.setItem(THEME_KEY, value ? "light" : "dark");
});
</script>

<style scoped>
.theme-toggle {
  background: transparent;
  border: 0;
  padding: 0;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
}

.theme-toggle__track {
  width: 44px;
  height: 24px;
  border-radius: 9999px;
  background: rgb(51 65 85);
  border: 1px solid rgb(71 85 105);
  position: relative;
  transition: background-color 0.2s ease;
}

.theme-toggle__track.is-light {
  background: rgb(254 215 170);
  border-color: rgb(251 146 60);
}

.theme-toggle__thumb {
  position: absolute;
  top: 1px;
  left: 1px;
  width: 20px;
  height: 20px;
  border-radius: 9999px;
  background: rgb(15 23 42);
  color: rgb(241 245 249);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  transition: transform 0.2s ease, background-color 0.2s ease, color 0.2s ease;
}

.theme-toggle__thumb.is-light {
  transform: translateX(20px);
  background: rgb(255 255 255);
  color: rgb(194 65 12);
}
</style>
