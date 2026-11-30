<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { fmtDate, shortId } from '../utils/format'

const { t } = useI18n()
const items = ref<any[]>([])
const status = ref('')
const workDate = ref('')
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const { data } = await api.get('/attendance', {
      params: {
        status: status.value || undefined,
        work_date: workDate.value || undefined,
      },
    })
    items.value = data || []
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader title="Attendance monitoring" subtitle="Track check-ins, late arrivals, and open sessions">
      <button class="btn-ghost" @click="load">{{ t('refresh') }}</button>
    </PageHeader>

    <div class="panel p-4 mb-4 grid gap-3 md:grid-cols-3">
      <input v-model="workDate" type="date" class="field" @change="load" />
      <select v-model="status" class="field" @change="load">
        <option value="">All statuses</option>
        <option>CheckedIn</option>
        <option>CheckedOut</option>
        <option>Late</option>
        <option>NotCheckedIn</option>
      </select>
      <button class="btn-ghost" @click="workDate=''; status=''; load()">Reset filters</button>
    </div>

    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Employee</th>
            <th>{{ t('status') }}</th>
            <th>Check-in</th>
            <th>Check-out</th>
            <th>Late</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading"><td colspan="6">{{ t('loading') }}</td></tr>
          <tr v-for="r in items" :key="r.id">
            <td class="font-medium">{{ r.work_date }}</td>
            <td class="font-mono text-xs">{{ shortId(r.employee_id) }}</td>
            <td><StatusBadge :status="r.status" /></td>
            <td class="text-xs">{{ fmtDate(r.check_in_at_utc) }}</td>
            <td class="text-xs">{{ fmtDate(r.check_out_at_utc) }}</td>
            <td>
              <span :class="r.late_minutes > 0 ? 'text-amber-700 font-semibold' : 'text-slate-500'">{{ r.late_minutes }}m</span>
            </td>
          </tr>
          <tr v-if="!loading && !items.length"><td colspan="6" class="text-slate-500">{{ t('empty') }}</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
