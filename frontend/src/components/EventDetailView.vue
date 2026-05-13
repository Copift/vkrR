<template>
  <section class="py-8">
    <div v-if="loading" class="py-10 text-center text-sm text-slate-400">
      Загрузка...
    </div>
    <div v-else-if="error" class="py-10 text-center text-sm text-red-300">
      {{ error }}
    </div>
    <div
      v-else-if="event"
      class="mx-auto max-w-2xl rounded-2xl bg-slate-900/80 p-6 shadow-xl shadow-black/60"
    >
      <div class="mb-4 flex items-center justify-between gap-3">
        <div>
          <span
            class="inline-flex items-center rounded-full bg-slate-800 px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.18em] text-slate-300"
          >
            {{ sportLabel(event.sport_type) }}
          </span>
          <h2 class="mt-2 text-xl font-semibold text-slate-50">
            {{ event.title }}
          </h2>
        </div>
        <div class="text-right text-sm">
          <div class="text-slate-400 text-[11px] uppercase tracking-wide">
            Стоимость
          </div>
          <div class="text-lg font-semibold text-orange-400">
            {{ event.price_per_person }} ₽
          </div>
        </div>
      </div>

      <div class="mb-4 grid gap-4 text-sm sm:grid-cols-2">
        <div>
          <div class="text-[11px] uppercase tracking-wide text-slate-400">
            Начало
          </div>
          <div class="text-slate-100">{{ formatDateTime(event.start_time) }}</div>
        </div>
        <div>
          <div class="text-[11px] uppercase tracking-wide text-slate-400">
            Окончание
          </div>
          <div class="text-slate-100">{{ formatDateTime(event.end_time) }}</div>
        </div>
        <div>
          <div class="text-[11px] uppercase tracking-wide text-slate-400">
            Занято мест
          </div>
          <div class="text-slate-100">
            {{ event.registered_count || 0 }} / {{ event.capacity }}
          </div>
        </div>
        <div v-if="auth.isAuthenticated">
          <div class="text-[11px] uppercase tracking-wide text-slate-400">
            Моя запись
          </div>
          <div v-if="event.my_registration_status" class="mt-1">
            <span
              :class="registrationBadgeClass(event.my_registration_status)"
              class="registration-pill"
            >
              {{ registrationStatusLabel(event.my_registration_status) }}
            </span>
          </div>
          <div v-else class="text-slate-400">Вы не записаны</div>
        </div>
      </div>

      <p v-if="event.description" class="mb-5 text-sm text-slate-200 whitespace-pre-line">
        {{ event.description }}
      </p>

      <div class="flex flex-wrap gap-2">
        <button
          v-if="canRegister"
          class="inline-flex items-center rounded-lg bg-orange-500 px-4 py-2 text-sm font-medium text-slate-950 transition hover:bg-orange-400"
          @click="onRegister"
        >
          Записаться
        </button>
        <button
          v-if="auth.isAuthenticated"
          class="inline-flex items-center rounded-lg bg-slate-800 px-4 py-2 text-sm font-medium text-slate-100 transition hover:bg-slate-700"
          @click="onCancelRegistration"
        >
          Отменить запись
        </button>
      </div>
    </div>

    <div v-else class="py-10 text-center text-sm text-slate-400">
      Мероприятие не найдено.
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import {
  cancelRegistrationForEvent,
  fetchEvent,
  registerForEvent,
  type Event,
} from "@/api/events";
import { useAuthStore } from "@/stores/auth";
import { sportLabel } from "@/constants/sports";
import { useToast } from "@/stores/toast";
import { registrationStatusLabel, type RegistrationStatus } from "@/constants/domain";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const toast = useToast();

const event = ref<Event | null>(null);
const loading = ref(false);
const error = ref("");
const registeredStatuses: RegistrationStatus[] = ["active", "waitlist", "attended"];

const canRegister = computed(() => {
  if (!event.value?.my_registration_status) return true;
  return !registeredStatuses.includes(event.value.my_registration_status);
});

function registrationBadgeClass(status: RegistrationStatus): string {
  if (status === "active") return "registration-pill--active";
  if (status === "waitlist") return "registration-pill--waitlist";
  return "registration-pill--attended";
}

function formatDateTime(s: string) {
  return new Date(s).toLocaleString("ru-RU", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

onMounted(async () => {
  await loadEvent();
});

async function loadEvent() {
  loading.value = true;
  try {
    const id = Number(route.params.id);
    const data = await fetchEvent(id, auth.token);
    event.value = data;
  } catch (e: any) {
    error.value = e.message || "Не удалось загрузить мероприятие";
  } finally {
    loading.value = false;
  }
}

async function onRegister() {
  if (!auth.token) {
    router.push("/login");
    return;
  }
  try {
    await registerForEvent(Number(route.params.id), auth.token as string);
    toast.success("Вы успешно записались (или попали в лист ожидания).");
    await loadEvent();
  } catch (e: any) {
    toast.error(e.message || "Не удалось записаться");
  }
}

async function onCancelRegistration() {
  if (!auth.token) {
    router.push("/login");
    return;
  }
  try {
    await cancelRegistrationForEvent(Number(route.params.id), auth.token as string);
    toast.success("Запись отменена.");
    await loadEvent();
  } catch (e: any) {
    toast.error(e.message || "Не удалось отменить запись");
  }
}

watch(
  () => auth.token,
  () => {
    loadEvent();
  }
);
</script>
