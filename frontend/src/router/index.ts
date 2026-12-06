import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import ArticlesView from '@/views/ArticlesView.vue'
import InventoriesView from '@/views/InventoriesView.vue'
import LabelsPrintView from '@/views/LabelsPrintView.vue'
import LabelsView from '@/views/LabelsView.vue'
import LoginView from '@/views/LoginView.vue'
import NotFoundView from '@/views/NotFoundView.vue'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    // Browser tab title, before " · Dashboard"
    title?: string
  }
}

const APP_NAME = 'Dashboard'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'login', component: LoginView, meta: { title: 'Connexion' } },
    {
      path: '/articles',
      name: 'articles',
      component: ArticlesView,
      meta: { requiresAuth: true, title: 'Articles' },
    },
    {
      path: '/inventories',
      name: 'inventories',
      component: InventoriesView,
      meta: { requiresAuth: true, title: 'Inventaires' },
    },
    {
      path: '/labels',
      name: 'labels',
      component: LabelsView,
      meta: { requiresAuth: true, title: 'Étiquettes' },
    },
    {
      path: '/labels/print/:batchId/:sheetNumber',
      name: 'labels-print',
      component: LabelsPrintView,
      // Replaced by the page once the sheet is loaded ("Petit 2/3 · Magasin")
      meta: { requiresAuth: true, title: 'Impression' },
    },
    // catch-all: must stay last
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: NotFoundView,
      meta: { title: 'Page introuvable' },
    },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()

  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { name: 'login' }
  }
  if (to.name === 'login' && auth.isLoggedIn) {
    return { name: 'articles' }
  }
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · ${APP_NAME}` : APP_NAME
})

export default router
