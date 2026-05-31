<script setup>
import { reactive, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { bus } from '../bus'
import { useModalStore } from '../stores/modal'
import { useFormatters } from '../composables/useFormatters'

const router = useRouter()
const modalStore = useModalStore()
const { formatHours, formatDate, formatDateLong, formatDayName, typeBadgeClass, typeLabel, ecartBadgeClass } = useFormatters()

const dash = reactive({})

async function loadDashboard() {
  const data = await api('/dashboard/')
  Object.assign(dash, data)
}

onMounted(async () => {
  await loadDashboard()
  bus.on('day-changed', loadDashboard)
})

onUnmounted(() => {
  bus.off('day-changed', loadDashboard)
})
</script>

<template>
  <div>
    <div class="d-flex align-items-center mb-3">
      <h5 class="mb-0 fw-bold">Tableau de bord</h5>
      <span class="ms-2 text-muted" style="font-size:.85rem">{{ formatDateLong(dash.today) }}</span>
    </div>

    <!-- Compteur mensuel -->
    <div class="compteur-card mb-4" v-if="dash.compteur_mensuel">
      <div class="d-flex justify-content-between align-items-start flex-wrap gap-3">

        <div>
          <div class="label mb-1" style="font-size:.75rem;color:#6b7280;text-transform:uppercase;letter-spacing:.05em">
            <i class="bi bi-speedometer2 me-1"></i>Compteur mensuel (horaires individualisés — 7h36/j · 38h/sem)
          </div>
          <div class="d-flex align-items-baseline gap-3 flex-wrap">
            <div>
              <span class="fw-bold" style="font-size:2rem;"
                    :style="{color: dash.compteur_mensuel.compteur_actuel > 8 ? '#ef4444' : dash.compteur_mensuel.compteur_actuel >= 0 ? '#10b981' : '#ef4444'}">
                {{ formatHours(dash.compteur_mensuel.compteur_actuel) }}
              </span>
              <span class="ms-1 text-muted" style="font-size:.85rem">/ 8h max</span>
            </div>
            <div class="d-flex flex-column" style="font-size:.8rem;color:#6b7280;line-height:1.6">
              <span>Report début de mois :
                <strong :class="dash.compteur_mensuel.report_debut_mois >= 0 ? 'text-success' : 'text-danger'">
                  {{ formatHours(dash.compteur_mensuel.report_debut_mois) }}
                </strong>
              </span>
              <span>Écart du mois :
                <strong :class="dash.compteur_mensuel.ecart_mois_courant > 0 ? 'text-success' : dash.compteur_mensuel.ecart_mois_courant < 0 ? 'text-danger' : ''">
                  {{ formatHours(dash.compteur_mensuel.ecart_mois_courant) }}
                </strong>
              </span>
            </div>
          </div>
          <div class="compteur-progress mt-2" style="width:260px">
            <div class="compteur-progress-bar"
                 :style="{
                   width: Math.min(Math.abs(dash.compteur_mensuel.compteur_actuel) / 8 * 100, 100) + '%',
                   background: dash.compteur_mensuel.depasse_plafond ? '#ef4444' : dash.compteur_mensuel.compteur_actuel >= 0 ? '#10b981' : '#f59e0b'
                 }"></div>
          </div>
          <div class="mt-1" style="font-size:.75rem">
            <template v-if="dash.compteur_mensuel.depasse_plafond">
              <span v-if="dash.quota_recup_hv && !dash.quota_recup_hv.peut_poser_ce_mois" class="text-danger fw-semibold">
                <i class="bi bi-exclamation-triangle-fill me-1"></i>
                Plafond dépassé de {{ formatHours(dash.compteur_mensuel.compteur_actuel - 8) }}
                — récupération déjà posée ce mois, <strong>{{ formatHours(dash.compteur_mensuel.compteur_actuel - 8) }} seront perdues</strong> en fin de mois
              </span>
              <span v-else class="text-danger fw-semibold">
                <i class="bi bi-exclamation-triangle-fill me-1"></i>
                Plafond dépassé de {{ formatHours(dash.compteur_mensuel.compteur_actuel - 8) }} — posez une récupération avant fin de mois
              </span>
            </template>
            <span v-else-if="dash.compteur_mensuel.marge_avant_plafond > 0" class="text-muted">
              Marge restante avant plafond : <strong>{{ formatHours(dash.compteur_mensuel.marge_avant_plafond) }}</strong>
            </span>
          </div>
        </div>

        <!-- Soldes secondaires -->
        <div class="d-flex gap-3 flex-wrap align-items-start" v-if="dash.contract">
          <div class="stat-box solde-card" style="min-width:110px">
            <div class="label"><i class="bi bi-umbrella me-1"></i>CP</div>
            <div class="val">{{ dash.contract.solde_conges_payes }}j</div>
          </div>
          <div class="stat-box solde-card" style="min-width:110px">
            <div class="label"><i class="bi bi-calendar-x me-1"></i>RTT</div>
            <div class="val">{{ dash.contract.solde_rtt }}j</div>
          </div>
          <div class="stat-box solde-card" style="min-width:110px">
            <div class="label"><i class="bi bi-ticket-perforated me-1"></i>Tickets</div>
            <div class="val">{{ dash.tickets_restaurant_mois }}</div>
            <div style="font-size:.72rem;color:#9ca3af">ce mois</div>
          </div>
        </div>

      </div>
    </div>

    <!-- Quotas Récupération HV -->
    <div class="card mb-4" v-if="dash.quota_recup_hv">
      <div class="card-header bg-white d-flex align-items-center gap-2 flex-wrap">
        <i class="bi bi-hourglass-top text-primary"></i>
        Récupération Horaires Variables
        <span v-if="dash.quota_recup_hv.bimestre_exclu" class="badge bg-warning text-dark ms-2">
          <i class="bi bi-lock me-1"></i>Bimestre juillet/août — indisponible
        </span>
        <span v-else-if="dash.quota_recup_hv.utilise_mois_entries > 0" class="badge bg-danger ms-2">
          <i class="bi bi-x-circle me-1"></i>Récupération déjà posée ce mois — indisponible
        </span>
        <span v-else-if="dash.quota_recup_hv.peut_poser_ce_mois" class="badge bg-success ms-2">
          <i class="bi bi-check-circle me-1"></i>Disponible ce mois
        </span>
      </div>
      <div class="card-body">
        <div class="stat-row">

          <div class="stat-box">
            <div class="label">Annuel utilisé</div>
            <div class="val">{{ dash.quota_recup_hv.utilise_annee_j }}j
              <small class="fw-normal text-muted">/ {{ dash.quota_recup_hv.plafond_annuel_j }}j</small>
            </div>
            <div class="compteur-progress mt-1">
              <div class="compteur-progress-bar"
                   :style="{width: (dash.quota_recup_hv.utilise_annee_j / dash.quota_recup_hv.plafond_annuel_j * 100) + '%',
                            background: dash.quota_recup_hv.reste_annee_j === 0 ? '#ef4444' : '#4f46e5'}"></div>
            </div>
            <div style="font-size:.72rem;color:#6b7280" class="mt-1">
              Reste : <strong>{{ dash.quota_recup_hv.reste_annee_j }}j</strong>
            </div>
          </div>

          <div class="stat-box">
            <div class="label">T{{ dash.quota_recup_hv.trimestre }} — trimestriel</div>
            <div class="val">{{ dash.quota_recup_hv.utilise_trimestre_j }}j
              <small class="fw-normal text-muted">/ {{ dash.quota_recup_hv.plafond_trimestriel_j }}j</small>
            </div>
            <div class="compteur-progress mt-1">
              <div class="compteur-progress-bar"
                   :style="{width: (dash.quota_recup_hv.utilise_trimestre_j / dash.quota_recup_hv.plafond_trimestriel_j * 100) + '%',
                            background: dash.quota_recup_hv.reste_trimestre_j === 0 ? '#ef4444' : '#6366f1'}"></div>
            </div>
            <div style="font-size:.72rem;color:#6b7280" class="mt-1">
              Reste : <strong>{{ dash.quota_recup_hv.reste_trimestre_j }}j</strong>
            </div>
          </div>

          <div class="stat-box" :class="{'opacity-50': dash.quota_recup_hv.bimestre_exclu}">
            <div class="label">Bimestre — demi-journées</div>
            <div class="val">{{ dash.quota_recup_hv.utilise_bimestre_dj }}
              <small class="fw-normal text-muted">/ {{ dash.quota_recup_hv.plafond_bimestriel_dj }} DJ</small>
            </div>
            <div class="compteur-progress mt-1">
              <div class="compteur-progress-bar"
                   :style="{width: (dash.quota_recup_hv.utilise_bimestre_dj / dash.quota_recup_hv.plafond_bimestriel_dj * 100) + '%',
                            background: dash.quota_recup_hv.reste_bimestre_dj === 0 ? '#ef4444' : '#8b5cf6'}"></div>
            </div>
            <div style="font-size:.72rem;color:#6b7280" class="mt-1">
              Reste : <strong>{{ dash.quota_recup_hv.reste_bimestre_dj }} DJ</strong>
              <span v-if="dash.quota_recup_hv.bimestre_exclu" class="text-warning ms-1">(indisponible)</span>
            </div>
          </div>

        </div>
      </div>
    </div>

    <!-- Semaine courante -->
    <div class="card">
      <div class="card-header bg-white d-flex justify-content-between align-items-center">
        <span>Semaine du {{ formatDate(dash.monday) }}</span>
        <RouterLink to="/week" class="btn btn-sm btn-outline-primary">
          <i class="bi bi-pencil me-1"></i>Saisie
        </RouterLink>
      </div>
      <div class="card-body p-0">
        <table class="table table-hover mb-0">
          <thead class="table-light">
            <tr>
              <th>Jour</th>
              <th>Début matin</th>
              <th>Fin matin</th>
              <th>Début AM</th>
              <th>Fin soir</th>
              <th>Type</th>
              <th>Total</th>
              <th>vs 7h36</th>
              <th>TT</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="day in dash.week_days" :key="day.date"
                class="day-row"
                :class="{'day-today': day.date === dash.today}"
                @click="modalStore.openEdit(day)">
              <td class="fw-medium">{{ formatDayName(day.date) }}</td>
              <td>{{ day.heure_debut_matin || '—' }}</td>
              <td>{{ day.heure_fin_matin || '—' }}</td>
              <td>{{ day.heure_debut_aprem || '—' }}</td>
              <td>{{ day.heure_fin_soir || '—' }}</td>
              <td><span class="badge" :class="typeBadgeClass(day.type_jour)">{{ typeLabel(day.type_jour) }}</span></td>
              <td>
                {{ day.temps_travaille ? formatHours(day.temps_travaille) : '—' }}
                <i v-if="day.pause_ajustee" class="bi bi-clock-history text-warning ms-1"
                   :title="'Pause midi ' + day.pause_midi + 'mn < 45mn — plafonnée à 45mn'" style="cursor:help"></i>
              </td>
              <td>
                <template v-if="day.temps_travaille || day.ecart !== 0">
                  <span class="ecart-pill" :class="day.ecart > 0.01 ? 'pos' : day.ecart < -0.01 ? 'neg' : 'zero'">
                    <i :class="day.ecart > 0.01 ? 'bi bi-arrow-up-short' : day.ecart < -0.01 ? 'bi bi-arrow-down-short' : 'bi bi-dash'"></i>
                    {{ day.ecart > 0.01 ? 'Au-dessus' : day.ecart < -0.01 ? 'En-dessous' : 'Contractuel' }}
                    <span v-if="day.ecart !== 0" class="ms-1">{{ formatHours(day.ecart) }}</span>
                  </span>
                </template>
                <span v-else class="text-muted">—</span>
              </td>
              <td>
                <i v-if="day.est_teletravail" class="bi bi-house-heart-fill text-primary"></i>
              </td>
              <td>
                <button class="btn btn-sm btn-link p-0" @click.stop="modalStore.openEdit(day)">
                  <i class="bi bi-pencil-square text-muted"></i>
                </button>
              </td>
            </tr>
          </tbody>
          <tfoot class="table-light fw-bold" v-if="dash.summary">
            <tr>
              <td colspan="6">Total semaine</td>
              <td>{{ formatHours(dash.summary.total_heures_travaillees) }}</td>
              <td>
                <span class="badge rounded-pill" :class="ecartBadgeClass(dash.summary.ecart_heures)">
                  {{ formatHours(dash.summary.ecart_heures) }}
                </span>
              </td>
              <td colspan="2"></td>
            </tr>
            <tr>
              <td colspan="6">Report précédent</td>
              <td colspan="2">{{ formatHours(dash.summary.report_precedent) }}</td>
              <td colspan="2"></td>
            </tr>
            <tr>
              <td colspan="6">Cumul semaine</td>
              <td colspan="2">
                <span :class="dash.summary.total_semaine_heures_plus_moins >= 0 ? 'text-success' : 'text-danger'" class="fw-bold">
                  {{ formatHours(dash.summary.total_semaine_heures_plus_moins) }}
                </span>
              </td>
              <td colspan="2"></td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  </div>
</template>
