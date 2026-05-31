<script setup>
import { useRoute } from 'vue-router'
import DayEditModal from './components/DayEditModal.vue'

const route = useRoute()
</script>

<template>
  <nav class="navbar navbar-expand-lg navbar-dark mb-4" style="background:linear-gradient(135deg,#4f46e5,#7c3aed);">
    <div class="container-fluid px-4">
      <span class="navbar-brand"><i class="bi bi-clock-history me-2"></i>Tempora</span>
      <ul class="nav nav-pills ms-auto">
        <li class="nav-item">
          <RouterLink class="nav-link text-white" :class="{ active: route.path === '/' }" to="/">
            <i class="bi bi-speedometer2 me-1"></i>Dashboard
          </RouterLink>
        </li>
        <li class="nav-item">
          <RouterLink class="nav-link text-white" :class="{ active: route.path === '/week' }" to="/week">
            <i class="bi bi-calendar-week me-1"></i>Semaine
          </RouterLink>
        </li>
        <li class="nav-item">
          <RouterLink class="nav-link text-white" :class="{ active: route.path === '/month' }" to="/month">
            <i class="bi bi-calendar-month me-1"></i>Mois
          </RouterLink>
        </li>
        <li class="nav-item">
          <RouterLink class="nav-link text-white" :class="{ active: route.path === '/settings' }" to="/settings">
            <i class="bi bi-gear me-1"></i>Contrat
          </RouterLink>
        </li>
      </ul>
    </div>
  </nav>

  <div class="container-fluid px-4">
    <RouterView />
  </div>

  <DayEditModal />
</template>
