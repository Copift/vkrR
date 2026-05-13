import { reactive } from "vue";

export type ToastType = "success" | "error" | "info" | "warning";

export type ToastItem = {
  id: number;
  type: ToastType;
  message: string;
  title: string;
};

const state = reactive({
  items: [] as ToastItem[],
});

const timers = new Map<number, ReturnType<typeof setTimeout>>();
let nextId = 1;

function defaultTitle(type: ToastType): string {
  if (type === "success") return "Успешно";
  if (type === "error") return "Ошибка";
  if (type === "warning") return "Внимание";
  return "Уведомление";
}

function remove(id: number) {
  const index = state.items.findIndex((item) => item.id === id);
  if (index >= 0) state.items.splice(index, 1);
  const timer = timers.get(id);
  if (timer) {
    clearTimeout(timer);
    timers.delete(id);
  }
}

function show(
  message: string,
  options?: {
    type?: ToastType;
    title?: string;
    durationMs?: number;
  }
): number {
  const normalizedMessage = String(message || "").trim();
  if (!normalizedMessage) return -1;

  const type = options?.type || "info";
  const id = nextId++;
  state.items.push({
    id,
    type,
    title: options?.title || defaultTitle(type),
    message: normalizedMessage,
  });

  while (state.items.length > 6) {
    remove(state.items[0].id);
  }

  const durationMs = options?.durationMs ?? 3500;
  if (durationMs > 0) {
    timers.set(
      id,
      setTimeout(() => {
        remove(id);
      }, durationMs)
    );
  }
  return id;
}

export function useToast() {
  return {
    toasts: state.items,
    remove,
    show,
    success: (message: string, durationMs = 3200) =>
      show(message, { type: "success", durationMs }),
    error: (message: string, durationMs = 4200) =>
      show(message, { type: "error", durationMs }),
    warning: (message: string, durationMs = 4200) =>
      show(message, { type: "warning", durationMs }),
    info: (message: string, durationMs = 3200) =>
      show(message, { type: "info", durationMs }),
  };
}
