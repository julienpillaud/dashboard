import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import ArticlesView from '@/views/ArticlesView.vue'
import InventoriesView from '@/views/InventoriesView.vue'
import LabelsPrintView from '@/views/LabelsPrintView.vue'
import LabelsView from '@/views/LabelsView.vue'
import LoginView from '@/views/LoginView.vue'
import NotFoundView from '@/views/NotFoundView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'login', component: LoginView },
    {
      path: '/articles',
      name: 'articles',
      component: ArticlesView,
      meta: { requiresAuth: true },
    },
    {
      path: '/inventories',
      name: 'inventories',
      component: InventoriesView,
      meta: { requiresAuth: true },
    },
    {
      path: '/labels',
      name: 'labels',
      component: LabelsView,
      meta: { requiresAuth: true },
    },
    {
      path: '/labels/print/:batchId/:sheetNumber',
      name: 'labels-print',
      component: LabelsPrintView,
      meta: { requiresAuth: true },
    },
    // catch-all: must stay last
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: NotFoundView,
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

export default router
