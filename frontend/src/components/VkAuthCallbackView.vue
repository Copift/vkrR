<template>
  <section class="py-10">
    <div class="mx-auto max-w-md rounded-2xl bg-slate-900/80 p-6 text-sm text-slate-200 shadow-xl shadow-black/60">
      <p v-if="loading">Завершаю вход через VK ID...</p>
      <p v-else>Не удалось завершить вход. Проверьте уведомление справа.</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { useToast } from "@/stores/toast";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const toast = useToast();
const loading = ref(true);

onMounted(async () => {
  const code = route.query.code;
  const state = route.query.state;
  const deviceId = route.query.device_id;
  if (typeof code !== "string" || typeof state !== "string") {
    toast.error("VK ID не вернул обязательные параметры авторизации.");
    loading.value = false;
    return;
  }
  try {
    await auth.loginWithVkCode(
      code,
      state,
      typeof deviceId === "string" ? deviceId : undefined
    );
    router.replace("/events");
  } catch (e: any) {
    toast.error(e.message || "Не удалось завершить вход через VK ID");
    loading.value = false;
  }
});
</script>
