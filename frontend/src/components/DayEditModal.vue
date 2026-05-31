<script setup>
import { useModalStore } from '../stores/modal'
import { useFormatters } from '../composables/useFormatters'
import { typeChoices } from '../composables/useFormatters'

const store = useModalStore()
const { formatDateLong } = useFormatters()
const { modal } = store
</script>

<template>
  <div v-if="modal.open" class="modal-overlay" @click.self="modal.open = false">
    <div class="modal-box">
      <div class="d-flex justify-content-between align-items-center mb-3">
        <h6 class="mb-0 fw-bold">{{ formatDateLong(modal.date) }}</h6>
        <button class="btn-close" @click="modal.open = false"></button>
      </div>

      <div v-if="modal.error" class="alert alert-danger py-2 mb-3" style="font-size:.85rem">
        {{ modal.error }}
      </div>

      <div class="mb-3">
        <div class="section-title">Type de journée</div>
        <div>
          <button
            v-for="t in typeChoices"
            :key="t.value"
            class="type-btn"
            :class="{ selected: modal.type_jour === t.value }"
            @click="modal.type_jour = t.value"
          >
            {{ t.label }}
          </button>
        </div>
      </div>

      <div class="form-check form-switch mb-3">
        <input class="form-check-input" type="checkbox" id="ttSwitch" v-model="modal.est_teletravail" />
        <label class="form-check-label" for="ttSwitch">
          <i class="bi bi-house-heart-fill me-1 text-primary"></i>Télétravail
        </label>
      </div>

      <div class="row g-2 mb-3">
        <div class="col-6">
          <label class="form-label small mb-1">Début matin</label>
          <input type="time" class="form-control form-control-sm" v-model="modal.heure_debut_matin" />
        </div>
        <div class="col-6">
          <label class="form-label small mb-1">Fin matin</label>
          <input type="time" class="form-control form-control-sm" v-model="modal.heure_fin_matin" />
        </div>
        <div class="col-6">
          <label class="form-label small mb-1">Début après-midi</label>
          <input type="time" class="form-control form-control-sm" v-model="modal.heure_debut_aprem" />
        </div>
        <div class="col-6">
          <label class="form-label small mb-1">Fin soir</label>
          <input type="time" class="form-control form-control-sm" v-model="modal.heure_fin_soir" />
        </div>
      </div>

      <div class="d-flex gap-2 justify-content-end">
        <button v-if="modal.id" class="btn btn-outline-danger btn-sm" @click="store.deleteCurrent">
          <i class="bi bi-trash3 me-1"></i>Supprimer
        </button>
        <button class="btn btn-secondary btn-sm" @click="modal.open = false">Annuler</button>
        <button class="btn btn-primary btn-sm" @click="store.saveDay">
          <i class="bi bi-floppy me-1"></i>Enregistrer
        </button>
      </div>
    </div>
  </div>
</template>
