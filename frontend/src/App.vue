<script setup lang="ts">
import ConfirmPopup from 'openvue/confirmpopup'
import Toast from 'openvue/toast'
import { RouterView } from 'vue-router'
</script>

<template>
  <RouterView />
  <Toast />
  <!-- Shared by every useConfirm().require() call, opened next to its target -->
  <ConfirmPopup />
</template>
