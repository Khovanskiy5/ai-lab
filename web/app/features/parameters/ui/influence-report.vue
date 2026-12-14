<script setup lang="ts">
import { computed } from "vue";

import type { LabData, Removal } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";

const { scan } = defineProps<{
    /** Прогнозы без отдельных слоёв и голов. */
    scan: LabData["scan"];
}>();
const scale = 100;
const precision = 3;
function sorted(rows: Removal[]): Removal[] {
    return rows
        .slice()
        .sort((a, b) => Math.abs(b.score - scan.before) - Math.abs(a.score - scan.before));
}
function delta(score: number): string {
    return ((score - scan.before) * scale).toFixed(precision);
}
const groups = computed(() => [
    { name: "Слой", rows: sorted(scan.layers) },
    { name: "Голова", rows: sorted(scan.heads) },
]);
</script>

<template>
    <p>
        Исходный лидер <code>{{ scan.target }}</code> · {{ percent(scan.before) }}. Сортируем по
        величине изменения его вероятности. «−» означает падение при отключении. Это результат для
        одного примера.
    </p>
    <div class="results">
        <div v-for="group in groups" :key="group.name">
            <table class="report" :aria-label="`Влияние: ${group.name}`">
                <thead>
                    <tr>
                        <th>{{ group.name }}</th>
                        <th>Без него</th>
                        <th>Δ, п. п.</th>
                        <th>Лидер</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="item in group.rows" :key="item.index">
                        <td>{{ item.index }}</td>
                        <td>{{ percent(item.score) }}</td>
                        <td>{{ delta(item.score) }}</td>
                        <td>{{ item.leader }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>
</template>

<style scoped>
.results {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.9375rem;
}

.results > div {
    max-block-size: 28.125rem;
    overflow: auto;
}

@media (max-width: 56.25rem) {
    .results {
        grid-template-columns: minmax(0, 1fr);
    }
}
</style>
