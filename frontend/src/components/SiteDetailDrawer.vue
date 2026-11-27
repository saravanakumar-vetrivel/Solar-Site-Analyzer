<template>
  <div v-if="site" class="fixed inset-y-0 right-0 z-40 w-full max-w-md bg-white shadow-2xl border-l border-slate-200 flex flex-col">
    <div class="p-5 border-b border-slate-200 flex items-start justify-between bg-slate-900 text-white">
      <div>
        <div class="flex items-center gap-2">
          <span class="text-xs font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full" :class="badgeClass">
            {{ site.category }}
          </span>
          <span v-if="site.rank" class="text-xs text-slate-300">
            Rank #{{ site.rank }} of {{ site.total_sites }}
          </span>
        </div>
        <h2 class="text-lg font-bold mt-1.5">{{ site.site_name }}</h2>
        <p class="text-xs text-slate-400 mt-0.5">
          {{ site.land_type }} • {{ site.region }} • {{ site.latitude.toFixed(4) }}, {{ site.longitude.toFixed(4) }}
        </p>
      </div>
      <button @click="$emit('close')" class="text-slate-400 hover:text-white text-xl leading-none p-1">&times;</button>
    </div>

    <div class="flex-1 overflow-y-auto p-5 space-y-5">
      <div class="grid grid-cols-2 gap-3">
        <div class="bg-slate-50 rounded-xl p-3.5 border border-slate-200">
          <div class="text-xs text-slate-500">Suitability Score</div>
          <div class="text-3xl font-extrabold text-slate-900 mt-0.5">{{ site.total_suitability_score.toFixed(1) }}<span class="text-sm font-normal text-slate-400">/100</span></div>
        </div>
        <div class="bg-amber-50 rounded-xl p-3.5 border border-amber-200">
          <div class="text-xs text-amber-700">Est. Capacity</div>
          <div class="text-3xl font-extrabold text-amber-900 mt-0.5">{{ site.estimated_capacity_mw }} <span class="text-sm font-semibold">MW</span></div>
        </div>
      </div>

      <div>
        <h3 class="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">Factor Score Breakdown</h3>
        <div class="space-y-2.5">
          <div v-for="factor in factors" :key="factor.label">
            <div class="flex justify-between text-xs mb-1">
              <span class="font-medium text-slate-700">{{ factor.label }} <span class="text-slate-400">({{ factor.raw }})</span></span>
              <span class="font-bold text-slate-900">{{ factor.score.toFixed(1) }}</span>
            </div>
            <div class="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
              <div class="h-full rounded-full transition-all duration-300" :style="{ width: factor.score + '%', backgroundColor: factor.color }"></div>
            </div>
          </div>
        </div>
      </div>

      <div class="bg-slate-50 rounded-xl p-3 border border-slate-200">
        <h3 class="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">Suitability Profile</h3>
        <div class="h-56">
          <canvas ref="radarCanvas"></canvas>
        </div>
      </div>

      <div class="grid grid-cols-2 gap-2 text-xs">
        <div class="p-2.5 bg-slate-50 rounded-lg border border-slate-100">
          <span class="text-slate-500 block">Elevation</span>
          <span class="font-semibold text-slate-800">{{ site.elevation_m }} m</span>
        </div>
        <div class="p-2.5 bg-slate-50 rounded-lg border border-slate-100">
          <span class="text-slate-500 block">Available Area</span>
          <span class="font-semibold text-slate-800">{{ site.area_sqm.toLocaleString() }} m²</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch, nextTick } from 'vue'
import { Chart, RadarController, RadialLinearScale, PointElement, LineElement, Filler, Tooltip } from 'chart.js'

Chart.register(RadarController, RadialLinearScale, PointElement, LineElement, Filler, Tooltip)

const props = defineProps({
  site: { type: Object, default: null },
})
defineEmits(['close'])

const radarCanvas = ref(null)
let chartInstance = null

const badgeClass = computed(() => {
  const s = props.site?.total_suitability_score ?? 0
  if (s >= 80) return 'bg-emerald-500/20 text-emerald-300'
  if (s >= 60) return 'bg-sky-500/20 text-sky-300'
  if (s >= 40) return 'bg-amber-500/20 text-amber-300'
  return 'bg-rose-500/20 text-rose-300'
})

const factors = computed(() => {
  if (!props.site) return []
  return [
    { label: 'Solar Irradiance', raw: `${props.site.solar_irradiance_kwh} kWh/m²/d`, score: props.site.solar_irradiance_score, color: '#f59e0b' },
    { label: 'Available Area', raw: `${(props.site.area_sqm / 10000).toFixed(2)} ha`, score: props.site.area_score, color: '#10b981' },
    { label: 'Grid Proximity', raw: `${props.site.grid_distance_km} km`, score: props.site.grid_distance_score, color: '#3b82f6' },
    { label: 'Terrain Slope', raw: `${props.site.slope_degrees}°`, score: props.site.slope_score, color: '#8b5cf6' },
    { label: 'Road Access', raw: `${props.site.road_distance_km} km`, score: props.site.infrastructure_score, color: '#ec4899' },
  ]
})

function renderChart() {
  if (chartInstance) {
    chartInstance.destroy()
    chartInstance = null
  }
  if (!props.site || !radarCanvas.value) return
  chartInstance = new Chart(radarCanvas.value, {
    type: 'radar',
    data: {
      labels: ['Solar', 'Area', 'Grid', 'Slope', 'Road'],
      datasets: [
        {
          label: props.site.site_name,
          data: [
            props.site.solar_irradiance_score,
            props.site.area_score,
            props.site.grid_distance_score,
            props.site.slope_score,
            props.site.infrastructure_score,
          ],
          backgroundColor: 'rgba(16, 185, 129, 0.2)',
          borderColor: '#10b981',
          pointBackgroundColor: '#10b981',
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: { min: 0, max: 100, ticks: { stepSize: 25, backdropColor: 'transparent' } },
      },
      plugins: { legend: { display: false } },
    },
  })
}

watch(
  () => props.site,
  async () => {
    await nextTick()
    renderChart()
  },
  { immediate: true }
)

onBeforeUnmount(() => {
  if (chartInstance) chartInstance.destroy()
})
</script>
