import { defineStore } from "pinia";
import { ref, computed } from "vue";
import {
  completeVkAuth,
  completeVkAuthByAccessToken,
  loginUser,
  registerUser,
} from "../api/auth.ts";
import { fetchMe, type UserOut } from "../api/users";

const TOKEN_KEY = "dipl_token";

export const useAuthStore = defineStore("auth", () => {
  const token = ref<string | null>(
    typeof window !== "undefined" ? localStorage.getItem(TOKEN_KEY) : null
  );
  const user = ref<UserOut | null>(null);
  const sessionResolved = ref(false);

  const isAuthenticated = computed(() => !!token.value && !!user.value);

  function setToken(t: string | null) {
    token.value = t;
    if (typeof window !== "undefined") {
      if (t) localStorage.setItem(TOKEN_KEY, t);
      else localStorage.removeItem(TOKEN_KEY);
    }
  }

  async function login(email: string, password: string) {
    const data = await loginUser(email, password);
    setToken(data.access_token);
    await loadMe();
  }

  async function logout() {
    setToken(null);
    user.value = null;
    sessionResolved.value = true;
  }

  async function loadMe() {
    if (!token.value) {
      user.value = null;
      sessionResolved.value = true;
      return;
    }
    try {
      user.value = await fetchMe(token.value);
    } catch {
      setToken(null);
      user.value = null;
    } finally {
      sessionResolved.value = true;
    }
  }

  async function register(data: {
    email: string;
    password: string;
    full_name?: string;
    phone?: string;
  }) {
    await registerUser(data);
  }

  async function loginWithVkCode(code: string, state: string, deviceId?: string) {
    const data = await completeVkAuth({
      code,
      state,
      device_id: deviceId,
    });
    setToken(data.access_token);
    await loadMe();
  }

  async function loginWithVkAccessToken(accessToken: string) {
    const data = await completeVkAuthByAccessToken(accessToken);
    setToken(data.access_token);
    await loadMe();
  }

  return {
    token,
    user,
    isAuthenticated,
    sessionResolved,
    login,
    logout,
    register,
    loadMe,
    loginWithVkCode,
    loginWithVkAccessToken,
  };
});
