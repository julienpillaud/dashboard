<script setup lang="ts">
import ConfirmPopup from 'openvue/confirmpopup'
import Toast from 'openvue/toast'
import { RouterView } from 'vue-router'
</script>

<template>
  <RouterView />
  <!-- 25rem wide by default: never wider than the screen minus its 20px offset on each side -->
  <Toast
    class="max-w-[calc(100vw-2.5rem)]"
    successIcon="oi oi-check-circle"
    errorIcon="oi oi-times-circle"
    warnIcon="oi oi-exclamation-circle"
  />
  <!-- Shared by every useConfirm().require() call, opened next to its target -->
  <ConfirmPopup />
</template>
