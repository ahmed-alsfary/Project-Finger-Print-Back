<script setup lang="ts">
import { computed } from 'vue'
import { statusTone } from '../utils/format'
const props = defineProps<{ status?: string }>()
const cls = computed(() => statusTone(props.status))
</script>
<template>
  <span class="badge" :class="cls">{{ status || '—' }}</span>
</template>
