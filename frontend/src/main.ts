import './assets/main.css'
import '@openvue/openicons/openicons.css'
import { definePreset } from '@openvue/themes'
import Aura from '@openvue/themes/aura'
import OpenVue from 'openvue/config'
import ConfirmationService from 'openvue/confirmationservice'
import ToastService from 'openvue/toastservice'
import { createPinia } from 'pinia'
import { createApp } from 'vue'

import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(ToastService)
app.use(ConfirmationService)

// Toast filled with the color of its severity, white text (Aura default: pale tint)
function solidToast(color: string) {
  return {
    background: `{${color}.500}`,
    borderColor: `{${color}.500}`,
    color: '{surface.0}',
    detailColor: 'color-mix(in srgb, {surface.0}, transparent 15%)',
    shadow: `0 10px 20px -6px color-mix(in srgb, {${color}.500}, transparent 50%)`,
    closeButton: {
      hoverBackground: 'color-mix(in srgb, {surface.0}, transparent 80%)',
      focusRing: { color: '{surface.0}', shadow: 'none' },
    },
  }
}

const MyPreset = definePreset(Aura, {
  semantic: {
    primary: {
      50: '{violet.50}',
      100: '{violet.100}',
      200: '{violet.200}',
      300: '{violet.300}',
      400: '{violet.400}',
      500: '{violet.500}',
      600: '{violet.600}',
      700: '{violet.700}',
      800: '{violet.800}',
      900: '{violet.900}',
      950: '{violet.950}',
    },
    // Compact form fields (Aura default: 0.5rem)
    formField: {
      paddingY: '0.375rem',
    },
  },
  components: {
    // Slightly lighter tags (Aura default: 700), less heavy next to the table text
    tag: {
      root: {
        fontWeight: '600',
      },
    },
    toast: {
      // Round icons, larger to fill the height of the toast (Aura default: 1.125rem)
      icon: {
        size: '1.75rem',
      },
      colorScheme: {
        light: {
          success: solidToast('green'),
          error: solidToast('red'),
          warn: solidToast('amber'),
        },
      },
    },
  },
})

app.use(OpenVue, {
  theme: {
    preset: MyPreset,
    options: {
      darkModeSelector: false,
    },
  },
  pt: {
    // Every table: no cell or header goes on two lines (the table scrolls instead),
    // and the paginator only keeps a bottom padding, the same as the page top padding
    // above it (pt-2), so it sits centered. "!": the theme padding would win otherwise
    datatable: {
      root: 'whitespace-nowrap',
      pcPaginator: { root: 'pt-0! pb-2!' },
    },
    // Every toast: the icon is vertically centered (Aura default: at the top)
    toast: {
      messageContent: 'items-center!',
    },
  },
})

app.mount('#app')
