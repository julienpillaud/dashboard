import Aura from '@openvue/themes/aura'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import OpenVue from 'openvue/config'
import ConfirmationService from 'openvue/confirmationservice'
import ToastService from 'openvue/toastservice'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'

import { GET_RESPONSES, STORE } from '@/__tests__/fixtures'
import type InventoriesViewComponent from '@/views/InventoriesView.vue'

// Shared by every fresh copy of the modules (see beforeEach)
const { api, toast } = vi.hoisted(() => ({
  api: { get: vi.fn(), post: vi.fn() },
  toast: { add: vi.fn() },
}))

vi.mock('@/services/api', () => ({ default: api }))
vi.mock('openvue/usetoast', () => ({ useToast: () => toast }))

enableAutoUnmount(afterEach)
// =============================================================================
// Helpers
let InventoriesView: typeof InventoriesViewComponent

const mountPage = () => {
  return mount(InventoriesView, {
    global: {
      plugins: [[OpenVue, { theme: { preset: Aura } }], ToastService, ConfirmationService],
      // The navigation needs the router
      stubs: { AppNav: true },
    },
  })
}

const getInventoriesStoreIds = () => {
  const storeIds = []
  for (const [url, config] of api.get.mock.calls) {
    if (url === '/inventories') storeIds.push(config.params.store_id)
  }
  return storeIds
}
// =============================================================================
// Tests
beforeEach(async () => {
  vi.resetAllMocks()
  api.get.mockImplementation(async (url: string) => {
    if (url === '/inventories') return { data: [] }
    return { data: GET_RESPONSES[url] }
  })

  // The stores are cached for the whole app: fresh modules give each test its own
  vi.resetModules()
  InventoriesView = (await import('@/views/InventoriesView.vue')).default
})

it('selects the first store when the page loads the stores', async () => {
  mountPage()
  await flushPromises()

  expect(getInventoriesStoreIds()).toEqual([STORE.id])
})

it('selects the first store when the stores are already loaded', async () => {
  // As after a visit to another page: the stores are already in the cache
  const { useStores } = await import('@/composables/useStores')
  useStores()
  await flushPromises()

  mountPage()
  await flushPromises()

  expect(getInventoriesStoreIds()).toEqual([STORE.id])
})
