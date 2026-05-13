import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";
import EventList from "@/components/EventList.vue";
import EventDetailView from "@/components/EventDetailView.vue";
import LoginView from "@/components/LoginView.vue";
import RegisterView from "@/components/RegisterView.vue";
import MyRegistrationsView from "@/components/MyRegistrationsView.vue";
import ManagerEventsView from "@/components/ManagerEventsView.vue";
import ManagerCreateEventView from "@/components/ManagerCreateEventView.vue";
import ProfileView from "@/components/ProfileView.vue";
import UsersDirectoryView from "@/components/UsersDirectoryView.vue";
import AdminPanelView from "@/components/AdminPanelView.vue";
import ModerationEventsView from "@/components/ModerationEventsView.vue";
import VkAuthCallbackView from "@/components/VkAuthCallbackView.vue";
import { useAuthStore } from "@/stores/auth";
import type { UserRole } from "@/constants/domain";

type AppRouteMeta = {
  requiresAuth?: boolean;
  roles?: UserRole[];
  guestOnly?: boolean;
};

const routes: RouteRecordRaw[] = [
  { path: "/", redirect: "/events" },
  { path: "/login", component: LoginView, meta: { guestOnly: true } satisfies AppRouteMeta },
  { path: "/register", component: RegisterView, meta: { guestOnly: true } satisfies AppRouteMeta },
  { path: "/events", component: EventList },
  { path: "/events/:id", component: EventDetailView, props: true },
  {
    path: "/profile/events",
    component: MyRegistrationsView,
    meta: { requiresAuth: true } satisfies AppRouteMeta,
  },
  {
    path: "/profile",
    component: ProfileView,
    meta: { requiresAuth: true } satisfies AppRouteMeta,
  },
  {
    path: "/users",
    component: UsersDirectoryView,
    meta: { requiresAuth: true, roles: ["manager", "admin"] } satisfies AppRouteMeta,
  },
  {
    path: "/manager/events",
    component: ManagerEventsView,
    meta: { requiresAuth: true, roles: ["manager", "admin"] } satisfies AppRouteMeta,
  },
  {
    path: "/manager/events/new",
    component: ManagerCreateEventView,
    meta: { requiresAuth: true, roles: ["manager", "admin"] } satisfies AppRouteMeta,
  },
  {
    path: "/admin",
    component: AdminPanelView,
    meta: { requiresAuth: true, roles: ["admin"] } satisfies AppRouteMeta,
  },
  {
    path: "/moderation/events",
    component: ModerationEventsView,
    meta: { requiresAuth: true, roles: ["admin"] } satisfies AppRouteMeta,
  },
  { path: "/auth/vk/callback", component: VkAuthCallbackView },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach(async (to) => {
  const auth = useAuthStore();
  const meta = (to.meta ?? {}) as AppRouteMeta;

  if (auth.token && !auth.user) {
    await auth.loadMe();
  }

  if (meta.guestOnly && auth.isAuthenticated) {
    return "/events";
  }

  if (meta.requiresAuth && !auth.isAuthenticated) {
    return { path: "/login", query: { redirect: to.fullPath } };
  }

  if (meta.roles?.length) {
    const role = auth.user?.role as UserRole | undefined;
    if (!role || !meta.roles.includes(role)) {
      return "/events";
    }
  }

  return true;
});

export default router;
