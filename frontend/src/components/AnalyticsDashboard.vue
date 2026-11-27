<template>
  <div v-if="stats" class="space-y-5">
    <!-- KPI Cards -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
        <div class="text-xs font-medium text-slate-500 uppercase">Total Analyzed Sites</div>
        <div class="text-3xl font-extrabold text-slate-900 mt-1">{{ stats.total_sites }}</div>
        <div class="text-xs text-emerald-600 mt-1">{{ stats.suitable_sites_count }} viable (score &ge; 60)</div>
      </div>
      <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
        <div class="text-xs font-medium text-slate-500 uppercase">Average Suitability</div>
        <div class="text-3xl font-extrabold text-slate-900 mt-1">{{ stats.avg_score.toFixed(1) }}</div>
        <div class="text-xs text-slate-500 mt-1">Std Dev: &plusmn;{{ stats.std_dev.toFixed(1) }} (Min {{ stats.min_score.toFixed(1) }})</div>
      </div>
      <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
        <div class="text-xs font-medium text-slate-500 uppercase">Top Site Score</div>
        <div class="text-3xl font-extrabold text-emerald-600 mt-1">{{ stats.max_score.toFixed(1) }}</div>
        <div class="text-xs text-slate-500 mt-1 truncate">{{ stats.top_sites[0]?.site_name }}</div>
      </div>
      <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
        <div class="text-xs font-medium text-slate-500 uppercase">Est. Portfolio Capacity</div>
        <div class="text-3xl font-extrabold text-amber-600 mt-1">{{ stats.total_estimated_capacity_mw }} MW</div>
        <div class="text-xs text-slate-500 mt-1">{{ stats.excellent_sites_count }} Excellent tier sites</div>
      </div>
    </div>

    <!-- Charts -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
        <h3 class="font-bold text-slate-800 text-sm mb-3">Suitability Score Distribution</h3>
        <div class="h-64"><canvas ref="distCanvas"></canvas></div>
      </div>
      <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
        <h3 class="font-bold text-slate-800 text-sm mb-3">Average Score by Land Type</h3>
        <div class="h-64"><canvas ref="landCanvas"></canvas></div>
      </div>
    </div>

    <!-- Top 10 Recommended Sites Table -->
    <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
      <div class="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
        <h3 class="font-bold text-slate-800">Top 10 Recommended Solar Sites</h3>
        <span class="text-xs text-slate-500">Click any row to inspect on map</span>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-sm text-left">
          <thead class="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th class="px-4 py-3">Rank</th>
              <th class="px-4 py-3">Site Name</th>
              <th class="px-4 py-3">Land Type</th>
              <th class="px-4 py-3">Solar (kWh/m²)</th>
              <th class="px-4 py-3">Area (m²)</th>
              <th class="px-4 py-3">Grid (km)</th>
              <th class="px-4 py-3">Est. MW</th>
              <th class="px-4 py-3 text-right">Score</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr
              v-for="(site, idx) in stats.top_sites"
              :key="site.site_id"
              @click="$emit('inspect-site', site.site_id)"
              class="hover:bg-emerald-50/50 cursor-pointer transition"
            >
              <td class="px-4 py-3 font-bold text-slate-500">#{{ idx + 1 }}</td>
              <td class="px-4 py-3 font-semibold text-slate-900">{{ site.site_name }}</td>
              <td class="px-4 py-3 text-slate-600">{{ site.land_type }}</td>
              <td class="px-4 py-3">{{ site.solar_irradiance_kwh }}</td>
              <td class="px-4 py-3">{{ site.area_sqm.toLocaleString() }}</td>
              <td class="px-4 py-3">{{ site.grid_distance_km }}</td>
              <td class="px-4 py-3 font-medium text-amber-700">{{ site.estimated_capacity_mw }}</td>
              <td class="px-4 py-3 text-right">
                <span class="px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800">
                  {{ site.total_suitability_score.toFixed(1) }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { Chart, BarController, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from 'chart.js'

Chart.register(BarController, BarElement, CategoryScale, LinearScale, Tooltip, Legend)

const props = defineProps({
  stats: { type: Object, default: null },
})
defineEmits(['inspect-site'])

const distCanvas = ref(null)
const landCanvas = ref(null)
let distChart = null
let landChart = null

function renderCharts() {
  if (!props.stats) return
  if (distChart) distChart.destroy()
  if (landChart) landChart.destroy()

  if (distCanvas.value) {
    distChart = new Chart(distCanvas.value, {
      type: 'bar',
      data: {
        labels: props.stats.score_distribution.map((d) => `${d.label} (${d.range})`),
        datasets: [
          {
            label: 'Sites',
            data: props.stats.score_distribution.map((d) => d.count),
            backgroundColor: ['#10b981', '#0ea5e9', '#f59e0b', '#f97316', '#f43f5e'],
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
      },
    })
  }

  if (landCanvas.value) {
    landChart = new Chart(landCanvas.value, {
      type: 'bar',
      data: {
        labels: props.stats.land_type_breakdown.map((l) => l.land_type),
        datasets: [
          {
            label: 'Avg Score',
            data: props.stats.land_type_breakdown.map((l) => l.avg_score),
            backgroundColor: '#0f172a',
            borderRadius: 6,
          },
        ],
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { min: 0, max: 100 } },
      },
    })
  }
}

watch(
  () => props.stats,
  async () => {
    await nextTick()
    renderCharts()
  },
  { immediate: true, deep: true }
)

onBeforeUnmount(() => {
  if (distChart) distChart.destroy()
  if (landChart) landChart.destroy()
})
</script>
