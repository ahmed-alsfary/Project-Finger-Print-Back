<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'

const { t } = useI18n()
const kind = ref('daily-attendance')
const dateFrom = ref(new Date(Date.now() - 7 * 86400000).toISOString().slice(0, 10))
const dateTo = ref(new Date().toISOString().slice(0, 10))
const items = ref<any[]>([])
const loading = ref(false)

const kinds = [
  { id: 'daily-attendance', label: 'Daily attendance' },
  { id: 'late-arrivals', label: 'Late arrivals' },
  { id: 'early-departures', label: 'Early departures' },
  { id: 'overtime', label: 'Overtime' },
  { id: 'absences', label: 'Absences' },
  { id: 'working-hours', label: 'Working hours' },
]

async function load() {
  loading.value = true
  try {
    const { data } = await api.get(`/reports/${kind.value}`, {
      params: { date_from: dateFrom.value, date_to: dateTo.value },
    })
    items.value = data.items || []
  } finally {
    loading.value = false
  }
}

function exportCsv() {
  const headers = ['employee_code', 'full_name', 'work_date', 'status', 'late_minutes', 'worked_minutes', 'overtime_minutes']
  const lines = [headers.join(',')]
  for (const row of items.value) {
    lines.push(headers.map((h) => JSON.stringify(row[h] ?? '')).join(','))
  }
  const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${kind.value}-${dateFrom.value}-${dateTo.value}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader title="Reports & analytics" subtitle="Filter by date range and export CSV snapshots">
      <button class="btn-ghost" @click="load">{{ t('refresh') }}</button>
      <button class="btn-primary" :disabled="!items.length" @click="exportCsv">Export CSV</button>
    </PageHeader>

    <div class="panel p-4 mb-4 grid gap-3 md:grid-cols-4">
      <select v-model="kind" class="field" @change="load">
        <option v-for="k in kinds" :key="k.id" :value="k.id">{{ k.label }}</option>
      </select>
      <input v-model="dateFrom" type="date" class="field" @change="load" />
      <input v-model="dateTo" type="date" class="field" @change="load" />
      <div class="flex items-center text-sm text-slate-500">{{ items.length }} rows</div>
    </div>

    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Code</th>
            <th>Name</th>
            <th>Date</th>
            <th>{{ t('status') }}</th>
            <th>Late</th>
            <th>Worked</th>
            <th>OT</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading"><td colspan="7">{{ t('loading') }}</td></tr>
          <tr v-for="(r, i) in items" :key="i">
            <td class="font-semibold">{{ r.employee_code }}</td>
            <td>{{ r.full_name }}</td>
            <td>{{ r.work_date }}</td>
            <td><StatusBadge :status="r.status" /></td>
            <td>{{ r.late_minutes }}m</td>
            <td>{{ r.worked_minutes }}m</td>
            <td>{{ r.overtime_minutes }}m</td>
          </tr>
          <tr v-if="!loading && !items.length"><td colspan="7" class="text-slate-500">{{ t('empty') }}</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
