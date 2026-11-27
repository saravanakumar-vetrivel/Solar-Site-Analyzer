<template>
  <div class="space-y-5">
    <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
      <h2 class="font-bold text-slate-900">Compare Sites Side-by-Side</h2>
      <p class="text-xs text-slate-500 mt-0.5">Select up to 4 sites to compare their suitability breakdown.</p>

      <div class="flex flex-wrap gap-2 mt-4">
        <button
          v-for="s in sites.slice(0, 20)"
          :key="s.site_id"
          @click="toggleSite(s.site_id)"
          class="text-xs px-3 py-1.5 rounded-full border transition"
          :class="
            selectedIds.includes(s.site_id)
              ? 'bg-emerald-600 text-white border-emerald-600 font-semibold'
              : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
          "
        >
          {{ s.site_name }} ({{ s.total_suitability_score.toFixed(0) }})
        </button>
      </div>
    </div>

    <div v-if="selectedSites.length" class="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <div class="lg:col-span-5 bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
        <h3 class="font-bold text-sm text-slate-800 mb-3">Multi-Factor Radar Comparison</h3>
        <div class="h-80"><canvas ref="radarCanvas"></canvas></div>
      </div>

      <div class="lg:col-span-7 bg-white rounded-2xl border border-slate-200 shadow-sm overflow-x-auto">
        <table class="w-full text-sm text-left">
          <thead class="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th class="px-4 py-3">Metric</th>
              <th v-for="s in selectedSites" :key="s.site_id" class="px-4 py-3 font-bold text-slate-800">
                {{ s.site_name }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr>
              <td class="px-4 py-2.5 font-medium text-slate-600">Total Suitability Score</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-4 py-2.5 font-extrabold text-emerald-700">
                {{ s.total_suitability_score.toFixed(1) }}
              </td>
            </tr>
            <tr>
              <td class="px-4 py-2.5 font-medium text-slate-600">Est. Capacity (MW)</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-4 py-2.5">{{ s.estimated_capacity_mw }} MW</td>
            </tr>
            <tr>
              <td class="px-4 py-2.5 font-medium text-slate-600">Solar Irradiance</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-4 py-2.5">{{ s.solar_irradiance_kwh }} kWh/m²/d</td>
            </tr>
            <tr>
              <td class="px-4 py-2.5 font-medium text-slate-600">Land Area</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-4 py-2.5">{{ s.area_sqm.toLocaleString() }} m²</td>
            </tr>
            <tr>
              <td class="px-4 py-2.5 font-medium text-slate-600">Grid Distance</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-4 py-2.5">{{ s.grid_distance_km }} km</td>
            </tr>
            <tr>
              <td class="px-4 py-2.5 font-medium text-slate-600">Terrain Slope</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-4 py-2.5">{{ s.slope_degrees }}°</td>
            </tr>
            <tr>
              <td class="px-4 py-2.5 font-medium text-slate-600">Road Distance</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-4 py-2.5">{{ s.road_distance_km }} km</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { Chart, RadarController, RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend } from 'chart.js'

Chart.register(RadarController, RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend)

const props = defineProps({
  sites: { type: Array, default: () => [] },
})

const selectedIds = ref([])
const radarCanvas = ref(null)
let chart = null

const palette = ['#10b981', '#3b82f6', '#f59e0b', '#ec4899']

watch(
  () => props.sites,
  (list) => {
    if (selectedIds.value.length === 0 && list.length >= 3) {
      selectedIds.value = list.slice(0, 3).map((s) => s.site_id)
    }
  },
  { immediate: true }
)

const selectedSites = computed(() =>
  props.sites.filter((s) => selectedIds.value.includes(s.site_id))
)

function toggleSite(id) {
  if (selectedIds.value.includes(id)) {
    selectedIds.value = selectedIds.value.filter((x) => x !== id)
  } else if (selectedIds.value.length < 4) {
    selectedIds.value = [...selectedIds.value, id]
  }
}

function renderRadar() {
  if (chart) chart.destroy()
  if (!radarCanvas.value || !selectedSites.value.length) return
  chart = new Chart(radarCanvas.value, {
    type: 'radar',
    data: {
      labels: ['Solar', 'Area', 'Grid', 'Slope', 'Road'],
      datasets: selectedSites.value.map((s, i) => ({
        label: s.site_name,
        data: [
          s.solar_irradiance_score,
          s.area_score,
          s.grid_distance_score,
          s.slope_score,
          s.infrastructure_score,
        ],
        borderColor: palette[i % palette.length],
        backgroundColor: palette[i % palette.length] + '22',
        borderWidth: 2,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { r: { min: 0, max: 100 } },
    },
  })
}

watch(
  selectedSites,
  async () => {
    await nextTick()
    renderRadar()
  },
  { immediate: true }
)

onBeforeUnmount(() => {
  if (chart) chart.destroy()
})
</script>
