<script setup lang="ts">
import { computed } from "vue";

import { percent } from "../../../contracts/trace";
import { type Audit, type Effect, number } from "../model/results";

const { data } = defineProps<{
    /** Контрольные проходы с занулением одной позиции и переносом из исходного прохода. */
    data: Audit;
}>();
const labels = computed(() => [
    "Ничего не возвращаем",
    `Вернули голову ${String(data.head)}`,
    `Вернули нейрон № ${String(data.neuron)}`,
    "Вернули оба выхода",
]);
function distance(row: Effect): number {
    return Math.abs(row.gap - data.base.gap);
}
const best = computed(() => data.recovery.toSorted((a, b) => distance(a) - distance(b))[0]);
</script>
<template>
    <h3>Можно ли восстановить прогноз?</h3>
    <p>
        Проверяем позицию с самым большим сдвигом. В четырёх проходах обнуляем один и тот же входной
        вектор, а на слое {{ data.layer }} возвращаем значения из исходного прохода в последнюю
        позицию.
    </p>
    <div class="origin">
        Вход без сигнала позиции {{ data.position }} · {{ data.tokens[data.position - 1] }}
    </div>
    <div class="branches">
        <div v-for="(row, i) in data.recovery" :key="i" class="branch">
            <b>{{ labels[i] }}</b>
            <span>Лидер: {{ row.leader }}</span>
            <span>{{ data.first }} · {{ percent(row.first) }}</span>
            <span>Разрыв: {{ number(row.gap) }}</span>
            <span>Отклонение: {{ number(distance(row)) }}</span>
        </div>
    </div>
    <p v-if="best">
        Ближе всего к исходному разрыву {{ number(data.base.gap) }}: «{{
            labels[data.recovery.indexOf(best)]
        }}». Совпадение одной разности логитов не означает, что восстановлено всё распределение.
    </p>
    <a
        :href="`/?lesson=features&layer=${data.layer}&neuron=${data.neuron}`"
        target="_blank"
        rel="noopener noreferrer"
        >Изучить нейрон № {{ data.neuron }} в микроскопе ↗</a
    >
</template>
<style scoped>
.origin {
    text-align: center;
    padding: 0.75rem;
    background: var(--color-wash);
    border-radius: 0.5rem;
}
.branches {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr));
    gap: 0.5rem;
}
.branch {
    position: relative;
    display: grid;
    padding: 0.75rem;
    margin-block-start: 1.75rem;
    border: 1px solid var(--color-edge);
    border-radius: 0.5rem;
    font-size: 0.875rem;
}
.branch::before {
    content: "↓";
    position: absolute;
    inset-block-end: 100%;
    inset-inline-start: 50%;
    color: var(--color-action);
    font-size: 1.125rem;
}
a {
    color: var(--color-action);
}
</style>
