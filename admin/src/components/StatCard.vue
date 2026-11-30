<script setup lang="ts">
defineProps<{ label: string; value: string | number; hint?: string; accent?: string }>()
</script>
<template>
  <div class="panel relative overflow-hidden p-5 transition hover:-translate-y-0.5">
    <div class="absolute -end-6 -top-6 h-24 w-24 rounded-full opacity-20" :class="accent || 'bg-teal-500'" />
    <div class="text-xs font-semibold uppercase tracking-wider text-slate-500">{{ label }}</div>
    <div class="mt-2 font-display text-3xl font-bold text-slate-900">{{ value }}</div>
    <div v-if="hint" class="mt-2 text-xs text-slate-500">{{ hint }}</div>
  </div>
</template>
