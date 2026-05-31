<script setup>
import { reactive, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { bus } from '../bus'
import { useFormatters } from '../composables/useFormatters'
import { typeChoices } from '../composables/useFormatters'

const { formatHours, formatDayName, ecartBadgeClass } = useFormatters()

const weekData = reactive({ monday: null, week_days: [], summary: null, contractuel_hebdo: 0, contract: {} })

function addDays(dateStr, days) {
  const d = new Date(dateStr)
  d.setDate(d.getDate() + days)
  return d.toISOString().split('T')[0]
}

function todayMonday() {
  const d = new Date()
  d.setDate(d.getDate() - d.getDay() + (d.getDay() === 0 ? -6 : 1))
  return d.toISOString().split('T')[0]
}

async function loadWeek(monday) {
  const data = await api('/week/?week=' + monday)
  Object.assign(weekData, data)
}

async function prevWeek() {
  await loadWeek(addDays(weekData.monday, -7))
}

async function nextWeek() {
  await loadWeek(addDays(weekData.monday, 7))
}

async function goToCurrentWeek() {
  await loadWeek(todayMonday())
}

async function quickSave(day, field, value) {
  const payload = {
    date: day.date,
    heure_debut_matin: day.heure_debut_matin || null,
    heure_fin_matin: day.heure_fin_matin || null,
    heure_debut_aprem: day.heure_debut_aprem || null,
    heure_fin_soir: day.heure_fin_soir || null,
    type_jour: day.type_jour || 'TRAVAILLE',
    est_teletravail: day.est_teletravail || false,
  }
  if (field === 'est_teletravail') {
    payload[field] = value
  } else {
    payload[field] = value || null
  }
  if (day.id) {
    await api('/workdays/' + day.id + '/', { method: 'PUT', body: JSON.stringify(payload) })
  } else {
    await api('/workdays/', { method: 'POST', body: JSON.stringify(payload) })
  }
  await loadWeek(weekData.monday)
}

async function deleteDay(day) {
  if (!day.id) return
  if (!confirm('Supprimer la journée du ' + day.date + ' ?')) return
  await api('/workdays/' + day.id + '/', { method: 'DELETE' })
  await loadWeek(weekData.monday)
}

function contractuelJour(day) {
  if (!weekData.contract) return 7.6
  const h = parseFloat(weekData.contract.heures_contractuelles_par_jour)
  const t = day.type_jour
  if (!t || t === 'TRAVAILLE' || t === 'FORMATION') return h
  if (t === 'DEMI_CP_MATIN' || t === 'DEMI_CP_APREM' || t === 'DEMI_RECUP') return h / 2
  return 0
}

function formatWeekLabel(monday) {
  if (!monday) return ''
  const d = new Date(monday + 'T12:00:00')
  return d.toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })
}

async function onDayChanged() {
  await loadWeek(weekData.monday)
}

onMounted(async () => {
  await loadWeek(todayMonday())
  bus.on('day-changed', onDayChanged)
})

onUnmounted(() => {
  bus.off('day-changed', onDayChanged)
})
</script>

<template>
  <div>
    <div class="d-flex align-items-center justify-content-between mb-3">
      <h5 class="mb-0 fw-bold">Vue semaine</h5>
      <div class="week-nav d-flex align-items-center gap-2">
        <button @click="prevWeek"><i class="bi bi-chevron-left"></i></button>
        <span class="fw-semibold">Semaine du {{ formatWeekLabel(weekData.monday) }}</span>
        <button @click="nextWeek"><i class="bi bi-chevron-right"></i></button>
        <button class="btn btn-sm btn-outline-secondary ms-2" @click="goToCurrentWeek">Aujourd'hui</button>
      </div>
    </div>

    <div class="card">
      <div class="card-body p-0">
        <table class="table table-hover mb-0">
          <thead class="table-light">
            <tr>
              <th style="width:120px">Jour</th>
              <th>Début matin</th>
              <th>Fin matin</th>
              <th>Début AM</th>
              <th>Fin soir</th>
              <th style="width:80px">Contractuel</th>
              <th style="width:80px">Total jour</th>
              <th style="width:80px">Heures +/-</th>
              <th>Type</th>
              <th>TT</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="day in weekData.week_days" :key="day.date" class="day-row">
              <td class="fw-medium">{{ formatDayName(day.date) }}</td>
              <td>
                <input type="time" class="form-control form-control-sm" style="width:100px"
                       :value="day.heure_debut_matin || ''"
                       @change="quickSave(day, 'heure_debut_matin', $event.target.value)" />
              </td>
              <td>
                <input type="time" class="form-control form-control-sm" style="width:100px"
                       :value="day.heure_fin_matin || ''"
                       @change="quickSave(day, 'heure_fin_matin', $event.target.value)" />
              </td>
              <td>
                <input type="time" class="form-control form-control-sm" style="width:100px"
                       :value="day.heure_debut_aprem || ''"
                       @change="quickSave(day, 'heure_debut_aprem', $event.target.value)" />
              </td>
              <td>
                <input type="time" class="form-control form-control-sm" style="width:100px"
                       :value="day.heure_fin_soir || ''"
                       @change="quickSave(day, 'heure_fin_soir', $event.target.value)" />
              </td>
              <td class="text-center">{{ formatHours(contractuelJour(day)) }}</td>
              <td class="text-center fw-medium">
                {{ day.temps_travaille ? formatHours(day.temps_travaille) : '—' }}
                <i v-if="day.pause_ajustee" class="bi bi-clock-history text-warning ms-1"
                   :title="'Pause midi ' + day.pause_midi + 'mn < 45mn — plafonnée à 45mn'" style="cursor:help"></i>
              </td>
              <td class="text-center">
                <span class="badge rounded-pill" :class="ecartBadgeClass(day.ecart)">
                  {{ formatHours(day.ecart) }}
                </span>
              </td>
              <td>
                <select class="form-select form-select-sm" style="width:160px"
                        :value="day.type_jour || 'TRAVAILLE'"
                        @change="quickSave(day, 'type_jour', $event.target.value)">
                  <option v-for="t in typeChoices" :key="t.value" :value="t.value">{{ t.label }}</option>
                </select>
              </td>
              <td class="text-center">
                <input type="checkbox" class="form-check-input"
                       :checked="day.est_teletravail"
                       @change="quickSave(day, 'est_teletravail', $event.target.checked)" />
              </td>
              <td>
                <button v-if="day.id" class="btn btn-sm btn-link text-danger p-0" @click="deleteDay(day)" title="Supprimer">
                  <i class="bi bi-trash3"></i>
                </button>
              </td>
            </tr>
          </tbody>
          <tfoot class="table-light fw-bold" v-if="weekData.summary">
            <tr>
              <td colspan="4">Total semaine</td>
              <td class="text-center">{{ formatHours(weekData.contractuel_hebdo) }}</td>
              <td class="text-center">{{ formatHours(weekData.summary.total_heures_travaillees) }}</td>
              <td class="text-center">
                <span class="badge rounded-pill" :class="ecartBadgeClass(weekData.summary.ecart_heures)">
                  {{ formatHours(weekData.summary.ecart_heures) }}
                </span>
              </td>
              <td colspan="4"></td>
            </tr>
            <tr>
              <td colspan="4">Report précédent</td>
              <td colspan="3" class="text-center">{{ formatHours(weekData.summary.report_precedent) }}</td>
              <td colspan="4"></td>
            </tr>
            <tr>
              <td colspan="4">Cumul (report + écart)</td>
              <td colspan="3" class="text-center">
                <span :class="weekData.summary.total_semaine_heures_plus_moins >= 0 ? 'text-success' : 'text-danger'" class="fw-bold fs-6">
                  {{ formatHours(weekData.summary.total_semaine_heures_plus_moins) }}
                </span>
              </td>
              <td colspan="4"></td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  </div>
</template>
