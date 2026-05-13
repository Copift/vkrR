<template>
  <TransitionGroup
    name="toast"
    tag="div"
    class="pointer-events-none fixed right-4 top-20 z-[80] flex w-[min(92vw,22rem)] flex-col gap-2"
  >
    <article
      v-for="item in toasts"
      :key="item.id"
      :class="['toast-card pointer-events-auto', `toast-card--${item.type}`]"
      role="status"
      aria-live="polite"
    >
      <div class="toast-card__header">
        <strong class="text-xs">{{ item.title }}</strong>
        <button
          type="button"
          class="toast-card__close"
          aria-label="Закрыть уведомление"
          @click="remove(item.id)"
        >
          ×
        </button>
      </div>
      <div class="mt-1 text-sm">{{ item.message }}</div>
    </article>
  </TransitionGroup>
</template>

<script setup lang="ts">
import { useToast } from "@/stores/toast";

const { toasts, remove } = useToast();
</script>

<style scoped>
.toast-card {
  border-radius: 10px;
  border: 1px solid transparent;
  padding: 10px 12px;
  box-shadow: 0 10px 22px rgba(2, 6, 23, 0.2);
}

.theme-dark .toast-card {
  background: rgba(15, 23, 42, 0.96);
  color: rgb(226 232 240);
}

.theme-light .toast-card {
  background: rgba(255, 255, 255, 0.97);
  color: rgb(15 23 42);
}

.toast-card--success {
  border-color: rgba(16, 185, 129, 0.55);
}

.toast-card--error {
  border-color: rgba(239, 68, 68, 0.6);
}

.toast-card--warning {
  border-color: rgba(245, 158, 11, 0.6);
}

.toast-card--info {
  border-color: rgba(59, 130, 246, 0.55);
}

.toast-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.toast-card__close {
  border: 0;
  background: transparent;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
  opacity: 0.7;
}

.toast-card__close:hover {
  opacity: 1;
}

.toast-enter-active,
.toast-leave-active {
  transition: all 0.2s ease;
}

.toast-enter-from,
.toast-leave-to {
  transform: translateX(10px);
  opacity: 0;
}
</style>
