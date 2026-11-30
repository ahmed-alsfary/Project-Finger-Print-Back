<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { shortId } from '../utils/format'

const { t } = useI18n()
const items = ref<any[]>([])
const status = ref('Pending')

async function load() {
  const { data } = await api.get('/attendance-requests', { params: { status: status.value || undefined } })
  items.value = data || []
}

async function decide(id: string, approve: boolean) {
  const path = approve ? 'approve' : 'reject'
  await api.post(`/attendance-requests/${id}/${path}`, { notes: approve ? 'Approved' : 'Rejected' })
  await load()
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader title="Attendance corrections" subtitle="Review employee correction requests with full audit trail">
      <select v-model="status" class="field !w-auto" @change="load">
        <option value="">All</option>
        <option>Pending</option>
        <option>Approved</option>
        <option>Rejected</option>
      </select>
      <button class="btn-ghost" @click="load">{{ t('refresh') }}</button>
    </PageHeader>

    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Employee</th>
            <th>Reason</th>
            <th>{{ t('status') }}</th>
            <th>{{ t('actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in items" :key="r.id">
            <td>{{ r.attendance_date }}</td>
            <td class="font-mono text-xs">{{ shortId(r.employee_id) }}</td>
            <td>{{ r.reason_code }}</td>
            <td><StatusBadge :status="r.status" /></td>
            <td class="space-x-2 rtl:space-x-reverse">
              <template v-if="r.status === 'Pending'">
                <button class="btn-success !py-1 !px-2 text-xs" @click="decide(r.id, true)">{{ t('approve') }}</button>
                <button class="btn-danger !py-1 !px-2 text-xs" @click="decide(r.id, false)">{{ t('reject') }}</button>
              </template>
              <span v-else class="text-xs text-slate-500">—</span>
            </td>
          </tr>
          <tr v-if="!items.length"><td colspan="5" class="text-slate-500">{{ t('empty') }}</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
