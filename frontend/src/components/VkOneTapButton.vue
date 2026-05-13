<template>
  <div ref="containerEl" class="min-h-[44px] w-full"></div>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";

type VkTokenResult = {
  access_token: string;
  refresh_token?: string;
  token_type?: string;
  expires_in?: number;
  user_id?: number | string;
};

const emit = defineEmits<{
  success: [payload: VkTokenResult];
  error: [message: string];
}>();

const containerEl = ref<HTMLElement | null>(null);

const VK_SDK_SRC = "https://unpkg.com/@vkid/sdk@<3.0.0/dist-sdk/umd/index.js";
const vkAppId = String(import.meta.env.VITE_VK_APP_ID || "54590250").trim();
const vkRedirectUrl = String(
  import.meta.env.VITE_VK_REDIRECT_URL || "https://adman.copift.ru/auth/vk/callback"
).trim();
const vkScope = String(import.meta.env.VITE_VK_SCOPE || "email phone").trim();

declare global {
  interface Window {
    VKIDSDK?: any;
    __vkid_sdk_loading__?: Promise<void>;
  }
}

function normalizeVkError(error: unknown): string {
  if (typeof error === "string") return error;
  if (error && typeof error === "object") {
    const maybe = error as Record<string, unknown>;
    if (typeof maybe.error_description === "string") return maybe.error_description;
    if (typeof maybe.error === "string") return maybe.error;
    if (typeof maybe.message === "string") return maybe.message;
  }
  return "Ошибка VK ID";
}

function loadVkSdk(): Promise<void> {
  if (window.VKIDSDK) return Promise.resolve();
  if (window.__vkid_sdk_loading__) return window.__vkid_sdk_loading__;

  window.__vkid_sdk_loading__ = new Promise<void>((resolve, reject) => {
    const existingScript = document.querySelector<HTMLScriptElement>(`script[src="${VK_SDK_SRC}"]`);
    if (existingScript) {
      existingScript.addEventListener("load", () => resolve(), { once: true });
      existingScript.addEventListener("error", () => reject(new Error("Не удалось загрузить VK SDK")), {
        once: true,
      });
      return;
    }

    const script = document.createElement("script");
    script.src = VK_SDK_SRC;
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error("Не удалось загрузить VK SDK"));
    document.head.appendChild(script);
  });

  return window.__vkid_sdk_loading__;
}

onMounted(async () => {
  if (!vkAppId) {
    emit("error", "VK ID: не задан VITE_VK_APP_ID");
    return;
  }

  try {
    await loadVkSdk();
    const VKID = window.VKIDSDK;
    if (!VKID) throw new Error("VK SDK не инициализирован");
    if (!containerEl.value) throw new Error("Контейнер VK ID не найден");

    VKID.Config.init({
      app: Number(vkAppId),
      redirectUrl: vkRedirectUrl,
      responseMode: VKID.ConfigResponseMode.Callback,
      source: VKID.ConfigSource.LOWCODE,
      scope: vkScope,
    });

    const oneTap = new VKID.OneTap();
    oneTap
      .render({
        container: containerEl.value,
        showAlternativeLogin: true,
        oauthList: ["ok_ru", "mail_ru"],
      })
      .on(VKID.WidgetEvents.ERROR, (error: unknown) => {
        const message = normalizeVkError(error);
        emit("error", message);
      })
      .on(VKID.OneTapInternalEvents.LOGIN_SUCCESS, (payload: Record<string, unknown>) => {
        const code = typeof payload.code === "string" ? payload.code : "";
        const deviceId = typeof payload.device_id === "string" ? payload.device_id : "";
        if (!code || !deviceId) {
          const message = "VK ID не вернул code/device_id";
          emit("error", message);
          return;
        }
        VKID.Auth.exchangeCode(code, deviceId)
          .then((data: VkTokenResult) => {
            emit("success", data);
          })
          .catch((error: unknown) => {
            const message = normalizeVkError(error);
            emit("error", message);
          });
      });
  } catch (error: unknown) {
    const message = normalizeVkError(error);
    emit("error", message);
  }
});
</script>
