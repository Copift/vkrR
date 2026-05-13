<template>
  <section class="py-10">
    <div class="mx-auto max-w-md rounded-2xl bg-slate-900/80 p-6 shadow-xl shadow-black/60">
      <h2 class="mb-1 text-xl font-semibold text-slate-50">Регистрация</h2>
      <p class="mb-4 text-xs text-slate-400">
        Создайте аккаунт, чтобы записываться на тренировки и игры.
      </p>

      <form @submit.prevent="onSubmit" class="space-y-4">
        <div>
          <label class="mb-1 block text-xs font-medium text-slate-300">Email</label>
          <input
            v-model="email"
            type="email"
            required
            class="w-full rounded-lg border border-slate-700 bg-slate-950/80 px-3 py-2 text-sm text-slate-50 outline-none focus:border-orange-500"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs font-medium text-slate-300">Пароль</label>
          <input
            v-model="password"
            type="password"
            required
            class="w-full rounded-lg border border-slate-700 bg-slate-950/80 px-3 py-2 text-sm text-slate-50 outline-none focus:border-orange-500"
          />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="mb-1 block text-xs font-medium text-slate-300">Имя</label>
            <input
              v-model="fullName"
              type="text"
              class="w-full rounded-lg border border-slate-700 bg-slate-950/80 px-3 py-2 text-sm text-slate-50 outline-none focus:border-orange-500"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs font-medium text-slate-300">Телефон</label>
            <input
              v-model="phone"
              type="text"
              class="w-full rounded-lg border border-slate-700 bg-slate-950/80 px-3 py-2 text-sm text-slate-50 outline-none focus:border-orange-500"
            />
          </div>
        </div>

        <button
          type="submit"
          class="flex w-full items-center justify-center rounded-lg bg-orange-500 px-4 py-2 text-sm font-medium text-slate-950 transition hover:bg-orange-400"
        >
          Зарегистрироваться
        </button>
        <div class="space-y-2">
          <div class="text-center text-xs text-slate-400">Регистрация через VK ID</div>
          <VkOneTapButton
            v-if="vkEnabled"
            @success="onVkOneTapSuccess"
            @error="onVkOneTapError"
          />
          <p v-if="!vkEnabled && vkReason" class="text-xs text-amber-300">{{ vkReason }}</p>
        </div>
      </form>

      <p class="mt-4 text-center text-xs text-slate-400">
        Уже есть аккаунт?
        <RouterLink to="/login" class="text-orange-400 hover:text-orange-300">
          Войдите
        </RouterLink>
      </p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useRouter, RouterLink } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { fetchVkAuthStatus } from "@/api/auth";
import VkOneTapButton from "@/components/VkOneTapButton.vue";
import { useToast } from "@/stores/toast";

const email = ref("");
const password = ref("");
const fullName = ref("");
const phone = ref("");
const vkEnabled = ref(true);
const vkReason = ref("");

const router = useRouter();
const auth = useAuthStore();
const toast = useToast();

async function onSubmit() {
  try {
    await auth.register({
      email: email.value,
      password: password.value,
      full_name: fullName.value,
      phone: phone.value,
    });
    toast.success("Регистрация успешна, теперь войдите.");
    setTimeout(() => router.push("/login"), 1000);
  } catch (e: any) {
    toast.error(e.message || "Ошибка регистрации");
  }
}

async function onVkOneTapSuccess(payload: { access_token: string }) {
  if (!payload.access_token) {
    toast.error("VK ID не вернул access_token");
    return;
  }
  try {
    await auth.loginWithVkAccessToken(payload.access_token);
    toast.success("Вход через VK ID выполнен");
    router.push("/events");
  } catch (e: any) {
    toast.error(e.message || "Не удалось завершить регистрацию через VK ID");
  }
}

function onVkOneTapError(message: string) {
  toast.error(message || "Не удалось начать регистрацию через VK ID");
}

async function loadVkStatus() {
  try {
    const status = await fetchVkAuthStatus();
    vkEnabled.value = Boolean(status.enabled);
    vkReason.value = status.reason || "";
  } catch {
    vkEnabled.value = true;
    vkReason.value = "";
  }
}

loadVkStatus();
</script>
