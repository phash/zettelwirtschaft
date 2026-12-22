<script setup>
import { ref, onMounted } from 'vue'
import { getWarranties, getWarrantyStats } from '../services/api'
import { useNotificationStore } from '../stores/notifications'
import StatCard from '../components/common/StatCard.vue'
import { formatDate, parseDate } from '../utils/formatters'
import { pluralize } from '../utils/pluralize'

const notify = useNotificationStore()
const loading = ref(true)
const loadError = ref(false)
const warranties = ref([])
const stats = ref(null)
const filterStatus = ref('all')

// Nur die Antwort der jüngsten Anfrage zählt (schneller Filterwechsel).
let requestId = 0

async function loadData() {
  const id = ++requestId
  loading.value = true
  try {
    const statusParam = filterStatus.value === 'all' ? undefined : filterStatus.value
    const [ws, st] = await Promise.all([
      getWarranties({ status: statusParam }),
      getWarrantyStats(),
    ])
    if (id !== requestId) return
    warranties.value = ws
    stats.value = st
    loadError.value = false
  } catch {
    if (id !== requestId) return
    loadError.value = true
    notify.error('Garantiedaten konnten nicht geladen werden.')
  } finally {
    if (id === requestId) loading.value = false
  }
}

function statusBadge(w) {
  if (w.is_expired) return { text: 'Abgelaufen', class: 'bg-red-100 text-red-700' }
  if (w.days_remaining === 0) return { text: 'Läuft heute ab', class: 'bg-amber-100 text-amber-700' }
  if (w.days_remaining <= 90) return { text: pluralize(w.days_remaining, 'Tag', 'Tage'), class: 'bg-amber-100 text-amber-700' }
  return { text: 'Aktiv', class: 'bg-green-100 text-green-700' }
}

// Anteil der verstrichenen Garantiezeit aus den echten Daten (Kauf → Ende),
// nicht aus Monaten * 30 — sonst falsch, sobald das Enddatum separat
// bearbeitet wurde. Ohne Kaufdatum: Beginn = Ende minus Laufzeit in Monaten.
function progressPercent(w) {
  const end = parseDate(w.warranty_end_date)
  if (!end) return 0
  let start = parseDate(w.purchase_date)
  if (!start) {
    start = new Date(end)
    start.setMonth(start.getMonth() - (w.warranty_duration_months || 0))
  }
  const totalMs = end - start
  if (totalMs <= 0) return 100
  const elapsed = Date.now() - start
  return Math.min(100, Math.max(0, (elapsed / totalMs) * 100))
}

onMounted(loadData)
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-bold text-gray-900">Garantien</h1>
      <div class="flex items-center gap-2">
        <select v-model="filterStatus" class="input !w-auto !py-1.5" aria-label="Status-Filter" @change="loadData">
          <option value="all">Alle</option>
          <option value="active">Aktiv</option>
          <option value="expiring">Bald ablaufend</option>
          <option value="expired">Abgelaufen</option>
        </select>
      </div>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="flex items-center justify-center py-16">
      <div class="h-10 w-10 animate-spin rounded-full border-4 border-primary-200 border-t-primary-600"></div>
    </div>

    <template v-else>
      <!-- Stats -->
      <div v-if="stats" class="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <StatCard label="Gesamt" :value="stats.total" icon="document" />
        <StatCard label="Aktiv" :value="stats.active" icon="check" />
        <StatCard label="Bald ablaufend" :value="stats.expiring_soon" icon="warning" />
        <StatCard label="Abgelaufen" :value="stats.expired" icon="error" />
      </div>

      <!-- Leerer Zustand -->
      <div v-if="loadError" class="card text-center py-12" role="alert">
        <p class="text-gray-600">Die Garantien sind gerade nicht abrufbar.</p>
        <button type="button" class="btn-primary mt-4" @click="loadData">Erneut versuchen</button>
      </div>
      <div v-else-if="warranties.length === 0" class="card text-center py-12">
        <svg class="mx-auto h-12 w-12 text-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1">
          <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
        </svg>
        <p class="mt-3 text-gray-500">Keine Garantien vorhanden.</p>
        <p class="mt-1 text-sm text-gray-400">Garantien werden automatisch aus Kaufbelegen erkannt.</p>
      </div>

      <!-- Garantie-Liste -->
      <div v-else class="space-y-3">
        <router-link
          v-for="w in warranties"
          :key="w.id"
          :to="`/dokumente/${w.document_id}`"
          :aria-label="`Garantie ${w.product_name} öffnen`"
          class="card !p-4 block cursor-pointer no-underline text-inherit hover:shadow-md transition-shadow focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          <div class="flex items-start gap-4">
            <div class="flex h-12 w-12 items-center justify-center rounded-lg bg-gray-100 text-gray-500 flex-shrink-0">
              <svg class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
                <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
              </svg>
            </div>
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2">
                <h3 class="text-sm font-semibold text-gray-900 truncate">{{ w.product_name }}</h3>
                <span :class="['badge', statusBadge(w).class]">{{ statusBadge(w).text }}</span>
              </div>
              <div class="mt-1 flex items-center gap-3 text-xs text-gray-500">
                <span v-if="w.retailer">{{ w.retailer }}</span>
                <span>Kauf: {{ formatDate(w.purchase_date) }}</span>
                <span>Ende: {{ formatDate(w.warranty_end_date) }}</span>
              </div>
              <!-- Fortschrittsbalken -->
              <div class="mt-2 h-1.5 rounded-full bg-gray-100 overflow-hidden">
                <div
                  :class="[
                    'h-full rounded-full transition-all',
                    w.is_expired ? 'bg-red-400' : w.days_remaining <= 90 ? 'bg-amber-400' : 'bg-green-400',
                  ]"
                  :style="{ width: progressPercent(w) + '%' }"
                ></div>
              </div>
            </div>
          </div>
        </router-link>
      </div>
    </template>
  </div>
</template>
